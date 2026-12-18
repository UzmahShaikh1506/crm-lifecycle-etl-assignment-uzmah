"""Tests for lifecycle classification and routing rules."""

from datetime import datetime

import pandas as pd

from src.classify import classify_and_route


REF = datetime(2026, 11, 16)


def _make_lead(**overrides):
    """Helper to build a single-row leads DataFrame."""
    base = {
        "lead_id": "L9999", "first_name": "Test", "last_name": "User",
        "email": "test@example.com", "phone": "", "company": "TestCo",
        "company_size": 50, "industry": "Tech", "country": "USA",
        "source": "Website", "lead_status": "New", "created_date": "2026-10-01",
        "owner": "", "lead_score": 0,
    }
    base.update(overrides)
    return pd.DataFrame([base])


EMPTY_DF = pd.DataFrame()


class TestClassification:

    def test_new_lead_default(self):
        """A lead with recent activity but low score stays New Lead."""
        leads = _make_lead(lead_score=5)
        # Give it a recent activity so it doesn't go Dormant
        acts = pd.DataFrame([{
            "activity_id": "A9999", "lead_id": "L9999",
            "activity_type": "web_visit", "activity_date": "2026-11-10"
        }])
        result = classify_and_route(leads, EMPTY_DF, EMPTY_DF, EMPTY_DF, acts, REF)
        assert result.iloc[0]["lifecycle_stage"] == "New Lead"
        assert result.iloc[0]["team"] == "Marketing Nurture"

    def test_mql_by_score(self):
        leads = _make_lead(lead_score=25)
        result = classify_and_route(leads, EMPTY_DF, EMPTY_DF, EMPTY_DF, EMPTY_DF, REF)
        assert result.iloc[0]["lifecycle_stage"] == "MQL"

    def test_sql_by_score(self):
        leads = _make_lead(lead_score=65)
        result = classify_and_route(leads, EMPTY_DF, EMPTY_DF, EMPTY_DF, EMPTY_DF, REF)
        assert result.iloc[0]["lifecycle_stage"] == "SQL"
        assert result.iloc[0]["team"] == "Inside Sales"

    def test_sql_enterprise_routing(self):
        leads = _make_lead(lead_score=65, company_size=300)
        result = classify_and_route(leads, EMPTY_DF, EMPTY_DF, EMPTY_DF, EMPTY_DF, REF)
        assert result.iloc[0]["team"] == "Enterprise Sales"

    def test_opportunity_stage(self):
        leads = _make_lead(lead_score=10)
        opps = pd.DataFrame([{
            "opp_id": "P9999", "lead_id": "L9999",
            "stage": "Proposal", "amount": 10000, "close_date": "2026-12-01"
        }])
        result = classify_and_route(leads, opps, EMPTY_DF, EMPTY_DF, EMPTY_DF, REF)
        assert result.iloc[0]["lifecycle_stage"] == "Opportunity"

    def test_escalated_ticket_beats_renewal(self):
        """Service - Escalated has higher precedence than Renewal."""
        leads = _make_lead()
        orders = pd.DataFrame([{
            "order_id": "O9999", "lead_id": "L9999",
            "order_date": "2026-06-01", "amount": 5000,
            "contract_end_date": "2026-12-01"
        }])
        tickets = pd.DataFrame([{
            "ticket_id": "T9999", "lead_id": "L9999",
            "opened_date": "2026-11-10", "status": "Escalated", "severity": "High"
        }])
        result = classify_and_route(leads, EMPTY_DF, orders, tickets, EMPTY_DF, REF)
        assert result.iloc[0]["lifecycle_stage"] == "Service - Escalated"
        assert result.iloc[0]["priority"] == "High"

    def test_renewal_stage(self):
        leads = _make_lead()
        orders = pd.DataFrame([{
            "order_id": "O9999", "lead_id": "L9999",
            "order_date": "2026-01-01", "amount": 15000,
            "contract_end_date": "2026-12-15"  # within 90d of ref date
        }])
        result = classify_and_route(leads, EMPTY_DF, orders, EMPTY_DF, EMPTY_DF, REF)
        assert result.iloc[0]["lifecycle_stage"] == "Renewal"

    def test_customer_active(self):
        leads = _make_lead()
        orders = pd.DataFrame([{
            "order_id": "O9999", "lead_id": "L9999",
            "order_date": "2026-06-01", "amount": 5000,
            "contract_end_date": "2027-06-01"  # not in renewal window
        }])
        result = classify_and_route(leads, EMPTY_DF, orders, EMPTY_DF, EMPTY_DF, REF)
        assert result.iloc[0]["lifecycle_stage"] == "Customer - Active"

    def test_dormant_lead(self):
        leads = _make_lead(lead_score=5)
        acts = pd.DataFrame([{
            "activity_id": "A9999", "lead_id": "L9999",
            "activity_type": "web_visit", "activity_date": "2026-01-01"
        }])
        result = classify_and_route(leads, EMPTY_DF, EMPTY_DF, EMPTY_DF, acts, REF)
        assert result.iloc[0]["lifecycle_stage"] == "Dormant"
