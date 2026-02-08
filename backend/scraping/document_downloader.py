"""Document download and deduplication utilities."""

import hashlib
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx

from ..database import get_connection


@dataclass
class DownloadResult:
    """Result of a document download attempt."""
    success: bool
    filename: Optional[str] = None
    file_path: Optional[Path] = None
    file_hash: Optional[str] = None
    file_size: Optional[int] = None
    is_duplicate: bool = False
    error: Optional[str] = None


class DocumentDownloader:
    """Handles downloading and storing documents with deduplication."""

    def __init__(self, download_dir: Path = None):
        if download_dir is None:
            download_dir = Path(__file__).parent.parent.parent / "data" / "pdfs"
        self.download_dir = download_dir
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def calculate_hash(self, content: bytes) -> str:
        """Calculate SHA-256 hash of content."""
        return hashlib.sha256(content).hexdigest()

    def is_duplicate(self, file_hash: str) -> bool:
        """Check if we've already downloaded this file."""
        conn = get_connection()
        cursor = conn.cursor()

        # Check document_sources table
        cursor.execute(
            "SELECT id FROM document_sources WHERE file_hash = ?",
            (file_hash,)
        )
        result = cursor.fetchone()
        conn.close()

        return result is not None

    def check_url_exists(self, url: str) -> bool:
        """Check if we've already downloaded from this URL."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM document_sources WHERE source_url = ?",
            (url,)
        )
        result = cursor.fetchone()
        conn.close()
        return result is not None

    def download(
        self,
        url: str,
        document_type: str,
        township_id: int = 1,
        document_date: datetime = None,
        timeout: float = 30.0
    ) -> DownloadResult:
        """
        Download a document from URL with deduplication.

        Args:
            url: URL to download from
            document_type: Type of document ('minutes', 'ordinance', 'agenda')
            township_id: Township ID for database tracking
            document_date: Optional date associated with document
            timeout: Request timeout in seconds

        Returns:
            DownloadResult with download status and metadata
        """
        # Check if URL already downloaded
        if self.check_url_exists(url):
            return DownloadResult(
                success=False,
                is_duplicate=True,
                error="URL already downloaded"
            )

        try:
            # Download the file
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                response = client.get(url, headers={
                    "User-Agent": "TownshipTrustTool/1.0 (Civic Transparency Project)"
                })
                response.raise_for_status()
                content = response.content

            # Calculate hash for deduplication
            file_hash = self.calculate_hash(content)

            # Check for duplicate content
            if self.is_duplicate(file_hash):
                return DownloadResult(
                    success=False,
                    file_hash=file_hash,
                    is_duplicate=True,
                    error="Duplicate file content"
                )

            # Determine filename
            filename = self._extract_filename(url, response)
            file_path = self.download_dir / filename

            # Handle filename conflicts
            if file_path.exists():
                base, ext = os.path.splitext(filename)
                counter = 1
                while file_path.exists():
                    filename = f"{base}_{counter}{ext}"
                    file_path = self.download_dir / filename
                    counter += 1

            # Save file
            with open(file_path, "wb") as f:
                f.write(content)

            file_size = len(content)

            # Record in database
            self._record_download(
                url=url,
                document_type=document_type,
                township_id=township_id,
                filename=filename,
                file_hash=file_hash,
                file_size=file_size,
                document_date=document_date
            )

            return DownloadResult(
                success=True,
                filename=filename,
                file_path=file_path,
                file_hash=file_hash,
                file_size=file_size,
                is_duplicate=False
            )

        except httpx.HTTPStatusError as e:
            return DownloadResult(
                success=False,
                error=f"HTTP error {e.response.status_code}: {str(e)}"
            )
        except httpx.RequestError as e:
            return DownloadResult(
                success=False,
                error=f"Request error: {str(e)}"
            )
        except Exception as e:
            return DownloadResult(
                success=False,
                error=f"Download error: {str(e)}"
            )

    def _extract_filename(self, url: str, response: httpx.Response) -> str:
        """Extract filename from URL or Content-Disposition header."""
        # Try Content-Disposition header first
        content_disp = response.headers.get("Content-Disposition", "")
        if "filename=" in content_disp:
            parts = content_disp.split("filename=")
            if len(parts) > 1:
                filename = parts[1].strip('"\'')
                if filename:
                    return filename

        # Fall back to URL path
        parsed = urlparse(url)
        filename = os.path.basename(parsed.path)

        if not filename or not filename.endswith(".pdf"):
            # Generate a filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"document_{timestamp}.pdf"

        return filename

    def _record_download(
        self,
        url: str,
        document_type: str,
        township_id: int,
        filename: str,
        file_hash: str,
        file_size: int,
        document_date: datetime = None
    ):
        """Record download in database."""
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO document_sources
            (township_id, source_url, document_type, filename, file_hash, file_size, document_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            township_id,
            url,
            document_type,
            filename,
            file_hash,
            file_size,
            document_date.isoformat() if document_date else None
        ))

        conn.commit()
        conn.close()

    def update_last_checked(self, url: str):
        """Update the last_checked_at timestamp for a URL."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE document_sources
            SET last_checked_at = CURRENT_TIMESTAMP
            WHERE source_url = ?
        """, (url,))
        conn.commit()
        conn.close()
