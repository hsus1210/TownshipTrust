# Township Trust Tool

A local web app that turns Flushing Township (Genesee County, Michigan) board meeting minutes into a database of motions, votes and dollar amounts.

It reads the PDF minutes the township publishes. It is not affiliated with the township, and the published minutes are always the authority.

## What works

- **Minutes parser:** reads each motion's mover, seconder, wording, outcome, dollar amount and roll-call votes, plus attendance and public comment periods. It flags anything that doesn't add up, such as an outcome that contradicts the vote.
- **Meetings page:** the meetings on file. Choose one to see who attended, each motion, who voted how, and the PDF it came from. Motions where the minutes contradict themselves or leave someone out are marked.
- **Financial page:** recent motions about money, with the amount and whether they passed.

## What doesn't work yet

- **Trust score:** removed from the app. It was built largely on default values rather than evidence. The old code is still in `backend/scoring/`, but nothing runs it.
- **Budgets:** the budget importer does not work, so the budget chart is empty.
- **Township website scraper:** does not start, and the addresses it uses are out of date. Add PDFs by hand for now.
- **Constitutional analysis, peer comparison and citizen issues:** there is no data behind these. Their pages are hidden.
- **Ordinances:** the page is there, but no ordinances have been loaded.

## Current data

| | Meetings | Motions | Roll-call votes by member |
|---|---|---|---|
| 2026 (January to December) | 13 | 130 | 461 |
| 2025 (full year) | 12 | 122 | 518 |
| 2023 (October only) | 1 | 10 | 49 |

2024 hasn't been loaded. The December 2026 entry comes from draft minutes.

How this was checked: the motions and votes up to October 2025 match a separate transcription in `backend/tests/fixtures/`, made by an AI agent and not fully checked by a person. For October 2025 onwards, the named votes were only compared with an automated count of the names in the PDFs.

Six motions have the outcome `unknown`, because the minutes don't say what happened to them. Votes the minutes give only as totals, such as "AYES: 5, NAYS: 2", are shown on the meeting's page but are not in the vote counts above.

If a motion's wording gives several dollar amounts and no total, no amount is stored.

## Setup

You need Python 3 (tested with 3.12) and Node.js.

```bash
python3 -m venv .venv
source .venv/bin/activate
./start.sh
```

This installs the dependencies, builds the database from `data/pdfs/` if there isn't one, and starts both servers:

- App: http://localhost:5173
- API documentation: http://localhost:8000/docs

To require a key for uploads and other write requests, copy `.env.example` to `.env` and set `API_KEY`.

## Adding minutes

With the virtual environment active:

```bash
python3 add_pdf.py path/to/251118m.pdf
```

You can also drop the PDF into `data/pdfs/` while the app is running. Either way:

- Loading a meeting again replaces it, so nothing is counted twice.
- Approved minutes replace a draft, but a draft never replaces approved minutes.
- Agendas and packets are skipped, because packets contain the previous meeting's minutes.

Check any line marked `CHECK:` in the output against the PDF.

To rebuild everything, delete `data/township_trust.db`, then run:

```bash
cd backend
python3 extraction/data_loader.py
```

## Tests

```bash
cd backend
python3 -m unittest discover tests
```

## Project layout

```
backend/
  main.py          API (FastAPI)
  extraction/      minutes parser and database loader
  database/        SQLite schema and connection
  file_watcher.py  loads PDFs dropped into data/pdfs/
  tests/           parser and loader tests
  scoring/, scraping/, constitutional/   not in use, see above
frontend/          React, Vite and Tailwind
data/pdfs/         source PDFs
```

## License

MIT License
