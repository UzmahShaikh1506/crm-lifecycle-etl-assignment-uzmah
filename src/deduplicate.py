"""
Feature 7: De-duplicate leads on email.
Keeps the most recent lead (by created_date). Re-points all child records
(activities, opportunities, orders, tickets) from the dropped duplicate
to the surviving lead_id.
"""

import logging
import pandas as pd

logger = logging.getLogger(__name__)


def deduplicate_leads(
    leads: pd.DataFrame,
    activities: pd.DataFrame,
    opportunities: pd.DataFrame,
    orders: pd.DataFrame,
    tickets: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Returns (clean_leads, activities, opportunities, orders, tickets, duplicate_log).
    duplicate_log records which lead_ids were merged and into which survivor.
    """
    before = len(leads)

    # Sort so the most recent created_date comes first; keep that one.
    leads_sorted = leads.sort_values("created_date", ascending=False)
    survivors = leads_sorted.drop_duplicates(subset=["email"], keep="first")
    duplicate_ids = set(leads_sorted["lead_id"]) - set(survivors["lead_id"])

    if not duplicate_ids:
        logger.info("Deduplication: no duplicates found")
        empty_log = pd.DataFrame(columns=["dropped_lead_id", "survivor_lead_id", "email"])
        return survivors, activities, opportunities, orders, tickets, empty_log

    # Build a mapping: dropped_lead_id → survivor_lead_id
    email_to_survivor = survivors.set_index("email")["lead_id"].to_dict()
    id_map = {}
    log_rows = []
    for _, row in leads_sorted.iterrows():
        if row["lead_id"] in duplicate_ids:
            survivor = email_to_survivor.get(row["email"])
            if survivor:
                id_map[row["lead_id"]] = survivor
                log_rows.append({
                    "dropped_lead_id": row["lead_id"],
                    "survivor_lead_id": survivor,
                    "email": row["email"],
                })

    # Re-point child records
    for df in (activities, opportunities, orders, tickets):
        df["lead_id"] = df["lead_id"].map(lambda x: id_map.get(x, x))

    after = len(survivors)
    logger.info(f"Deduplication: {before} → {after} leads ({before - after} duplicates merged)")

    duplicate_log = pd.DataFrame(log_rows)
    return survivors, activities, opportunities, orders, tickets, duplicate_log
