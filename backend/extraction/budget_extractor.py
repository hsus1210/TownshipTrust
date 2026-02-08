"""Budget PDF extraction module for township budget documents."""

import re
import pdfplumber
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict
from dataclasses import dataclass, field


@dataclass
class BudgetItem:
    """A single line item from a budget."""
    gl_code: Optional[str] = None
    account_name: str = ""
    description: Optional[str] = None
    department: Optional[str] = None
    fund_name: Optional[str] = None
    budgeted_amount: float = 0.0
    previous_year_amount: Optional[float] = None
    category: Optional[str] = None  # revenue, expense, capital


@dataclass
class BudgetData:
    """Extracted budget data."""
    fiscal_year: str
    budget_type: str  # 'adopted', 'proposed', 'amended'
    total_revenue: float = 0.0
    total_expenditure: float = 0.0
    line_items: List[BudgetItem] = field(default_factory=list)
    funds: Dict[str, float] = field(default_factory=dict)  # fund_name -> total


class BudgetExtractor:
    """Extract structured data from township budget PDFs."""

    def __init__(self, pdf_path: Path):
        self.pdf_path = pdf_path
        self.text_content = ""

    def extract(self) -> BudgetData:
        """Main extraction method."""
        with pdfplumber.open(self.pdf_path) as pdf:
            # Extract all text
            self.text_content = "\n".join(page.extract_text() or "" for page in pdf.pages)

        # Parse basic metadata
        fiscal_year = self._extract_fiscal_year()
        budget_type = self._extract_budget_type()

        # Extract line items
        line_items = self._extract_line_items()

        # Calculate totals
        total_revenue = sum(item.budgeted_amount for item in line_items if item.category == 'revenue')
        total_expenditure = sum(item.budgeted_amount for item in line_items if item.category == 'expense')

        # Group by fund
        funds = {}
        for item in line_items:
            if item.fund_name:
                funds[item.fund_name] = funds.get(item.fund_name, 0.0) + item.budgeted_amount

        return BudgetData(
            fiscal_year=fiscal_year,
            budget_type=budget_type,
            total_revenue=total_revenue,
            total_expenditure=total_expenditure,
            line_items=line_items,
            funds=funds
        )

    def _extract_fiscal_year(self) -> str:
        """Extract fiscal year from document."""
        # Look for patterns like "2023-2024", "FY 2023", "2023/2024"
        patterns = [
            r'(?:FY\s*)?(\d{4})[/-](\d{2,4})',  # 2023-2024 or FY 2023-24
            r'(?:Fiscal Year|FY)\s*(\d{4})',     # Fiscal Year 2023
            r'(\d{4})\s*Budget',                  # 2023 Budget
        ]

        for pattern in patterns:
            match = re.search(pattern, self.text_content, re.IGNORECASE)
            if match:
                if len(match.groups()) == 2:
                    year1, year2 = match.groups()
                    # Handle 2-digit year
                    if len(year2) == 2:
                        year2 = year1[:2] + year2
                    return f"{year1}-{year2}"
                else:
                    year = match.group(1)
                    # Assume fiscal year spans to next year
                    return f"{year}-{int(year)+1}"

        # Fallback: extract from filename
        filename = self.pdf_path.name
        match = re.search(r'(\d{4})[/-]?(\d{2,4})?', filename)
        if match:
            year1 = match.group(1)
            year2 = match.group(2)
            if year2:
                if len(year2) == 2:
                    year2 = year1[:2] + year2
                return f"{year1}-{year2}"
            return f"{year1}-{int(year1)+1}"

        return "Unknown"

    def _extract_budget_type(self) -> str:
        """Determine if this is adopted, proposed, or amended budget."""
        text_lower = self.text_content.lower()

        if 'adopted' in text_lower or 'final' in text_lower:
            return 'adopted'
        elif 'proposed' in text_lower or 'draft' in text_lower:
            return 'proposed'
        elif 'amended' in text_lower or 'revised' in text_lower:
            return 'amended'

        # Check filename
        filename_lower = self.pdf_path.name.lower()
        if 'adopted' in filename_lower:
            return 'adopted'
        elif 'proposed' in filename_lower:
            return 'proposed'
        elif 'resolution' in filename_lower:
            return 'adopted'

        return 'adopted'  # Default assumption

    def _extract_line_items(self) -> List[BudgetItem]:
        """Extract individual budget line items."""
        line_items = []

        lines = self.text_content.split('\n')
        current_fund = None
        current_department = None
        current_category = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Detect fund headers (e.g., "General Fund", "Water & Sewer Fund")
            if self._is_fund_header(line):
                current_fund = line.replace('FUND', '').replace('Fund', '').strip()
                continue

            # Detect department headers
            if self._is_department_header(line):
                current_department = line
                continue

            # Detect category (Revenue vs Expenditure)
            if re.search(r'\b(revenue|revenues|receipts)\b', line, re.IGNORECASE):
                current_category = 'revenue'
                continue
            elif re.search(r'\b(expenditure|expenditures|expenses|appropriation)\b', line, re.IGNORECASE):
                current_category = 'expense'
                continue

            # Try to parse as line item
            item = self._parse_line_item(line, current_fund, current_department, current_category)
            if item and item.budgeted_amount > 0:
                line_items.append(item)

        return line_items

    def _is_fund_header(self, line: str) -> bool:
        """Check if line is a fund header."""
        fund_keywords = ['fund', 'general fund', 'water', 'sewer', 'special', 'capital']
        line_lower = line.lower()

        # Must contain "fund" and be relatively short (headers are concise)
        if 'fund' in line_lower and len(line) < 50:
            # Check if it contains fund type keywords
            return any(keyword in line_lower for keyword in fund_keywords)

        return False

    def _is_department_header(self, line: str) -> bool:
        """Check if line is a department/section header."""
        dept_keywords = ['department', 'administration', 'public works', 'police', 'fire',
                         'clerk', 'treasurer', 'assessor', 'building', 'planning', 'recreation']
        line_lower = line.lower()

        # Headers are typically short and in title case
        if len(line) < 60 and any(keyword in line_lower for keyword in dept_keywords):
            return True

        return False

    def _parse_line_item(self, line: str, fund: Optional[str],
                         department: Optional[str], category: Optional[str]) -> Optional[BudgetItem]:
        """Parse a single line item."""
        # Look for GL codes (various formats: 101-101-101, 101.101, etc.)
        gl_match = re.search(r'\b(\d{2,3}[-.\s]\d{2,3}[-.\s]?\d{2,3})\b', line)
        gl_code = gl_match.group(1) if gl_match else None

        # Extract amounts (look for dollar amounts: $1,234.56 or 1,234.56 or 1234.56)
        amount_pattern = r'\$?\s*([\d,]+\.?\d{0,2})\s*(?:\$|$)'
        amounts = re.findall(amount_pattern, line.replace(',', ''))

        if not amounts:
            return None

        # Parse the largest amount as budgeted amount
        try:
            budgeted = float(max(amounts, key=lambda x: float(x)))
            if budgeted < 1:  # Skip trivial amounts
                return None
        except (ValueError, TypeError):
            return None

        # Previous year amount (if multiple amounts, second might be prior year)
        previous_year = None
        if len(amounts) > 1:
            try:
                previous_year = float(amounts[-2])
            except (ValueError, TypeError):
                pass

        # Extract account name (text before first amount)
        first_amount_pos = line.find(amounts[0])
        account_text = line[:first_amount_pos] if first_amount_pos > 0 else line

        # Clean up account name (remove GL code if present)
        if gl_code:
            account_text = account_text.replace(gl_code, '')
        account_name = account_text.strip()

        # Skip header rows and non-item lines
        if not account_name or len(account_name) < 3:
            return None

        skip_keywords = ['total', 'subtotal', 'page', 'budget', 'fund', 'summary']
        if any(keyword in account_name.lower() for keyword in skip_keywords):
            return None

        return BudgetItem(
            gl_code=gl_code,
            account_name=account_name,
            department=department,
            fund_name=fund,
            budgeted_amount=budgeted,
            previous_year_amount=previous_year,
            category=category
        )


def extract_budget(pdf_path: Path) -> Optional[BudgetData]:
    """
    Extract budget data from a PDF file.

    Args:
        pdf_path: Path to the budget PDF file

    Returns:
        BudgetData object with extracted information, or None if extraction fails
    """
    try:
        extractor = BudgetExtractor(pdf_path)
        return extractor.extract()
    except Exception as e:
        print(f"Error extracting budget from {pdf_path}: {e}")
        return None


if __name__ == "__main__":
    # Test with a sample budget PDF
    import sys

    if len(sys.argv) > 1:
        pdf_path = Path(sys.argv[1])
    else:
        # Default to testing with first budget PDF found
        data_dir = Path(__file__).parent.parent.parent / "data" / "pdfs"
        budget_pdfs = sorted(data_dir.glob("*budget*.pdf"))
        if not budget_pdfs:
            print("No budget PDFs found in data/pdfs/")
            sys.exit(1)
        pdf_path = budget_pdfs[0]

    print(f"Extracting budget from: {pdf_path.name}\n")

    budget = extract_budget(pdf_path)
    if budget:
        print(f"Fiscal Year: {budget.fiscal_year}")
        print(f"Budget Type: {budget.budget_type}")
        print(f"Total Revenue: ${budget.total_revenue:,.2f}")
        print(f"Total Expenditure: ${budget.total_expenditure:,.2f}")
        print(f"\nFunds:")
        for fund_name, amount in budget.funds.items():
            print(f"  {fund_name}: ${amount:,.2f}")
        print(f"\nLine Items: {len(budget.line_items)}")

        # Show first few line items
        print("\nSample Line Items:")
        for item in budget.line_items[:10]:
            print(f"  {item.gl_code or 'N/A':<15} {item.account_name:<40} ${item.budgeted_amount:>12,.2f}")
    else:
        print("Failed to extract budget data")
