"""Load extracted PDF data into the database."""

import hashlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_connection, init_db
from extraction.pdf_extractor import (
    extract_meeting, MeetingData, MeetingMinutesExtractor, NotMinutesError
)

QUORUM = 4  # of the seven board members


def get_file_hash(filepath: Path) -> str:
    """Calculate the SHA-256 hash of a file. Every import path must use this one."""
    return hashlib.sha256(Path(filepath).read_bytes()).hexdigest()


def is_duplicate(file_hash: str) -> bool:
    """Check if this exact file has already been processed."""
    conn = get_connection()
    row = conn.execute("SELECT id FROM processed_files WHERE file_hash = ?", (file_hash,)).fetchone()
    conn.close()
    return row is not None


def get_or_create_township(conn, name: str = "Flushing Township") -> int:
    """Get or create township and return its ID."""
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM townships WHERE name = ?", (name,))
    row = cursor.fetchone()
    if row:
        return row[0]

    cursor.execute("""
        INSERT INTO townships (name, county, state, is_primary)
        VALUES (?, 'Genesee', 'MI', TRUE)
    """, (name,))
    conn.commit()
    return cursor.lastrowid


def get_or_create_official(conn, township_id: int, name: str) -> int:
    """Get or create an official and return their ID."""
    row = conn.execute("""
        SELECT id FROM officials WHERE township_id = ? AND name = ?
    """, (township_id, name)).fetchone()
    if row:
        return row[0]

    role = MeetingMinutesExtractor.OFFICIALS.get(name, ("trustee",))[0]
    return conn.execute("""
        INSERT INTO officials (township_id, name, role, is_active)
        VALUES (?, ?, ?, TRUE)
    """, (township_id, name, role)).lastrowid


def save_meeting(conn, township_id: int, data: MeetingData) -> int:
    """Insert a meeting, or replace what is stored for it. Returns the meeting ID.

    Returns None if approved minutes are already stored and this is only a draft.
    The caller commits, so a failure part way through changes nothing.
    """
    meeting_date = data.meeting_date.isoformat()
    details = (
        data.start_time, data.end_time,
        data.agenda_posted_date and data.agenda_posted_date.isoformat(),
        sum(status == "present" for status in data.attendance.values()) >= QUORUM,
        data.pdf_source,
    )
    existing = conn.execute("""
        SELECT id, pdf_source FROM meetings
        WHERE township_id = ? AND meeting_date = ? AND meeting_type = ?
    """, (township_id, meeting_date, data.meeting_type)).fetchone()

    if existing:
        if data.is_draft and "draft" not in (existing["pdf_source"] or "").lower():
            return None
        meeting_id = existing["id"]
        conn.execute("""
            UPDATE meetings SET start_time = ?, end_time = ?, agenda_posted_date = ?,
                                quorum_present = ?, pdf_source = ?
            WHERE id = ?
        """, (*details, meeting_id))
        conn.execute(
            "DELETE FROM votes WHERE motion_id IN (SELECT id FROM motions WHERE meeting_id = ?)",
            (meeting_id,))
        conn.execute("DELETE FROM motions WHERE meeting_id = ?", (meeting_id,))
        conn.execute("DELETE FROM attendance WHERE meeting_id = ?", (meeting_id,))
        conn.execute("DELETE FROM public_comments WHERE meeting_id = ?", (meeting_id,))
    else:
        meeting_id = conn.execute("""
            INSERT INTO meetings (
                start_time, end_time, agenda_posted_date, quorum_present, pdf_source,
                township_id, meeting_type, meeting_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (*details, township_id, data.meeting_type, meeting_date)).lastrowid

    def official(name):
        return get_or_create_official(conn, township_id, name)

    for name, status in data.attendance.items():
        arrival = data.arrivals.get(name)
        conn.execute("""
            INSERT INTO attendance (meeting_id, official_id, status, arrival_time)
            VALUES (?, ?, ?, ?)
        """, (meeting_id, official(name), "present" if arrival else status, arrival))

    for motion in data.motions:
        motion_id = conn.execute("""
            INSERT INTO motions (
                meeting_id, motion_number, motion_type, category,
                description, mover_id, seconder_id, outcome, vote_type,
                financial_amount
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            meeting_id, motion.motion_number, motion.motion_type, motion.category,
            motion.description, official(motion.mover), official(motion.seconder),
            motion.outcome, motion.vote_type, motion.financial_amount
        )).lastrowid
        conn.executemany(
            "INSERT INTO votes (motion_id, official_id, vote) VALUES (?, ?, ?)",
            [(motion_id, official(vote.official_name), vote.vote) for vote in motion.votes])

    conn.executemany("""
        INSERT INTO public_comments (meeting_id, comment_period_type, topic, summary)
        VALUES (?, ?, ?, ?)
    """, [(meeting_id, c.comment_type, c.topic, c.summary) for c in data.public_comments])

    # Current board members are those on the roll of the most recent meeting
    conn.execute("""
        UPDATE officials SET is_active = id IN (
            SELECT official_id FROM attendance WHERE meeting_id = (
                SELECT m.id FROM meetings m JOIN attendance a ON a.meeting_id = m.id
                WHERE m.township_id = ? ORDER BY m.meeting_date DESC LIMIT 1))
        WHERE township_id = ?
    """, (township_id, township_id))
    return meeting_id


def process_pdf(pdf_path: Path) -> dict:
    """Extract one PDF and store it.

    Returns a dict whose "status" is "success", "skipped" or "failed", with a
    "reason" unless it succeeded.
    """
    pdf_path = Path(pdf_path)
    print(f"Processing: {pdf_path.name}")

    try:
        data = extract_meeting(str(pdf_path))
    except NotMinutesError as e:
        print(f"  Skipped: {e}")
        return {"status": "skipped", "reason": f"not board minutes: {e}"}
    except Exception as e:
        print(f"  Could not read the PDF: {e}")
        return {"status": "failed", "reason": str(e)}

    if not data.meeting_date:
        print("  Could not extract the meeting date")
        return {"status": "failed", "reason": "no date extracted"}

    conn = get_connection()
    try:
        township_id = get_or_create_township(conn)
        meeting_id = save_meeting(conn, township_id, data)
        if meeting_id is None:
            print("  Skipped: approved minutes for this meeting are already stored")
            return {"status": "skipped", "reason": "approved minutes already stored"}
        conn.execute("""
            INSERT INTO processed_files (filename, file_hash, file_size, meeting_id)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(file_hash) DO UPDATE SET
                filename = excluded.filename, meeting_id = excluded.meeting_id,
                processed_at = CURRENT_TIMESTAMP
        """, (pdf_path.name, get_file_hash(pdf_path), pdf_path.stat().st_size, meeting_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"  Nothing saved: {e}")
        return {"status": "failed", "reason": str(e)}
    finally:
        conn.close()

    print(f"  {data.meeting_date} {data.meeting_type}: {len(data.motions)} motions, "
          f"{sum(len(m.votes) for m in data.motions)} votes")
    for warning in data.warnings:
        print(f"  CHECK: {warning}")
    return {
        "status": "success", "meeting_id": meeting_id, "meeting_date": str(data.meeting_date),
        "motions": len(data.motions), "warnings": data.warnings,
    }


def process_all_pdfs(pdf_dir: Path):
    """Process all meeting minute PDFs in a directory."""
    # Pattern for meeting minutes: YYMMDD followed by 'm' for minutes
    # e.g., 250114m.pdf, 250211m.pdf
    minute_files = sorted(pdf_dir.glob("*m.pdf"))

    # Also check for draft minutes
    draft_files = sorted(pdf_dir.glob("*draft*.pdf"))

    all_files = list(set(minute_files + draft_files))
    all_files.sort()

    print(f"Found {len(all_files)} meeting minute PDFs")

    counts = {"success": 0, "skipped": 0, "failed": 0}
    for pdf_path in all_files:
        counts[process_pdf(pdf_path)["status"]] += 1

    print(f"\nProcessed: {counts['success']} loaded, {counts['skipped']} skipped, {counts['failed']} failed")


def main():
    """Main entry point."""
    init_db()

    pdf_dir = Path(__file__).parent.parent.parent / "data" / "pdfs"
    if not pdf_dir.exists():
        print(f"PDF directory not found: {pdf_dir}")
        return

    process_all_pdfs(pdf_dir)

    # Print summary
    conn = get_connection()
    cursor = conn.cursor()

    print("\n=== Database Summary ===")
    # Hardcoded table names (safe from SQL injection)
    tables = ['townships', 'meetings', 'officials', 'motions', 'votes', 'public_comments']
    for table in tables:
        # Table names cannot be parameterized, but we validate against whitelist
        if table not in tables:
            continue
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"{table}: {count} records")

    conn.close()


if __name__ == "__main__":
    main()
