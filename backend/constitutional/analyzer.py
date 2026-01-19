"""Main constitutional analysis orchestration."""

import json
from datetime import datetime
from typing import List, Optional

from ..database import get_connection, dict_from_row
from .claude_client import ClaudeClient
from .prompts import SYSTEM_PROMPT, AMENDMENT_PROMPTS, CATEGORY_NAMES, PROMPT_VERSION
from .risk_scorer import RiskScorer


class ConstitutionalAnalyzer:
    """Orchestrates constitutional analysis of township documents."""

    # Categories to analyze by default
    DEFAULT_CATEGORIES = [
        "1st_speech",
        "1st_assembly",
        "2nd",
        "5th_takings",
        "14th_due_process",
    ]

    def __init__(self, api_key: str = None):
        """
        Initialize the analyzer.

        Args:
            api_key: Anthropic API key (uses env var if not provided)
        """
        self.claude = ClaudeClient(api_key=api_key)
        self.scorer = RiskScorer()

    def _get_ordinance(self, ordinance_id: int) -> Optional[dict]:
        """Get ordinance from database."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM ordinances WHERE id = ?",
            (ordinance_id,)
        )
        row = cursor.fetchone()
        conn.close()
        return dict_from_row(row)

    def _get_motion(self, motion_id: int) -> Optional[dict]:
        """Get motion from database."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM motions WHERE id = ?",
            (motion_id,)
        )
        row = cursor.fetchone()
        conn.close()
        return dict_from_row(row)

    def _save_analysis(
        self,
        document_type: str,
        document_id: int,
        category: str,
        result: dict
    ) -> int:
        """Save analysis result to database."""
        conn = get_connection()
        cursor = conn.cursor()

        # Upsert analysis
        cursor.execute("""
            INSERT INTO constitutional_analyses
            (document_type, document_id, amendment_category, risk_level, risk_score,
             summary, detailed_analysis, potential_issues, recommendations,
             michigan_specific_notes, analyzer_model, prompt_version)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(document_type, document_id, amendment_category)
            DO UPDATE SET
                risk_level = excluded.risk_level,
                risk_score = excluded.risk_score,
                summary = excluded.summary,
                detailed_analysis = excluded.detailed_analysis,
                potential_issues = excluded.potential_issues,
                recommendations = excluded.recommendations,
                michigan_specific_notes = excluded.michigan_specific_notes,
                analyzer_model = excluded.analyzer_model,
                prompt_version = excluded.prompt_version,
                analyzed_at = CURRENT_TIMESTAMP
        """, (
            document_type,
            document_id,
            category,
            result.get("risk_level", "none"),
            result.get("risk_score", 0),
            result.get("summary", ""),
            result.get("detailed_analysis", ""),
            json.dumps(result.get("specific_issues", [])),
            json.dumps(result.get("recommendations", [])),
            result.get("michigan_notes", ""),
            self.claude.model,
            PROMPT_VERSION
        ))

        analysis_id = cursor.lastrowid

        # If this was an update, get the existing ID
        if analysis_id == 0:
            cursor.execute("""
                SELECT id FROM constitutional_analyses
                WHERE document_type = ? AND document_id = ? AND amendment_category = ?
            """, (document_type, document_id, category))
            row = cursor.fetchone()
            if row:
                analysis_id = row[0]

        # Save case citations
        case_law = result.get("applicable_case_law", [])
        for case in case_law:
            cursor.execute("""
                INSERT INTO case_citations
                (analysis_id, case_name, citation, court, year, relevance, holding_summary)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                analysis_id,
                case.get("case_name", ""),
                case.get("citation", ""),
                case.get("court", ""),
                case.get("year"),
                case.get("relevance", ""),
                case.get("holding_summary", "")
            ))

        conn.commit()
        conn.close()

        return analysis_id

    def _analyze_category(
        self,
        document_text: str,
        category: str
    ) -> Optional[dict]:
        """
        Analyze document for a single constitutional category.

        Args:
            document_text: Text of the document to analyze
            category: Amendment category to analyze

        Returns:
            Analysis result dict or None on error
        """
        prompt_template = AMENDMENT_PROMPTS.get(category)
        if not prompt_template:
            print(f"No prompt template for category: {category}")
            return None

        result = self.claude.analyze_with_system(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt_template.format(document_text=document_text)
        )

        return result

    def analyze_ordinance(
        self,
        ordinance_id: int,
        categories: List[str] = None
    ) -> List[dict]:
        """
        Perform constitutional analysis on an ordinance.

        Args:
            ordinance_id: Database ID of the ordinance
            categories: List of categories to analyze (defaults to all)

        Returns:
            List of analysis results
        """
        ordinance = self._get_ordinance(ordinance_id)
        if not ordinance:
            raise ValueError(f"Ordinance {ordinance_id} not found")

        # Get document text
        document_text = ordinance.get("full_text")
        if not document_text:
            # Fall back to title if no full text
            document_text = f"Ordinance {ordinance.get('ordinance_number')}: {ordinance.get('title')}"

        categories = categories or self.DEFAULT_CATEGORIES
        results = []

        for category in categories:
            print(f"Analyzing {CATEGORY_NAMES.get(category, category)}...")

            analysis = self._analyze_category(document_text, category)

            if analysis:
                # Save to database
                self._save_analysis(
                    document_type="ordinance",
                    document_id=ordinance_id,
                    category=category,
                    result=analysis
                )

                results.append({
                    "category": category,
                    "category_name": CATEGORY_NAMES.get(category, category),
                    **analysis
                })
            else:
                print(f"  Analysis failed for {category}")

        return results

    def analyze_motion(
        self,
        motion_id: int,
        categories: List[str] = None
    ) -> List[dict]:
        """
        Perform constitutional analysis on a motion.

        Args:
            motion_id: Database ID of the motion
            categories: List of categories to analyze

        Returns:
            List of analysis results
        """
        motion = self._get_motion(motion_id)
        if not motion:
            raise ValueError(f"Motion {motion_id} not found")

        # For motions, we analyze based on motion type and description
        document_text = f"""
Motion Type: {motion.get('motion_type', 'unknown')}
Category: {motion.get('category', 'unknown')}
Description: {motion.get('description', '')}
Financial Amount: {motion.get('financial_amount', 'N/A')}
Contract Vendor: {motion.get('contract_vendor', 'N/A')}
Outcome: {motion.get('outcome', 'unknown')}
"""

        # Determine relevant categories based on motion type
        if categories is None:
            categories = self._determine_motion_categories(motion)

        results = []

        for category in categories:
            analysis = self._analyze_category(document_text, category)

            if analysis:
                self._save_analysis(
                    document_type="motion",
                    document_id=motion_id,
                    category=category,
                    result=analysis
                )

                results.append({
                    "category": category,
                    "category_name": CATEGORY_NAMES.get(category, category),
                    **analysis
                })

        return results

    def _determine_motion_categories(self, motion: dict) -> List[str]:
        """
        Determine which categories to analyze based on motion content.

        Args:
            motion: Motion dict

        Returns:
            List of relevant category keys
        """
        categories = []
        motion_type = (motion.get("motion_type") or "").lower()
        category = (motion.get("category") or "").lower()
        description = (motion.get("description") or "").lower()

        # Ordinances get full analysis
        if motion_type == "ordinance":
            return self.DEFAULT_CATEGORIES

        # Property/zoning related
        if any(x in description or x in category for x in
               ["zoning", "property", "land", "setback", "variance", "permit"]):
            categories.extend(["5th_takings", "14th_due_process"])

        # Public safety / firearms
        if any(x in description for x in ["firearm", "gun", "weapon", "discharge"]):
            categories.append("2nd")

        # Licensing / permits
        if any(x in description for x in ["license", "permit", "fee", "registration"]):
            categories.extend(["1st_assembly", "14th_due_process"])

        # Administrative actions
        if any(x in description for x in ["revoke", "suspend", "deny", "terminate"]):
            categories.append("14th_due_process")

        # Default to due process for any motion
        if not categories:
            categories = ["14th_due_process"]

        return list(set(categories))  # Remove duplicates

    def get_analysis_for_document(
        self,
        document_type: str,
        document_id: int
    ) -> List[dict]:
        """
        Get all analyses for a document.

        Args:
            document_type: 'ordinance' or 'motion'
            document_id: Document ID

        Returns:
            List of analysis dicts with case citations
        """
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM constitutional_analyses
            WHERE document_type = ? AND document_id = ?
            ORDER BY amendment_category
        """, (document_type, document_id))

        analyses = [dict_from_row(row) for row in cursor.fetchall()]

        # Get case citations for each analysis
        for analysis in analyses:
            cursor.execute("""
                SELECT * FROM case_citations
                WHERE analysis_id = ?
            """, (analysis["id"],))
            analysis["case_citations"] = [dict_from_row(row) for row in cursor.fetchall()]

            # Parse JSON fields
            if analysis.get("potential_issues"):
                try:
                    analysis["potential_issues"] = json.loads(analysis["potential_issues"])
                except json.JSONDecodeError:
                    analysis["potential_issues"] = []

            if analysis.get("recommendations"):
                try:
                    analysis["recommendations"] = json.loads(analysis["recommendations"])
                except json.JSONDecodeError:
                    analysis["recommendations"] = []

        conn.close()
        return analyses

    def get_high_risk_items(
        self,
        township_id: int,
        min_risk_level: str = "moderate"
    ) -> List[dict]:
        """
        Get all high-risk items for a township.

        Args:
            township_id: Township ID
            min_risk_level: Minimum risk level to include

        Returns:
            List of high-risk items with document details
        """
        risk_levels = ["moderate", "high", "critical"]
        if min_risk_level in risk_levels:
            risk_levels = risk_levels[risk_levels.index(min_risk_level):]

        conn = get_connection()
        cursor = conn.cursor()

        # Get high-risk ordinance analyses
        placeholders = ",".join("?" * len(risk_levels))
        cursor.execute(f"""
            SELECT ca.*, o.ordinance_number, o.title as document_title, 'ordinance' as doc_type
            FROM constitutional_analyses ca
            JOIN ordinances o ON ca.document_id = o.id
            WHERE ca.document_type = 'ordinance'
            AND o.township_id = ?
            AND ca.risk_level IN ({placeholders})
            ORDER BY ca.risk_score DESC
        """, [township_id] + risk_levels)

        results = [dict_from_row(row) for row in cursor.fetchall()]

        # Get high-risk motion analyses
        cursor.execute(f"""
            SELECT ca.*, m.motion_number, m.description as document_title, 'motion' as doc_type
            FROM constitutional_analyses ca
            JOIN motions m ON ca.document_id = m.id
            JOIN meetings mt ON m.meeting_id = mt.id
            WHERE ca.document_type = 'motion'
            AND mt.township_id = ?
            AND ca.risk_level IN ({placeholders})
            ORDER BY ca.risk_score DESC
        """, [township_id] + risk_levels)

        results.extend([dict_from_row(row) for row in cursor.fetchall()])

        conn.close()

        # Sort all by risk score
        results.sort(key=lambda x: x.get("risk_score", 0), reverse=True)

        return results

    def get_constitutional_summary(self, township_id: int) -> dict:
        """
        Get summary of constitutional compliance for a township.

        Args:
            township_id: Township ID

        Returns:
            Summary dict with scores and risk counts
        """
        conn = get_connection()
        cursor = conn.cursor()

        # Get all analyses for township's ordinances
        cursor.execute("""
            SELECT ca.amendment_category, ca.risk_level, ca.risk_score
            FROM constitutional_analyses ca
            JOIN ordinances o ON ca.document_id = o.id AND ca.document_type = 'ordinance'
            WHERE o.township_id = ? AND o.status = 'active'
        """, (township_id,))

        analyses = cursor.fetchall()
        conn.close()

        if not analyses:
            return {
                "overall_score": 100,
                "first_amendment_score": 100,
                "second_amendment_score": 100,
                "property_rights_score": 100,
                "due_process_score": 100,
                "total_ordinances_analyzed": 0,
                "risk_counts": {"none": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0}
            }

        # Calculate category scores
        category_risks = {}
        risk_counts = {"none": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0}

        for category, risk_level, risk_score in analyses:
            if category not in category_risks:
                category_risks[category] = []
            category_risks[category].append(risk_score)
            risk_counts[risk_level] = risk_counts.get(risk_level, 0) + 1

        # Average risk scores per category, convert to compliance
        def avg_compliance(scores):
            if not scores:
                return 100
            return 100 - (sum(scores) / len(scores))

        first_scores = category_risks.get("1st_speech", []) + category_risks.get("1st_assembly", [])
        second_scores = category_risks.get("2nd", [])
        property_scores = category_risks.get("5th_takings", [])
        due_process_scores = category_risks.get("14th_due_process", [])

        summary = {
            "first_amendment_score": round(avg_compliance(first_scores), 1),
            "second_amendment_score": round(avg_compliance(second_scores), 1),
            "property_rights_score": round(avg_compliance(property_scores), 1),
            "due_process_score": round(avg_compliance(due_process_scores), 1),
            "risk_counts": risk_counts,
        }

        # Calculate weighted overall
        all_scores = {
            "1st_speech": summary["first_amendment_score"],
            "2nd": summary["second_amendment_score"],
            "5th_takings": summary["property_rights_score"],
            "14th_due_process": summary["due_process_score"],
        }
        summary["overall_score"] = round(self.scorer.calculate_overall_score(all_scores), 1)

        return summary


def analyze_all_ordinances(township_id: int = 1) -> dict:
    """
    Analyze all active ordinances for a township.

    Args:
        township_id: Township ID

    Returns:
        Summary of analysis results
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, ordinance_number, title FROM ordinances
        WHERE township_id = ? AND status = 'active'
        AND full_text IS NOT NULL AND full_text != ''
    """, (township_id,))

    ordinances = cursor.fetchall()
    conn.close()

    if not ordinances:
        return {"analyzed": 0, "errors": [], "message": "No ordinances to analyze"}

    analyzer = ConstitutionalAnalyzer()
    results = {
        "analyzed": 0,
        "errors": [],
        "ordinances": []
    }

    for ord_id, ord_num, title in ordinances:
        try:
            print(f"\nAnalyzing Ordinance {ord_num}: {title}")
            analyses = analyzer.analyze_ordinance(ord_id)
            results["analyzed"] += 1
            results["ordinances"].append({
                "id": ord_id,
                "number": ord_num,
                "title": title,
                "analyses_count": len(analyses)
            })
        except Exception as e:
            results["errors"].append(f"Ordinance {ord_num}: {str(e)}")

    return results
