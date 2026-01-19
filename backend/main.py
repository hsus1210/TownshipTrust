from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
from pathlib import Path
import json
import shutil

from database import get_connection, dict_from_row, init_db
from file_watcher import start_watcher, stop_watcher, get_watcher

app = FastAPI(
    title="Township Trust Rating API",
    description="API for tracking municipal transparency and trust ratings",
    version="1.0.0"
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models
class TownshipResponse(BaseModel):
    id: int
    name: str
    county: str
    state: str
    website_url: Optional[str] = None
    population: Optional[int] = None
    is_primary: bool


class MeetingResponse(BaseModel):
    id: int
    township_id: int
    meeting_type: str
    meeting_date: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = None
    agenda_posted_date: Optional[str] = None
    quorum_present: bool
    pdf_source: Optional[str] = None


class MotionResponse(BaseModel):
    id: int
    meeting_id: int
    motion_number: Optional[int] = None
    motion_type: Optional[str] = None
    category: Optional[str] = None
    description: str
    outcome: str
    vote_type: Optional[str] = None
    financial_amount: Optional[float] = None
    mover_name: Optional[str] = None
    seconder_name: Optional[str] = None


class TrustScoreResponse(BaseModel):
    township_id: int
    period_type: str
    period_start: str
    period_end: str
    overall_score: float
    financial_score: float
    meeting_score: float
    responsiveness_score: float


class DashboardSummary(BaseModel):
    township_name: str
    overall_score: float
    financial_score: float
    meeting_score: float
    responsiveness_score: float
    total_meetings: int
    total_motions: int
    total_issues: int
    issues_resolved: int
    recent_meetings: list


class OrdinanceResponse(BaseModel):
    id: int
    township_id: int
    ordinance_number: str
    title: str
    category: Optional[str] = None
    effective_date: Optional[str] = None
    adoption_date: Optional[str] = None
    status: str
    has_full_text: bool = False


class ConstitutionalAnalysisResponse(BaseModel):
    id: int
    document_type: str
    document_id: int
    amendment_category: str
    risk_level: str
    risk_score: int
    summary: str
    analyzed_at: str


class ConstitutionalSummaryResponse(BaseModel):
    overall_score: float
    first_amendment_score: float
    second_amendment_score: float
    property_rights_score: float
    due_process_score: float
    risk_counts: dict


class ScrapeJobResponse(BaseModel):
    id: int
    job_type: str
    status: str
    documents_found: int
    documents_new: int
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


# Routes
@app.get("/")
def root():
    return {"message": "Township Trust Rating API", "version": "1.0.0"}


@app.get("/api/townships")
def get_townships():
    """Get all townships."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM townships ORDER BY is_primary DESC, name").fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/townships/{township_id}")
def get_township(township_id: int):
    """Get a single township by ID."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM townships WHERE id = ?", (township_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Township not found")
    return dict_from_row(row)


@app.get("/api/townships/{township_id}/meetings")
def get_meetings(township_id: int, limit: int = 50):
    """Get meetings for a township."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM meetings
        WHERE township_id = ?
        ORDER BY meeting_date DESC
        LIMIT ?
    """, (township_id, limit)).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/meetings/{meeting_id}")
def get_meeting(meeting_id: int):
    """Get a single meeting with details."""
    conn = get_connection()
    meeting = conn.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,)).fetchone()
    if not meeting:
        conn.close()
        raise HTTPException(status_code=404, detail="Meeting not found")

    # Get attendance
    attendance = conn.execute("""
        SELECT a.*, o.name, o.role
        FROM attendance a
        JOIN officials o ON a.official_id = o.id
        WHERE a.meeting_id = ?
    """, (meeting_id,)).fetchall()

    # Get motions
    motions = conn.execute("""
        SELECT m.*,
               mover.name as mover_name,
               seconder.name as seconder_name
        FROM motions m
        LEFT JOIN officials mover ON m.mover_id = mover.id
        LEFT JOIN officials seconder ON m.seconder_id = seconder.id
        WHERE m.meeting_id = ?
        ORDER BY m.motion_number
    """, (meeting_id,)).fetchall()

    # Get public comments
    comments = conn.execute("""
        SELECT * FROM public_comments WHERE meeting_id = ?
    """, (meeting_id,)).fetchall()

    conn.close()

    return {
        "meeting": dict_from_row(meeting),
        "attendance": [dict_from_row(a) for a in attendance],
        "motions": [dict_from_row(m) for m in motions],
        "public_comments": [dict_from_row(c) for c in comments]
    }


@app.get("/api/meetings/{meeting_id}/motions")
def get_meeting_motions(meeting_id: int):
    """Get all motions for a meeting."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT m.*,
               mover.name as mover_name,
               seconder.name as seconder_name
        FROM motions m
        LEFT JOIN officials mover ON m.mover_id = mover.id
        LEFT JOIN officials seconder ON m.seconder_id = seconder.id
        WHERE m.meeting_id = ?
        ORDER BY m.motion_number
    """, (meeting_id,)).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/motions/{motion_id}/votes")
def get_motion_votes(motion_id: int):
    """Get roll call votes for a motion."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT v.*, o.name, o.role
        FROM votes v
        JOIN officials o ON v.official_id = o.id
        WHERE v.motion_id = ?
    """, (motion_id,)).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/townships/{township_id}/officials")
def get_officials(township_id: int, active_only: bool = True):
    """Get officials for a township."""
    conn = get_connection()
    query = "SELECT * FROM officials WHERE township_id = ?"
    if active_only:
        query += " AND is_active = TRUE"
    query += " ORDER BY role, name"
    rows = conn.execute(query, (township_id,)).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/townships/{township_id}/trust-scores")
def get_trust_scores(township_id: int, period_type: str = "monthly", limit: int = 12):
    """Get trust scores for a township."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM trust_scores
        WHERE township_id = ? AND period_type = ?
        ORDER BY period_start DESC
        LIMIT ?
    """, (township_id, period_type, limit)).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/townships/{township_id}/latest-score")
def get_latest_trust_score(township_id: int):
    """Get the most recent trust score for a township."""
    conn = get_connection()
    row = conn.execute("""
        SELECT * FROM trust_scores
        WHERE township_id = ?
        ORDER BY period_end DESC
        LIMIT 1
    """, (township_id,)).fetchone()
    conn.close()
    if not row:
        return {
            "township_id": township_id,
            "overall_score": 0,
            "financial_score": 0,
            "meeting_score": 0,
            "responsiveness_score": 0,
            "message": "No scores calculated yet"
        }
    return dict_from_row(row)


@app.get("/api/townships/{township_id}/issues")
def get_citizen_issues(township_id: int, status: Optional[str] = None, limit: int = 50):
    """Get citizen issues for a township."""
    conn = get_connection()
    query = "SELECT * FROM citizen_issues WHERE township_id = ?"
    params = [township_id]
    if status:
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY opened_date DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/townships/{township_id}/budget/{fiscal_year}")
def get_budget(township_id: int, fiscal_year: int):
    """Get budget items for a township and fiscal year."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM budget_items
        WHERE township_id = ? AND fiscal_year = ?
        ORDER BY fund_name, category, line_item
    """, (township_id, fiscal_year)).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/townships/{township_id}/dashboard")
def get_dashboard_summary(township_id: int):
    """Get dashboard summary for a township."""
    conn = get_connection()

    # Get township
    township = conn.execute(
        "SELECT * FROM townships WHERE id = ?", (township_id,)
    ).fetchone()
    if not township:
        conn.close()
        raise HTTPException(status_code=404, detail="Township not found")

    # Get latest score
    score = conn.execute("""
        SELECT * FROM trust_scores
        WHERE township_id = ?
        ORDER BY period_end DESC
        LIMIT 1
    """, (township_id,)).fetchone()

    # Get meeting counts
    meeting_count = conn.execute(
        "SELECT COUNT(*) FROM meetings WHERE township_id = ?", (township_id,)
    ).fetchone()[0]

    # Get motion counts
    motion_count = conn.execute("""
        SELECT COUNT(*) FROM motions m
        JOIN meetings mt ON m.meeting_id = mt.id
        WHERE mt.township_id = ?
    """, (township_id,)).fetchone()[0]

    # Get issue counts
    issue_stats = conn.execute("""
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN status = 'resolved' THEN 1 ELSE 0 END) as resolved
        FROM citizen_issues WHERE township_id = ?
    """, (township_id,)).fetchone()

    # Get recent meetings
    recent_meetings = conn.execute("""
        SELECT id, meeting_type, meeting_date, pdf_source
        FROM meetings WHERE township_id = ?
        ORDER BY meeting_date DESC LIMIT 5
    """, (township_id,)).fetchall()

    conn.close()

    return {
        "township_name": township["name"],
        "overall_score": score["overall_score"] if score else 0,
        "financial_score": score["financial_score"] if score else 0,
        "meeting_score": score["meeting_score"] if score else 0,
        "responsiveness_score": score["responsiveness_score"] if score else 0,
        "constitutional_score": score["constitutional_score"] if score and score["constitutional_score"] else None,
        "total_meetings": meeting_count,
        "total_motions": motion_count,
        "total_issues": issue_stats[0] or 0,
        "issues_resolved": issue_stats[1] or 0,
        "recent_meetings": [dict_from_row(m) for m in recent_meetings]
    }


@app.get("/api/comparison")
def get_township_comparison():
    """Get comparison data across all townships."""
    conn = get_connection()

    # Get latest scores for all townships
    rows = conn.execute("""
        SELECT t.id, t.name, t.county, t.is_primary,
               ts.overall_score, ts.financial_score,
               ts.meeting_score, ts.responsiveness_score,
               ts.period_start, ts.period_end
        FROM townships t
        LEFT JOIN trust_scores ts ON t.id = ts.township_id
            AND ts.period_end = (
                SELECT MAX(period_end)
                FROM trust_scores
                WHERE township_id = t.id
            )
        ORDER BY ts.overall_score DESC NULLS LAST
    """).fetchall()

    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/benchmarks")
def get_benchmarks():
    """Get benchmark data."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM benchmarks ORDER BY benchmark_type, dimension
    """).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


# ============================================
# ORDINANCE ENDPOINTS
# ============================================

@app.get("/api/townships/{township_id}/ordinances")
def get_ordinances(
    township_id: int,
    category: Optional[str] = None,
    status: str = "active",
    limit: int = 100
):
    """Get ordinances for a township."""
    conn = get_connection()
    query = """
        SELECT id, township_id, ordinance_number, title, category,
               effective_date, adoption_date, status,
               CASE WHEN full_text IS NOT NULL AND full_text != '' THEN 1 ELSE 0 END as has_full_text
        FROM ordinances
        WHERE township_id = ?
    """
    params = [township_id]

    if status != "all":
        query += " AND status = ?"
        params.append(status)

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY ordinance_number DESC LIMIT ?"
    params.append(limit)

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/ordinances/{ordinance_id}")
def get_ordinance(ordinance_id: int):
    """Get a single ordinance with full details."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM ordinances WHERE id = ?",
        (ordinance_id,)
    ).fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Ordinance not found")

    return dict_from_row(row)


@app.post("/api/ordinances/{ordinance_id}/analyze")
def trigger_ordinance_analysis(
    ordinance_id: int,
    background_tasks: BackgroundTasks,
    categories: Optional[str] = None
):
    """
    Trigger constitutional analysis of an ordinance.

    Args:
        ordinance_id: ID of ordinance to analyze
        categories: Comma-separated list of categories (optional)
    """
    # Verify ordinance exists
    conn = get_connection()
    row = conn.execute(
        "SELECT id, full_text FROM ordinances WHERE id = ?",
        (ordinance_id,)
    ).fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Ordinance not found")

    if not row[1]:
        raise HTTPException(
            status_code=400,
            detail="Ordinance has no full text to analyze"
        )

    # Parse categories if provided
    category_list = None
    if categories:
        category_list = [c.strip() for c in categories.split(",")]

    # Run analysis in background
    def run_analysis():
        from constitutional.analyzer import ConstitutionalAnalyzer
        analyzer = ConstitutionalAnalyzer()
        analyzer.analyze_ordinance(ordinance_id, category_list)

    background_tasks.add_task(run_analysis)

    return {
        "status": "analysis_started",
        "ordinance_id": ordinance_id,
        "message": "Constitutional analysis running in background"
    }


@app.post("/api/upload/ordinance")
async def upload_ordinance(
    file: UploadFile = File(...),
    ordinance_number: str = Form(...),
    title: str = Form(...),
    category: Optional[str] = Form(None),
    effective_date: Optional[str] = Form(None),
    township_id: int = Form(1)
):
    """Upload an ordinance PDF for processing."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    # Save the file
    pdf_dir = Path(__file__).parent.parent / "data" / "pdfs"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    file_path = pdf_dir / file.filename

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Create ordinance record
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO ordinances
            (township_id, ordinance_number, title, category, effective_date, pdf_source, status)
            VALUES (?, ?, ?, ?, ?, ?, 'active')
        """, (
            township_id,
            ordinance_number,
            title,
            category,
            effective_date,
            file.filename
        ))
        ordinance_id = cursor.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Failed to create ordinance: {e}")

    conn.close()

    return {
        "status": "uploaded",
        "ordinance_id": ordinance_id,
        "filename": file.filename,
        "message": "Ordinance uploaded. Run extraction to populate full text."
    }


# ============================================
# CONSTITUTIONAL ANALYSIS ENDPOINTS
# ============================================

@app.get("/api/ordinances/{ordinance_id}/constitutional-analysis")
def get_ordinance_constitutional_analysis(ordinance_id: int):
    """Get constitutional analysis results for an ordinance."""
    conn = get_connection()

    # Verify ordinance exists
    ordinance = conn.execute(
        "SELECT id, ordinance_number, title FROM ordinances WHERE id = ?",
        (ordinance_id,)
    ).fetchone()

    if not ordinance:
        conn.close()
        raise HTTPException(status_code=404, detail="Ordinance not found")

    # Get analyses
    analyses = conn.execute("""
        SELECT * FROM constitutional_analyses
        WHERE document_type = 'ordinance' AND document_id = ?
        ORDER BY amendment_category
    """, (ordinance_id,)).fetchall()

    result = []
    for analysis in analyses:
        analysis_dict = dict_from_row(analysis)

        # Get case citations
        citations = conn.execute("""
            SELECT * FROM case_citations WHERE analysis_id = ?
        """, (analysis_dict["id"],)).fetchall()
        analysis_dict["case_citations"] = [dict_from_row(c) for c in citations]

        # Parse JSON fields
        if analysis_dict.get("potential_issues"):
            try:
                analysis_dict["potential_issues"] = json.loads(analysis_dict["potential_issues"])
            except:
                analysis_dict["potential_issues"] = []

        if analysis_dict.get("recommendations"):
            try:
                analysis_dict["recommendations"] = json.loads(analysis_dict["recommendations"])
            except:
                analysis_dict["recommendations"] = []

        result.append(analysis_dict)

    conn.close()

    return {
        "ordinance": dict_from_row(ordinance),
        "analyses": result,
        "disclaimer": "This analysis is for informational purposes only and does not constitute legal advice. Consult a licensed attorney for legal guidance."
    }


@app.get("/api/townships/{township_id}/constitutional-summary")
def get_constitutional_summary(township_id: int):
    """Get constitutional compliance summary for a township."""
    try:
        from constitutional.analyzer import ConstitutionalAnalyzer
        analyzer = ConstitutionalAnalyzer()
        summary = analyzer.get_constitutional_summary(township_id)
        summary["disclaimer"] = "This analysis is for informational purposes only and does not constitute legal advice."
        return summary
    except Exception as e:
        # Return default scores if no data
        return {
            "overall_score": 100,
            "first_amendment_score": 100,
            "second_amendment_score": 100,
            "property_rights_score": 100,
            "due_process_score": 100,
            "risk_counts": {"none": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0},
            "disclaimer": "This analysis is for informational purposes only and does not constitute legal advice.",
            "message": f"Error loading summary: {str(e)}"
        }


@app.get("/api/townships/{township_id}/high-risk-items")
def get_high_risk_items(township_id: int, risk_level: str = "moderate"):
    """Get high-risk constitutional items for a township."""
    try:
        from constitutional.analyzer import ConstitutionalAnalyzer
        analyzer = ConstitutionalAnalyzer()
        items = analyzer.get_high_risk_items(township_id, risk_level)
        return {
            "items": items,
            "count": len(items),
            "min_risk_level": risk_level,
            "disclaimer": "This analysis is for informational purposes only and does not constitute legal advice."
        }
    except Exception as e:
        return {
            "items": [],
            "count": 0,
            "min_risk_level": risk_level,
            "error": str(e),
            "disclaimer": "This analysis is for informational purposes only and does not constitute legal advice."
        }


# ============================================
# WEB SCRAPING ENDPOINTS
# ============================================

@app.post("/api/townships/{township_id}/scrape")
def trigger_scrape(
    township_id: int,
    background_tasks: BackgroundTasks,
    job_type: str = "all",
    year: Optional[int] = None
):
    """
    Trigger web scraping for township documents.

    Args:
        township_id: Township ID
        job_type: Type of scrape ('minutes', 'ordinances', 'all')
        year: Year for minutes scraping (defaults to current year)
    """
    def run_scrape():
        from scraping.scheduler import run_scrape_now
        return run_scrape_now(job_type, year)

    background_tasks.add_task(run_scrape)

    return {
        "status": "scrape_started",
        "job_type": job_type,
        "township_id": township_id,
        "message": f"Scraping {job_type} in background"
    }


@app.get("/api/scrape-jobs")
def get_scrape_jobs(township_id: int = 1, limit: int = 20):
    """Get recent scrape job history."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM scrape_jobs
        WHERE township_id = ?
        ORDER BY created_at DESC
        LIMIT ?
    """, (township_id, limit)).fetchall()
    conn.close()
    return [dict_from_row(r) for r in rows]


@app.get("/api/status")
def get_status():
    """Get system status including last update time."""
    conn = get_connection()

    # Get last processed file time
    cursor = conn.cursor()
    cursor.execute("""
        SELECT processed_at, filename FROM processed_files
        ORDER BY processed_at DESC LIMIT 1
    """)
    last_file = cursor.fetchone()

    # Get counts
    cursor.execute("SELECT COUNT(*) FROM meetings")
    meeting_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM processed_files")
    file_count = cursor.fetchone()[0]

    cursor.execute("SELECT MAX(calculated_at) FROM trust_scores")
    last_score = cursor.fetchone()[0]

    conn.close()

    watcher = get_watcher()

    return {
        "status": "running",
        "file_watcher": "active" if watcher.is_running else "inactive",
        "watch_directory": str(watcher.watch_dir),
        "last_file_processed": last_file[1] if last_file else None,
        "last_file_time": last_file[0] if last_file else None,
        "last_score_update": last_score,
        "total_meetings": meeting_count,
        "total_files_processed": file_count,
    }


# Initialize database, file watcher, and scheduler on startup
@app.on_event("startup")
async def startup_event():
    init_db()
    start_watcher()
    print("[API] File watcher started - drop PDFs in data/pdfs/ folder")

    # Configure and start the scraping scheduler
    try:
        from scraping.scheduler import configure_scheduler, start_scheduler
        configure_scheduler()
        start_scheduler()
        print("[API] Scraping scheduler started - daily scrape at 6 AM")
    except ImportError:
        print("[API] Scraping module not available - scheduler disabled")
    except Exception as e:
        print(f"[API] Scheduler startup error: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    stop_watcher()
    print("[API] File watcher stopped")

    # Stop the scheduler
    try:
        from scraping.scheduler import stop_scheduler
        stop_scheduler()
        print("[API] Scraping scheduler stopped")
    except:
        pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
