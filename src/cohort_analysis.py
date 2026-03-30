"""
Cohort analysis module.
Detailed cohort-based retention and revenue analysis.
"""

import logging

logger = logging.getLogger(__name__)


class CohortAnalysis:
    """Cohort-based retention and revenue analysis."""
    
    @staticmethod
    def analyze_cohort_retention(connection, months_back=12):
        """
        Analyze retention by acquisition cohort.
        
        Args:
            connection: Snowflake connection object
            months_back: Number of months of data to analyze
        
        Returns:
            dict: Cohort retention matrix
        """
        query = f"""
        WITH customer_cohorts AS (
            SELECT 
                DATE_TRUNC('month', c.acquisition_date) as cohort_month,
                c.customer_id,
                c.acquisition_date
            FROM customers c
            WHERE c.acquisition_date >= DATEADD('month', -{months_back}, CURRENT_DATE())
        ),
        customer_activity AS (
            SELECT 
                cc.cohort_month,
                cc.customer_id,
                DATEDIFF('month', cc.cohort_month, DATE_TRUNC('month', CURRENT_DATE())) as cohort_age
            FROM customer_cohorts cc
            INNER JOIN subscriptions s ON cc.customer_id = s.customer_id
            WHERE s.status = 'active' OR (s.end_date >= DATEADD('month', -1, CURRENT_DATE()))
            GROUP BY cc.cohort_month, cc.customer_id
        ),
        cohort_sizes AS (
            SELECT 
                cohort_month,
                COUNT(DISTINCT customer_id) as cohort_size
            FROM customer_cohorts
            GROUP BY cohort_month
        )
        SELECT 
            ca.cohort_month,
            ca.cohort_age,
            COUNT(DISTINCT ca.customer_id) as customers,
            cs.cohort_size,
            ROUND(COUNT(DISTINCT ca.customer_id) * 100.0 / cs.cohort_size, 1) as retention_rate_pct
        FROM customer_activity ca
        LEFT JOIN cohort_sizes cs ON ca.cohort_month = cs.cohort_month
        GROUP BY ca.cohort_month, ca.cohort_age, cs.cohort_size
        ORDER BY ca.cohort_month DESC, ca.cohort_age
        """
        
        results = connection.execute_query_dict(query)
        return results
    
    @staticmethod
    def analyze_cohort_revenue(connection, months_back=12):
        """
        Analyze revenue by acquisition cohort.
        
        Args:
            connection: Snowflake connection object
            months_back: Number of months of data to analyze
        
        Returns:
            dict: Cohort revenue analysis
        """
        query = f"""
        WITH customer_cohorts AS (
            SELECT 
                DATE_TRUNC('month', c.acquisition_date) as cohort_month,
                c.customer_id
            FROM customers c
            WHERE c.acquisition_date >= DATEADD('month', -{months_back}, CURRENT_DATE())
        ),
        cohort_revenue AS (
            SELECT 
                cc.cohort_month,
                DATEDIFF('month', cc.cohort_month, DATE_TRUNC('month', t.transaction_date)) as cohort_age,
                SUM(t.transaction_amount) as revenue,
                COUNT(DISTINCT cc.customer_id) as customers
            FROM customer_cohorts cc
            INNER JOIN transactions t ON cc.customer_id = t.customer_id
            GROUP BY cc.cohort_month, cohort_age
        )
        SELECT 
            cohort_month,
            cohort_age,
            customers,
            revenue,
            ROUND(revenue / NULLIF(customers, 0), 2) as revenue_per_customer
        FROM cohort_revenue
        WHERE cohort_age >= 0
        ORDER BY cohort_month DESC, cohort_age
        """
        
        results = connection.execute_query_dict(query)
        return results
    
    @staticmethod
    def analyze_cohort_expansion(connection):
        """
        Analyze revenue expansion within cohorts (upsells, cross-sells).
        
        Args:
            connection: Snowflake connection object
        
        Returns:
            list: Cohort expansion metrics
        """
        query = """
        WITH customer_cohorts AS (
            SELECT 
                DATE_TRUNC('month', c.acquisition_date) as cohort_month,
                c.customer_id
            FROM customers c
        ),
        expansion_metrics AS (
            SELECT 
                cc.cohort_month,
                cc.customer_id,
                COUNT(DISTINCT s.subscription_id) as subscription_count,
                SUM(s.monthly_value) as total_monthly_value,
                MAX(s.monthly_value) - MIN(s.monthly_value) as max_expansion
            FROM customer_cohorts cc
            LEFT JOIN subscriptions s ON cc.customer_id = s.customer_id
            GROUP BY cc.cohort_month, cc.customer_id
        )
        SELECT 
            cohort_month,
            COUNT(DISTINCT customer_id) as customers,
            ROUND(AVG(subscription_count), 2) as avg_subscriptions,
            ROUND(AVG(total_monthly_value), 2) as avg_mrr,
            COUNT(CASE WHEN subscription_count > 1 THEN 1 END) as multi_product_customers,
            ROUND(COUNT(CASE WHEN subscription_count > 1 THEN 1 END) * 100.0 / COUNT(*), 1) as expansion_rate_pct
        FROM expansion_metrics
        GROUP BY cohort_month
        ORDER BY cohort_month DESC
        """
        
        results = connection.execute_query_dict(query)
        return results
