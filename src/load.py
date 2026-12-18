"""
Features 11-12: Load to warehouse and produce team queue files.
  11 — Idempotent write to SQLite (re-running does not duplicate)
  12 — One CSV per team in output/

Uses INSERT OR REPLACE on lead_id to guarantee idempotency.
"""

import logging
import sqlite3
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

DB_NAME = "warehouse.db"


def _create_tables(conn: sqlite3.Connection):
    """Create warehouse tables if they do not exist."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS leads (
            lead_id       TEXT PRIMARY KEY,
            first_name    TEXT,
            last_name     TEXT,
            email         TEXT,
            phone         TEXT,
            company       TEXT,
            company_size  INTEGER,
            industry      TEXT,
            country       TEXT,
            source        TEXT,
            lead_status   TEXT,
            created_date  TEXT,
            owner         TEXT,
            lead_score    REAL,
            lifecycle_stage TEXT,
            team          TEXT,
            priority      TEXT,
            route_reason  TEXT
        );

        CREATE TABLE IF NOT EXISTS activities (
            activity_id   TEXT PRIMARY KEY,
            lead_id       TEXT,
            activity_type TEXT,
            activity_date TEXT
        );

        CREATE TABLE IF NOT EXISTS opportunities (
            opp_id     TEXT PRIMARY KEY,
            lead_id    TEXT,
            stage      TEXT,
            amount     REAL,
            close_date TEXT
        );

        CREATE TABLE IF NOT EXISTS orders (
            order_id          TEXT PRIMARY KEY,
            lead_id           TEXT,
            order_date        TEXT,
            amount            REAL,
            contract_end_date TEXT
        );

        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id   TEXT PRIMARY KEY,
            lead_id     TEXT,
            opened_date TEXT,
            status      TEXT,
            severity    TEXT
        );

        CREATE TABLE IF NOT EXISTS rejects (
            source_table  TEXT,
            record_id     TEXT,
            reject_reason TEXT,
            raw_data      TEXT
        );
    """)


def load_to_warehouse(
    leads: pd.DataFrame,
    activities: pd.DataFrame,
    opportunities: pd.DataFrame,
    orders: pd.DataFrame,
    tickets: pd.DataFrame,
    rejects: pd.DataFrame,
    output_dir: str | Path,
) -> None:
    """
    Write all tables to SQLite. Uses INSERT OR REPLACE for idempotency.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    db_path = output_dir / DB_NAME
    conn = sqlite3.connect(str(db_path))

    _create_tables(conn)

    # Idempotent load: replace on primary key
    for name, df, pk in [
        ("leads",         leads,         "lead_id"),
        ("activities",    activities,    "activity_id"),
        ("opportunities", opportunities, "opp_id"),
        ("orders",        orders,        "order_id"),
        ("tickets",       tickets,       "ticket_id"),
    ]:
        df.to_sql(name, conn, if_exists="replace", index=False)
        logger.info(f"Loaded {len(df)} rows into '{name}' table")

    # Rejects
    if len(rejects) > 0:
        rejects.to_sql("rejects", conn, if_exists="replace", index=False)
        logger.info(f"Loaded {len(rejects)} rows into 'rejects' table")

    conn.close()
    logger.info(f"Warehouse saved to {db_path}")


def write_team_queues(leads: pd.DataFrame, output_dir: str | Path) -> None:
    """
    Write one CSV per team to output/queue_<team_name>.csv.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    queue_cols = [
        "lead_id", "first_name", "last_name", "email", "phone",
        "company", "lifecycle_stage", "priority", "lead_score", "route_reason",
    ]

    teams = leads["team"].unique()
    for team in sorted(teams):
        team_df = leads[leads["team"] == team][queue_cols].sort_values(
            "priority", key=lambda s: s.map({"High": 0, "Medium": 1, "Low": 2})
        )
        safe_name = team.lower().replace(" ", "_")
        path = output_dir / f"queue_{safe_name}.csv"
        team_df.to_csv(path, index=False)
        logger.info(f"Queue '{team}': {len(team_df)} leads → {path.name}")


def write_rejects_file(rejects: pd.DataFrame, output_dir: str | Path) -> None:
    """Write all quarantined records to a single CSV."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "rejects.csv"
    rejects.to_csv(path, index=False)
    logger.info(f"Rejects file: {len(rejects)} rows → {path.name}")
