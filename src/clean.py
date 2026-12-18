"""
Features 2-6: Validate and clean fields.
  2 — Email validation
  3 — Date normalisation (mixed formats → YYYY-MM-DD)
  4 — Phone normalisation
  5 — Country normalisation
  6 — Amount parsing (currency strings → float)

Every row that fails validation is quarantined with a reason.
Nothing is dropped silently.
"""

import logging
import re
from datetime import datetime

import pandas as pd

logger = logging.getLogger(__name__)

# ── Helpers ──────────────────────────────────────────────────────────

EMAIL_RE = re.compile(
    r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)

COUNTRY_MAP = {
    "us":  "USA", "usa": "USA", "united states": "USA", "u.s.a": "USA",
    "u.s.": "USA", "united states of america": "USA",
    "uk":  "UK", "united kingdom": "UK", "gb": "UK", "great britain": "UK",
    "in":  "India", "india": "India", "ind": "India",
    "de":  "Germany", "germany": "Germany", "deu": "Germany",
    "fr":  "France", "france": "France", "fra": "France",
    "au":  "Australia", "australia": "Australia", "aus": "Australia",
    "ca":  "Canada", "canada": "Canada", "can": "Canada",
    "sg":  "Singapore", "singapore": "Singapore",
    "jp":  "Japan", "japan": "Japan",
    "ae":  "UAE", "uae": "UAE", "united arab emirates": "UAE",
}

DATE_FORMATS = [
    "%Y-%m-%d",       # 2026-04-09
    "%d/%m/%Y",       # 09/04/2026
    "%d-%b-%Y",       # 09-Apr-2026
    "%m/%d/%Y",       # 04/09/2026  (ambiguous — tried after dd/mm)
]


def clean_email(val: str) -> tuple[str | None, str | None]:
    """Return (cleaned_email, rejection_reason)."""
    val = val.strip().lower()
    if not val:
        return None, "email_missing"
    if not EMAIL_RE.match(val):
        return None, f"email_invalid:{val}"
    return val, None


def parse_date(val: str, ref_date: datetime | None = None) -> tuple[str | None, str | None]:
    """Try multiple date formats. Return (YYYY-MM-DD string, reason)."""
    val = val.strip()
    if not val:
        return None, "date_missing"
    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(val, fmt)
            return dt.strftime("%Y-%m-%d"), None
        except ValueError:
            continue
    return None, f"date_unparseable:{val}"


def clean_phone(val: str) -> str:
    """Strip to digits only; keep leading + for international."""
    val = val.strip()
    if not val:
        return ""
    has_plus = val.startswith("+")
    digits = re.sub(r"[^\d]", "", val)
    if has_plus:
        digits = "+" + digits
    return digits


def normalise_country(val: str) -> str:
    val = val.strip()
    if not val:
        return "Unknown"
    lookup = val.lower().strip(".")
    return COUNTRY_MAP.get(lookup, val.title())


def parse_amount(val: str) -> tuple[float | None, str | None]:
    """Parse currency strings like '$12,500' → 12500.0."""
    val = val.strip()
    if not val:
        return None, "amount_missing"
    cleaned = re.sub(r"[^\d.\-]", "", val)
    try:
        return float(cleaned), None
    except ValueError:
        return None, f"amount_unparseable:{val}"


# ── Per-table cleaning ───────────────────────────────────────────────

def clean_leads(df: pd.DataFrame, ref_date: datetime) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Clean the leads table.  Returns (clean_df, quarantine_df).
    Quarantine rows have an extra 'reject_reason' column.
    """
    clean_rows = []
    reject_rows = []

    for _, row in df.iterrows():
        reasons = []
        rec = row.to_dict()

        # Email
        email_clean, email_err = clean_email(rec.get("email", ""))
        if email_err:
            reasons.append(email_err)
        rec["email"] = email_clean or ""

        # Dates
        dt_str, dt_err = parse_date(rec.get("created_date", ""), ref_date)
        if dt_err:
            reasons.append(f"created_{dt_err}")
        rec["created_date"] = dt_str or ""

        # Future date check
        if dt_str and datetime.strptime(dt_str, "%Y-%m-%d") > ref_date:
            reasons.append(f"created_date_future:{dt_str}")

        # Phone
        rec["phone"] = clean_phone(rec.get("phone", ""))

        # Country
        rec["country"] = normalise_country(rec.get("country", ""))

        # Company size
        cs = rec.get("company_size", "").strip()
        if cs:
            try:
                rec["company_size"] = int(cs)
            except ValueError:
                reasons.append(f"company_size_invalid:{cs}")
                rec["company_size"] = None
        else:
            rec["company_size"] = None

        # Normalise status casing
        rec["lead_status"] = rec.get("lead_status", "").strip().title()

        # Normalise names
        rec["first_name"] = rec.get("first_name", "").strip().title()
        rec["last_name"]  = rec.get("last_name", "").strip().title()

        if reasons:
            rec["reject_reason"] = "; ".join(reasons)
            reject_rows.append(rec)
        else:
            clean_rows.append(rec)

    clean_df  = pd.DataFrame(clean_rows)
    reject_df = pd.DataFrame(reject_rows)
    logger.info(f"Leads: {len(clean_df)} clean, {len(reject_df)} quarantined")
    return clean_df, reject_df


def clean_activities(df: pd.DataFrame, ref_date: datetime) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clean activities. Reject future dates and duplicates."""
    # Deduplicate on activity_id (assignment says some are repeated)
    before = len(df)
    df = df.drop_duplicates(subset=["activity_id"], keep="first").copy()
    dupes = before - len(df)
    if dupes:
        logger.info(f"Activities: removed {dupes} duplicate activity_ids")

    clean_rows = []
    reject_rows = []

    for _, row in df.iterrows():
        rec = row.to_dict()
        reasons = []

        dt_str, dt_err = parse_date(rec.get("activity_date", ""), ref_date)
        if dt_err:
            reasons.append(f"activity_{dt_err}")
        elif dt_str and datetime.strptime(dt_str, "%Y-%m-%d") > ref_date:
            reasons.append(f"activity_date_future:{dt_str}")
        rec["activity_date"] = dt_str or ""

        if reasons:
            rec["reject_reason"] = "; ".join(reasons)
            reject_rows.append(rec)
        else:
            clean_rows.append(rec)

    clean_df  = pd.DataFrame(clean_rows)
    reject_df = pd.DataFrame(reject_rows)
    logger.info(f"Activities: {len(clean_df)} clean, {len(reject_df)} quarantined")
    return clean_df, reject_df


def clean_opportunities(df: pd.DataFrame, ref_date: datetime) -> tuple[pd.DataFrame, pd.DataFrame]:
    clean_rows = []
    reject_rows = []

    for _, row in df.iterrows():
        rec = row.to_dict()
        reasons = []

        dt_str, dt_err = parse_date(rec.get("close_date", ""))
        if dt_err:
            reasons.append(f"close_{dt_err}")
        rec["close_date"] = dt_str or ""

        amt, amt_err = parse_amount(rec.get("amount", ""))
        if amt_err:
            reasons.append(amt_err)
        rec["amount"] = amt

        rec["stage"] = rec.get("stage", "").strip().title()

        if reasons:
            rec["reject_reason"] = "; ".join(reasons)
            reject_rows.append(rec)
        else:
            clean_rows.append(rec)

    clean_df  = pd.DataFrame(clean_rows)
    reject_df = pd.DataFrame(reject_rows)
    logger.info(f"Opportunities: {len(clean_df)} clean, {len(reject_df)} quarantined")
    return clean_df, reject_df


def clean_orders(df: pd.DataFrame, ref_date: datetime) -> tuple[pd.DataFrame, pd.DataFrame]:
    clean_rows = []
    reject_rows = []

    for _, row in df.iterrows():
        rec = row.to_dict()
        reasons = []

        for col in ("order_date", "contract_end_date"):
            dt_str, dt_err = parse_date(rec.get(col, ""))
            if dt_err:
                reasons.append(f"{col}_{dt_err}")
            rec[col] = dt_str or ""

        amt, amt_err = parse_amount(rec.get("amount", ""))
        if amt_err:
            reasons.append(amt_err)
        rec["amount"] = amt

        if reasons:
            rec["reject_reason"] = "; ".join(reasons)
            reject_rows.append(rec)
        else:
            clean_rows.append(rec)

    clean_df  = pd.DataFrame(clean_rows)
    reject_df = pd.DataFrame(reject_rows)
    logger.info(f"Orders: {len(clean_df)} clean, {len(reject_df)} quarantined")
    return clean_df, reject_df


def clean_tickets(df: pd.DataFrame, ref_date: datetime) -> tuple[pd.DataFrame, pd.DataFrame]:
    clean_rows = []
    reject_rows = []

    for _, row in df.iterrows():
        rec = row.to_dict()
        reasons = []

        dt_str, dt_err = parse_date(rec.get("opened_date", ""))
        if dt_err:
            reasons.append(f"opened_{dt_err}")
        rec["opened_date"] = dt_str or ""

        rec["status"]   = rec.get("status", "").strip().title()
        rec["severity"] = rec.get("severity", "").strip().title()

        if reasons:
            rec["reject_reason"] = "; ".join(reasons)
            reject_rows.append(rec)
        else:
            clean_rows.append(rec)

    clean_df  = pd.DataFrame(clean_rows)
    reject_df = pd.DataFrame(reject_rows)
    logger.info(f"Tickets: {len(clean_df)} clean, {len(reject_df)} quarantined")
    return clean_df, reject_df
