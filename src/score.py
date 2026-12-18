"""
Feature 8: Lead scoring.
Score = sum of (activity_weight × recency_multiplier) + company_size_bonus.
Weights and windows are in config.py.
"""

import logging
from datetime import datetime, timedelta

import pandas as pd

from src.config import (
    ACTIVITY_WEIGHTS,
    COMPANY_SIZE_BONUS,
    RECENCY_DEFAULT,
    RECENCY_WINDOWS,
)

logger = logging.getLogger(__name__)


def _recency_multiplier(activity_date: str, ref_date: datetime) -> float:
    """Return a multiplier based on how recent the activity is."""
    try:
        act_dt = datetime.strptime(activity_date, "%Y-%m-%d")
    except (ValueError, TypeError):
        return RECENCY_DEFAULT
    days_ago = (ref_date - act_dt).days
    for window_days, mult in sorted(RECENCY_WINDOWS.items()):
        if days_ago <= window_days:
            return mult
    return RECENCY_DEFAULT


def _company_bonus(company_size) -> int:
    """Return bonus points based on company size."""
    try:
        size = int(company_size)
    except (ValueError, TypeError):
        return 0
    for threshold, bonus in sorted(COMPANY_SIZE_BONUS.items(), reverse=True):
        if size >= threshold:
            return bonus
    return 0


def compute_lead_scores(
    leads: pd.DataFrame,
    activities: pd.DataFrame,
    ref_date: datetime,
) -> pd.DataFrame:
    """
    Add a 'lead_score' column to leads.
    Returns the leads DataFrame with the new column.
    """
    scores = {}

    for lead_id in leads["lead_id"].unique():
        lead_acts = activities[activities["lead_id"] == lead_id]
        raw = 0.0
        for _, act in lead_acts.iterrows():
            act_type = act.get("activity_type", "")
            weight = ACTIVITY_WEIGHTS.get(act_type, 0)
            mult = _recency_multiplier(act.get("activity_date", ""), ref_date)
            raw += weight * mult

        # Company size bonus
        lead_row = leads[leads["lead_id"] == lead_id].iloc[0]
        raw += _company_bonus(lead_row.get("company_size"))

        scores[lead_id] = round(raw, 1)

    leads = leads.copy()
    leads["lead_score"] = leads["lead_id"].map(scores).fillna(0)
    logger.info(
        f"Scoring: min={leads['lead_score'].min()}, "
        f"max={leads['lead_score'].max()}, "
        f"mean={leads['lead_score'].mean():.1f}"
    )
    return leads
