-- Part C: Analytics queries (run against warehouse.db)
-- Reference date: 2026-11-16

-- ═══════════════════════════════════════════════════════════════════
-- Q1: How many leads sit in each lifecycle stage?
-- ═══════════════════════════════════════════════════════════════════
SELECT
    lifecycle_stage,
    COUNT(*) AS lead_count
FROM leads
GROUP BY lifecycle_stage
ORDER BY lead_count DESC;

-- ═══════════════════════════════════════════════════════════════════
-- Q2: What is the workload (lead count) per team and priority?
-- ═══════════════════════════════════════════════════════════════════
SELECT
    team,
    priority,
    COUNT(*) AS lead_count
FROM leads
GROUP BY team, priority
ORDER BY team,
    CASE priority
        WHEN 'High'   THEN 1
        WHEN 'Medium' THEN 2
        WHEN 'Low'    THEN 3
    END;

-- ═══════════════════════════════════════════════════════════════════
-- Q3: How much customer lifetime value is in the renewal window?
--     (sum of order amounts for leads in the Renewal stage)
-- ═══════════════════════════════════════════════════════════════════
SELECT
    SUM(o.amount) AS renewal_window_clv
FROM orders o
JOIN leads l ON o.lead_id = l.lead_id
WHERE l.lifecycle_stage = 'Renewal';

-- ═══════════════════════════════════════════════════════════════════
-- Q4: Which lead source produces the best share of SQL-or-better leads?
--     (SQL, Opportunity, Customer stages, Renewal, Win-back)
-- ═══════════════════════════════════════════════════════════════════
SELECT
    source,
    COUNT(*) AS total_leads,
    SUM(CASE
        WHEN lifecycle_stage IN (
            'SQL', 'Opportunity',
            'Customer - Active', 'Customer - Onboarding',
            'Renewal', 'Win-back', 'Service - Escalated'
        ) THEN 1 ELSE 0
    END) AS sql_or_better,
    ROUND(
        100.0 * SUM(CASE
            WHEN lifecycle_stage IN (
                'SQL', 'Opportunity',
                'Customer - Active', 'Customer - Onboarding',
                'Renewal', 'Win-back', 'Service - Escalated'
            ) THEN 1 ELSE 0
        END) / COUNT(*), 1
    ) AS pct_sql_or_better
FROM leads
GROUP BY source
ORDER BY pct_sql_or_better DESC;

-- ═══════════════════════════════════════════════════════════════════
-- Q5: Which customers have a high-severity open ticket, ranked by value?
-- ═══════════════════════════════════════════════════════════════════
SELECT
    l.lead_id,
    l.first_name || ' ' || l.last_name AS customer_name,
    l.company,
    t.ticket_id,
    t.severity,
    t.status   AS ticket_status,
    COALESCE(clv.total_value, 0) AS lifetime_value
FROM tickets t
JOIN leads l ON t.lead_id = l.lead_id
LEFT JOIN (
    SELECT lead_id, SUM(amount) AS total_value
    FROM orders
    GROUP BY lead_id
) clv ON l.lead_id = clv.lead_id
WHERE t.severity = 'High'
  AND t.status IN ('Open', 'Pending', 'Escalated')
ORDER BY clv.total_value DESC;

-- ═══════════════════════════════════════════════════════════════════
-- STRETCH: Stage transitions across daily snapshots
-- ═══════════════════════════════════════════════════════════════════
-- Show leads whose stage changed between consecutive snapshots.
-- (Requires at least two pipeline runs with different reference dates.)
SELECT
    curr.lead_id,
    prev.run_date        AS previous_date,
    prev.lifecycle_stage AS previous_stage,
    curr.run_date        AS current_date,
    curr.lifecycle_stage AS current_stage
FROM stage_snapshots curr
JOIN stage_snapshots prev
    ON curr.lead_id = prev.lead_id
    AND prev.run_date = (
        SELECT MAX(s2.run_date)
        FROM stage_snapshots s2
        WHERE s2.lead_id = curr.lead_id
          AND s2.run_date < curr.run_date
    )
WHERE curr.lifecycle_stage != prev.lifecycle_stage
ORDER BY curr.run_date, curr.lead_id;
