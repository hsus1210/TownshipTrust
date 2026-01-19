# Township Trust Rating Tool

A web dashboard to track Flushing Township's transparency and compare it to peer townships using a trust rating system based on municipal transparency standards.

## Features

- **Trust Score Dashboard**: Overall transparency score with breakdowns by dimension
- **Financial Transparency**: Budget clarity, vote recording, contract disclosure
- **Meeting Transparency**: Agenda notice, minutes completeness, vote recording
- **Citizen Engagement**: Issue resolution tracking, response times
- **Peer Comparison**: Compare against other Genesee County townships and state benchmarks

## Tech Stack

- **Backend**: Python FastAPI + SQLite
- **Frontend**: React + Vite + TailwindCSS + Recharts
- **PDF Extraction**: pdfplumber

## Quick Start

### Option 1: Use the startup script

```bash
cd township-trust-tool
./start.sh
```

### Option 2: Manual startup

**Backend:**
```bash
cd backend
pip3 install -r requirements.txt
python3 -m uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
township-trust-tool/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── requirements.txt     # Python dependencies
│   ├── database/
│   │   ├── __init__.py      # Database connection
│   │   └── schema.sql       # SQLite schema
│   ├── extraction/
│   │   ├── pdf_extractor.py # PDF parsing
│   │   └── data_loader.py   # Load PDFs to DB
│   └── scoring/
│       └── calculator.py    # Trust score engine
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── App.jsx
│   │   ├── pages/           # Dashboard pages
│   │   ├── components/      # UI components
│   │   └── hooks/           # API hooks
│   └── ...
├── data/
│   ├── pdfs/                # Source PDF files
│   └── township_trust.db    # SQLite database
└── start.sh                 # Startup script
```

## Trust Scoring Dimensions

### Financial Transparency (30% weight)
- Budget clarity (GL codes, itemization)
- Roll call votes on financial items
- Contract disclosure
- Variance explanations

### Meeting Transparency (40% weight)
- Agenda advance notice (7+ days ideal)
- Minutes completeness
- Full vote recording
- Public comment periods

### Responsiveness (30% weight)
- Issue resolution rate
- Average resolution time
- Public comment engagement
- Follow-up completion

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/townships` | List all townships |
| `GET /api/townships/{id}/dashboard` | Dashboard summary |
| `GET /api/townships/{id}/meetings` | Meeting records |
| `GET /api/townships/{id}/trust-scores` | Historical scores |
| `GET /api/comparison` | Peer comparison |

Full API documentation available at `http://localhost:8000/docs`

## Adding New Meeting Minutes

1. Add PDF files to `data/pdfs/`
2. Run the data loader:
   ```bash
   cd backend
   python3 extraction/data_loader.py
   ```
3. Recalculate scores:
   ```bash
   python3 scoring/calculator.py
   ```

## Current Data

- 10 meeting minutes processed (Jan-Oct 2025)
- 95 motions recorded with 608 individual votes
- 22 public comment periods tracked
- Trust scores calculated monthly and quarterly

## License

MIT License
