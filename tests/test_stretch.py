"""Tests for stretch goals: YAML rules, incremental loading, daily snapshots."""

import os
import shutil
import sqlite3
from pathlib import Path

import pytest

from src.pipeline import run
from src.snapshots import get_lead_history


OUTPUT_DIR = "test_stretch_output"


@pytest.fixture(autouse=True)
def cleanup():
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    yield
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)


class TestYAMLRules:
    def test_pipeline_loads_yaml(self):
        """Pipeline should run successfully with rules.yaml config."""
        run(data_dir="data/raw", output_dir=OUTPUT_DIR)
        db = Path(OUTPUT_DIR) / "warehouse.db"
        assert db.exists()

        conn = sqlite3.connect(str(db))
        # Verify stages match what's in rules.yaml
        stages = [r[0] for r in conn.execute(
            "SELECT DISTINCT lifecycle_stage FROM leads"
        ).fetchall()]
        conn.close()

        # These are the stages defined in rules.yaml
        valid_stages = {
            "Service - Escalated", "Renewal", "Customer - Onboarding",
            "Customer - Active", "Win-back", "Opportunity", "SQL",
            "MQL", "Dormant", "New Lead", "Disqualified",
        }
        for s in stages:
            assert s in valid_stages, f"Unexpected stage: {s}"


class TestIncrementalLoading:
    def test_incremental_first_run(self):
        """First incremental run processes all rows (no prior hashes)."""
        run(data_dir="data/raw", output_dir=OUTPUT_DIR, incremental=True)
        db = Path(OUTPUT_DIR) / "warehouse.db"
        conn = sqlite3.connect(str(db))

        lead_count = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        assert lead_count > 0

        # Hash table should exist and have entries
        hash_count = conn.execute("SELECT COUNT(*) FROM row_hashes").fetchone()[0]
        assert hash_count > 0
        conn.close()

    def test_incremental_second_run_skips(self):
        """Second incremental run with same data should skip unchanged rows."""
        # First run
        run(data_dir="data/raw", output_dir=OUTPUT_DIR, incremental=True)
        db = Path(OUTPUT_DIR) / "warehouse.db"
        conn = sqlite3.connect(str(db))
        count1 = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        conn.close()

        # Second run — same data, should skip
        run(data_dir="data/raw", output_dir=OUTPUT_DIR, incremental=True)
        conn = sqlite3.connect(str(db))
        count2 = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        conn.close()

        assert count1 == count2


class TestDailySnapshots:
    def test_snapshot_created(self):
        """A snapshot row should exist for each lead after a run."""
        run(data_dir="data/raw", output_dir=OUTPUT_DIR)
        db = Path(OUTPUT_DIR) / "warehouse.db"
        conn = sqlite3.connect(str(db))

        snap_count = conn.execute("SELECT COUNT(*) FROM stage_snapshots").fetchone()[0]
        lead_count = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        assert snap_count == lead_count

        # Snapshot should have the reference date
        dates = conn.execute(
            "SELECT DISTINCT run_date FROM stage_snapshots"
        ).fetchall()
        assert len(dates) == 1
        assert dates[0][0] == "2026-11-16"
        conn.close()

    def test_snapshot_idempotent(self):
        """Re-running same date should not duplicate snapshots."""
        run(data_dir="data/raw", output_dir=OUTPUT_DIR)
        db = Path(OUTPUT_DIR) / "warehouse.db"
        conn = sqlite3.connect(str(db))
        count1 = conn.execute("SELECT COUNT(*) FROM stage_snapshots").fetchone()[0]
        conn.close()

        run(data_dir="data/raw", output_dir=OUTPUT_DIR)
        conn = sqlite3.connect(str(db))
        count2 = conn.execute("SELECT COUNT(*) FROM stage_snapshots").fetchone()[0]
        conn.close()

        assert count1 == count2

    def test_lead_history(self):
        """get_lead_history should return snapshot rows for a lead."""
        run(data_dir="data/raw", output_dir=OUTPUT_DIR)
        db = Path(OUTPUT_DIR) / "warehouse.db"

        # Pick the first lead_id
        conn = sqlite3.connect(str(db))
        lead_id = conn.execute("SELECT lead_id FROM leads LIMIT 1").fetchone()[0]
        conn.close()

        history = get_lead_history(lead_id, db)
        assert len(history) == 1
        assert history.iloc[0]["lead_id"] == lead_id
        assert history.iloc[0]["lifecycle_stage"] is not None
