"""Load budget data from PDFs into the database."""

from pathlib import Path
import sys
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_connection
from extraction.budget_extractor import extract_budget, BudgetData


def load_budget(budget_data: BudgetData, township_id: int = 1, pdf_filename: str = "") -> int:
    """
    Load budget data into the database.

    Args:
        budget_data: Extracted budget data
        township_id: Township ID (default 1 for Flushing Township)
        pdf_filename: Original PDF filename

    Returns:
        budget_id: ID of created budget record
    """
    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Insert budget record
        cursor.execute("""
            INSERT INTO budgets
            (township_id, fiscal_year, budget_type, total_revenue, total_expenditure,
             adoption_date, pdf_source, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            township_id,
            budget_data.fiscal_year,
            budget_data.budget_type,
            budget_data.total_revenue,
            budget_data.total_expenditure,
            None,  # adoption_date - could parse from document
            pdf_filename,
            datetime.now().isoformat()
        ))

        budget_id = cursor.lastrowid

        # Insert budget items
        for item in budget_data.line_items:
            cursor.execute("""
                INSERT INTO budget_items
                (budget_id, gl_code, account_name, description, department, fund_name,
                 budgeted_amount, previous_year_amount, category)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                budget_id,
                item.gl_code,
                item.account_name,
                item.description,
                item.department,
                item.fund_name,
                item.budgeted_amount,
                item.previous_year_amount,
                item.category
            ))

        conn.commit()
        print(f"✓ Loaded budget {budget_data.fiscal_year} ({budget_data.budget_type})")
        print(f"  - Budget ID: {budget_id}")
        print(f"  - Line items: {len(budget_data.line_items)}")
        print(f"  - Total revenue: ${budget_data.total_revenue:,.2f}")
        print(f"  - Total expenditure: ${budget_data.total_expenditure:,.2f}")

        return budget_id

    except Exception as e:
        conn.rollback()
        print(f"✗ Error loading budget: {e}")
        raise
    finally:
        conn.close()


def budget_exists(fiscal_year: str, budget_type: str, township_id: int = 1) -> bool:
    """Check if budget already exists in database."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id FROM budgets
        WHERE township_id = ? AND fiscal_year = ? AND budget_type = ?
    """, (township_id, fiscal_year, budget_type))

    result = cursor.fetchone()
    conn.close()

    return result is not None


def process_all_budgets(pdf_dir: Path = None, township_id: int = 1):
    """Process all budget PDFs in the specified directory."""
    if pdf_dir is None:
        pdf_dir = Path(__file__).parent.parent.parent / "data" / "pdfs"

    # Find all budget PDFs
    budget_pdfs = sorted(pdf_dir.glob("*budget*.pdf"))

    if not budget_pdfs:
        print(f"No budget PDFs found in {pdf_dir}")
        return

    print(f"\nProcessing {len(budget_pdfs)} budget PDFs...\n")

    processed = 0
    skipped = 0
    failed = 0

    for pdf_path in budget_pdfs:
        print(f"\nProcessing: {pdf_path.name}")

        try:
            # Extract budget data
            budget_data = extract_budget(pdf_path)

            if not budget_data:
                print(f"  ✗ Extraction failed")
                failed += 1
                continue

            # Check if already in database
            if budget_exists(budget_data.fiscal_year, budget_data.budget_type, township_id):
                print(f"  ⊙ Already in database (skipping)")
                skipped += 1
                continue

            # Load into database
            load_budget(budget_data, township_id, pdf_path.name)
            processed += 1

        except Exception as e:
            print(f"  ✗ Error: {e}")
            failed += 1

    print(f"\n=== Budget Processing Summary ===")
    print(f"Processed: {processed}")
    print(f"Skipped (already in DB): {skipped}")
    print(f"Failed: {failed}")
    print(f"Total: {len(budget_pdfs)}")


def print_budget_summary():
    """Print summary of budgets in database."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            b.fiscal_year,
            b.budget_type,
            COUNT(bi.id) as item_count,
            b.total_revenue,
            b.total_expenditure
        FROM budgets b
        LEFT JOIN budget_items bi ON b.id = bi.budget_id
        GROUP BY b.id
        ORDER BY b.fiscal_year DESC
    """)

    results = cursor.fetchall()
    conn.close()

    if not results:
        print("\nNo budgets in database")
        return

    print("\n=== Budgets in Database ===")
    for row in results:
        fiscal_year, budget_type, item_count, revenue, expenditure = row
        print(f"\n{fiscal_year} ({budget_type})")
        print(f"  Line items: {item_count}")
        print(f"  Revenue: ${revenue:,.2f}")
        print(f"  Expenditure: ${expenditure:,.2f}")


if __name__ == "__main__":
    # Check for command line arguments
    if len(sys.argv) > 1:
        # Process specific PDF
        pdf_path = Path(sys.argv[1])
        if not pdf_path.exists():
            print(f"Error: File not found: {pdf_path}")
            sys.exit(1)

        print(f"Processing single budget: {pdf_path.name}\n")
        budget_data = extract_budget(pdf_path)

        if budget_data:
            if budget_exists(budget_data.fiscal_year, budget_data.budget_type):
                print("Budget already exists in database")
            else:
                load_budget(budget_data, 1, pdf_path.name)
        else:
            print("Failed to extract budget data")
            sys.exit(1)
    else:
        # Process all budgets
        process_all_budgets()

    # Print summary
    print_budget_summary()
