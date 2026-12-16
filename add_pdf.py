#!/usr/bin/env python3
"""
Add new PDF meeting minutes to the Township Trust database.

Usage:
    python3 add_pdf.py <path_to_pdf>
    python3 add_pdf.py <path_to_pdf> <another_pdf> ...
    python3 add_pdf.py /path/to/folder/*.pdf

Examples:
    python3 add_pdf.py ~/Downloads/251112m.pdf
    python3 add_pdf.py "../Township Minutes 2025/"*.pdf
"""

import sys
import shutil
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from database import get_connection, init_db
from extraction.data_loader import get_file_hash, is_duplicate, process_pdf


def add_pdf(pdf_path: str, pdf_dir: Path) -> dict:
    """
    Add a single PDF to the system.

    Returns dict with status info.
    """
    source = Path(pdf_path).resolve()

    if not source.exists():
        return {"status": "error", "message": f"File not found: {pdf_path}"}

    if not source.suffix.lower() == '.pdf':
        return {"status": "error", "message": f"Not a PDF file: {pdf_path}"}

    # Calculate hash
    file_hash = get_file_hash(source)

    if is_duplicate(file_hash):
        return {
            "status": "skipped",
            "message": f"Duplicate file (already processed): {source.name}",
        }

    # Copy to data/pdfs if not already there
    dest = pdf_dir / source.name
    if source != dest:
        if dest.exists():
            # File with same name but different content
            # Add hash suffix to avoid overwriting
            dest = pdf_dir / f"{source.stem}_{file_hash[:8]}{source.suffix}"
        shutil.copy2(source, dest)
        print(f"Copied to: {dest}")

    result = process_pdf(dest)
    if result["status"] == "success":
        return {"status": "success", "message": f"Successfully processed: {source.name}"}
    return {"status": result["status"], "message": f"{source.name}: {result['reason']}"}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nNo PDF files specified.")
        print(f"\nPDF directory: {Path(__file__).parent / 'data' / 'pdfs'}")
        sys.exit(1)

    # Initialize database
    init_db()

    pdf_dir = Path(__file__).parent / "data" / "pdfs"
    pdf_dir.mkdir(parents=True, exist_ok=True)

    results = {"success": 0, "skipped": 0, "failed": 0, "error": 0}

    print("=" * 50)
    print("Adding PDF files to Township Trust database")
    print("=" * 50)
    print()

    for pdf_path in sys.argv[1:]:
        result = add_pdf(pdf_path, pdf_dir)
        results[result["status"]] += 1

        icon = {"success": "+", "skipped": "-", "failed": "!", "error": "X"}[result["status"]]
        print(f"[{icon}] {result['message']}")
        print()

    print("=" * 50)
    print(f"Results: {results['success']} added, {results['skipped']} skipped, {results['failed']} failed")
    print("=" * 50)

    # Print current database stats
    conn = get_connection()
    cursor = conn.cursor()
    print("\n=== Current Database ===")
    cursor.execute("SELECT COUNT(*) FROM meetings")
    print(f"Meetings: {cursor.fetchone()[0]}")
    cursor.execute("SELECT COUNT(*) FROM motions")
    print(f"Motions: {cursor.fetchone()[0]}")
    cursor.execute("SELECT COUNT(*) FROM processed_files")
    print(f"PDF files tracked: {cursor.fetchone()[0]}")
    conn.close()


if __name__ == "__main__":
    main()
