"""
Stretch goal 1: Incremental loading — only process changed records.

Computes a hash of each row on extract. On subsequent runs, compares
against the previously stored hashes and processes only new or changed rows.
Unchanged rows are skipped entirely.
"""

import hashlib
import json
import logging
import sqlite3
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

HASH_TABLE = "row_hashes"


def _row_hash(row: pd.Series) -> str:
    """Deterministic hash of a row's values."""
    raw = json.dumps(row.to_dict(), sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _ensure_hash_table(conn: sqlite3.Connection):
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {HASH_TABLE} (
            table_name TEXT,
            record_id  TEXT,
            row_hash   TEXT,
            PRIMARY KEY (table_name, record_id)
        )
    """)


def filter_changed_rows(
    df: pd.DataFrame,
    table_name: str,
    id_col: str,
    db_path: str | Path,
) -> pd.DataFrame:
    """
    Return only rows that are new or changed since the last run.
    Updates the hash store for the next comparison.
    """
    db_path = Path(db_path)

    if not db_path.exists():
        # First run — everything is new
        logger.info(f"  [{table_name}] First run — all {len(df)} rows are new")
        return df

    conn = sqlite3.connect(str(db_path))
    _ensure_hash_table(conn)

    # Load existing hashes
    try:
        existing = dict(conn.execute(
            f"SELECT record_id, row_hash FROM {HASH_TABLE} WHERE table_name = ?",
            (table_name,)
        ).fetchall())
    except sqlite3.OperationalError:
        existing = {}
    conn.close()

    # Compute current hashes and filter
    current_hashes = {}
    changed_indices = []

    for idx, row in df.iterrows():
        rid = str(row[id_col])
        h = _row_hash(row)
        current_hashes[rid] = h
        if existing.get(rid) != h:
            changed_indices.append(idx)

    changed_df = df.loc[changed_indices]
    skipped = len(df) - len(changed_df)
    if skipped > 0:
        logger.info(f"  [{table_name}] {skipped} unchanged rows skipped, {len(changed_df)} to process")
    else:
        logger.info(f"  [{table_name}] All {len(df)} rows are new or changed")

    return changed_df


def save_hashes(
    df: pd.DataFrame,
    table_name: str,
    id_col: str,
    db_path: str | Path,
):
    """Store row hashes after a successful load."""
    db_path = Path(db_path)
    conn = sqlite3.connect(str(db_path))
    _ensure_hash_table(conn)

    for _, row in df.iterrows():
        rid = str(row[id_col])
        h = _row_hash(row)
        conn.execute(
            f"INSERT OR REPLACE INTO {HASH_TABLE} (table_name, record_id, row_hash) VALUES (?, ?, ?)",
            (table_name, rid, h)
        )

    conn.commit()
    conn.close()
