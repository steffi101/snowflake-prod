"""
Usage and engagement metrics calculation module.
Calculates DAU, MAU, feature adoption, and engagement metrics.
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class UsageMetrics:
    """Calculate usage and engagement metrics."""
    
    @staticmethod
    def calculate_daily_active_users(connection, days_back=30):
        """
        Calculate Daily Active Users (DAU).
        
        Args:
            connection: Snowflake connection object
            days_back: Number of days to look back
        
        Returns:
            list: Daily active user counts
        """
        query = f"""
        SELECT 
            DATE(event_date) as date,
            COUNT(DISTINCT customer_id) as dau,
            COUNT(DISTINCT event_id) as total_events,
            ROUND(COUNT(DISTINCT event_id) / COUNT(DISTINCT customer_id), 2) as events_per_user
        FROM usage_events
        WHERE event_date >= DATEADD('day', -{days_back}, CURRENT_DATE())
        GROUP BY DATE(event_date)
        ORDER BY date DESC
        """
        
        results = connection.execute_query_dict(query)
        return results
    
    @staticmethod
    def calculate_monthly_active_users(connection, months_back=12):
        """
        Calculate Monthly Active Users (MAU).
        
        Args:
            connection: Snowflake connection object
            months_back: Number of months to look back
        
        Returns:
            list: Monthly active user counts
        """
        query = f"""
        SELECT 
            DATE_TRUNC('month', event_date) as month,
            COUNT(DISTINCT customer_id) as mau,
            COUNT(DISTINCT event_id) as total_events,
            ROUND(COUNT(DISTINCT event_id) / COUNT(DISTINCT customer_id), 2) as events_per_user
        FROM usage_events
        WHERE event_date >= DATEADD('month', -{months_back}, CURRENT_DATE())
        GROUP BY DATE_TRUNC('month', event_date)
        ORDER BY month DESC
        """
        
        results = connection.execute_query_dict(query)
        return results
    
    @staticmethod
    def calculate_feature_adoption(connection):
        """
        Calculate feature adoption rates.
        
        Args:
            connection: Snowflake connection object
        
        Returns:
            list: Feature adoption metrics
        """
        query = """
        WITH total_customers AS (
            SELECT COUNT(DISTINCT customer_id) as total FROM customers WHERE status = 'active'
        )
        SELECT 
            feature_name,
            COUNT(DISTINCT customer_id) as users,
            (SELECT total FROM total_customers) as total_customers,
            ROUND(COUNT(DISTINCT customer_id) * 100.0 / (SELECT total FROM total_customers), 2) as adoption_rate_pct,
            COUNT(*) as total_events,
            MAX(event_date) as last_used
        FROM usage_events
        WHERE feature_name IS NOT NULL
        GROUP BY feature_name
        ORDER BY adoption_rate_pct DESC
        """
        
        results = connection.execute_query_dict(query)
        return results
    
    @staticmethod
    def calculate_engagement_segments(connection):
        """
        Segment customers by engagement level.
        
        Args:
            connection: Snowflake connection object
        
        Returns:
            list: Customer segments with engagement metrics
        """
        query = """
        WITH customer_engagement AS (
            SELECT 
                c.customer_id,
                COUNT(DISTINCT u.event_date) as days_active_30d,
                COUNT(DISTINCT u.event_id) as events_30d,
                DATEDIFF('day', MAX(u.event_date), CURRENT_DATE()) as days_since_active
            FROM customers c
            LEFT JOIN usage_events u ON c.customer_id = u.customer_id
                AND u.event_date >= DATEADD('day', -30, CURRENT_DATE())
            GROUP BY c.customer_id
        )
        SELECT 
            CASE 
                WHEN days_active_30d >= 15 AND events_30d > 100 THEN 'Highly Engaged'
                WHEN days_active_30d >= 5 AND events_30d > 20 THEN 'Engaged'
                WHEN days_active_30d >= 1 THEN 'Low Engagement'
                ELSE 'Inactive'
            END as engagement_segment,
            COUNT(*) as customers,
            ROUND(AVG(days_active_30d), 1) as avg_days_active,
            ROUND(AVG(events_30d), 1) as avg_events,
            ROUND(AVG(days_since_active), 1) as avg_days_since_active
        FROM customer_engagement
        GROUP BY engagement_segment
        ORDER BY customers DESC
        """
        
        results = connection.execute_query_dict(query)
        return results
    
    @staticmethod
    def calculate_retention_cohort(connection, months_back=6):
        """
        Calculate cohort-based retention analysis.
        
        Args:
            connection: Snowflake connection object
            months_back: Number of cohorts to analyze
        
        Returns:
            list: Retention cohort data
        """
        query = f"""
        WITH cohorts AS (
            SELECT 
                DATE_TRUNC('month', c.acquisition_date) as cohort_month,
                c.customer_id,
                DATEDIFF('month', DATE_TRUNC('month', c.acquisition_date), DATE_TRUNC('month', CURRENT_DATE())) as cohort_age_months
            FROM customers c
            WHERE c.acquisition_date >= DATEADD('month', -{months_back}, CURRENT_DATE())
        ),
        retention AS (
            SELECT 
                cohort_month,
                cohort_age_months,
                COUNT(DISTINCT customer_id) as customers_in_cohort
            FROM cohorts
            WHERE cohort_age_months >= 0
            GROUP BY cohort_month, cohort_age_months
        )
        SELECT 
            cohort_month,
            cohort_age_months,
            customers_in_cohort,
            ROUND(
                customers_in_cohort * 100.0 / 
                MAX(CASE WHEN cohort_age_months = 0 THEN customers_in_cohort END) 
                OVER (PARTITION BY cohort_month), 
                1
            ) as retention_pct
        FROM retention
        ORDER BY cohort_month, cohort_age_months
        """
        
        results = connection.execute_query_dict(query)
        return results
