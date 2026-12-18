"""Integration test: run the full pipeline end-to-end and verify outputs exist."""

import os
import shutil
import sqlite3
from pathlib import Path

import pytest

from src.pipeline import run


OUTPUT_DIR = "test_output"


@pytest.fixture(autouse=True)
def cleanup():
    """Remove test output before and after each test."""
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    yield
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)


class TestPipelineIntegration:

    def test_full_run(self):
        run(data_dir="data/raw", output_dir=OUTPUT_DIR)

        # Warehouse exists
        db_path = Path(OUTPUT_DIR) / "warehouse.db"
        assert db_path.exists()

        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()

        # All tables exist
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {r[0] for r in cur.fetchall()}
        assert tables >= {"leads", "activities", "opportunities", "orders", "tickets", "rejects"}

        # Leads have routing columns
        cur.execute("SELECT lifecycle_stage, team, priority FROM leads LIMIT 1")
        row = cur.fetchone()
        assert row is not None
        assert row[0] is not None  # lifecycle_stage
        assert row[1] is not None  # team

        # No nulls in lifecycle_stage
        cur.execute("SELECT COUNT(*) FROM leads WHERE lifecycle_stage IS NULL")
        assert cur.fetchone()[0] == 0

        conn.close()

        # Team queue files exist
        queue_files = list(Path(OUTPUT_DIR).glob("queue_*.csv"))
        assert len(queue_files) >= 3  # at least 3 teams

        # Rejects file exists
        assert (Path(OUTPUT_DIR) / "rejects.csv").exists()

    def test_idempotent(self):
        """Running twice should produce the same row counts."""
        run(data_dir="data/raw", output_dir=OUTPUT_DIR)

        conn = sqlite3.connect(str(Path(OUTPUT_DIR) / "warehouse.db"))
        count1 = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        conn.close()

        # Run again
        run(data_dir="data/raw", output_dir=OUTPUT_DIR)

        conn = sqlite3.connect(str(Path(OUTPUT_DIR) / "warehouse.db"))
        count2 = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        conn.close()

        assert count1 == count2
