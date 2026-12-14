-- MPLAD Insight Analytical Queries (PostgreSQL 14+)

-- 1. Overall portfolio summary by data_source
SELECT
    data_source,
    COUNT(*) AS total_works,
    SUM(recommended_amount) AS total_recommended_inr,
    SUM(sanctioned_amount) AS total_sanctioned_inr,
    SUM(expenditure) AS total_expenditure_inr,
    ROUND(SUM(expenditure) / NULLIF(SUM(sanctioned_amount), 0) * 100, 2) AS overall_utilisation_pct
FROM works
GROUP BY data_source;

-- 2. Fund utilisation % by state
SELECT
    state,
    COUNT(*) AS total_works,
    SUM(sanctioned_amount) AS total_sanctioned,
    SUM(expenditure) AS total_expenditure,
    SUM(remaining_amount) AS total_remaining,
    ROUND(SUM(expenditure) / NULLIF(SUM(sanctioned_amount), 0) * 100, 2) AS utilisation_pct
FROM works
GROUP BY state
ORDER BY total_sanctioned DESC NULLS LAST, total_works DESC;

-- 3. Top 10 districts by remaining amount
SELECT
    state,
    district,
    COUNT(*) AS work_count,
    SUM(sanctioned_amount) AS total_sanctioned,
    SUM(expenditure) AS total_expenditure,
    SUM(remaining_amount) AS total_remaining
FROM works
WHERE district IS NOT NULL
GROUP BY state, district
ORDER BY total_remaining DESC NULLS LAST
LIMIT 10;

-- 4. Status counts by work category
SELECT
    work_category,
    SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_count,
    SUM(CASE WHEN status = 'Ongoing' THEN 1 ELSE 0 END) AS ongoing_count,
    SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
    SUM(CASE WHEN status = 'Other' THEN 1 ELSE 0 END) AS other_count,
    COUNT(*) AS total_works
FROM works
GROUP BY work_category
ORDER BY total_works DESC;

-- 5. Average project cost by work category
SELECT
    work_category,
    COUNT(*) AS work_count,
    ROUND(AVG(COALESCE(sanctioned_amount, recommended_amount)), 2) AS avg_cost_inr,
    MIN(COALESCE(sanctioned_amount, recommended_amount)) AS min_cost_inr,
    MAX(COALESCE(sanctioned_amount, recommended_amount)) AS max_cost_inr
FROM works
GROUP BY work_category
ORDER BY avg_cost_inr DESC;

-- 6. Long-ongoing works (> 730 days since sanction)
SELECT
    work_id,
    state,
    district,
    work_category,
    work_description,
    sanction_date,
    days_since_sanction,
    sanctioned_amount,
    expenditure
FROM works
WHERE status = 'Ongoing'
  AND days_since_sanction > 730
ORDER BY days_since_sanction DESC;

-- 7. Flagged counts by anomaly rule
SELECT
    rule_id,
    COUNT(*) AS flagged_count,
    COUNT(DISTINCT work_id) AS distinct_works
FROM flagged_records
GROUP BY rule_id
ORDER BY flagged_count DESC;

-- 8. States with at least 50 works and average recommended cost > 500,000 INR (GROUP BY + HAVING)
SELECT
    state,
    COUNT(*) AS total_works,
    ROUND(AVG(recommended_amount), 2) AS avg_recommended_inr
FROM works
GROUP BY state
HAVING COUNT(*) >= 50
   AND AVG(recommended_amount) > 500000
ORDER BY avg_recommended_inr DESC;

-- 9. Window function: rank states by total recommended amount within each house
SELECT
    house,
    state,
    COUNT(*) AS total_works,
    SUM(recommended_amount) AS total_recommended,
    RANK() OVER (PARTITION BY house ORDER BY SUM(recommended_amount) DESC) AS state_rank_in_house
FROM works
GROUP BY house, state
ORDER BY house, state_rank_in_house;

-- 10. CTE: category share of total recommended funds
WITH category_totals AS (
    SELECT
        work_category,
        COUNT(*) AS work_count,
        SUM(recommended_amount) AS cat_recommended
    FROM works
    GROUP BY work_category
),
grand_total AS (
    SELECT SUM(cat_recommended) AS all_recommended FROM category_totals
)
SELECT
    c.work_category,
    c.work_count,
    c.cat_recommended,
    ROUND(c.cat_recommended / NULLIF(g.all_recommended, 0) * 100, 2) AS pct_share
FROM category_totals c
CROSS JOIN grand_total g
ORDER BY c.cat_recommended DESC;

-- 11. Join works with flagged_records for human review queue
SELECT
    f.work_id,
    f.rule_id,
    f.severity,
    w.state,
    w.constituency,
    w.mp_name,
    w.implementing_agency,
    w.work_description,
    f.reason,
    f.supporting_values
FROM flagged_records f
INNER JOIN works w ON f.work_id = w.work_id
ORDER BY f.severity DESC, f.work_id;

-- 12. Severity distribution (works triggering multiple review rules)
SELECT
    severity AS rules_triggered,
    COUNT(DISTINCT work_id) AS work_count
FROM flagged_records
GROUP BY severity
ORDER BY severity DESC;
