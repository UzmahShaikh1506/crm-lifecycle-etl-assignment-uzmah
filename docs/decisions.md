# Decisions and Assumptions

## Data quality issues found

1. **Mixed date formats** across all CSVs — `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-Mon-YYYY`. Pipeline tries all three in order.
2. **Future-dated activities** — some activity_date values are after the reference date (2026-11-16). These are quarantined.
3. **Duplicate activity_ids** — some rows in activities.csv share the same activity_id. Deduplicated on first occurrence.
4. **Inconsistent casing** — lead_status, names and country values have mixed casing. Normalised to Title Case.
5. **Currency strings in amount fields** — `$12,500` format with dollar signs and commas. Stripped to float.
6. **Missing/invalid emails** — some leads have blank or malformed emails. Quarantined with reason.
7. **Inconsistent country names** — mix of codes (`US`, `IN`) and full names (`United States`, `India`). Mapped to canonical values.
8. **Duplicate leads by email** — multiple lead_ids for the same email address. Merged, keeping the most recent, with child records re-pointed.

## Technical decisions

| Decision | Rationale |
|---|---|
| SQLite as warehouse | Assignment says "SQLite or DuckDB is plenty." No external dependencies needed. |
| `INSERT OR REPLACE` for idempotency | Re-running the pipeline overwrites existing rows by primary key instead of appending duplicates. |
| Reference date as CLI parameter | `python run_pipeline.py 2026-11-16` — not read from system clock, so results are reproducible. |
| All config in `src/config.py` | Scoring weights, thresholds and team mappings are in one file. A rule change (e.g. "SQL threshold moves from 60 to 70") requires editing one number, not rewriting pipeline logic. |
| Rejects file has a `reject_reason` column | Nothing is dropped silently. Every quarantined record states why. |

## Stretch goals (implemented)

- **Incremental loading**: SHA-256 row hashes stored in the warehouse; on `--incremental` runs, only new or changed rows are processed.
- **Rule table in YAML**: all thresholds, scoring weights, stage definitions and team mappings live in `config/rules.yaml`. Non-engineers can change "SQL threshold from 60 to 70" without touching Python.
- **Daily snapshots**: the `stage_snapshots` table records every lead's lifecycle stage per run date. Over multiple runs, this enables stage-transition reporting and shows how leads progress through the funnel.

## What I would do with more time

- **Airflow DAG**: wrap the pipeline as an Airflow DAG with task-level retries, SLA alerts and a Slack notification on failure.
- **Data contracts**: add Great Expectations or similar to validate incoming CSVs before processing.
- **Snapshot dashboard**: build a visual report from the stage_snapshots table showing funnel conversion rates over time.
