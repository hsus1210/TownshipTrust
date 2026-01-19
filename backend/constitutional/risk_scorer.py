"""Risk scoring utilities for constitutional analysis."""

from typing import List, Optional


class RiskScorer:
    """Calculate and aggregate constitutional risk scores."""

    # Risk level thresholds
    THRESHOLDS = {
        "none": (0, 10),
        "low": (11, 30),
        "moderate": (31, 60),
        "high": (61, 85),
        "critical": (86, 100),
    }

    # Weights for different amendment categories in overall score
    CATEGORY_WEIGHTS = {
        "1st_speech": 0.25,
        "1st_assembly": 0.15,
        "2nd": 0.15,
        "5th_takings": 0.25,
        "14th_due_process": 0.20,
    }

    @staticmethod
    def score_to_level(score: int) -> str:
        """
        Convert numeric score to risk level.

        Args:
            score: Risk score 0-100

        Returns:
            Risk level string
        """
        if score <= 10:
            return "none"
        elif score <= 30:
            return "low"
        elif score <= 60:
            return "moderate"
        elif score <= 85:
            return "high"
        else:
            return "critical"

    @staticmethod
    def level_to_score_midpoint(level: str) -> int:
        """
        Get midpoint score for a risk level.

        Args:
            level: Risk level string

        Returns:
            Midpoint score
        """
        thresholds = RiskScorer.THRESHOLDS.get(level, (0, 10))
        return (thresholds[0] + thresholds[1]) // 2

    @classmethod
    def calculate_issue_score(cls, issues: List[dict]) -> int:
        """
        Calculate risk score from a list of specific issues.

        Args:
            issues: List of issue dicts with 'severity' key

        Returns:
            Calculated risk score 0-100
        """
        if not issues:
            return 0

        severity_scores = {
            "low": 15,
            "moderate": 35,
            "high": 70,
        }

        # Sum severity scores, weighted by position (earlier issues matter more)
        total = 0
        for i, issue in enumerate(issues):
            severity = issue.get("severity", "low")
            base_score = severity_scores.get(severity, 15)
            # Diminishing weight for later issues
            weight = 1.0 / (1 + i * 0.3)
            total += base_score * weight

        # Normalize to 0-100, accounting for multiple issues
        # More issues = higher baseline
        issue_count_bonus = min(len(issues) * 5, 30)
        score = min(int(total + issue_count_bonus), 100)

        return score

    @classmethod
    def calculate_category_score(
        cls,
        category: str,
        analysis_result: Optional[dict]
    ) -> int:
        """
        Calculate score for a single amendment category.

        Args:
            category: Amendment category key
            analysis_result: Analysis result dict from Claude

        Returns:
            Score 0-100 (100 = fully compliant, 0 = severe violations)
        """
        if analysis_result is None:
            return 100  # No analysis = assume compliant

        # Get risk score from analysis (higher = more risk)
        risk_score = analysis_result.get("risk_score", 0)

        # Convert to compliance score (higher = more compliant)
        compliance_score = 100 - risk_score

        return max(0, min(100, compliance_score))

    @classmethod
    def calculate_overall_score(cls, category_scores: dict) -> int:
        """
        Calculate overall constitutional compliance score.

        Args:
            category_scores: Dict of category -> compliance score

        Returns:
            Weighted overall compliance score 0-100
        """
        if not category_scores:
            return 100  # No categories analyzed = assume compliant

        weighted_sum = 0
        total_weight = 0

        for category, score in category_scores.items():
            weight = cls.CATEGORY_WEIGHTS.get(category, 0.1)
            weighted_sum += score * weight
            total_weight += weight

        if total_weight == 0:
            return 100

        return int(weighted_sum / total_weight)

    @classmethod
    def aggregate_risk_levels(cls, risk_levels: List[str]) -> str:
        """
        Aggregate multiple risk levels into overall risk.

        Returns the highest risk level found.

        Args:
            risk_levels: List of risk level strings

        Returns:
            Highest risk level
        """
        if not risk_levels:
            return "none"

        level_order = ["none", "low", "moderate", "high", "critical"]

        max_index = 0
        for level in risk_levels:
            if level in level_order:
                idx = level_order.index(level)
                max_index = max(max_index, idx)

        return level_order[max_index]

    @classmethod
    def get_risk_summary(cls, analyses: List[dict]) -> dict:
        """
        Generate a summary of risk findings across analyses.

        Args:
            analyses: List of analysis result dicts

        Returns:
            Summary dict with counts and highest risk
        """
        summary = {
            "total_analyses": len(analyses),
            "risk_counts": {
                "none": 0,
                "low": 0,
                "moderate": 0,
                "high": 0,
                "critical": 0,
            },
            "highest_risk": "none",
            "total_issues": 0,
            "high_severity_issues": 0,
        }

        risk_levels = []

        for analysis in analyses:
            risk_level = analysis.get("risk_level", "none")
            risk_levels.append(risk_level)
            summary["risk_counts"][risk_level] = summary["risk_counts"].get(risk_level, 0) + 1

            issues = analysis.get("specific_issues", [])
            summary["total_issues"] += len(issues)
            summary["high_severity_issues"] += sum(
                1 for i in issues if i.get("severity") == "high"
            )

        summary["highest_risk"] = cls.aggregate_risk_levels(risk_levels)

        return summary
