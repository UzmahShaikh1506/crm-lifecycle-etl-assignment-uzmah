"""
Main pipeline orchestrator.
Ties together extract → clean → deduplicate → score → classify → load.
Logs row counts at every stage.

Stretch goals integrated:
  - Incremental loading (--incremental flag)
  - Rule table loaded from config/rules.yaml
  - Daily snapshots saved after each run
"""

import logging
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.clean import (
    clean_activities,
    clean_leads,
    clean_opportunities,
    clean_orders,
    clean_tickets,
)
from src.classify import classify_and_route
from src.config import REFERENCE_DATE
from src.deduplicate import deduplicate_leads
from src.extract import extract_all
from src.incremental import filter_changed_rows, save_hashes
from src.load import DB_NAME, load_to_warehouse, write_rejects_file, write_team_queues
from src.score import compute_lead_scores
from src.snapshots import save_snapshot

logger = logging.getLogger("pipeline")


def run(
    data_dir: str = "data/raw",
    output_dir: str = "output",
    ref_date_str: str | None = None,
    incremental: bool = False,
) -> None:
    """Execute the full pipeline."""
    ref_date_str = ref_date_str or REFERENCE_DATE
    ref_date = datetime.strptime(ref_date_str, "%Y-%m-%d")

    mode = "incremental" if incremental else "full"
    logger.info(f"═══ Pipeline start ({mode} mode, reference date: {ref_date_str}) ═══")
    logger.info(f"  Rules loaded from config/rules.yaml")

    output_path = Path(output_dir)
    db_path = output_path / DB_NAME

    # ── 1. Extract ───────────────────────────────────────────────────
    logger.info("── Stage 1: Extract ──")
    raw = extract_all(data_dir)

    # ── 1b. Incremental filter (stretch goal) ────────────────────────
    if incremental:
        logger.info("── Stage 1b: Incremental filter ──")
        id_cols = {
            "leads": "lead_id", "activities": "activity_id",
            "opportunities": "opp_id", "orders": "order_id", "tickets": "ticket_id",
        }
        for table, id_col in id_cols.items():
            raw[table] = filter_changed_rows(raw[table], table, id_col, db_path)

    # ── 2. Clean ─────────────────────────────────────────────────────
    logger.info("── Stage 2: Clean & validate ──")
    leads_clean,  rej_leads  = clean_leads(raw["leads"], ref_date)
    acts_clean,   rej_acts   = clean_activities(raw["activities"], ref_date)
    opps_clean,   rej_opps   = clean_opportunities(raw["opportunities"], ref_date)
    ords_clean,   rej_ords   = clean_orders(raw["orders"], ref_date)
    tix_clean,    rej_tix    = clean_tickets(raw["tickets"], ref_date)

    # Combine all rejects with source tagging
    all_rejects = []
    for name, rej_df in [
        ("leads", rej_leads), ("activities", rej_acts),
        ("opportunities", rej_opps), ("orders", rej_ords), ("tickets", rej_tix),
    ]:
        if len(rej_df) > 0:
            rej = rej_df.copy()
            rej["source_table"] = name
            all_rejects.append(rej)

    rejects = pd.concat(all_rejects, ignore_index=True) if all_rejects else pd.DataFrame()

    # ── 3. Deduplicate ───────────────────────────────────────────────
    logger.info("── Stage 3: Deduplicate leads ──")
    leads_dedup, acts_clean, opps_clean, ords_clean, tix_clean, dup_log = (
        deduplicate_leads(leads_clean, acts_clean, opps_clean, ords_clean, tix_clean)
    )

    # ── 4. Score ─────────────────────────────────────────────────────
    logger.info("── Stage 4: Lead scoring ──")
    leads_scored = compute_lead_scores(leads_dedup, acts_clean, ref_date)

    # ── 5. Classify & route ──────────────────────────────────────────
    logger.info("── Stage 5: Classify & route ──")
    leads_routed = classify_and_route(
        leads_scored, opps_clean, ords_clean, tix_clean, acts_clean, ref_date
    )

    # ── 6. Load ──────────────────────────────────────────────────────
    logger.info("── Stage 6: Load ──")
    load_to_warehouse(
        leads_routed, acts_clean, opps_clean, ords_clean, tix_clean, rejects, output_dir
    )
    write_team_queues(leads_routed, output_dir)
    write_rejects_file(rejects, output_dir)

    # ── 6b. Save row hashes for incremental (stretch goal) ───────────
    if incremental:
        logger.info("── Stage 6b: Save incremental hashes ──")
        hash_tables = {
            "leads": ("lead_id", leads_routed),
            "activities": ("activity_id", acts_clean),
            "opportunities": ("opp_id", opps_clean),
            "orders": ("order_id", ords_clean),
            "tickets": ("ticket_id", tix_clean),
        }
        for table, (id_col, df) in hash_tables.items():
            save_hashes(df, table, id_col, db_path)

    # ── 7. Daily snapshot (stretch goal) ─────────────────────────────
    logger.info("── Stage 7: Daily snapshot ──")
    save_snapshot(leads_routed, ref_date_str, db_path)

    # ── Summary ──────────────────────────────────────────────────────
    logger.info("═══ Pipeline complete ═══")
    logger.info(f"  Clean leads:   {len(leads_routed)}")
    logger.info(f"  Quarantined:   {len(rejects)}")
    logger.info(f"  Teams served:  {leads_routed['team'].nunique()}")
    logger.info(f"  Duplicates:    {len(dup_log)}")


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(name)-12s  %(message)s",
        datefmt="%H:%M:%S",
    )

    args = sys.argv[1:]
    incremental = "--incremental" in args
    args = [a for a in args if a != "--incremental"]
    ref = args[0] if args else None

    run(ref_date_str=ref, incremental=incremental)


if __name__ == "__main__":
    main()
