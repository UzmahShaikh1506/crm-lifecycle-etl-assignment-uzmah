"""
Stretch goal 3: Daily snapshots — track how each lead's stage moves over time.

After each pipeline run, records every lead's current lifecycle_stage with
the run date. Over multiple runs, this builds a history table showing
stage transitions.
"""

import logging
import sqlite3
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

SNAPSHOT_TABLE = "stage_snapshots"


def _ensure_snapshot_table(conn: sqlite3.Connection):
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {SNAPSHOT_TABLE} (
            run_date        TEXT,
            lead_id         TEXT,
            lifecycle_stage TEXT,
            team            TEXT,
            lead_score      REAL,
            priority        TEXT,
            PRIMARY KEY (run_date, lead_id)
        )
    """)


def save_snapshot(
    leads: pd.DataFrame,
    run_date: str,
    db_path: str | Path,
) -> None:
    """
    Write one snapshot row per lead for this run_date.
    Uses INSERT OR REPLACE so re-running the same date overwrites (idempotent).
    """
    db_path = Path(db_path)
    conn = sqlite3.connect(str(db_path))
    _ensure_snapshot_table(conn)

    rows = []
    for _, lead in leads.iterrows():
        rows.append((
            run_date,
            lead["lead_id"],
            lead["lifecycle_stage"],
            lead["team"],
            float(lead.get("lead_score", 0)),
            lead["priority"],
        ))

    conn.executemany(
        f"INSERT OR REPLACE INTO {SNAPSHOT_TABLE} "
        f"(run_date, lead_id, lifecycle_stage, team, lead_score, priority) "
        f"VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()

    logger.info(f"Snapshot: saved {len(rows)} lead states for {run_date}")

    # Log stage transitions if there is a previous snapshot
    prev_dates = conn.execute(
        f"SELECT DISTINCT run_date FROM {SNAPSHOT_TABLE} WHERE run_date < ? ORDER BY run_date DESC LIMIT 1",
        (run_date,)
    ).fetchall()

    if prev_dates:
        prev_date = prev_dates[0][0]
        transitions = conn.execute(f"""
            SELECT
                curr.lead_id,
                prev.lifecycle_stage AS from_stage,
                curr.lifecycle_stage AS to_stage
            FROM {SNAPSHOT_TABLE} curr
            JOIN {SNAPSHOT_TABLE} prev
                ON curr.lead_id = prev.lead_id AND prev.run_date = ?
            WHERE curr.run_date = ?
              AND curr.lifecycle_stage != prev.lifecycle_stage
        """, (prev_date, run_date)).fetchall()

        if transitions:
            logger.info(f"Snapshot: {len(transitions)} leads changed stage since {prev_date}")
            for lid, from_s, to_s in transitions[:5]:
                logger.info(f"  {lid}: {from_s} → {to_s}")
            if len(transitions) > 5:
                logger.info(f"  ... and {len(transitions) - 5} more")

    conn.close()


def get_lead_history(
    lead_id: str,
    db_path: str | Path,
) -> pd.DataFrame:
    """Return the stage history for one lead across all snapshots."""
    conn = sqlite3.connect(str(Path(db_path)))
    _ensure_snapshot_table(conn)
    df = pd.read_sql_query(
        f"SELECT * FROM {SNAPSHOT_TABLE} WHERE lead_id = ? ORDER BY run_date",
        conn,
        params=(lead_id,),
    )
    conn.close()
    return df
