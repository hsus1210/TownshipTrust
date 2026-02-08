"""Load extracted PDF data into the database."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_connection, init_db
from extraction.pdf_extractor import extract_meeting, MeetingData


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


def get_or_create_official(conn, township_id: int, name: str, role: str) -> int:
    """Get or create an official and return their ID."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id FROM officials WHERE township_id = ? AND name = ?
    """, (township_id, name))
    row = cursor.fetchone()
    if row:
        return row[0]

    cursor.execute("""
        INSERT INTO officials (township_id, name, role, is_active)
        VALUES (?, ?, ?, TRUE)
    """, (township_id, name, role))
    conn.commit()
    return cursor.lastrowid


def load_meeting(conn, township_id: int, meeting_data: MeetingData) -> int:
    """Load a meeting into the database."""
    cursor = conn.cursor()

    # Check if meeting already exists
    cursor.execute("""
        SELECT id FROM meetings
        WHERE township_id = ? AND meeting_date = ? AND meeting_type = ?
    """, (township_id, meeting_data.meeting_date, meeting_data.meeting_type))
    existing = cursor.fetchone()
    if existing:
        print(f"  Meeting already exists: {meeting_data.meeting_date}")
        return existing[0]

    # Insert meeting
    cursor.execute("""
        INSERT INTO meetings (
            township_id, meeting_type, meeting_date, start_time, end_time,
            agenda_posted_date, quorum_present, pdf_source
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        township_id,
        meeting_data.meeting_type,
        meeting_data.meeting_date,
        meeting_data.start_time,
        meeting_data.end_time,
        meeting_data.agenda_posted_date,
        len([s for s in meeting_data.attendance.values() if s == 'present']) >= 4,
        meeting_data.pdf_source
    ))
    meeting_id = cursor.lastrowid
    conn.commit()

    return meeting_id


def load_attendance(conn, township_id: int, meeting_id: int, attendance: dict):
    """Load attendance records."""
    cursor = conn.cursor()

    # Official roles mapping
    roles = {
        "Frederick R. Thorsby": "supervisor",
        "Wendy D. Meinburg": "clerk",
        "Terry A. Peck": "treasurer",
        "William Bain": "trustee",
        "Linda Minarik": "trustee",
        "Joshua Upleger": "trustee",
        "Andrew Eichorn": "trustee",
    }

    for name, status in attendance.items():
        role = roles.get(name, "trustee")
        official_id = get_or_create_official(conn, township_id, name, role)

        try:
            cursor.execute("""
                INSERT INTO attendance (meeting_id, official_id, status)
                VALUES (?, ?, ?)
            """, (meeting_id, official_id, status))
        except Exception:
            pass  # Already exists

    conn.commit()


def load_motions(conn, township_id: int, meeting_id: int, motions: list):
    """Load motions and votes."""
    cursor = conn.cursor()

    roles = {
        "Frederick R. Thorsby": "supervisor",
        "Wendy D. Meinburg": "clerk",
        "Terry A. Peck": "treasurer",
        "William Bain": "trustee",
        "Linda Minarik": "trustee",
        "Joshua Upleger": "trustee",
        "Andrew Eichorn": "trustee",
    }

    for motion in motions:
        # Get mover and seconder IDs
        mover_id = None
        seconder_id = None

        if motion.mover:
            role = roles.get(motion.mover, "trustee")
            mover_id = get_or_create_official(conn, township_id, motion.mover, role)

        if motion.seconder:
            role = roles.get(motion.seconder, "trustee")
            seconder_id = get_or_create_official(conn, township_id, motion.seconder, role)

        cursor.execute("""
            INSERT INTO motions (
                meeting_id, motion_number, motion_type, category,
                description, mover_id, seconder_id, outcome, vote_type,
                financial_amount
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            meeting_id,
            motion.motion_number,
            motion.motion_type,
            motion.category,
            motion.description,
            mover_id,
            seconder_id,
            motion.outcome,
            motion.vote_type,
            motion.financial_amount
        ))
        motion_id = cursor.lastrowid

        # Load individual votes
        for vote in motion.votes:
            role = roles.get(vote.official_name, "trustee")
            official_id = get_or_create_official(conn, township_id, vote.official_name, role)

            try:
                cursor.execute("""
                    INSERT INTO votes (motion_id, official_id, vote)
                    VALUES (?, ?, ?)
                """, (motion_id, official_id, vote.vote))
            except Exception:
                pass  # Already exists

    conn.commit()


def load_public_comments(conn, meeting_id: int, comments: list):
    """Load public comment records."""
    cursor = conn.cursor()

    for comment in comments:
        cursor.execute("""
            INSERT INTO public_comments (
                meeting_id, comment_period_type, topic, summary
            ) VALUES (?, ?, ?, ?)
        """, (
            meeting_id,
            comment.comment_type,
            comment.topic,
            comment.summary
        ))

    conn.commit()


def process_pdf(pdf_path: Path) -> bool:
    """Process a single PDF file."""
    print(f"Processing: {pdf_path.name}")

    try:
        meeting_data = extract_meeting(str(pdf_path))

        if not meeting_data.meeting_date:
            print(f"  Could not extract meeting date, skipping")
            return False

        conn = get_connection()
        township_id = get_or_create_township(conn)

        meeting_id = load_meeting(conn, township_id, meeting_data)
        load_attendance(conn, township_id, meeting_id, meeting_data.attendance)
        load_motions(conn, township_id, meeting_id, meeting_data.motions)
        load_public_comments(conn, meeting_id, meeting_data.public_comments)

        conn.close()

        print(f"  Date: {meeting_data.meeting_date}")
        print(f"  Type: {meeting_data.meeting_type}")
        print(f"  Motions: {len(meeting_data.motions)}")
        print(f"  Attendance: {len(meeting_data.attendance)}")
        return True

    except Exception as e:
        print(f"  Error: {e}")
        import traceback
        traceback.print_exc()
        return False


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

    success = 0
    failed = 0

    for pdf_path in all_files:
        if process_pdf(pdf_path):
            success += 1
        else:
            failed += 1
        print()

    print(f"Processed: {success} successful, {failed} failed")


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
