"""
Flask API server — serves ETL warehouse data to the React frontend.
Run: python server.py
"""

import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(
    __name__,
    static_folder='frontend/dist',
    static_url_path='',
)
CORS(app)

DB_PATH = Path("output/warehouse.db")
RUN_LOG: list[dict] = []  # in-memory run history


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def rows_to_dicts(rows):
    return [dict(r) for r in rows]


# ── Health ───────────────────────────────────────────────────────────

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "db_exists": DB_PATH.exists()})


# ── Overview ─────────────────────────────────────────────────────────

@app.route("/api/overview")
def overview():
    if not DB_PATH.exists():
        return jsonify({"error": "Run the pipeline first"}), 404

    conn = get_db()
    stats = {}

    stats["total_customers"] = conn.execute(
        "SELECT COUNT(*) FROM leads"
    ).fetchone()[0]

    stats["valid_records"] = conn.execute(
        "SELECT COUNT(*) FROM leads"
    ).fetchone()[0]

    stats["rejected_records"] = conn.execute(
        "SELECT COUNT(*) FROM rejects"
    ).fetchone()[0]

    stats["total_activities"] = conn.execute(
        "SELECT COUNT(*) FROM activities"
    ).fetchone()[0]

    stats["total_orders"] = conn.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    stats["total_opportunities"] = conn.execute(
        "SELECT COUNT(*) FROM opportunities"
    ).fetchone()[0]

    # Lifecycle distribution
    stages = rows_to_dicts(conn.execute(
        "SELECT lifecycle_stage, COUNT(*) as count FROM leads GROUP BY lifecycle_stage ORDER BY count DESC"
    ).fetchall())
    stats["lifecycle_distribution"] = stages

    # Team workload
    teams = rows_to_dicts(conn.execute(
        "SELECT team, priority, COUNT(*) as count FROM leads GROUP BY team, priority ORDER BY team"
    ).fetchall())
    stats["team_workload"] = teams

    # Recent runs
    stats["runs"] = RUN_LOG[-5:] if RUN_LOG else []

    # Latest pipeline execution
    stats["latest_run"] = RUN_LOG[-1] if RUN_LOG else None

    conn.close()
    return jsonify(stats)


# ── Customers ────────────────────────────────────────────────────────

@app.route("/api/customers")
def customers():
    if not DB_PATH.exists():
        return jsonify({"error": "Run the pipeline first"}), 404

    conn = get_db()

    # Query params
    search = request.args.get("search", "").strip()
    stage = request.args.get("stage", "")
    source = request.args.get("source", "")
    team = request.args.get("team", "")
    sort_by = request.args.get("sort", "lead_id")
    sort_dir = request.args.get("dir", "asc")
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))

    allowed_sorts = {
        "lead_id", "first_name", "last_name", "email", "company",
        "lead_score", "lifecycle_stage", "created_date", "team", "priority"
    }
    if sort_by not in allowed_sorts:
        sort_by = "lead_id"
    if sort_dir not in ("asc", "desc"):
        sort_dir = "asc"

    where = []
    params = []

    if search:
        where.append(
            "(first_name LIKE ? OR last_name LIKE ? OR email LIKE ? OR company LIKE ? OR lead_id LIKE ?)"
        )
        s = f"%{search}%"
        params.extend([s, s, s, s, s])

    if stage:
        where.append("lifecycle_stage = ?")
        params.append(stage)

    if source:
        where.append("source = ?")
        params.append(source)

    if team:
        where.append("team = ?")
        params.append(team)

    where_clause = " AND ".join(where) if where else "1=1"

    # Count
    total = conn.execute(
        f"SELECT COUNT(*) FROM leads WHERE {where_clause}", params
    ).fetchone()[0]

    # Data
    offset = (page - 1) * per_page
    rows = rows_to_dicts(conn.execute(
        f"SELECT * FROM leads WHERE {where_clause} ORDER BY {sort_by} {sort_dir} LIMIT ? OFFSET ?",
        params + [per_page, offset]
    ).fetchall())

    # Filter options
    stages_list = [r[0] for r in conn.execute(
        "SELECT DISTINCT lifecycle_stage FROM leads ORDER BY lifecycle_stage"
    ).fetchall()]
    sources_list = [r[0] for r in conn.execute(
        "SELECT DISTINCT source FROM leads ORDER BY source"
    ).fetchall()]
    teams_list = [r[0] for r in conn.execute(
        "SELECT DISTINCT team FROM leads ORDER BY team"
    ).fetchall()]

    conn.close()
    return jsonify({
        "data": rows,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
        "filters": {
            "stages": stages_list,
            "sources": sources_list,
            "teams": teams_list,
        }
    })


@app.route("/api/customers/<lead_id>")
def customer_detail(lead_id):
    if not DB_PATH.exists():
        return jsonify({"error": "Run the pipeline first"}), 404

    conn = get_db()
    lead = conn.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
    if not lead:
        conn.close()
        return jsonify({"error": "Not found"}), 404

    result = dict(lead)
    result["activities"] = rows_to_dicts(conn.execute(
        "SELECT * FROM activities WHERE lead_id = ? ORDER BY activity_date DESC", (lead_id,)
    ).fetchall())
    result["opportunities"] = rows_to_dicts(conn.execute(
        "SELECT * FROM opportunities WHERE lead_id = ?", (lead_id,)
    ).fetchall())
    result["orders"] = rows_to_dicts(conn.execute(
        "SELECT * FROM orders WHERE lead_id = ?", (lead_id,)
    ).fetchall())
    result["tickets"] = rows_to_dicts(conn.execute(
        "SELECT * FROM tickets WHERE lead_id = ?", (lead_id,)
    ).fetchall())

    # Stage history from snapshots
    try:
        result["stage_history"] = rows_to_dicts(conn.execute(
            "SELECT * FROM stage_snapshots WHERE lead_id = ? ORDER BY run_date", (lead_id,)
        ).fetchall())
    except sqlite3.OperationalError:
        result["stage_history"] = []

    conn.close()
    return jsonify(result)


# ── Lifecycle ────────────────────────────────────────────────────────

@app.route("/api/lifecycle")
def lifecycle():
    if not DB_PATH.exists():
        return jsonify({"error": "Run the pipeline first"}), 404

    conn = get_db()

    stages = rows_to_dicts(conn.execute("""
        SELECT lifecycle_stage, team, priority, COUNT(*) as count,
               ROUND(AVG(lead_score), 1) as avg_score
        FROM leads
        GROUP BY lifecycle_stage
        ORDER BY count DESC
    """).fetchall())

    # Stage detail — if stage filter provided
    stage_filter = request.args.get("stage", "")
    stage_customers = []
    if stage_filter:
        stage_customers = rows_to_dicts(conn.execute(
            "SELECT lead_id, first_name, last_name, email, company, lead_score, priority, route_reason "
            "FROM leads WHERE lifecycle_stage = ? ORDER BY lead_score DESC",
            (stage_filter,)
        ).fetchall())

    conn.close()
    return jsonify({
        "stages": stages,
        "stage_customers": stage_customers,
    })


# ── Pipeline ─────────────────────────────────────────────────────────

@app.route("/api/pipeline/run", methods=["POST"])
def run_pipeline():
    ref_date = request.json.get("ref_date", "2026-11-16") if request.json else "2026-11-16"
    incremental = request.json.get("incremental", False) if request.json else False

    run_id = f"RUN-{len(RUN_LOG) + 1:04d}"
    start = time.time()

    try:
        cmd = [sys.executable, "run_pipeline.py", ref_date]
        if incremental:
            cmd.append("--incremental")

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        duration = round(time.time() - start, 2)

        run_record = {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "ref_date": ref_date,
            "incremental": incremental,
            "status": "success" if result.returncode == 0 else "failed",
            "duration_seconds": duration,
            "log": result.stdout + result.stderr,
        }

        # Parse counts from log
        for line in result.stdout.split("\n"):
            if "Clean leads:" in line:
                run_record["clean_leads"] = int(line.split(":")[-1].strip())
            elif "Quarantined:" in line:
                run_record["quarantined"] = int(line.split(":")[-1].strip())
            elif "Teams served:" in line:
                run_record["teams_served"] = int(line.split(":")[-1].strip())
            elif "Duplicates:" in line:
                run_record["duplicates"] = int(line.split(":")[-1].strip())

        RUN_LOG.append(run_record)
        return jsonify(run_record)

    except subprocess.TimeoutExpired:
        run_record = {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "status": "timeout",
            "duration_seconds": 120,
        }
        RUN_LOG.append(run_record)
        return jsonify(run_record), 504

    except Exception as e:
        run_record = {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "error": str(e),
        }
        RUN_LOG.append(run_record)
        return jsonify(run_record), 500


@app.route("/api/pipeline/status")
def pipeline_status():
    return jsonify({
        "db_exists": DB_PATH.exists(),
        "last_run": RUN_LOG[-1] if RUN_LOG else None,
        "total_runs": len(RUN_LOG),
    })


# ── Data Quality ─────────────────────────────────────────────────────

@app.route("/api/data-quality")
def data_quality():
    if not DB_PATH.exists():
        return jsonify({"error": "Run the pipeline first"}), 404

    conn = get_db()

    source_filter = request.args.get("source", "")
    reason_filter = request.args.get("reason", "")

    where = []
    params = []
    if source_filter:
        where.append("source_table = ?")
        params.append(source_filter)
    if reason_filter:
        where.append("reject_reason LIKE ?")
        params.append(f"%{reason_filter}%")

    where_clause = " AND ".join(where) if where else "1=1"

    rejects = rows_to_dicts(conn.execute(
        f"SELECT * FROM rejects WHERE {where_clause}", params
    ).fetchall())

    # Summary by source table
    summary = rows_to_dicts(conn.execute(
        "SELECT source_table, COUNT(*) as count FROM rejects GROUP BY source_table ORDER BY count DESC"
    ).fetchall())

    # Common rejection reasons
    reasons = rows_to_dicts(conn.execute(
        "SELECT reject_reason, COUNT(*) as count FROM rejects GROUP BY reject_reason ORDER BY count DESC"
    ).fetchall())

    conn.close()
    return jsonify({
        "rejects": rejects,
        "summary": summary,
        "reasons": reasons,
        "total": len(rejects),
    })


# ── Run History ──────────────────────────────────────────────────────

@app.route("/api/runs")
def runs():
    return jsonify({"runs": list(reversed(RUN_LOG))})


@app.route("/api/runs/<run_id>")
def run_detail(run_id):
    for r in RUN_LOG:
        if r["run_id"] == run_id:
            return jsonify(r)
    return jsonify({"error": "Not found"}), 404


# ── Snapshots ────────────────────────────────────────────────────────

@app.route("/api/snapshots")
def snapshots():
    if not DB_PATH.exists():
        return jsonify({"error": "Run the pipeline first"}), 404

    conn = get_db()
    try:
        dates = [r[0] for r in conn.execute(
            "SELECT DISTINCT run_date FROM stage_snapshots ORDER BY run_date DESC"
        ).fetchall()]

        # Distribution per date
        distributions = []
        for d in dates[:10]:
            dist = rows_to_dicts(conn.execute(
                "SELECT lifecycle_stage, COUNT(*) as count FROM stage_snapshots WHERE run_date = ? GROUP BY lifecycle_stage",
                (d,)
            ).fetchall())
            distributions.append({"date": d, "stages": dist})

        conn.close()
        return jsonify({"dates": dates, "distributions": distributions})
    except sqlite3.OperationalError:
        conn.close()
        return jsonify({"dates": [], "distributions": []})


# ── Serve React frontend (catch-all for client-side routing) ─────────

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_frontend(path):
    if path and os.path.exists(os.path.join(app.static_folder, path)):
        return app.send_static_file(path)
    return app.send_static_file('index.html')


if __name__ == "__main__":
    # Auto-run pipeline if DB doesn't exist
    if not DB_PATH.exists():
        print("No warehouse found — running pipeline first...")
        subprocess.run([sys.executable, "run_pipeline.py"], check=True)
        print("Pipeline complete. Starting server...")

    print("\n  Furnishka CRM running at http://localhost:5000\n")
    app.run(debug=True, port=5000)
