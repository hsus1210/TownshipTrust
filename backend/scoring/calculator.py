"""Trust score calculation engine."""

import sys
from pathlib import Path
from datetime import date, timedelta
from dataclasses import dataclass
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent.parent))
from database import get_connection


@dataclass
class ScoreBreakdown:
    """Detailed score breakdown for a dimension."""
    score: float
    components: dict
    details: str = ""


@dataclass
class TrustScore:
    """Complete trust score with all dimensions."""
    overall_score: float
    financial: ScoreBreakdown
    meeting: ScoreBreakdown
    responsiveness: ScoreBreakdown
    constitutional: Optional[ScoreBreakdown]
    period_start: date
    period_end: date


class TrustScoreCalculator:
    """Calculate trust scores for a township."""

    # Weights for overall score (updated with constitutional dimension)
    WEIGHTS = {
        "financial": 0.25,        # Was 0.30
        "meeting": 0.35,          # Was 0.40
        "responsiveness": 0.25,   # Was 0.30
        "constitutional": 0.15,   # NEW
    }

    def __init__(self, township_id: int):
        self.township_id = township_id

    def calculate_financial_score(self, start_date: date, end_date: date) -> ScoreBreakdown:
        """
        Calculate financial transparency score (30% of overall).

        Components:
        - Budget clarity (25%): Are budget items clearly itemized?
        - Roll call votes on financial items (25%): Financial motions have recorded votes
        - Contract disclosure (25%): Contracts publicly voted on
        - Variance explanations (25%): Budget variances explained
        """
        conn = get_connection()
        cursor = conn.cursor()

        components = {}

        # Budget clarity: Check if we have budget items with GL codes
        cursor.execute("""
            SELECT COUNT(*), SUM(CASE WHEN gl_code IS NOT NULL THEN 1 ELSE 0 END)
            FROM budget_items
            WHERE township_id = ? AND fiscal_year >= ?
        """, (self.township_id, start_date.year))
        row = cursor.fetchone()
        total_items = row[0] or 0
        items_with_codes = row[1] or 0

        if total_items > 0:
            components["budget_clarity"] = (items_with_codes / total_items) * 100
        else:
            # If no budget data, give partial credit for having meetings
            components["budget_clarity"] = 50.0  # Neutral score

        # Roll call votes on financial motions
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN m.vote_type = 'roll_call' THEN 1 ELSE 0 END)
            FROM motions m
            JOIN meetings mt ON m.meeting_id = mt.id
            WHERE mt.township_id = ?
              AND mt.meeting_date BETWEEN ? AND ?
              AND m.category = 'financial'
        """, (self.township_id, start_date, end_date))
        row = cursor.fetchone()
        total_financial = row[0] or 0
        roll_call_financial = row[1] or 0

        if total_financial > 0:
            components["vote_recording"] = (roll_call_financial / total_financial) * 100
        else:
            components["vote_recording"] = 70.0  # Neutral if no financial motions

        # Contract disclosure: Check if contracts are voted on
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN m.vote_type IN ('roll_call', 'voice') THEN 1 ELSE 0 END)
            FROM motions m
            JOIN meetings mt ON m.meeting_id = mt.id
            WHERE mt.township_id = ?
              AND mt.meeting_date BETWEEN ? AND ?
              AND (m.category = 'contract' OR m.motion_type = 'contract')
        """, (self.township_id, start_date, end_date))
        row = cursor.fetchone()
        total_contracts = row[0] or 0
        voted_contracts = row[1] or 0

        if total_contracts > 0:
            components["contract_disclosure"] = (voted_contracts / total_contracts) * 100
        else:
            components["contract_disclosure"] = 80.0  # Good score if no contracts needed

        # Variance explanations: Check budget items with variances
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN variance_explanation IS NOT NULL THEN 1 ELSE 0 END)
            FROM budget_items
            WHERE township_id = ?
              AND fiscal_year >= ?
              AND ABS(COALESCE(variance, 0)) > 1000
        """, (self.township_id, start_date.year))
        row = cursor.fetchone()
        total_variances = row[0] or 0
        explained_variances = row[1] or 0

        if total_variances > 0:
            components["variance_explanation"] = (explained_variances / total_variances) * 100
        else:
            components["variance_explanation"] = 90.0  # Good if no significant variances

        conn.close()

        # Calculate weighted average
        score = (
            components["budget_clarity"] * 0.25 +
            components["vote_recording"] * 0.25 +
            components["contract_disclosure"] * 0.25 +
            components["variance_explanation"] * 0.25
        )

        return ScoreBreakdown(
            score=min(100, max(0, score)),
            components=components,
            details=f"Based on {total_financial} financial motions, {total_contracts} contracts"
        )

    def calculate_meeting_score(self, start_date: date, end_date: date) -> ScoreBreakdown:
        """
        Calculate meeting transparency score (40% of overall).

        Components:
        - Agenda advance notice (25%): Posted 7+ days before = 100, less = proportional
        - Minutes completeness (25%): All required elements present
        - Full vote recording (25%): Roll call votes recorded
        - Public comment period (25%): Time allocated for public input
        """
        conn = get_connection()
        cursor = conn.cursor()

        components = {}

        # Get meetings in period
        cursor.execute("""
            SELECT id, meeting_date, agenda_posted_date, start_time, end_time
            FROM meetings
            WHERE township_id = ?
              AND meeting_date BETWEEN ? AND ?
        """, (self.township_id, start_date, end_date))
        meetings = cursor.fetchall()

        if not meetings:
            conn.close()
            return ScoreBreakdown(
                score=0,
                components={"agenda_notice": 0, "completeness": 0, "vote_recording": 0, "public_comment": 0},
                details="No meetings in period"
            )

        # Agenda advance notice
        notice_scores = []
        for meeting in meetings:
            if meeting["agenda_posted_date"] and meeting["meeting_date"]:
                meeting_date = date.fromisoformat(meeting["meeting_date"]) if isinstance(meeting["meeting_date"], str) else meeting["meeting_date"]
                posted_date = date.fromisoformat(meeting["agenda_posted_date"]) if isinstance(meeting["agenda_posted_date"], str) else meeting["agenda_posted_date"]
                days_notice = (meeting_date - posted_date).days
                # 7+ days = 100, scale down to 0 at 0 days
                score = min(100, (days_notice / 7) * 100)
                notice_scores.append(max(0, score))
            else:
                notice_scores.append(50)  # Unknown, partial credit

        components["agenda_notice"] = sum(notice_scores) / len(notice_scores) if notice_scores else 50

        # Minutes completeness: Check for required elements
        completeness_scores = []
        for meeting in meetings:
            meeting_id = meeting["id"]
            score = 0

            # Has attendance recorded?
            cursor.execute("SELECT COUNT(*) FROM attendance WHERE meeting_id = ?", (meeting_id,))
            if cursor.fetchone()[0] > 0:
                score += 25

            # Has motions recorded?
            cursor.execute("SELECT COUNT(*) FROM motions WHERE meeting_id = ?", (meeting_id,))
            if cursor.fetchone()[0] > 0:
                score += 25

            # Has public comments section?
            cursor.execute("SELECT COUNT(*) FROM public_comments WHERE meeting_id = ?", (meeting_id,))
            if cursor.fetchone()[0] > 0:
                score += 25

            # Has start/end times?
            if meeting["start_time"] and meeting["end_time"]:
                score += 25
            elif meeting["start_time"]:
                score += 12.5

            completeness_scores.append(score)

        components["completeness"] = sum(completeness_scores) / len(completeness_scores)

        # Vote recording: Percentage of motions with roll call votes
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN vote_type = 'roll_call' THEN 1 ELSE 0 END)
            FROM motions m
            JOIN meetings mt ON m.meeting_id = mt.id
            WHERE mt.township_id = ?
              AND mt.meeting_date BETWEEN ? AND ?
        """, (self.township_id, start_date, end_date))
        row = cursor.fetchone()
        total_motions = row[0] or 0
        roll_call_motions = row[1] or 0

        if total_motions > 0:
            # Give full credit if at least 30% are roll call (important items)
            roll_call_pct = (roll_call_motions / total_motions)
            components["vote_recording"] = min(100, roll_call_pct * 100 + 50)  # Base 50 for voice votes
        else:
            components["vote_recording"] = 50

        # Public comment: Check if comment periods are held
        cursor.execute("""
            SELECT COUNT(DISTINCT m.id),
                   COUNT(DISTINCT pc.meeting_id)
            FROM meetings m
            LEFT JOIN public_comments pc ON m.id = pc.meeting_id
            WHERE m.township_id = ?
              AND m.meeting_date BETWEEN ? AND ?
        """, (self.township_id, start_date, end_date))
        row = cursor.fetchone()
        total_meetings = row[0] or 0
        meetings_with_comments = row[1] or 0

        if total_meetings > 0:
            components["public_comment"] = (meetings_with_comments / total_meetings) * 100
        else:
            components["public_comment"] = 0

        conn.close()

        # Calculate weighted average
        score = (
            components["agenda_notice"] * 0.25 +
            components["completeness"] * 0.25 +
            components["vote_recording"] * 0.25 +
            components["public_comment"] * 0.25
        )

        return ScoreBreakdown(
            score=min(100, max(0, score)),
            components=components,
            details=f"Based on {len(meetings)} meetings, {total_motions} motions"
        )

    def calculate_responsiveness_score(self, start_date: date, end_date: date) -> ScoreBreakdown:
        """
        Calculate responsiveness score (30% of overall).

        Components:
        - Issue resolution rate (30%): % of issues resolved
        - Average resolution time (30%): Speed of resolution
        - Public comment engagement (20%): Responses to comments
        - Follow-up completion (20%): Promised follow-ups completed
        """
        conn = get_connection()
        cursor = conn.cursor()

        components = {}

        # Issue resolution rate
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN status = 'resolved' THEN 1 ELSE 0 END),
                   AVG(CASE WHEN actual_resolution_date IS NOT NULL
                       THEN julianday(actual_resolution_date) - julianday(opened_date)
                       ELSE NULL END)
            FROM citizen_issues
            WHERE township_id = ?
              AND opened_date BETWEEN ? AND ?
        """, (self.township_id, start_date, end_date))
        row = cursor.fetchone()
        total_issues = row[0] or 0
        resolved_issues = row[1] or 0
        avg_resolution_days = row[2]

        if total_issues > 0:
            components["resolution_rate"] = (resolved_issues / total_issues) * 100
        else:
            components["resolution_rate"] = 80.0  # Good if no issues reported

        # Resolution time score (faster = better)
        if avg_resolution_days is not None:
            # 7 days = 100, 30 days = 50, 60+ days = 0
            if avg_resolution_days <= 7:
                components["resolution_time"] = 100
            elif avg_resolution_days <= 30:
                components["resolution_time"] = 100 - ((avg_resolution_days - 7) / 23 * 50)
            elif avg_resolution_days <= 60:
                components["resolution_time"] = 50 - ((avg_resolution_days - 30) / 30 * 50)
            else:
                components["resolution_time"] = 0
        else:
            components["resolution_time"] = 75.0  # Neutral

        # Public comment engagement
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN response_given = 1 THEN 1 ELSE 0 END)
            FROM public_comments pc
            JOIN meetings m ON pc.meeting_id = m.id
            WHERE m.township_id = ?
              AND m.meeting_date BETWEEN ? AND ?
              AND pc.summary IS NOT NULL
              AND pc.summary != 'No public comments'
        """, (self.township_id, start_date, end_date))
        row = cursor.fetchone()
        total_comments = row[0] or 0
        responded_comments = row[1] or 0

        if total_comments > 0:
            components["comment_engagement"] = (responded_comments / total_comments) * 100
        else:
            components["comment_engagement"] = 70.0  # Neutral if no substantive comments

        # Follow-up completion
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN ci.status = 'resolved' THEN 1 ELSE 0 END)
            FROM public_comments pc
            JOIN meetings m ON pc.meeting_id = m.id
            LEFT JOIN citizen_issues ci ON pc.id = ci.source_comment_id
            WHERE m.township_id = ?
              AND m.meeting_date BETWEEN ? AND ?
              AND pc.follow_up_promised = 1
        """, (self.township_id, start_date, end_date))
        row = cursor.fetchone()
        promised_followups = row[0] or 0
        completed_followups = row[1] or 0

        if promised_followups > 0:
            components["followup_completion"] = (completed_followups / promised_followups) * 100
        else:
            components["followup_completion"] = 80.0  # Good if no follow-ups needed

        conn.close()

        # Calculate weighted average
        score = (
            components["resolution_rate"] * 0.30 +
            components["resolution_time"] * 0.30 +
            components["comment_engagement"] * 0.20 +
            components["followup_completion"] * 0.20
        )

        return ScoreBreakdown(
            score=min(100, max(0, score)),
            components=components,
            details=f"Based on {total_issues} issues, {total_comments} public comments"
        )

    def calculate_constitutional_score(self, start_date: date, end_date: date) -> ScoreBreakdown:
        """
        Calculate constitutional compliance score (15% of overall).

        Based on constitutional analysis results for active ordinances.
        Components:
        - First Amendment (25%): Speech and assembly protections
        - Second Amendment (20%): Firearms regulations compliance
        - Property Rights (30%): Takings and land use
        - Due Process (25%): Procedural fairness
        """
        conn = get_connection()
        cursor = conn.cursor()

        components = {
            "first_amendment": 100.0,
            "second_amendment": 100.0,
            "property_rights": 100.0,
            "due_process": 100.0,
        }

        # Get constitutional analyses for active ordinances
        cursor.execute("""
            SELECT ca.amendment_category, ca.risk_score
            FROM constitutional_analyses ca
            JOIN ordinances o ON ca.document_id = o.id AND ca.document_type = 'ordinance'
            WHERE o.township_id = ? AND o.status = 'active'
        """, (self.township_id,))

        analyses = cursor.fetchall()
        conn.close()

        if not analyses:
            # No constitutional analyses yet - assume compliant
            return ScoreBreakdown(
                score=100.0,
                components=components,
                details="No constitutional analyses performed yet"
            )

        # Group by category and calculate average compliance
        category_risks = {
            "1st_speech": [],
            "1st_assembly": [],
            "2nd": [],
            "5th_takings": [],
            "14th_due_process": [],
        }

        for category, risk_score in analyses:
            if category in category_risks:
                category_risks[category].append(risk_score or 0)

        # Calculate component scores (100 - average risk = compliance)
        first_amend_risks = category_risks["1st_speech"] + category_risks["1st_assembly"]
        if first_amend_risks:
            components["first_amendment"] = 100 - (sum(first_amend_risks) / len(first_amend_risks))

        if category_risks["2nd"]:
            components["second_amendment"] = 100 - (sum(category_risks["2nd"]) / len(category_risks["2nd"]))

        if category_risks["5th_takings"]:
            components["property_rights"] = 100 - (sum(category_risks["5th_takings"]) / len(category_risks["5th_takings"]))

        if category_risks["14th_due_process"]:
            components["due_process"] = 100 - (sum(category_risks["14th_due_process"]) / len(category_risks["14th_due_process"]))

        # Ensure scores are in valid range
        for key in components:
            components[key] = max(0, min(100, components[key]))

        # Calculate weighted average
        score = (
            components["first_amendment"] * 0.25 +
            components["second_amendment"] * 0.20 +
            components["property_rights"] * 0.30 +
            components["due_process"] * 0.25
        )

        return ScoreBreakdown(
            score=min(100, max(0, score)),
            components=components,
            details=f"Based on {len(analyses)} constitutional analyses"
        )

    def calculate(self, start_date: date, end_date: date) -> TrustScore:
        """Calculate complete trust score for a period."""
        financial = self.calculate_financial_score(start_date, end_date)
        meeting = self.calculate_meeting_score(start_date, end_date)
        responsiveness = self.calculate_responsiveness_score(start_date, end_date)
        constitutional = self.calculate_constitutional_score(start_date, end_date)

        overall = (
            financial.score * self.WEIGHTS["financial"] +
            meeting.score * self.WEIGHTS["meeting"] +
            responsiveness.score * self.WEIGHTS["responsiveness"] +
            constitutional.score * self.WEIGHTS["constitutional"]
        )

        return TrustScore(
            overall_score=round(overall, 2),
            financial=financial,
            meeting=meeting,
            responsiveness=responsiveness,
            constitutional=constitutional,
            period_start=start_date,
            period_end=end_date,
        )

    def save_score(self, score: TrustScore, period_type: str = "monthly"):
        """Save a trust score to the database."""
        conn = get_connection()
        cursor = conn.cursor()

        # Get constitutional components if available
        const_score = score.constitutional.score if score.constitutional else None
        first_amend = score.constitutional.components.get("first_amendment", None) if score.constitutional else None
        second_amend = score.constitutional.components.get("second_amendment", None) if score.constitutional else None
        property_rights = score.constitutional.components.get("property_rights", None) if score.constitutional else None
        due_process = score.constitutional.components.get("due_process", None) if score.constitutional else None

        cursor.execute("""
            INSERT OR REPLACE INTO trust_scores (
                township_id, period_type, period_start, period_end,
                financial_score, budget_clarity_score, vote_recording_score,
                contract_disclosure_score, variance_explanation_score,
                meeting_score, agenda_notice_score, minutes_completeness_score,
                full_vote_recording_score, public_comment_score,
                responsiveness_score, issue_resolution_rate_score,
                avg_resolution_time_score, comment_engagement_score,
                follow_up_completion_score,
                constitutional_score, first_amendment_score, second_amendment_score,
                property_rights_score, due_process_score,
                overall_score
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            self.township_id,
            period_type,
            score.period_start,
            score.period_end,
            score.financial.score,
            score.financial.components.get("budget_clarity", 0),
            score.financial.components.get("vote_recording", 0),
            score.financial.components.get("contract_disclosure", 0),
            score.financial.components.get("variance_explanation", 0),
            score.meeting.score,
            score.meeting.components.get("agenda_notice", 0),
            score.meeting.components.get("completeness", 0),
            score.meeting.components.get("vote_recording", 0),
            score.meeting.components.get("public_comment", 0),
            score.responsiveness.score,
            score.responsiveness.components.get("resolution_rate", 0),
            score.responsiveness.components.get("resolution_time", 0),
            score.responsiveness.components.get("comment_engagement", 0),
            score.responsiveness.components.get("followup_completion", 0),
            const_score,
            first_amend,
            second_amend,
            property_rights,
            due_process,
            score.overall_score,
        ))

        conn.commit()
        conn.close()


def calculate_all_scores(township_id: int = 1):
    """Calculate and save scores for all available periods."""
    conn = get_connection()
    cursor = conn.cursor()

    # Get date range from meetings
    cursor.execute("""
        SELECT MIN(meeting_date), MAX(meeting_date)
        FROM meetings WHERE township_id = ?
    """, (township_id,))
    row = cursor.fetchone()
    conn.close()

    if not row[0]:
        print("No meetings found")
        return

    min_date = date.fromisoformat(row[0]) if isinstance(row[0], str) else row[0]
    max_date = date.fromisoformat(row[1]) if isinstance(row[1], str) else row[1]

    calculator = TrustScoreCalculator(township_id)

    # Calculate monthly scores
    current = date(min_date.year, min_date.month, 1)
    while current <= max_date:
        # End of month
        if current.month == 12:
            end = date(current.year + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(current.year, current.month + 1, 1) - timedelta(days=1)

        score = calculator.calculate(current, end)
        calculator.save_score(score, "monthly")

        const_score = score.constitutional.score if score.constitutional else 0
        print(f"{current.strftime('%Y-%m')}: Overall {score.overall_score:.1f} "
              f"(F:{score.financial.score:.1f} M:{score.meeting.score:.1f} R:{score.responsiveness.score:.1f} C:{const_score:.1f})")

        # Move to next month
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)

    # Calculate quarterly scores
    current = date(min_date.year, ((min_date.month - 1) // 3) * 3 + 1, 1)
    while current <= max_date:
        # End of quarter
        quarter_end_month = current.month + 2
        next_month = quarter_end_month + 1
        if next_month > 12:
            end = date(current.year + 1, next_month - 12, 1) - timedelta(days=1)
        else:
            end = date(current.year, next_month, 1) - timedelta(days=1)

        if end > max_date:
            end = max_date

        score = calculator.calculate(current, end)
        calculator.save_score(score, "quarterly")

        print(f"Q{((current.month - 1) // 3) + 1} {current.year}: Overall {score.overall_score:.1f}")

        # Move to next quarter
        next_month = current.month + 3
        if next_month > 12:
            current = date(current.year + 1, next_month - 12, 1)
        else:
            current = date(current.year, next_month, 1)


if __name__ == "__main__":
    calculate_all_scores()
