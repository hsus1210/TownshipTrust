-- Township Trust Rating Tool Database Schema

-- Township metadata
CREATE TABLE IF NOT EXISTS townships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    county TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'MI',
    website_url TEXT,
    population INTEGER,
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Meeting records
CREATE TABLE IF NOT EXISTS meetings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    meeting_type TEXT NOT NULL, -- 'regular', 'special', 'budget', 'planning'
    meeting_date DATE NOT NULL,
    start_time TIME,
    end_time TIME,
    location TEXT,
    agenda_posted_date DATE,
    minutes_approved_date DATE,
    quorum_present BOOLEAN DEFAULT TRUE,
    pdf_source TEXT, -- original PDF filename
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(township_id, meeting_date, meeting_type)
);

-- Board members and officials
CREATE TABLE IF NOT EXISTS officials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    name TEXT NOT NULL,
    role TEXT NOT NULL, -- 'supervisor', 'clerk', 'treasurer', 'trustee'
    term_start DATE,
    term_end DATE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Meeting attendance records
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL REFERENCES meetings(id),
    official_id INTEGER NOT NULL REFERENCES officials(id),
    status TEXT NOT NULL, -- 'present', 'absent', 'excused', 'remote'
    arrival_time TIME,
    departure_time TIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(meeting_id, official_id)
);

-- Motions/resolutions
CREATE TABLE IF NOT EXISTS motions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL REFERENCES meetings(id),
    motion_number INTEGER, -- order in meeting
    motion_type TEXT, -- 'consent', 'resolution', 'ordinance', 'budget', 'contract', 'other'
    category TEXT, -- 'financial', 'administrative', 'planning', 'public_safety', etc.
    description TEXT NOT NULL,
    mover_id INTEGER REFERENCES officials(id),
    seconder_id INTEGER REFERENCES officials(id),
    outcome TEXT NOT NULL, -- 'passed', 'failed', 'tabled', 'withdrawn', 'superseded', 'unknown'
    vote_type TEXT, -- 'roll_call', 'voice', 'unanimous', 'consent'
    yes_count INTEGER, -- totals, only when the minutes give numbers instead of names
    no_count INTEGER,
    financial_amount DECIMAL(15, 2), -- if financial motion
    contract_vendor TEXT, -- if contract-related
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Individual roll call votes
CREATE TABLE IF NOT EXISTS votes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    motion_id INTEGER NOT NULL REFERENCES motions(id),
    official_id INTEGER NOT NULL REFERENCES officials(id),
    vote TEXT NOT NULL, -- 'yes', 'no', 'abstain', 'absent'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(motion_id, official_id)
);

-- Public comment periods
CREATE TABLE IF NOT EXISTS public_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL REFERENCES meetings(id),
    comment_period_type TEXT, -- 'general', 'agenda_item', 'public_hearing'
    speaker_name TEXT,
    topic TEXT,
    summary TEXT,
    duration_minutes INTEGER,
    response_given BOOLEAN DEFAULT FALSE,
    follow_up_promised BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Citizen issues tracking (for responsiveness scoring)
CREATE TABLE IF NOT EXISTS citizen_issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    source_meeting_id INTEGER REFERENCES meetings(id),
    source_comment_id INTEGER REFERENCES public_comments(id),
    issue_type TEXT, -- 'complaint', 'request', 'question', 'suggestion'
    category TEXT, -- 'roads', 'zoning', 'utilities', 'safety', etc.
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open', -- 'open', 'in_progress', 'resolved', 'closed'
    priority TEXT DEFAULT 'normal', -- 'low', 'normal', 'high', 'urgent'
    opened_date DATE NOT NULL,
    target_resolution_date DATE,
    actual_resolution_date DATE,
    resolution_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Budget line items
CREATE TABLE IF NOT EXISTS budget_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    fiscal_year INTEGER NOT NULL,
    fund_name TEXT NOT NULL, -- 'general', 'road', 'fire', etc.
    gl_code TEXT, -- general ledger code
    category TEXT NOT NULL,
    line_item TEXT NOT NULL,
    budgeted_amount DECIMAL(15, 2),
    actual_amount DECIMAL(15, 2),
    variance DECIMAL(15, 2),
    variance_explanation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Contracts and agreements
CREATE TABLE IF NOT EXISTS contracts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    motion_id INTEGER REFERENCES motions(id),
    vendor_name TEXT NOT NULL,
    contract_type TEXT, -- 'service', 'construction', 'equipment', 'professional'
    description TEXT,
    amount DECIMAL(15, 2),
    start_date DATE,
    end_date DATE,
    renewal_terms TEXT,
    bid_process TEXT, -- 'competitive', 'sole_source', 'cooperative', 'none'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Trust scores (calculated periodically)
CREATE TABLE IF NOT EXISTS trust_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    period_type TEXT NOT NULL, -- 'monthly', 'quarterly', 'annual'
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,

    -- Financial Transparency (30% weight)
    financial_score DECIMAL(5, 2),
    budget_clarity_score DECIMAL(5, 2),
    vote_recording_score DECIMAL(5, 2),
    contract_disclosure_score DECIMAL(5, 2),
    variance_explanation_score DECIMAL(5, 2),

    -- Meeting Transparency (40% weight)
    meeting_score DECIMAL(5, 2),
    agenda_notice_score DECIMAL(5, 2),
    minutes_completeness_score DECIMAL(5, 2),
    full_vote_recording_score DECIMAL(5, 2),
    public_comment_score DECIMAL(5, 2),

    -- Responsiveness (25% weight - was 30%)
    responsiveness_score DECIMAL(5, 2),
    issue_resolution_rate_score DECIMAL(5, 2),
    avg_resolution_time_score DECIMAL(5, 2),
    comment_engagement_score DECIMAL(5, 2),
    follow_up_completion_score DECIMAL(5, 2),

    -- Constitutional Compliance (15% weight - NEW)
    constitutional_score DECIMAL(5, 2),
    first_amendment_score DECIMAL(5, 2),
    second_amendment_score DECIMAL(5, 2),
    property_rights_score DECIMAL(5, 2),
    due_process_score DECIMAL(5, 2),

    -- Overall
    overall_score DECIMAL(5, 2),

    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(township_id, period_type, period_start)
);

-- Comparison benchmarks (state/national averages)
CREATE TABLE IF NOT EXISTS benchmarks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    benchmark_type TEXT NOT NULL, -- 'state_avg', 'county_avg', 'national_avg', 'best_practice'
    dimension TEXT NOT NULL, -- 'financial', 'meeting', 'responsiveness', 'overall'
    score DECIMAL(5, 2) NOT NULL,
    source TEXT,
    year INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Processed PDF files (for duplicate detection)
CREATE TABLE IF NOT EXISTS processed_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_hash TEXT NOT NULL UNIQUE,
    file_size INTEGER,
    meeting_id INTEGER REFERENCES meetings(id),
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_processed_files_hash ON processed_files(file_hash);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_meetings_township_date ON meetings(township_id, meeting_date);
CREATE INDEX IF NOT EXISTS idx_motions_meeting ON motions(meeting_id);
CREATE INDEX IF NOT EXISTS idx_votes_motion ON votes(motion_id);
CREATE INDEX IF NOT EXISTS idx_attendance_meeting ON attendance(meeting_id);
CREATE INDEX IF NOT EXISTS idx_trust_scores_township_period ON trust_scores(township_id, period_start);
CREATE INDEX IF NOT EXISTS idx_citizen_issues_status ON citizen_issues(township_id, status);
CREATE INDEX IF NOT EXISTS idx_budget_items_year ON budget_items(township_id, fiscal_year);

-- ============================================
-- CONSTITUTIONAL ANALYSIS TABLES (NEW)
-- ============================================

-- Ordinances (separate from meeting motions)
CREATE TABLE IF NOT EXISTS ordinances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    ordinance_number TEXT NOT NULL,
    title TEXT NOT NULL,
    full_text TEXT,
    category TEXT, -- 'zoning', 'firearms', 'assembly', 'property', 'noise', 'licensing', 'general'
    effective_date DATE,
    adoption_date DATE,
    adopting_meeting_id INTEGER REFERENCES meetings(id),
    adopting_motion_id INTEGER REFERENCES motions(id),
    pdf_url TEXT,
    pdf_source TEXT,
    status TEXT DEFAULT 'active', -- 'active', 'amended', 'repealed'
    supersedes_id INTEGER REFERENCES ordinances(id),
    superseded_by_id INTEGER REFERENCES ordinances(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(township_id, ordinance_number)
);

-- Constitutional analyses results
CREATE TABLE IF NOT EXISTS constitutional_analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_type TEXT NOT NULL, -- 'ordinance', 'motion', 'policy'
    document_id INTEGER NOT NULL,
    amendment_category TEXT NOT NULL, -- '1st_speech', '1st_assembly', '1st_religion', '1st_petition', '2nd', '5th_takings', '14th_due_process', '14th_equal_protection'
    risk_level TEXT NOT NULL, -- 'none', 'low', 'moderate', 'high', 'critical'
    risk_score INTEGER CHECK(risk_score >= 0 AND risk_score <= 100),
    summary TEXT NOT NULL,
    detailed_analysis TEXT,
    potential_issues TEXT, -- JSON array of specific concerns
    recommendations TEXT, -- JSON array of recommendations
    michigan_specific_notes TEXT, -- MI Constitution, preemption issues
    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    analyzer_model TEXT,
    prompt_version TEXT,
    UNIQUE(document_type, document_id, amendment_category)
);

-- Case law citations for analyses
CREATE TABLE IF NOT EXISTS case_citations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_id INTEGER NOT NULL REFERENCES constitutional_analyses(id),
    case_name TEXT NOT NULL,
    citation TEXT,
    court TEXT, -- 'supreme_court', '6th_circuit', 'mi_supreme', 'mi_appeals', 'federal_district'
    year INTEGER,
    relevance TEXT,
    holding_summary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Web scraping job tracking
CREATE TABLE IF NOT EXISTS scrape_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    job_type TEXT NOT NULL, -- 'minutes', 'ordinances', 'agendas', 'all'
    source_url TEXT,
    status TEXT DEFAULT 'pending', -- 'pending', 'running', 'completed', 'failed'
    documents_found INTEGER DEFAULT 0,
    documents_new INTEGER DEFAULT 0,
    documents_processed INTEGER DEFAULT 0,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Downloaded document source tracking
CREATE TABLE IF NOT EXISTS document_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    township_id INTEGER NOT NULL REFERENCES townships(id),
    source_url TEXT NOT NULL,
    document_type TEXT NOT NULL, -- 'minutes', 'ordinance', 'agenda', 'budget', 'other'
    filename TEXT,
    file_hash TEXT,
    file_size INTEGER,
    document_date DATE,
    downloaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_checked_at TIMESTAMP,
    meeting_id INTEGER REFERENCES meetings(id),
    ordinance_id INTEGER REFERENCES ordinances(id),
    UNIQUE(source_url)
);

-- Indexes for new tables
CREATE INDEX IF NOT EXISTS idx_ordinances_township ON ordinances(township_id);
CREATE INDEX IF NOT EXISTS idx_ordinances_category ON ordinances(category);
CREATE INDEX IF NOT EXISTS idx_ordinances_status ON ordinances(status);
CREATE INDEX IF NOT EXISTS idx_analyses_document ON constitutional_analyses(document_type, document_id);
CREATE INDEX IF NOT EXISTS idx_analyses_risk ON constitutional_analyses(risk_level);
CREATE INDEX IF NOT EXISTS idx_analyses_category ON constitutional_analyses(amendment_category);
CREATE INDEX IF NOT EXISTS idx_citations_analysis ON case_citations(analysis_id);
CREATE INDEX IF NOT EXISTS idx_scrape_jobs_status ON scrape_jobs(status);
CREATE INDEX IF NOT EXISTS idx_scrape_jobs_township ON scrape_jobs(township_id);
CREATE INDEX IF NOT EXISTS idx_document_sources_url ON document_sources(source_url);
CREATE INDEX IF NOT EXISTS idx_document_sources_hash ON document_sources(file_hash);
