# Township Trust Tool - Quick Start Guide

## First-Time Setup

### 1. Install Dependencies

```bash
# Backend dependencies
cd backend
pip3 install -r requirements.txt

# Frontend dependencies (if Node.js installed)
cd ../frontend
npm install
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your keys
nano .env
```

**Required Configuration:**
```bash
# Generate a secure API key
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Add to .env:
API_KEY=<generated-key-here>

# Optional: For constitutional analysis
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### 3. Initialize Database

```bash
# Process meeting minutes and calculate initial scores
cd backend
python3 extraction/data_loader.py
python3 scoring/calculator.py
```

### 4. Start the Application

```bash
# From project root
./start.sh
```

**Access:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## Common Tasks

### Upload an Ordinance

```bash
curl -X POST http://localhost:8000/api/upload/ordinance \
  -H "X-API-Key: your-api-key" \
  -F "file=@ordinance.pdf" \
  -F "ordinance_number=2024-01" \
  -F "title=Budget Appropriation Act" \
  -F "category=financial" \
  -F "effective_date=2024-01-15"
```

### Trigger Constitutional Analysis

```bash
curl -X POST http://localhost:8000/api/ordinances/1/analyze \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json"
```

### Process Budget PDFs

```bash
# Single budget
python3 backend/extraction/budget_loader.py data/pdfs/2023-24-adopted-budget.pdf

# All budgets
python3 backend/extraction/budget_loader.py
```

### Trigger Web Scraping

```bash
curl -X POST http://localhost:8000/api/townships/1/scrape \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json"
```

### Add New Meeting Minutes

```bash
# Simply drop PDF in watched directory
cp meeting-minutes.pdf data/pdfs/

# File watcher will automatically:
# 1. Detect new file
# 2. Extract meeting data
# 3. Update database
# 4. Recalculate scores
```

---

## API Endpoints

### Public Endpoints (No Auth Required)

```bash
# Dashboard overview
GET /api/townships/1/dashboard

# Trust scores
GET /api/townships/1/trust-scores?period_type=monthly

# Score breakdown (NEW!)
GET /api/townships/1/score-breakdown

# Meetings list
GET /api/townships/1/meetings?limit=50

# Meeting details
GET /api/meetings/{meeting_id}

# Officials list
GET /api/townships/1/officials

# Budget data
GET /api/townships/1/budget/2024

# Financial motions
GET /api/townships/1/financial-motions?limit=50

# Ordinances
GET /api/townships/1/ordinances?status=active

# Constitutional analyses
GET /api/townships/1/constitutional-summary
GET /api/townships/1/high-risk-items?risk_level=moderate
```

### Protected Endpoints (Require X-API-Key)

```bash
# Upload ordinance (10/min)
POST /api/upload/ordinance

# Trigger analysis (10/min)
POST /api/ordinances/{id}/analyze

# Trigger scraping (5/min)
POST /api/townships/{id}/scrape
```

---

## Monitoring & Logs

### Check Logs

```bash
# View recent activity
tail -f township_trust.log

# Search for errors
grep ERROR township_trust.log

# Watch for specific events
tail -f township_trust.log | grep "constitutional"
```

### Database Queries

```bash
# Open database
sqlite3 data/township_trust.db

# Quick stats
.mode column
.headers on

SELECT 'Meetings' as table_name, COUNT(*) as count FROM meetings
UNION ALL
SELECT 'Motions', COUNT(*) FROM motions
UNION ALL
SELECT 'Votes', COUNT(*) FROM votes
UNION ALL
SELECT 'Budgets', COUNT(*) FROM budgets
UNION ALL
SELECT 'Budget Items', COUNT(*) FROM budget_items
UNION ALL
SELECT 'Ordinances', COUNT(*) FROM ordinances
UNION ALL
SELECT 'Analyses', COUNT(*) FROM constitutional_analyses;
```

### System Status

```bash
# Check if services are running
ps aux | grep uvicorn
ps aux | grep "npm run dev"

# Check port usage
lsof -i :8000  # Backend
lsof -i :5173  # Frontend

# Test API health
curl http://localhost:8000/api/townships/1/dashboard
```

---

## Troubleshooting

### Backend Won't Start

```bash
# Check Python version (3.8+ required)
python3 --version

# Reinstall dependencies
pip3 install -r backend/requirements.txt

# Check for port conflicts
lsof -i :8000
```

### Frontend Won't Start

```bash
# Check Node.js version (14+ required)
node --version
npm --version

# Clear cache and reinstall
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Database Issues

```bash
# Backup database
cp data/township_trust.db data/township_trust.db.backup

# Reinitialize (WARNING: Deletes all data)
rm data/township_trust.db
python3 backend/extraction/data_loader.py
```

### Rate Limiting Errors

If you get HTTP 429 (Too Many Requests):
- Wait 1 minute for limits to reset
- Rate limits are per IP address
- Write endpoints: 10/minute
- Scraping: 5/minute

### Authentication Errors

If you get HTTP 401 (Unauthorized):
```bash
# Check API key is set
cat .env | grep API_KEY

# Include in requests
curl -H "X-API-Key: your-key-here" ...
```

---

## Security Best Practices

### API Key Management

```bash
# Generate new key
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Never commit .env to git
# .env is in .gitignore by default

# Rotate keys regularly
# Update .env with new key
# Restart backend: pkill uvicorn && ./start.sh
```

### Network Security

```bash
# Backend only accessible from localhost
# To allow network access, use reverse proxy (nginx):

server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:5173;
    }

    location /api {
        proxy_pass http://127.0.0.1:8000;
    }
}
```

### File Uploads

- Max size: 50MB
- Only PDFs accepted
- Files stored with UUID names (prevents path traversal)
- Original filenames preserved in database

---

## Development

### Run Tests

```bash
# Unit tests (when implemented)
cd backend
pytest tests/

# Integration tests
pytest tests/integration/

# With coverage
pytest --cov=. --cov-report=html
```

### Code Style

```bash
# Format code
black backend/
black frontend/

# Lint
pylint backend/**/*.py
eslint frontend/src/
```

### Adding New Features

1. Create feature branch
   ```bash
   git checkout -b feature/my-feature
   ```

2. Make changes

3. Test locally
   ```bash
   ./start.sh
   # Test in browser
   ```

4. Commit with descriptive message
   ```bash
   git add .
   git commit -m "Add feature: description"
   ```

5. Push and create PR
   ```bash
   git push origin feature/my-feature
   ```

---

## Production Deployment

### Prerequisites

- [ ] PostgreSQL database
- [ ] Redis (for caching)
- [ ] Nginx (reverse proxy)
- [ ] SSL certificates
- [ ] Domain name
- [ ] Server (VPS/cloud)

### Deployment Steps

See `IMPLEMENTATION_SUMMARY.md` for detailed production deployment guide.

**Quick checklist:**
1. Set up PostgreSQL
2. Migrate data from SQLite
3. Configure nginx
4. Set up SSL with Let's Encrypt
5. Configure systemd services
6. Set up monitoring (Sentry, Datadog)
7. Configure backups
8. Load test

---

## Resources

- **Full Documentation:** `IMPLEMENTATION_SUMMARY.md`
- **Security Audit:** `security_audit.md`
- **API Docs:** http://localhost:8000/docs (interactive)
- **Git History:** `git log --oneline`

## Getting Help

1. Check logs: `township_trust.log`
2. Review documentation in repo
3. Search issues on GitHub
4. Run with debug mode:
   ```bash
   cd backend
   uvicorn main:app --host 127.0.0.1 --port 8000 --log-level debug
   ```

---

**Last Updated:** February 8, 2026
**Version:** 1.1.0-dev
