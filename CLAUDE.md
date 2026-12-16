# Township Trust Tool

Municipal transparency tracker for Flushing Township (Genesee County, MI).
Python FastAPI backend + React/Vite frontend + SQLite.

## Commands

```bash
# Start both servers (auto-installs deps, inits DB if needed)
./start.sh
# Frontend: http://localhost:5173  |  API: http://localhost:8000  |  API docs: http://localhost:8000/docs

# Backend only
cd backend && python3 -m uvicorn main:app --reload --port 8000

# Frontend only
cd frontend && npm run dev

# Frontend production build
cd frontend && npm run build

# Add PDF meeting minutes
python3 add_pdf.py <path_to_pdf>
python3 add_pdf.py file1.pdf file2.pdf      # multiple files
python3 add_pdf.py /path/to/folder/*.pdf    # glob expansion

# Load or reload all minutes in data/pdfs (replaces each meeting, never duplicates)
cd backend && python3 extraction/data_loader.py

# Initialize/reset database (idempotent — safe to re-run)
cd backend && python3 -c "from database import init_db; init_db()"
```

## Testing

```bash
# Parser and loader tests (no extra packages needed)
cd backend && python3 -m unittest discover tests

# Security test suite (requires backend running with API_KEY set)
./test_security.sh
```

## Environment Variables

Create `.env` in the **project root** (not backend/):
- `ANTHROPIC_API_KEY` — Required for constitutional analysis features (Claude API)
- `API_KEY` — Optional; when set, write endpoints require `X-API-Key` header. When unset, auth is disabled (dev mode)

## Architecture

- `backend/` — FastAPI app (`main.py` is the entry point)
  - `database/` — SQLite connection + schema + migrations (migrations run in `__init__.py`)
  - `extraction/` — PDF parsing (pdfplumber) and DB loading
  - `scoring/` — Old trust score engine. Nothing runs it: most of its inputs are defaults, not data
  - `constitutional/` — Constitutional analysis using Claude API. Never worked: fails on import
  - `scraping/` — Township website scraping. Never worked: fails on import, and its URLs return 404
  - `file_watcher.py` — Watches `data/pdfs/` for new files
- `frontend/` — React 18 + Vite + TailwindCSS + Recharts
  - Pages: Overview, Financial, Meetings, Ordinances. Engagement, Comparison and Constitutional are hidden (no data)
- `data/pdfs/` — Source PDF files (meeting minutes, budgets)
- `data/ordinances/` — Uploaded ordinance PDFs. Kept out of `data/pdfs/` so the file watcher can't load an upload as minutes
- `data/township_trust.db` — SQLite database (auto-created, gitignored)

## Gotchas and Non-Obvious Patterns

- **Vite proxy**: Frontend fetches `/api/*` — Vite proxies this to `localhost:8000`. No full URLs needed in frontend code
- **Township ID = 1**: Flushing Township is auto-seeded as id=1. All frontend hooks default to `townshipId=1`
- **Loading minutes**: every path goes through `process_pdf()` in `data_loader.py`, which replaces a meeting's rows in one transaction. Approved minutes beat drafts
- **Packets are not minutes**: agenda packets contain the previous meeting's minutes, so the parser refuses any PDF not titled Board Meeting Minutes
- **Parser warnings**: `CHECK:` lines mean something in the minutes doesn't add up. Read the PDF before trusting that motion
- **Never show made-up values**: if data is missing, say so. Don't fall back to sample numbers or default scores
- **PDF dedup**: `add_pdf.py` and the file watcher skip files whose SHA-256 is in `processed_files`
- **Constitutional analysis is async**: POST `/api/ordinances/{id}/analyze` runs in a BackgroundTask, not synchronous
- **Startup lifecycle**: `init_db()` → schema (idempotent `CREATE IF NOT EXISTS`) → seeds Flushing Township → runs migrations → starts file watcher (the scraping scheduler fails to import and is skipped)
- **Foreign keys enforced**: `PRAGMA foreign_keys = ON` on every connection
- **Upload security**: PDF uploads validated by magic bytes + 50MB limit, saved with UUID filenames
- **Rate limiting**: slowapi on write/analysis endpoints (e.g., 10/min on analysis, 5/min on scrape)
