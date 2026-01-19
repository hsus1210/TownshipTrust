"""Web scraper for Flushing Township documents."""

import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from ..database import get_connection
from .document_downloader import DocumentDownloader, DownloadResult


@dataclass
class DocumentInfo:
    """Information about a discovered document."""
    url: str
    title: str
    document_type: str  # 'minutes', 'agenda', 'ordinance'
    document_date: Optional[datetime] = None
    meeting_type: Optional[str] = None
    description: Optional[str] = None


@dataclass
class ScrapeResult:
    """Result of a scraping job."""
    job_id: int
    status: str  # 'completed', 'failed'
    documents_found: int = 0
    documents_new: int = 0
    documents_processed: int = 0
    errors: List[str] = field(default_factory=list)
    downloaded_files: List[str] = field(default_factory=list)


class FlushingTownshipScraper:
    """Scraper for Flushing Township website documents."""

    BASE_URL = "https://www.flushingtownship.com"

    # Common URL patterns for township websites
    MINUTES_PATTERNS = [
        "/meetings",
        "/minutes",
        "/board-meetings",
        "/township-board",
        "/agendas-minutes",
    ]

    ORDINANCE_PATTERNS = [
        "/ordinances",
        "/codes",
        "/municipal-code",
        "/township-ordinances",
    ]

    def __init__(self, township_id: int = 1, delay: float = 1.0):
        """
        Initialize the scraper.

        Args:
            township_id: Database ID of the township
            delay: Delay between requests in seconds (be polite)
        """
        self.township_id = township_id
        self.delay = delay
        self.downloader = DocumentDownloader()
        self.session = httpx.Client(
            timeout=30.0,
            follow_redirects=True,
            headers={
                "User-Agent": "TownshipTrustTool/1.0 (Civic Transparency Project)"
            }
        )

    def __del__(self):
        """Clean up HTTP session."""
        if hasattr(self, 'session'):
            self.session.close()

    def _create_job(self, job_type: str, source_url: str = None) -> int:
        """Create a scrape job record in database."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO scrape_jobs (township_id, job_type, source_url, status, started_at)
            VALUES (?, ?, ?, 'running', CURRENT_TIMESTAMP)
        """, (self.township_id, job_type, source_url or self.BASE_URL))
        job_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return job_id

    def _update_job(
        self,
        job_id: int,
        status: str,
        documents_found: int = 0,
        documents_new: int = 0,
        documents_processed: int = 0,
        error_message: str = None
    ):
        """Update scrape job status."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE scrape_jobs
            SET status = ?, documents_found = ?, documents_new = ?,
                documents_processed = ?, error_message = ?, completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (status, documents_found, documents_new, documents_processed, error_message, job_id))
        conn.commit()
        conn.close()

    def _fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch and parse a web page."""
        try:
            response = self.session.get(url)
            response.raise_for_status()
            time.sleep(self.delay)  # Be polite
            return BeautifulSoup(response.text, "lxml")
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None

    def _find_pdf_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Find all PDF links on a page."""
        pdf_links = []
        for link in soup.find_all("a", href=True):
            href = link["href"]
            if href.lower().endswith(".pdf"):
                full_url = urljoin(base_url, href)
                pdf_links.append(full_url)
        return list(set(pdf_links))  # Remove duplicates

    def _parse_date_from_filename(self, filename: str) -> Optional[datetime]:
        """Try to parse a date from a filename like '250114m.pdf'."""
        # Pattern: YYMMDD
        match = re.search(r'(\d{2})(\d{2})(\d{2})[ms]?\.pdf', filename, re.IGNORECASE)
        if match:
            try:
                year = 2000 + int(match.group(1))
                month = int(match.group(2))
                day = int(match.group(3))
                return datetime(year, month, day)
            except ValueError:
                pass

        # Pattern: YYYY-MM-DD or YYYYMMDD
        match = re.search(r'(\d{4})-?(\d{2})-?(\d{2})', filename)
        if match:
            try:
                return datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)))
            except ValueError:
                pass

        return None

    def _classify_document(self, url: str, link_text: str = "") -> tuple[str, Optional[str]]:
        """
        Classify a document by type and meeting type.

        Returns:
            Tuple of (document_type, meeting_type)
        """
        url_lower = url.lower()
        text_lower = link_text.lower()

        # Check for ordinance
        if "ordinance" in url_lower or "ordinance" in text_lower:
            return ("ordinance", None)

        # Check for agenda
        if "agenda" in url_lower or "agenda" in text_lower:
            return ("agenda", None)

        # Check for minutes
        if any(x in url_lower for x in ["minute", "minutes", "m.pdf"]):
            # Determine meeting type
            if "special" in url_lower or "special" in text_lower or "s.pdf" in url_lower:
                return ("minutes", "special")
            elif "budget" in url_lower or "budget" in text_lower:
                return ("minutes", "budget")
            elif "planning" in url_lower or "planning" in text_lower:
                return ("minutes", "planning")
            else:
                return ("minutes", "regular")

        # Default to other
        return ("other", None)

    def scrape_minutes(self, year: int = None) -> ScrapeResult:
        """
        Scrape meeting minutes from the township website.

        Args:
            year: Specific year to scrape, or current year if None

        Returns:
            ScrapeResult with scraping outcome
        """
        if year is None:
            year = datetime.now().year

        job_id = self._create_job("minutes")
        result = ScrapeResult(job_id=job_id, status="completed")
        documents = []

        try:
            # Try different URL patterns
            for pattern in self.MINUTES_PATTERNS:
                url = urljoin(self.BASE_URL, pattern)
                soup = self._fetch_page(url)

                if soup is None:
                    continue

                # Find PDF links
                pdf_links = self._find_pdf_links(soup, url)

                for pdf_url in pdf_links:
                    filename = pdf_url.split("/")[-1]
                    doc_date = self._parse_date_from_filename(filename)

                    # Filter by year if specified
                    if doc_date and doc_date.year != year:
                        continue

                    doc_type, meeting_type = self._classify_document(pdf_url)

                    if doc_type == "minutes":
                        documents.append(DocumentInfo(
                            url=pdf_url,
                            title=filename,
                            document_type=doc_type,
                            document_date=doc_date,
                            meeting_type=meeting_type
                        ))

                if documents:
                    break  # Found documents, no need to try other patterns

            result.documents_found = len(documents)

            # Download new documents
            for doc in documents:
                download_result = self.downloader.download(
                    url=doc.url,
                    document_type=doc.document_type,
                    township_id=self.township_id,
                    document_date=doc.document_date
                )

                if download_result.success:
                    result.documents_new += 1
                    result.downloaded_files.append(download_result.filename)
                elif not download_result.is_duplicate:
                    result.errors.append(f"Failed to download {doc.url}: {download_result.error}")

                result.documents_processed += 1

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))

        self._update_job(
            job_id,
            status=result.status,
            documents_found=result.documents_found,
            documents_new=result.documents_new,
            documents_processed=result.documents_processed,
            error_message="; ".join(result.errors) if result.errors else None
        )

        return result

    def scrape_ordinances(self) -> ScrapeResult:
        """
        Scrape ordinances from the township website.

        Returns:
            ScrapeResult with scraping outcome
        """
        job_id = self._create_job("ordinances")
        result = ScrapeResult(job_id=job_id, status="completed")
        documents = []

        try:
            # Try different URL patterns
            for pattern in self.ORDINANCE_PATTERNS:
                url = urljoin(self.BASE_URL, pattern)
                soup = self._fetch_page(url)

                if soup is None:
                    continue

                # Find PDF links
                pdf_links = self._find_pdf_links(soup, url)

                for pdf_url in pdf_links:
                    filename = pdf_url.split("/")[-1]
                    doc_type, _ = self._classify_document(pdf_url)

                    documents.append(DocumentInfo(
                        url=pdf_url,
                        title=filename,
                        document_type="ordinance",
                        document_date=None
                    ))

                if documents:
                    break

            result.documents_found = len(documents)

            # Download new documents
            for doc in documents:
                download_result = self.downloader.download(
                    url=doc.url,
                    document_type="ordinance",
                    township_id=self.township_id
                )

                if download_result.success:
                    result.documents_new += 1
                    result.downloaded_files.append(download_result.filename)
                elif not download_result.is_duplicate:
                    result.errors.append(f"Failed to download {doc.url}: {download_result.error}")

                result.documents_processed += 1

        except Exception as e:
            result.status = "failed"
            result.errors.append(str(e))

        self._update_job(
            job_id,
            status=result.status,
            documents_found=result.documents_found,
            documents_new=result.documents_new,
            documents_processed=result.documents_processed,
            error_message="; ".join(result.errors) if result.errors else None
        )

        return result

    def scrape_all(self, year: int = None) -> ScrapeResult:
        """
        Scrape all document types.

        Args:
            year: Year for minutes scraping

        Returns:
            Combined ScrapeResult
        """
        job_id = self._create_job("all")
        combined = ScrapeResult(job_id=job_id, status="completed")

        # Scrape minutes
        minutes_result = self.scrape_minutes(year)
        combined.documents_found += minutes_result.documents_found
        combined.documents_new += minutes_result.documents_new
        combined.documents_processed += minutes_result.documents_processed
        combined.errors.extend(minutes_result.errors)
        combined.downloaded_files.extend(minutes_result.downloaded_files)

        # Scrape ordinances
        ordinances_result = self.scrape_ordinances()
        combined.documents_found += ordinances_result.documents_found
        combined.documents_new += ordinances_result.documents_new
        combined.documents_processed += ordinances_result.documents_processed
        combined.errors.extend(ordinances_result.errors)
        combined.downloaded_files.extend(ordinances_result.downloaded_files)

        if combined.errors:
            combined.status = "completed_with_errors"

        self._update_job(
            job_id,
            status=combined.status,
            documents_found=combined.documents_found,
            documents_new=combined.documents_new,
            documents_processed=combined.documents_processed,
            error_message="; ".join(combined.errors[:5]) if combined.errors else None  # Truncate errors
        )

        return combined


def discover_township_website(base_url: str) -> dict:
    """
    Discover what's available on a township website.

    Returns dict with found URLs for minutes, ordinances, etc.
    """
    discovered = {
        "minutes_url": None,
        "ordinances_url": None,
        "agendas_url": None,
        "other_urls": []
    }

    try:
        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            response = client.get(base_url)
            soup = BeautifulSoup(response.text, "lxml")

            for link in soup.find_all("a", href=True):
                href = link["href"].lower()
                text = link.get_text().lower()

                full_url = urljoin(base_url, link["href"])

                if any(x in href or x in text for x in ["minute", "meeting"]):
                    discovered["minutes_url"] = full_url
                elif any(x in href or x in text for x in ["ordinance", "code"]):
                    discovered["ordinances_url"] = full_url
                elif "agenda" in href or "agenda" in text:
                    discovered["agendas_url"] = full_url

    except Exception as e:
        print(f"Error discovering website: {e}")

    return discovered
