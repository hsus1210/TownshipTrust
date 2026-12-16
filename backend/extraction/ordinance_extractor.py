"""PDF extraction module for township ordinances."""

import re
import sys
import pdfplumber
from pathlib import Path
from datetime import datetime, date
from typing import Optional
from dataclasses import dataclass

sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_connection


@dataclass
class OrdinanceData:
    """Extracted ordinance data."""
    ordinance_number: str
    title: str
    full_text: str
    category: Optional[str] = None
    effective_date: Optional[date] = None
    adoption_date: Optional[date] = None
    summary: Optional[str] = None
    pdf_source: Optional[str] = None


class OrdinanceExtractor:
    """Extract structured data from township ordinance PDFs."""

    # Category keywords for classification
    CATEGORY_KEYWORDS = {
        "zoning": ["zoning", "zone", "land use", "setback", "lot", "residential", "commercial", "industrial"],
        "firearms": ["firearm", "gun", "weapon", "discharge", "ammunition", "pistol", "rifle"],
        "assembly": ["assembly", "parade", "protest", "demonstration", "gathering", "permit"],
        "property": ["property", "nuisance", "blight", "maintenance", "junk", "abandoned"],
        "noise": ["noise", "sound", "decibel", "quiet", "amplification"],
        "licensing": ["license", "permit", "registration", "vendor", "business"],
        "animals": ["animal", "dog", "pet", "livestock", "kennel"],
        "signs": ["sign", "billboard", "advertising", "banner"],
        "utilities": ["water", "sewer", "utility", "connection"],
        "general": []  # Default
    }

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.text = ""
        self.pages = []

    def extract_text(self) -> str:
        """Extract all text from the PDF."""
        with pdfplumber.open(self.pdf_path) as pdf:
            self.pages = [page.extract_text() or "" for page in pdf.pages]
            self.text = "\n".join(self.pages)
        return self.text

    def parse_date(self, date_str: str) -> Optional[date]:
        """Parse various date formats."""
        if not date_str:
            return None

        date_str = date_str.strip()
        # Remove ordinal suffixes
        date_str = re.sub(r'(\d+)(ST|ND|RD|TH)', r'\1', date_str, flags=re.IGNORECASE)

        formats = [
            "%B %d, %Y",
            "%B %d %Y",
            "%m/%d/%Y",
            "%m-%d-%Y",
            "%Y-%m-%d",
            "%d %B %Y",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue
        return None

    def extract_ordinance_number(self) -> Optional[str]:
        """Extract ordinance number from text."""
        patterns = [
            r'ORDINANCE\s+(?:NO\.?|NUMBER|#)\s*([0-9\-]+)',
            r'ORDINANCE\s+([0-9]{4}-[0-9]+)',
            r'ORD\.?\s+(?:NO\.?|#)\s*([0-9\-]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return None

    def extract_title(self) -> str:
        """Extract ordinance title."""
        patterns = [
            # "AN ORDINANCE TO..." pattern
            r'AN\s+ORDINANCE\s+(TO\s+[^\n]+)',
            # "ORDINANCE NO. X - Title" pattern
            r'ORDINANCE\s+(?:NO\.?|NUMBER|#)\s*[0-9\-]+[\s\-:]+([^\n]+)',
            # "TITLE:" pattern
            r'TITLE:?\s*([^\n]+)',
            # First non-header paragraph
            r'(?:TOWNSHIP|COUNTY|STATE).*?\n\n([^\n]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                title = match.group(1).strip()
                # Clean up title
                title = re.sub(r'\s+', ' ', title)
                title = title.rstrip('.')
                if len(title) > 10:  # Reasonable title length
                    return title[:500]  # Limit length

        # Fallback: use first 100 chars of text
        clean_text = re.sub(r'\s+', ' ', self.text[:500])
        return clean_text[:100] + "..."

    def extract_effective_date(self) -> Optional[date]:
        """Extract when ordinance takes effect."""
        patterns = [
            r'(?:EFFECTIVE|TAKES?\s+EFFECT)(?:\s+ON)?:?\s*([A-Z]+\s+\d+,?\s+\d{4})',
            r'(?:EFFECTIVE|TAKES?\s+EFFECT)(?:\s+ON)?:?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})',
            r'(?:SHALL\s+)?(?:BECOME|BE)\s+EFFECTIVE\s+(?:ON\s+)?([A-Z]+\s+\d+,?\s+\d{4})',
            r'EFFECTIVE\s+DATE:?\s*([^\n]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                date_str = match.group(1).strip()
                parsed = self.parse_date(date_str)
                if parsed:
                    return parsed

        return None

    def extract_adoption_date(self) -> Optional[date]:
        """Extract when ordinance was adopted."""
        patterns = [
            r'(?:ADOPTED|ENACTED|PASSED)(?:\s+ON)?:?\s*([A-Z]+\s+\d+,?\s+\d{4})',
            r'(?:ADOPTED|ENACTED|PASSED)(?:\s+ON)?:?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})',
            r'(?:ADOPTED|ENACTED|PASSED)\s+(?:BY|THIS)\s+.+?(?:ON\s+)?([A-Z]+\s+\d+,?\s+\d{4})',
        ]

        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                date_str = match.group(1).strip()
                parsed = self.parse_date(date_str)
                if parsed:
                    return parsed

        return None

    def classify_category(self) -> str:
        """Classify the ordinance category based on content."""
        text_lower = self.text.lower()

        scores = {}
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            if not keywords:
                continue
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                scores[category] = score

        if scores:
            # Return category with highest score
            return max(scores, key=scores.get)

        return "general"

    def extract_summary(self) -> Optional[str]:
        """Extract or generate a summary of the ordinance."""
        # Look for "PURPOSE" or "INTENT" section
        patterns = [
            r'(?:PURPOSE|INTENT|WHEREAS|PREAMBLE):?\s*(.{100,500})',
            r'SECTION\s+1[\.:]?\s*(?:PURPOSE|INTENT)?[\.:]?\s*(.{100,500})',
        ]

        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE | re.DOTALL)
            if match:
                summary = match.group(1).strip()
                summary = re.sub(r'\s+', ' ', summary)
                return summary[:500]

        # Fallback: first substantial paragraph
        paragraphs = re.split(r'\n\s*\n', self.text)
        for para in paragraphs[1:5]:  # Skip header
            para = para.strip()
            if len(para) > 100:
                return re.sub(r'\s+', ' ', para)[:500]

        return None

    def extract(self) -> OrdinanceData:
        """Extract all ordinance data from the PDF."""
        self.extract_text()

        return OrdinanceData(
            ordinance_number=self.extract_ordinance_number() or "UNKNOWN",
            title=self.extract_title(),
            full_text=self.text,
            category=self.classify_category(),
            effective_date=self.extract_effective_date(),
            adoption_date=self.extract_adoption_date(),
            summary=self.extract_summary(),
            pdf_source=self.pdf_path.name,
        )


def extract_ordinance(pdf_path: str) -> OrdinanceData:
    """Convenience function to extract ordinance data from a PDF."""
    extractor = OrdinanceExtractor(pdf_path)
    return extractor.extract()


def process_ordinance_pdf(
    pdf_path: str,
    township_id: int = 1,
    override_number: str = None,
    override_title: str = None,
    override_category: str = None
) -> int:
    """
    Process an ordinance PDF and store in database.

    Args:
        pdf_path: Path to PDF file
        township_id: Township ID
        override_*: Optional overrides for extracted values

    Returns:
        Ordinance ID in database
    """
    data = extract_ordinance(pdf_path)

    conn = get_connection()
    cursor = conn.cursor()

    ordinance_number = override_number or data.ordinance_number
    title = override_title or data.title
    category = override_category or data.category

    try:
        cursor.execute("""
            INSERT INTO ordinances
            (township_id, ordinance_number, title, full_text, category,
             effective_date, adoption_date, pdf_source, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active')
            ON CONFLICT(township_id, ordinance_number)
            DO UPDATE SET
                title = excluded.title,
                full_text = excluded.full_text,
                category = excluded.category,
                effective_date = COALESCE(excluded.effective_date, effective_date),
                adoption_date = excluded.adoption_date,
                pdf_source = excluded.pdf_source
        """, (
            township_id,
            ordinance_number,
            title,
            data.full_text,
            category,
            data.effective_date.isoformat() if data.effective_date else None,
            data.adoption_date.isoformat() if data.adoption_date else None,
            data.pdf_source
        ))

        # Get the ID (either new or existing)
        cursor.execute(
            "SELECT id FROM ordinances WHERE township_id = ? AND ordinance_number = ?",
            (township_id, ordinance_number)
        )
        ordinance_id = cursor.fetchone()[0]

        conn.commit()
        print(f"Processed ordinance {ordinance_number}: {title[:50]}...")

    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

    return ordinance_id


def process_all_ordinance_pdfs(directory: str = None) -> dict:
    """
    Fill in the text of uploaded ordinances.

    Each file only updates the record it was uploaded for. The ordinance number
    printed in the PDF never decides which record is changed.

    Args:
        directory: Directory containing PDFs (defaults to data/ordinances, where uploads are saved)

    Returns:
        Dict with processing results
    """
    if directory is None:
        directory = Path(__file__).parent.parent.parent / "data" / "ordinances"
    else:
        directory = Path(directory)

    results = {
        "processed": 0,
        "errors": [],
        "ordinances": []
    }

    for pdf_path in sorted(directory.glob("*.pdf")):
        try:
            conn = get_connection()
            record = conn.execute(
                "SELECT township_id, ordinance_number, title, category FROM ordinances WHERE pdf_source = ?",
                (pdf_path.name,)
            ).fetchone()
            conn.close()
            if record is None:
                raise ValueError("no ordinance record was uploaded with this file")

            printed = extract_ordinance(str(pdf_path)).ordinance_number
            if printed not in ("UNKNOWN", record["ordinance_number"]):
                raise ValueError(
                    f"the PDF says ordinance {printed}, but it was uploaded as {record['ordinance_number']}")

            ord_id = process_ordinance_pdf(
                str(pdf_path), record["township_id"], override_number=record["ordinance_number"],
                override_title=record["title"], override_category=record["category"])
            results["processed"] += 1
            results["ordinances"].append({
                "id": ord_id,
                "filename": pdf_path.name
            })
        except Exception as e:
            results["errors"].append(f"{pdf_path.name}: {str(e)}")

    return results


if __name__ == "__main__":
    if len(sys.argv) > 1:
        data = extract_ordinance(sys.argv[1])
        print(f"Ordinance: {data.ordinance_number}")
        print(f"Title: {data.title}")
        print(f"Category: {data.category}")
        print(f"Effective Date: {data.effective_date}")
        print(f"Adoption Date: {data.adoption_date}")
        print(f"Summary: {data.summary}")
        print(f"Full text length: {len(data.full_text)} chars")
    else:
        print("Usage: python ordinance_extractor.py <pdf_path>")
