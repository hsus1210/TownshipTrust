"""Watch for new PDF files and automatically process them."""

import time
import threading
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from database import init_db
from extraction.data_loader import get_file_hash, is_duplicate, process_pdf

# Track recently processed files to avoid duplicates
_recently_processed = set()
_processing_lock = threading.Lock()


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
        except Exception as e:
            return {"status": "error", "reason": str(e)}

        # Check for duplicate
        if is_duplicate(file_hash):
            _recently_processed.add(str(pdf_path))
            return {"status": "skipped", "reason": "duplicate file"}

        print(f"[FileWatcher] Processing new PDF: {pdf_path.name}")

        result = process_pdf(pdf_path)
        if result["status"] != "failed":
            _recently_processed.add(str(pdf_path))
        print(f"[FileWatcher] {pdf_path.name}: {result['status']} {result.get('reason', '')}".rstrip())
        return result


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
