"""
Pipeline configuration — loads from config/rules.yaml when available,
falls back to hardcoded defaults.

Stretch goal: all thresholds, weights and team mappings live in a YAML
file that non-engineers can edit without touching Python code.
"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# ── Defaults (used if YAML is missing) ───────────────────────────────

REFERENCE_DATE = "2026-11-16"

ACTIVITY_WEIGHTS = {
    "demo_request": 20, "meeting": 15, "form_submit": 10,
    "call": 8, "email_open": 3, "web_visit": 1,
}

RECENCY_WINDOWS = {30: 1.5, 90: 1.0, 180: 0.5}
RECENCY_DEFAULT = 0.25

COMPANY_SIZE_BONUS = {500: 15, 200: 10, 50: 5}

SQL_SCORE_THRESHOLD = 60
MQL_SCORE_THRESHOLD = 20
RENEWAL_WINDOW_DAYS = 90
DORMANT_DAYS = 90

STAGE_PRECEDENCE = {
    "Service - Escalated": 1, "Renewal": 2, "Customer - Onboarding": 3,
    "Customer - Active": 4, "Win-back": 5, "Opportunity": 6, "SQL": 7,
    "MQL": 8, "Dormant": 9, "New Lead": 10, "Disqualified": 11,
}

STAGE_TEAM = {
    "Service - Escalated": "Service", "Renewal": "Renewals",
    "Customer - Onboarding": "Customer Success",
    "Customer - Active": "Account Management", "Win-back": "Win-back",
    "Opportunity": "Inside Sales", "SQL": "Inside Sales",
    "MQL": "Marketing Nurture", "Dormant": "Reactivation",
    "New Lead": "Marketing Nurture", "Disqualified": "Marketing Nurture",
}

STAGE_PRIORITY = {
    "Service - Escalated": "High", "Renewal": "High",
    "Customer - Onboarding": "Medium", "Customer - Active": "Low",
    "Win-back": "Medium", "Opportunity": "Medium", "SQL": "Medium",
    "MQL": "Low", "Dormant": "Low", "New Lead": "Low", "Disqualified": "Low",
}

ENTERPRISE_THRESHOLD = 200

PRIORITY_HIGH   = "High"
PRIORITY_MEDIUM = "Medium"
PRIORITY_LOW    = "Low"


# ── Load from YAML if present ────────────────────────────────────────

def _load_yaml_config(yaml_path: str | Path | None = None) -> None:
    """Override module-level constants from a YAML file."""
    global REFERENCE_DATE, ACTIVITY_WEIGHTS, RECENCY_WINDOWS, RECENCY_DEFAULT
    global COMPANY_SIZE_BONUS, SQL_SCORE_THRESHOLD, MQL_SCORE_THRESHOLD
    global RENEWAL_WINDOW_DAYS, DORMANT_DAYS, ENTERPRISE_THRESHOLD
    global STAGE_PRECEDENCE, STAGE_TEAM, STAGE_PRIORITY

    if yaml_path is None:
        yaml_path = Path(__file__).parent.parent / "config" / "rules.yaml"
    else:
        yaml_path = Path(yaml_path)

    if not yaml_path.exists():
        logger.info("No rules.yaml found — using hardcoded defaults")
        return

    try:
        import yaml
    except ImportError:
        logger.warning("PyYAML not installed — using hardcoded defaults")
        return

    with open(yaml_path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    if not cfg:
        return

    logger.info(f"Loaded rules from {yaml_path}")

    REFERENCE_DATE = cfg.get("reference_date", REFERENCE_DATE)

    scoring = cfg.get("scoring", {})
    if "activity_weights" in scoring:
        ACTIVITY_WEIGHTS.update(scoring["activity_weights"])
    if "recency_windows" in scoring:
        RECENCY_WINDOWS.clear()
        RECENCY_WINDOWS.update({int(k): v for k, v in scoring["recency_windows"].items()})
    if "recency_default" in scoring:
        RECENCY_DEFAULT = scoring["recency_default"]
    if "company_size_bonus" in scoring:
        COMPANY_SIZE_BONUS.clear()
        COMPANY_SIZE_BONUS.update({int(k): v for k, v in scoring["company_size_bonus"].items()})

    thresholds = cfg.get("thresholds", {})
    SQL_SCORE_THRESHOLD = thresholds.get("sql_score", SQL_SCORE_THRESHOLD)
    MQL_SCORE_THRESHOLD = thresholds.get("mql_score", MQL_SCORE_THRESHOLD)
    RENEWAL_WINDOW_DAYS = thresholds.get("renewal_window", RENEWAL_WINDOW_DAYS)
    DORMANT_DAYS        = thresholds.get("dormant_days", DORMANT_DAYS)
    ENTERPRISE_THRESHOLD = thresholds.get("enterprise_size", ENTERPRISE_THRESHOLD)

    stages = cfg.get("stages", [])
    if stages:
        STAGE_PRECEDENCE.clear()
        STAGE_TEAM.clear()
        STAGE_PRIORITY.clear()
        for s in stages:
            name = s["name"]
            STAGE_PRECEDENCE[name] = s["precedence"]
            STAGE_TEAM[name]       = s["team"]
            STAGE_PRIORITY[name]   = s.get("priority", "Low")


# Auto-load on import
_load_yaml_config()
