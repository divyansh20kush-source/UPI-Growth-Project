USE upi_analytics;

-- 1. Data coverage check
SELECT
    COUNT(*) AS total_months,
    MIN(date) AS first_month,
    MAX(date) AS last_month,
    SUM(CASE WHEN volume_mn IS NULL OR value_cr IS NULL THEN 1 ELSE 0 END) AS null_metric_rows
FROM upi_monthly_stats;

-- 2. Rolling 3-month volume & value trend + YoY check
SELECT
    date,
    volume_mn,
    value_cr,
    AVG(volume_mn) OVER (
        ORDER BY date
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ) AS vol_rolling_3m,
    LAG(volume_mn, 12) OVER (ORDER BY date) AS vol_12m_ago,
    ROUND(
        ((volume_mn - LAG(volume_mn, 12) OVER (ORDER BY date))
            / NULLIF(LAG(volume_mn, 12) OVER (ORDER BY date), 0)) * 100,
        2
    ) AS calc_vol_yoy_pct
FROM upi_monthly_stats
ORDER BY date;

-- 3. Calendar-month seasonality index (100 = overall monthly average)
WITH monthly_avg AS (
    SELECT AVG(volume_mn) AS overall_avg_vol
    FROM upi_monthly_stats
)
SELECT
    MONTH(date) AS month_num,
    MONTHNAME(date) AS month_name,
    ROUND(AVG(volume_mn), 2) AS avg_volume_mn,
    ROUND((AVG(volume_mn) / overall_avg_vol) * 100, 2) AS seasonality_index
FROM upi_monthly_stats
CROSS JOIN monthly_avg
GROUP BY MONTH(date), MONTHNAME(date), overall_avg_vol
ORDER BY month_num;

-- 4. Ticket-size shift: first 12 months vs. latest 12 months
WITH ranked AS (
    SELECT
        avg_ticket_size_inr,
        ROW_NUMBER() OVER (ORDER BY date ASC) AS rn_asc,
        ROW_NUMBER() OVER (ORDER BY date DESC) AS rn_desc
    FROM upi_monthly_stats
)
SELECT
    ROUND(AVG(CASE WHEN rn_asc <= 12 THEN avg_ticket_size_inr END), 2) AS first_12m_avg_ats_inr,
    ROUND(AVG(CASE WHEN rn_desc <= 12 THEN avg_ticket_size_inr END), 2) AS latest_12m_avg_ats_inr
FROM ranked;