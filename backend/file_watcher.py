"""Watch for new PDF files and automatically process them."""

import time
import hashlib
import threading
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from database import get_connection, init_db
from extraction.pdf_extractor import extract_meeting
from extraction.data_loader import (
    get_or_create_township, load_meeting, load_attendance,
    load_motions, load_public_comments
)
from scoring.calculator import calculate_all_scores

# Track recently processed files to avoid duplicates
_recently_processed = set()
_processing_lock = threading.Lock()


def get_file_hash(filepath: Path) -> str:
    """Calculate SHA-256 hash of a file."""
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def is_duplicate(file_hash: str) -> bool:
    """Check if file has already been processed."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM processed_files WHERE file_hash = ?", (file_hash,))
    row = cursor.fetchone()
    conn.close()
    return row is not None


def record_processed_file(filename: str, file_hash: str, file_size: int, meeting_id: int = None):
    """Record a processed file."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT OR IGNORE INTO processed_files (filename, file_hash, file_size, meeting_id)
            VALUES (?, ?, ?, ?)
        """, (filename, file_hash, file_size, meeting_id))
        conn.commit()
    except Exception:
        pass
    conn.close()


def process_new_pdf(pdf_path: Path) -> dict:
    """Process a new PDF file."""
    global _recently_processed

    with _processing_lock:
        # Skip if recently processed (within this session)
        if str(pdf_path) in _recently_processed:
            return {"status": "skipped", "reason": "recently processed"}

        if not pdf_path.exists():
            return {"status": "error", "reason": "file not found"}

        if pdf_path.suffix.lower() != '.pdf':
            return {"status": "skipped", "reason": "not a PDF"}

        # Wait a moment for file to finish writing
        time.sleep(1)

        try:
            file_hash = get_file_hash(pdf_path)
            file_size = pdf_path.stat().st_size
        except Exception as e:
            return {"status": "error", "reason": str(e)}

        # Check for duplicate
        if is_duplicate(file_hash):
            _recently_processed.add(str(pdf_path))
            return {"status": "skipped", "reason": "duplicate file"}

        print(f"[FileWatcher] Processing new PDF: {pdf_path.name}")

        try:
            meeting_data = extract_meeting(str(pdf_path))

            if not meeting_data.meeting_date:
                print(f"[FileWatcher] Could not extract date from {pdf_path.name}")
                return {"status": "failed", "reason": "no date extracted"}

            conn = get_connection()
            township_id = get_or_create_township(conn)

            meeting_id = load_meeting(conn, township_id, meeting_data)
            load_attendance(conn, township_id, meeting_id, meeting_data.attendance)
            load_motions(conn, township_id, meeting_id, meeting_data.motions)
            load_public_comments(conn, meeting_id, meeting_data.public_comments)

            conn.close()

            # Record the file
            record_processed_file(pdf_path.name, file_hash, file_size, meeting_id)
            _recently_processed.add(str(pdf_path))

            # Recalculate scores
            print(f"[FileWatcher] Recalculating scores...")
            calculate_all_scores()

            print(f"[FileWatcher] Successfully processed: {pdf_path.name}")
            print(f"[FileWatcher]   Meeting date: {meeting_data.meeting_date}")
            print(f"[FileWatcher]   Motions: {len(meeting_data.motions)}")

            return {
                "status": "success",
                "meeting_date": str(meeting_data.meeting_date),
                "motions": len(meeting_data.motions)
            }

        except Exception as e:
            print(f"[FileWatcher] Error processing {pdf_path.name}: {e}")
            return {"status": "error", "reason": str(e)}


class PDFHandler(FileSystemEventHandler):
    """Handle new PDF files."""

    def on_created(self, event):
        if event.is_directory:
            return

        pdf_path = Path(event.src_path)
        if pdf_path.suffix.lower() == '.pdf':
            # Process in a separate thread to not block the watcher
            thread = threading.Thread(target=process_new_pdf, args=(pdf_path,))
            thread.start()

    def on_moved(self, event):
        """Handle files moved into the directory."""
        if event.is_directory:
            return

        pdf_path = Path(event.dest_path)
        if pdf_path.suffix.lower() == '.pdf':
            thread = threading.Thread(target=process_new_pdf, args=(pdf_path,))
            thread.start()


class PDFWatcher:
    """Watch a directory for new PDF files."""

    def __init__(self, watch_dir: Path):
        self.watch_dir = watch_dir
        self.observer = None
        self._running = False

    def start(self):
        """Start watching for new files."""
        if self._running:
            return

        self.watch_dir.mkdir(parents=True, exist_ok=True)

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

        self.observer = Observer()
        self.observer.schedule(PDFHandler(), str(self.watch_dir), recursive=False)
        self.observer.start()
        self._running = True
        print(f"[FileWatcher] Watching for new PDFs in: {self.watch_dir}")

    def stop(self):
        """Stop watching."""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self._running = False
            print("[FileWatcher] Stopped")

    @property
    def is_running(self):
        return self._running


# Global watcher instance
_watcher = None


def get_watcher() -> PDFWatcher:
    """Get the global watcher instance."""
    global _watcher
    if _watcher is None:
        watch_dir = Path(__file__).parent.parent / "data" / "pdfs"
        _watcher = PDFWatcher(watch_dir)
    return _watcher


def start_watcher():
    """Start the global file watcher."""
    watcher = get_watcher()
    watcher.start()
    return watcher


def stop_watcher():
    """Stop the global file watcher."""
    global _watcher
    if _watcher:
        _watcher.stop()


if __name__ == "__main__":
    # Test the watcher standalone
    init_db()
    watcher = start_watcher()

    print("Watching for PDFs. Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        watcher.stop()
