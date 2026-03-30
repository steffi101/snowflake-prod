"""
Example Queries and Use Cases

This file contains useful SQL queries for the Product Finance team
to run directly in Snowflake or through the metrics framework.

Copy and modify these queries based on your specific needs.
"""

# ==============================================================================
# REVENUE ANALYSIS QUERIES
# ==============================================================================

"""
Query 1: Monthly Revenue Trend (MRR and ARR)
Shows monthly recurring revenue progression over time.
"""

SELECT 
    DATE_TRUNC('month', start_date) as month,
    COUNT(DISTINCT customer_id) as active_customers,
    SUM(monthly_value) as mrr,
    SUM(monthly_value) * 12 as arr,
    AVG(monthly_value) as avg_contract_value
FROM SUBSCRIPTIONS
WHERE status = 'active'
GROUP BY DATE_TRUNC('month', start_date)
ORDER BY month DESC;


"""
Query 2: Revenue by Plan Type
Breaks down MRR and ARR by monthly vs annual subscriptions.
"""

SELECT 
    plan_type,
    COUNT(DISTINCT customer_id) as customers,
    SUM(monthly_value) as monthly_revenue,
    SUM(monthly_value) * 12 as annual_revenue,
    AVG(monthly_value) as avg_value,
    SUM(monthly_value) * 100.0 / (SELECT SUM(monthly_value) FROM SUBSCRIPTIONS WHERE status = 'active') as revenue_pct
FROM SUBSCRIPTIONS
WHERE status = 'active'
GROUP BY plan_type;


"""
Query 3: Top Customers by Revenue
Identifies your highest-value customers.
"""

SELECT 
    c.customer_id,
    c.company_name,
    c.acquisition_date,
    COUNT(DISTINCT s.subscription_id) as sub_count,
    SUM(s.monthly_value) as total_monthly_revenue,
    SUM(s.monthly_value) * 12 as annual_revenue
FROM CUSTOMERS c
LEFT JOIN SUBSCRIPTIONS s ON c.customer_id = s.customer_id AND s.status = 'active'
GROUP BY c.customer_id, c.company_name, c.acquisition_date
ORDER BY annual_revenue DESC
LIMIT 20;


"""
Query 4: Revenue Lost (Churn Analysis)
Identifies revenue at risk due to churn.
"""

SELECT 
    DATE_TRUNC('month', end_date) as churn_month,
    COUNT(DISTINCT customer_id) as churned_customers,
    SUM(monthly_value) as mrr_lost,
    SUM(monthly_value) * 12 as arr_lost
FROM SUBSCRIPTIONS
WHERE end_date IS NOT NULL
GROUP BY DATE_TRUNC('month', end_date)
ORDER BY churn_month DESC;


# ==============================================================================
# CUSTOMER ANALYSIS QUERIES
# ==============================================================================

"""
Query 5: Customer Acquisition Over Time
Tracks new customer acquisition by source.
"""

SELECT 
    DATE_TRUNC('month', c.acquisition_date) as month,
    c.acquisition_channel,
    COUNT(*) as new_customers,
    AVG(c.acquisition_cost) as avg_cac,
    SUM(c.acquisition_cost) as total_acquisition_spend
FROM CUSTOMERS c
GROUP BY DATE_TRUNC('month', c.acquisition_date), c.acquisition_channel
ORDER BY month DESC;


"""
Query 6: Customer Lifetime Metrics by Cohort
Analyzes customer value and payback period by acquisition month.
"""

WITH customer_cohorts AS (
    SELECT 
        DATE_TRUNC('month', c.acquisition_date) as cohort_month,
        c.customer_id,
        c.acquisition_cost,
        SUM(s.monthly_value) as monthly_revenue
    FROM CUSTOMERS c
    LEFT JOIN SUBSCRIPTIONS s ON c.customer_id = s.customer_id AND s.status = 'active'
    GROUP BY DATE_TRUNC('month', c.acquisition_date), c.customer_id, c.acquisition_cost
)
SELECT 
    cohort_month,
    COUNT(*) as customers,
    AVG(acquisition_cost) as avg_cac,
    AVG(monthly_revenue) as avg_mrr,
    ROUND(AVG(acquisition_cost) / NULLIF(AVG(monthly_revenue), 0), 1) as avg_payback_months,
    COUNT(CASE WHEN monthly_revenue IS NOT NULL THEN 1 END) * 100.0 / COUNT(*) as revenue_active_pct
FROM customer_cohorts
GROUP BY cohort_month
ORDER BY cohort_month DESC;


"""
Query 7: High-Risk Churners
Identifies customers likely to churn (low engagement + high NRR risk).
"""

SELECT 
    c.customer_id,
    c.company_name,
    s.monthly_value as mrr,
    DATEDIFF('day', MAX(u.event_date), CURRENT_DATE()) as days_since_activity,
    COUNT(DISTINCT u.event_id) as events_last_30d,
    CASE 
        WHEN DATEDIFF('day', MAX(u.event_date), CURRENT_DATE()) > 30 THEN 'High Risk'
        WHEN DATEDIFF('day', MAX(u.event_date), CURRENT_DATE()) > 14 THEN 'Medium Risk'
        ELSE 'Low Risk'
    END as churn_risk
FROM CUSTOMERS c
LEFT JOIN SUBSCRIPTIONS s ON c.customer_id = s.customer_id AND s.status = 'active'
LEFT JOIN USAGE_EVENTS u ON c.customer_id = u.customer_id
WHERE s.subscription_id IS NOT NULL
GROUP BY c.customer_id, c.company_name, s.monthly_value
HAVING days_since_activity > 7
ORDER BY days_since_activity DESC;


# ==============================================================================
# ENGAGEMENT & USAGE ANALYSIS
# ==============================================================================

"""
Query 8: Feature Adoption Rates
Shows which features are most/least used across customers.
"""

WITH customer_base AS (
    SELECT COUNT(DISTINCT customer_id) as total FROM CUSTOMERS WHERE status = 'active'
)
SELECT 
    feature_name,
    COUNT(DISTINCT customer_id) as users,
    (SELECT total FROM customer_base) as total_customers,
    ROUND(COUNT(DISTINCT customer_id) * 100.0 / (SELECT total FROM customer_base), 2) as adoption_pct,
    COUNT(*) as total_events,
    MAX(event_date) as last_used_date
FROM USAGE_EVENTS
WHERE feature_name IS NOT NULL
GROUP BY feature_name
ORDER BY adoption_pct DESC;


"""
Query 9: User Engagement Distribution
Segments customers by activity level to identify engagement tiers.
"""

WITH user_activity AS (
    SELECT 
        c.customer_id,
        c.company_name,
        COUNT(DISTINCT u.event_date) as active_days_30d,
        COUNT(DISTINCT u.event_id) as events_30d,
        DATEDIFF('day', MAX(u.event_date), CURRENT_DATE()) as days_since_active
    FROM CUSTOMERS c
    LEFT JOIN USAGE_EVENTS u ON c.customer_id = u.customer_id
        AND u.event_date >= DATEADD('day', -30, CURRENT_DATE())
    GROUP BY c.customer_id, c.company_name
)
SELECT 
    CASE 
        WHEN active_days_30d >= 15 AND events_30d > 100 THEN 'Power Users'
        WHEN active_days_30d >= 8 AND events_30d > 30 THEN 'Active Users'
        WHEN active_days_30d >= 2 THEN 'Regular Users'
        ELSE 'Inactive'
    END as engagement_tier,
    COUNT(*) as customer_count,
    ROUND(AVG(active_days_30d), 1) as avg_active_days,
    ROUND(AVG(events_30d), 1) as avg_events,
    COUNT(*) * 100.0 / (SELECT COUNT(*) FROM CUSTOMERS WHERE status = 'active') as pct_of_total
FROM user_activity
WHERE days_since_active <= 30
GROUP BY engagement_tier
ORDER BY avg_events DESC;


"""
Query 10: Daily Active Users Trend
Tracks daily active user count over time to monitor product health.
"""

SELECT 
    DATE(event_date) as date,
    COUNT(DISTINCT customer_id) as dau,
    COUNT(DISTINCT event_id) as events,
    ROUND(COUNT(DISTINCT event_id) * 1.0 / COUNT(DISTINCT customer_id), 2) as events_per_user
FROM USAGE_EVENTS
WHERE event_date >= DATEADD('day', -90, CURRENT_DATE())
GROUP BY DATE(event_date)
ORDER BY date DESC;


# ==============================================================================
# FINANCIAL ANALYSIS
# ==============================================================================

"""
Query 11: Gross Margin Analysis
Calculates margin if you track COGS or cost data.
"""

SELECT 
    c.acquisition_channel,
    COUNT(DISTINCT c.customer_id) as customers,
    SUM(c.acquisition_cost) as total_cac,
    SUM(s.monthly_value) * 12 as annual_revenue,
    ROUND(SUM(s.monthly_value) * 12 - SUM(c.acquisition_cost), 2) as gross_margin,
    ROUND((SUM(s.monthly_value) * 12 - SUM(c.acquisition_cost)) * 100.0 / (SUM(s.monthly_value) * 12), 1) as margin_pct
FROM CUSTOMERS c
LEFT JOIN SUBSCRIPTIONS s ON c.customer_id = s.customer_id AND s.status = 'active'
GROUP BY c.acquisition_channel
ORDER BY margin_pct DESC;


"""
Query 12: Net Revenue Retention (NRR)
Calculates the percentage of revenue retained from existing customers.
"""

WITH cohorts AS (
    SELECT 
        DATE_TRUNC('month', c.acquisition_date) as cohort_month,
        c.customer_id,
        SUM(s.monthly_value) as base_mrr
    FROM CUSTOMERS c
    LEFT JOIN SUBSCRIPTIONS s ON c.customer_id = s.customer_id
    WHERE c.acquisition_date >= DATEADD('month', -12, CURRENT_DATE())
    GROUP BY DATE_TRUNC('month', c.acquisition_date), c.customer_id
),
current_revenue AS (
    SELECT 
        cohort_month,
        SUM(base_mrr) as previous_mrr,
        (SELECT SUM(monthly_value) FROM SUBSCRIPTIONS s 
         WHERE s.customer_id IN (SELECT customer_id FROM cohorts WHERE cohort_month <= DATE_TRUNC('month', CURRENT_DATE()))
         AND DATE_TRUNC('month', s.start_date) <= DATE_TRUNC('month', CURRENT_DATE())) as current_mrr
    FROM cohorts
    GROUP BY cohort_month
)
SELECT 
    cohort_month,
    ROUND(current_mrr / NULLIF(previous_mrr, 0) * 100, 1) as nrr_pct
FROM current_revenue
ORDER BY cohort_month DESC;


"""
Query 13: Weekly Revenue Tracking
Aggregates revenue on a weekly basis for tactical monitoring.
"""

SELECT 
    DATE_TRUNC('week', acquisition_date) as week,
    SUM(monthly_value) as weekly_arr
FROM SUBSCRIPTIONS
WHERE status = 'active'
GROUP BY DATE_TRUNC('week', acquisition_date)
ORDER BY week DESC;


# ==============================================================================
# CUSTOM ANALYSIS - ADD YOUR OWN
# ==============================================================================

"""
TEMPLATE: Create your own analysis queries here

SELECT 
    [columns]
FROM SUBSCRIPTIONS s
JOIN CUSTOMERS c ON s.customer_id = c.customer_id
LEFT JOIN USAGE_EVENTS u ON c.customer_id = u.customer_id
WHERE [filters]
GROUP BY [grouping]
ORDER BY [sorting];

"""
