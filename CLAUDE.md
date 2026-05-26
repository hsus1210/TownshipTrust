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

# Manually process PDFs and recalculate scores (two steps, order matters)
cd backend && python3 extraction/data_loader.py
cd backend && python3 scoring/calculator.py

# Initialize/reset database (idempotent — safe to re-run)
cd backend && python3 -c "from database import init_db; init_db()"
```

## Testing

```bash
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
  - `scoring/` — Trust score calculation engine
  - `constitutional/` — Constitutional rights analysis using Claude API
  - `scraping/` — Township website scraping + scheduled jobs
  - `file_watcher.py` — Watches `data/pdfs/` for new files
- `frontend/` — React 18 + Vite + TailwindCSS + Recharts
  - Pages: Overview, Financial, Meetings, Engagement, Comparison, Constitutional, Ordinances
- `data/pdfs/` — Source PDF files (meeting minutes, budgets)
- `data/township_trust.db` — SQLite database (auto-created, gitignored)

## Gotchas and Non-Obvious Patterns

- **Vite proxy**: Frontend fetches `/api/*` — Vite proxies this to `localhost:8000`. No full URLs needed in frontend code
- **Township ID = 1**: Flushing Township is auto-seeded as id=1. All frontend hooks default to `townshipId=1`
- **Score weights**: Financial 25%, Meeting 35%, Responsiveness 25%, Constitutional 15% (4 dimensions, not 3)
- **PDF dedup**: File watcher uses SHA-256 hashing (`processed_files` table). Re-dropping the same PDF is a no-op
- **Constitutional analysis is async**: POST `/api/ordinances/{id}/analyze` runs in a BackgroundTask, not synchronous
- **Startup lifecycle**: `init_db()` → schema (idempotent `CREATE IF NOT EXISTS`) → seeds Flushing Township → runs migrations → starts file watcher → starts scraping scheduler (daily at 6 AM)
- **Foreign keys enforced**: `PRAGMA foreign_keys = ON` on every connection
- **Upload security**: PDF uploads validated by magic bytes + 50MB limit, saved with UUID filenames
- **Rate limiting**: slowapi on write/analysis endpoints (e.g., 10/min on analysis, 5/min on scrape)
