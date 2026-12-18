# Part A: Lifecycle Design

## 1. Lifecycle Stages and Entry Conditions

| Stage | Entry condition (from available data) | Owner team |
|---|---|---|
| **Service - Escalated** | Has ≥ 1 open/pending/escalated ticket with severity = High | Service |
| **Renewal** | Is a customer (has orders) AND contract_end_date falls within 90 days of today | Renewals |
| **Customer - Onboarding** | Most recent order placed within last 30 days | Customer Success |
| **Customer - Active** | Has orders, no escalated tickets, not in renewal window | Account Management |
| **Win-back** | Has past orders but lead_status = Lost | Win-back |
| **Opportunity** | Has an open opportunity (stage ≠ Closed Won/Lost) | Inside Sales (or Enterprise Sales if company ≥ 200) |
| **SQL** | Lead score ≥ 60 | Inside Sales (or Enterprise Sales if company ≥ 200) |
| **MQL** | Lead score ≥ 20 and < 60 | Marketing Nurture |
| **Dormant** | Last activity > 90 days ago (or no activity at all and not a customer) | Reactivation |
| **New Lead** | Fallback — none of the above apply | Marketing Nurture |
| **Disqualified** | lead_status = Disqualified | Marketing Nurture |

## 2. Precedence (multi-stage conflict resolution)

A lead can qualify for more than one stage. For example, a customer whose contract is ending (Renewal) may also have an escalated ticket (Service). In that case, the **higher-precedence stage wins** (lower number):

1. Service - Escalated
2. Renewal
3. Customer - Onboarding
4. Customer - Active
5. Win-back
6. Opportunity
7. SQL
8. MQL
9. Dormant
10. New Lead
11. Disqualified

**Rationale:** An escalated ticket is the most urgent — a customer in pain takes priority over everything. Renewals come next because revenue at risk has a deadline. Customer stages outrank sales stages because retaining a customer outweighs acquiring a new one.

## 3. Business Rule Assumptions

| # | Assumption made | Question for the business |
|---|---|---|
| 1 | SQL threshold is set at score ≥ 60. MQL at ≥ 20. | What score thresholds does the sales team actually use? Have they been validated against conversion data? |
| 2 | Renewal window is 90 days before contract_end_date. | How far in advance does the renewals team want to start outreach — 60, 90 or 120 days? |
| 3 | A lead with status "Lost" who has past orders goes to Win-back. A lost lead with no orders goes to Dormant or New Lead. | Does the business distinguish between a lost prospect and a churned customer? Should churned customers go to a different team? |
| 4 | Enterprise Sales threshold is company_size ≥ 200 employees. | What is the actual SMB/Enterprise split? Is it by employee count, deal size, or industry? |
| 5 | "Dormant" is defined as no activity in 90+ days. | What inactivity window does marketing use for re-engagement campaigns? |
