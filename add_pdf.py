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
import hashlib
import shutil
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from database import get_connection, init_db
from extraction.data_loader import process_pdf, get_or_create_township
from scoring.calculator import calculate_all_scores


def get_file_hash(filepath: Path) -> str:
    """Calculate MD5 hash of a file."""
    hasher = hashlib.md5()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def is_duplicate(conn, file_hash: str) -> bool:
    """Check if a file with this hash has already been processed."""
    cursor = conn.cursor()
    cursor.execute("SELECT filename FROM processed_files WHERE file_hash = ?", (file_hash,))
    row = cursor.fetchone()
    return row is not None


def record_processed_file(conn, filename: str, file_hash: str, file_size: int, meeting_id: int = None):
    """Record a processed file in the database."""
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO processed_files (filename, file_hash, file_size, meeting_id)
            VALUES (?, ?, ?, ?)
        """, (filename, file_hash, file_size, meeting_id))
        conn.commit()
    except Exception as e:
        # Hash already exists (duplicate)
        pass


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
    file_size = source.stat().st_size

    conn = get_connection()

    # Check for duplicate
    if is_duplicate(conn, file_hash):
        conn.close()
        return {
            "status": "skipped",
            "message": f"Duplicate file (already processed): {source.name}",
            "hash": file_hash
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

    # Process the PDF
    success = process_pdf(dest)

    if success:
        # Get the meeting ID that was created
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id FROM meetings WHERE pdf_source = ? ORDER BY id DESC LIMIT 1
        """, (dest.name,))
        row = cursor.fetchone()
        meeting_id = row[0] if row else None

        # Record the processed file
        record_processed_file(conn, dest.name, file_hash, file_size, meeting_id)
        conn.close()

        return {
            "status": "success",
            "message": f"Successfully processed: {source.name}",
            "meeting_id": meeting_id,
            "hash": file_hash
        }
    else:
        conn.close()
        return {
            "status": "failed",
            "message": f"Failed to extract data from: {source.name}",
            "hash": file_hash
        }


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nNo PDF files specified.")
        print(f"\nPDF directory: {Path(__file__).parent / 'data' / 'pdfs'}")
        sys.exit(1)

    # Initialize database
    init_db()

    # Ensure processed_files table exists
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS processed_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            file_hash TEXT NOT NULL UNIQUE,
            file_size INTEGER,
            meeting_id INTEGER,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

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
    print(f"Results: {results['success']} added, {results['skipped']} duplicates skipped, {results['failed']} failed")
    print("=" * 50)

    # Recalculate scores if any new files were added
    if results["success"] > 0:
        print("\nRecalculating trust scores...")
        calculate_all_scores()
        print("\nScores updated!")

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
