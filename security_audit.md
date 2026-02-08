# Security Audit: Township Trust Tool

**Date:** 2026-02-08
**Auditor:** Claude Code (Automated Review)
**Scope:** Full codebase review of backend, frontend, and supporting scripts

---

## CRITICAL Issues

### 1. Path Traversal in File Upload
- **File:** `backend/main.py:578`
- **Code:** `file_path = pdf_dir / file.filename`
- **Risk:** The uploaded filename is used directly without sanitization. An attacker can craft a filename like `../../etc/cron.d/malicious.pdf` to write files outside the intended directory. `file.filename` comes from the client and is untrusted.
- **Fix:** Use `pathlib.PurePath(file.filename).name` or generate a UUID-based filename to strip any directory components.

### 2. Error Message Information Leakage
- **File:** `backend/main.py:604`
- **Code:** `raise HTTPException(status_code=400, detail=f"Failed to create ordinance: {e}")`
- **Risk:** Raw exception details (which may include SQL errors, file paths, or internal state) are returned to the client. Similar issues at `main.py:695-696` where `str(e)` is returned in API responses.
- **Fix:** Log the full exception server-side and return a generic error message to the client.

---

## HIGH Issues

### 3. No Authentication or Authorization
- **Files:** All endpoints in `backend/main.py`
- **Risk:** The entire API has zero authentication. Any network-reachable client can:
  - Trigger web scraping (`POST /api/townships/{id}/scrape`)
  - Upload arbitrary PDFs (`POST /api/upload/ordinance`)
  - Trigger constitutional analysis, consuming Anthropic API credits (`POST /api/ordinances/{id}/analyze`)
  - Read all township data
- **Fix:** Add at minimum an API key middleware for write/mutation operations. Consider OAuth or session-based auth for production use.

### 4. Server Binds to All Interfaces
- **File:** `backend/main.py:853`
- **Code:** `uvicorn.run(app, host="0.0.0.0", port=8000)`
- **Risk:** Combined with no authentication, the API is exposed to the entire local network (and potentially the internet if port-forwarded).
- **Fix:** Bind to `127.0.0.1` for local-only use. Use a reverse proxy (nginx, Caddy) for any production deployment.

### 5. No Rate Limiting on Expensive Operations
- **Files:** `backend/main.py` (scrape and analysis endpoints)
- **Risk:** The scrape and constitutional analysis endpoints can be called repeatedly without limits:
  - Excessive requests to the township website (risking IP bans)
  - Uncontrolled Anthropic API costs
  - Denial of service through resource exhaustion
- **Fix:** Add rate limiting middleware (e.g., `slowapi` for FastAPI). Limit scrape jobs to one concurrent run and analysis requests to a reasonable rate.

### 6. SQL Injection Pattern in data_loader.py
- **File:** `backend/extraction/data_loader.py:271`
- **Code:** `cursor.execute(f"SELECT COUNT(*) FROM {table}")`
- **Risk:** The `table` variable is from a hardcoded list so it is not currently exploitable, but this f-string SQL pattern is dangerous. If anyone adds dynamic table names later, it becomes a SQL injection vector.
- **Fix:** Use a whitelist check or keep the hardcoded list but add explicit validation.

---

## MEDIUM Issues

### 7. Bare `except` Clauses Silently Swallowing Errors
- **Locations:**
  - `backend/main.py:656-657` -- bare `except:` with no logging
  - `backend/main.py:847-848` -- bare `except: pass`
  - `backend/extraction/data_loader.py:105-106` -- `except Exception: pass`
  - `backend/extraction/data_loader.py:168-169` -- `except Exception: pass`
- **Risk:** Hides bugs and potential security issues. Failed operations are silently ignored.
- **Fix:** Log all caught exceptions. Use specific exception types where possible.

### 8. MD5 Used for File Hashing
- **Files:** `backend/file_watcher.py:24`, `add_pdf.py:30`, `backend/scraping/document_downloader.py:39`
- **Risk:** MD5 is cryptographically broken. While used here for deduplication (not security), two different files could produce the same hash via collision attacks.
- **Fix:** Replace `hashlib.md5()` with `hashlib.sha256()` across all three files.

### 9. No File Size Limit on Upload
- **File:** `backend/main.py:562-613`
- **Risk:** No maximum file size check on the upload endpoint. An attacker could upload extremely large files to fill disk space.
- **Fix:** Add a file size check early in the upload handler (e.g., reject files over 50MB). FastAPI supports request body size limits via middleware.

### 10. Insufficient File Type Validation
- **File:** `backend/main.py:572`
- **Code:** `if not file.filename.lower().endswith(".pdf")`
- **Risk:** Only validates the file extension, not the actual file content. A malicious non-PDF file with a `.pdf` extension would be accepted and stored.
- **Fix:** Validate the file's magic bytes (PDF files start with `%PDF`). Optionally attempt to parse with pdfplumber before accepting.

### 11. Overly Permissive CORS Configuration
- **File:** `backend/main.py:26-32`
- **Code:** `allow_methods=["*"], allow_headers=["*"]`
- **Risk:** While origins are restricted to localhost, wildcard methods and headers are more permissive than necessary. Acceptable for local development but should be tightened for deployment.
- **Fix:** Restrict to only the HTTP methods and headers actually used by the frontend.

---

## LOW Issues

### 12. No HTTPS
- **Risk:** The backend runs plain HTTP. Credentials or sensitive data would be transmitted in cleartext.
- **Fix:** Use HTTPS via a reverse proxy for any non-localhost deployment.

### 13. No Content-Disposition Sanitization
- **File:** `backend/scraping/document_downloader.py:177-180`
- **Risk:** The filename from `Content-Disposition` headers received from external servers is used with minimal validation. A malicious server could return a path-traversal filename.
- **Fix:** Sanitize the extracted filename using `pathlib.PurePath(filename).name` before use.

### 14. `sys.path.insert` Manipulation
- **Files:** `add_pdf.py:21`, `backend/extraction/data_loader.py:5`
- **Risk:** Path manipulation can lead to module shadowing if an attacker can place files in the modified path. Not exploitable in the current local context, but fragile.
- **Fix:** Consider using proper Python packaging or relative imports instead.

### 15. No Input Validation on Query Parameters
- **Files:** Various GET endpoints in `backend/main.py`
- **Risk:** Parameters like `limit`, `period_type`, and `status` have no validation bounds. While SQLite handles them safely via parameterized queries, a `limit` of `999999999` could cause memory issues.
- **Fix:** Add maximum bounds to `limit` parameters (e.g., cap at 1000). Validate `period_type` and `status` against allowed values.

---

## Positive Findings

- All SQL queries use parameterized queries (except the noted f-string pattern)
- `.gitignore` correctly excludes `.env` files
- `.env.example` uses a placeholder key, not a real credential
- Web scraper includes a polite delay and identifies itself with a User-Agent string
- CORS origins are restricted to specific localhost ports
- File deduplication prevents redundant processing
- Database foreign keys are enabled

---

## Recommended Fix Priority

| Priority | Issue | Effort |
|----------|-------|--------|
| 1 | Sanitize upload filenames (path traversal) | Low |
| 2 | Bind to `127.0.0.1` instead of `0.0.0.0` | Trivial |
| 3 | Stop leaking exception details in HTTP responses | Low |
| 4 | Add authentication for write endpoints | Medium |
| 5 | Add file size limits to upload | Low |
| 6 | Add rate limiting on scrape/analysis endpoints | Medium |
| 7 | Replace MD5 with SHA-256 | Low |
| 8 | Validate file content type (magic bytes) | Low |
| 9 | Sanitize Content-Disposition filenames | Low |
| 10 | Add query parameter validation/bounds | Low |
