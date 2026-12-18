"""
Features 9-10: Lifecycle classification and team routing.
  9  — Classify each lead into exactly one lifecycle stage
  10 — Assign a team, priority and human-readable reason

Precedence logic (config.STAGE_PRECEDENCE) resolves conflicts when a lead
qualifies for more than one stage.
"""

import logging
from datetime import datetime, timedelta

import pandas as pd

from src.config import (
    DORMANT_DAYS,
    ENTERPRISE_THRESHOLD,
    MQL_SCORE_THRESHOLD,
    PRIORITY_HIGH,
    PRIORITY_LOW,
    PRIORITY_MEDIUM,
    RENEWAL_WINDOW_DAYS,
    SQL_SCORE_THRESHOLD,
    STAGE_PRECEDENCE,
    STAGE_PRIORITY,
    STAGE_TEAM,
)

logger = logging.getLogger(__name__)


def _candidate_stages(
    lead: dict,
    opps: pd.DataFrame,
    ords: pd.DataFrame,
    tix: pd.DataFrame,
    acts: pd.DataFrame,
    ref_date: datetime,
) -> list[tuple[str, str]]:
    """
    Return a list of (stage, reason) tuples the lead qualifies for.
    The caller picks the highest-precedence one.
    """
    lid = lead["lead_id"]
    candidates = []

    lead_opps = opps[opps["lead_id"] == lid] if len(opps) else pd.DataFrame()
    lead_ords = ords[ords["lead_id"] == lid] if len(ords) else pd.DataFrame()
    lead_tix  = tix[tix["lead_id"] == lid]   if len(tix) else pd.DataFrame()
    lead_acts = acts[acts["lead_id"] == lid]  if len(acts) else pd.DataFrame()

    is_customer = len(lead_ords) > 0
    status = str(lead.get("lead_status", "")).lower()
    score  = float(lead.get("lead_score", 0))

    # ── Service - Escalated ──────────────────────────────────────────
    esc_tix = lead_tix[
        (lead_tix["status"].str.lower().isin(["open", "pending", "escalated"]))
        & (lead_tix["severity"].str.lower().isin(["high"]))
    ] if len(lead_tix) else pd.DataFrame()
    if len(esc_tix) > 0:
        candidates.append((
            "Service - Escalated",
            f"Has {len(esc_tix)} open high-severity ticket(s)"
        ))

    # ── Renewal ──────────────────────────────────────────────────────
    if is_customer:
        window_start = ref_date
        window_end = ref_date + timedelta(days=RENEWAL_WINDOW_DAYS)
        for _, o in lead_ords.iterrows():
            try:
                end_dt = datetime.strptime(str(o["contract_end_date"]), "%Y-%m-%d")
                if window_start <= end_dt <= window_end:
                    candidates.append((
                        "Renewal",
                        f"Contract ends {o['contract_end_date']} (within {RENEWAL_WINDOW_DAYS}d window)"
                    ))
                    break
            except (ValueError, TypeError):
                continue

    # ── Customer stages ──────────────────────────────────────────────
    if is_customer:
        # Onboarding: most recent order within 30 days
        most_recent_order = lead_ords["order_date"].max()
        try:
            order_dt = datetime.strptime(str(most_recent_order), "%Y-%m-%d")
            if (ref_date - order_dt).days <= 30:
                candidates.append((
                    "Customer - Onboarding",
                    f"Recent order on {most_recent_order}"
                ))
        except (ValueError, TypeError):
            pass

        # Active customer (catch-all for customers without issues)
        candidates.append((
            "Customer - Active",
            f"Customer with {len(lead_ords)} order(s)"
        ))

    # ── Win-back ─────────────────────────────────────────────────────
    if status in ("lost",) and is_customer:
        candidates.append((
            "Win-back",
            "Former customer now marked Lost"
        ))

    # ── Opportunity ──────────────────────────────────────────────────
    open_opps = lead_opps[
        ~lead_opps["stage"].str.lower().isin(["closed won", "closed lost"])
    ] if len(lead_opps) else pd.DataFrame()
    if len(open_opps) > 0:
        stages_list = ", ".join(open_opps["stage"].unique())
        candidates.append((
            "Opportunity",
            f"Open opportunity at stage(s): {stages_list}"
        ))

    # ── SQL ──────────────────────────────────────────────────────────
    if score >= SQL_SCORE_THRESHOLD:
        candidates.append((
            "SQL",
            f"Lead score {score} >= {SQL_SCORE_THRESHOLD} threshold"
        ))

    # ── MQL ──────────────────────────────────────────────────────────
    if score >= MQL_SCORE_THRESHOLD:
        candidates.append((
            "MQL",
            f"Lead score {score} >= {MQL_SCORE_THRESHOLD} threshold"
        ))

    # ── Dormant ──────────────────────────────────────────────────────
    if len(lead_acts) > 0:
        latest_act = lead_acts["activity_date"].max()
        try:
            latest_dt = datetime.strptime(str(latest_act), "%Y-%m-%d")
            if (ref_date - latest_dt).days > DORMANT_DAYS:
                candidates.append((
                    "Dormant",
                    f"Last activity {latest_act} ({(ref_date - latest_dt).days}d ago)"
                ))
        except (ValueError, TypeError):
            pass
    elif not is_customer:
        # No activities at all and not a customer → dormant
        candidates.append((
            "Dormant",
            "No recorded activity"
        ))

    # ── Disqualified ─────────────────────────────────────────────────
    if status in ("disqualified",):
        candidates.append((
            "Disqualified",
            "Lead status is Disqualified"
        ))

    # ── New Lead (fallback) ──────────────────────────────────────────
    candidates.append((
        "New Lead",
        f"Default stage (status: {lead.get('lead_status', 'unknown')})"
    ))

    return candidates


def _assign_priority(stage: str, lead: dict) -> str:
    """Assign a work-queue priority from the YAML rule table."""
    return STAGE_PRIORITY.get(stage, PRIORITY_LOW)


def classify_and_route(
    leads: pd.DataFrame,
    opportunities: pd.DataFrame,
    orders: pd.DataFrame,
    tickets: pd.DataFrame,
    activities: pd.DataFrame,
    ref_date: datetime,
) -> pd.DataFrame:
    """
    Add lifecycle_stage, team, priority, route_reason columns to leads.
    Returns enriched leads DataFrame.
    """
    stages = []
    teams = []
    priorities = []
    reasons = []

    for _, lead in leads.iterrows():
        candidates = _candidate_stages(
            lead.to_dict(), opportunities, orders, tickets, activities, ref_date
        )

        # Pick highest-precedence (lowest number)
        candidates.sort(key=lambda c: STAGE_PRECEDENCE.get(c[0], 99))
        best_stage, best_reason = candidates[0]

        # Assign team
        team = STAGE_TEAM.get(best_stage, "Marketing Nurture")
        # Enterprise override
        try:
            cs = int(lead.get("company_size", 0) or 0)
        except (ValueError, TypeError):
            cs = 0
        if best_stage in ("Opportunity", "SQL") and cs >= ENTERPRISE_THRESHOLD:
            team = "Enterprise Sales"

        priority = _assign_priority(best_stage, lead.to_dict())

        stages.append(best_stage)
        teams.append(team)
        priorities.append(priority)
        reasons.append(best_reason)

    leads = leads.copy()
    leads["lifecycle_stage"] = stages
    leads["team"]            = teams
    leads["priority"]        = priorities
    leads["route_reason"]    = reasons

    # Log summary
    for stage in leads["lifecycle_stage"].unique():
        count = (leads["lifecycle_stage"] == stage).sum()
        logger.info(f"  Stage '{stage}': {count} leads")

    return leads
