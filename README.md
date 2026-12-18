# Furnishka CRM — Lifecycle ETL Application

A full-stack CRM application with an ETL pipeline that cleans CRM data, classifies leads into lifecycle stages, and routes them to the right team — with a React frontend for operational management.

## Quick Start

```bash
# 1. Clone and enter the project
git clone <your-repo-url>
cd crm-lifecycle-etl

# 2. Install Python dependencies (Python 3.9+)
pip install -r requirements.txt

# 3. Install frontend dependencies and build
cd frontend
npm install
npm run build
cd ..

# 4. Start the application (auto-runs pipeline if needed)
python server.py
```

Open **http://localhost:5000** — the full CRM interface will load.

## Development mode

To run frontend and backend separately with hot-reload:

```bash
# Terminal 1: Flask API
python server.py

# Terminal 2: React dev server (proxies API to Flask)
cd frontend
npm run dev
```

Frontend dev server runs at http://localhost:3000.

## Run the ETL pipeline (CLI)

```bash
# Full run
python run_pipeline.py 2026-11-16

# Incremental mode — only process changed records
python run_pipeline.py 2026-11-16 --incremental
```

## Run tests

```bash
pytest tests/ -v
```

## Application Pages

| Page | Purpose |
|---|---|
| **Overview** | Operational stats strip, lifecycle distribution, team workload, recent runs |
| **Customers** | Searchable, sortable, paginated customer table with detail panel |
| **Customer Lifecycle** | Stage distribution with drill-down into each stage's leads |
| **ETL Pipeline** | Run the pipeline, monitor processing stages, view execution logs |
| **Data Quality** | Inspect rejected records, filter by source and reason |
| **Run History** | Structured execution history with expandable logs |

## Pipeline Features

| # | Feature | Description |
|---|---|---|
| 1 | Extract | Loads 5 raw CSV files with row-count logging |
| 2 | Email validation | Validates format, normalises casing, quarantines invalid |
| 3 | Date normalisation | Parses 3 date formats → YYYY-MM-DD, rejects future dates |
| 4 | Phone normalisation | Strips formatting to digits, preserves + prefix |
| 5 | Country normalisation | Maps codes and variants to canonical names |
| 6 | Amount parsing | Strips currency symbols and commas → float |
| 7 | Deduplication | Merges duplicate leads by email, re-points all child records |
| 8 | Lead scoring | Weighted activity score with recency multiplier + company-size bonus |
| 9 | Lifecycle classification | Assigns one stage per lead using precedence rules |
| 10 | Team routing | Maps stage → team with Enterprise override, sets priority and reason |
| 11 | Idempotent warehouse load | SQLite with INSERT OR REPLACE — re-runs don't duplicate |
| 12 | Team queue files + rejects | One CSV per team; one rejects file with reasons |
| **Stretch goals** | | |
| 13 | YAML rule table | All thresholds, weights and stage mappings in `config/rules.yaml` |
| 14 | Incremental loading | Hashes each row; on re-run, skips unchanged records |
| 15 | Daily snapshots | Records every lead's stage per run date; tracks transitions |

## Project Structure

```
crm-lifecycle-etl/
├── README.md
├── requirements.txt
├── server.py                    # Flask API + serves built frontend
├── run_pipeline.py              # CLI entry point
├── src/                         # ETL pipeline
│   ├── config.py                # Loads from config/rules.yaml
│   ├── extract.py               # CSV loading
│   ├── clean.py                 # Validation and cleaning
│   ├── deduplicate.py           # Dedup + child re-pointing
│   ├── score.py                 # Lead scoring
│   ├── classify.py              # Stage + team routing
│   ├── load.py                  # Warehouse + queue files
│   ├── incremental.py           # Row-hash change detection
│   ├── snapshots.py             # Daily stage snapshots
│   └── pipeline.py              # Orchestrator
├── config/
│   └── rules.yaml               # All rules in editable YAML
├── frontend/                    # React + TypeScript + Vite
│   ├── src/
│   │   ├── app/                 # App root and routing
│   │   ├── components/          # Reusable UI components
│   │   │   ├── ui/              # Button, Input, Select, MetricStrip, etc.
│   │   │   └── layout/          # AppShell with navigation
│   │   ├── features/            # Feature pages
│   │   │   ├── overview/
│   │   │   ├── customers/       # Table + detail panel
│   │   │   ├── lifecycle/
│   │   │   ├── pipeline/
│   │   │   ├── data-quality/
│   │   │   └── run-history/
│   │   ├── services/api.ts      # Centralised API service
│   │   ├── hooks/useApi.ts      # Data fetching hook
│   │   ├── types/               # TypeScript interfaces
│   │   └── styles/              # Design tokens + globals
│   └── dist/                    # Built frontend (served by Flask)
├── tests/                       # 35 automated tests
├── data/raw/                    # Input CSVs
├── output/                      # Generated (not committed)
├── sql/analytics.sql            # 5 analytics queries + snapshot query
└── docs/
    ├── lifecycle_design.md      # Part A
    └── decisions.md             # Assumptions and trade-offs
```

## Design System

Built on Furnishka's brand identity:

- **Primary orange** (#F15B22) — buttons, active nav, key highlights
- **Soft lavender** (#F4F1FA / #E7DFF3) — selected sections, detail panels, analytical surfaces
- **White/ivory** (70%) — main workspace
- **Inter** typeface — matching Furnishka's website
- Design tokens centralised in `frontend/src/styles/tokens.css`

## Scoring Formula

```
lead_score = Σ (activity_weight × recency_multiplier) + company_size_bonus
```

Weights: demo_request (20), meeting (15), form_submit (10), call (8), email_open (3), web_visit (1).

Recency: 30 days → 1.5×, 90 days → 1.0×, 180 days → 0.5×, older → 0.25×.

Company bonus: 500+ → +15, 200+ → +10, 50+ → +5.

## Nightly Production Run (Part D)

In production, this pipeline would run as an **Airflow DAG** nightly:

1. **Sensor task** waits for fresh CSV exports from the CRM.
2. **Extract → Clean → Dedup → Score → Classify → Load** as separate Airflow tasks with retries.
3. **Observability**: row counts logged at each stage; alert if quarantine rate exceeds 5%.
4. **Rule changes**: edit `config/rules.yaml` — no code changes needed. Daily snapshots preserve history.
5. **Incremental mode**: `--incremental` processes only changed rows via SHA-256 hashes.
6. **Bad run detection**: compare current row counts against the previous run's snapshot; alert on >10% deviation.
