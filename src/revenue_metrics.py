"""
Revenue metrics calculation module.
Calculates MRR, ARR, growth rate, and retention metrics.
"""

import logging
from datetime import datetime, timedelta
import pandas as pd

logger = logging.getLogger(__name__)


class RevenueMetrics:
    """Calculate ARR, MRR, and revenue growth metrics."""
    
    @staticmethod
    def calculate_mrr(connection, month_date=None):
        """
        Calculate Monthly Recurring Revenue (MRR).
        
        Args:
            connection: Snowflake connection object
            month_date: Target month (YYYY-MM format), defaults to current month
        
        Returns:
            dict: MRR data with breakdown by plan/segment
        """
        if month_date is None:
            month_date = datetime.now().strftime('%Y-%m')
        
        query = f"""
        SELECT 
            '{month_date}' as period,
            COUNT(DISTINCT customer_id) as active_customers,
            SUM(monthly_value) as mrr_total,
            SUM(CASE WHEN plan_type = 'annual' THEN monthly_value ELSE 0 END) as mrr_annual,
            SUM(CASE WHEN plan_type = 'monthly' THEN monthly_value ELSE 0 END) as mrr_monthly,
            AVG(monthly_value) as avg_customer_value
        FROM subscriptions
        WHERE DATE_TRUNC('month', start_date) <= '{month_date}'
            AND (end_date IS NULL OR DATE_TRUNC('month', end_date) > '{month_date}')
            AND status = 'active'
        """
        
        results = connection.execute_query_dict(query)
        return results[0] if results else {}
    
    @staticmethod
    def calculate_arr(connection, month_date=None):
        """
        Calculate Annual Recurring Revenue (ARR).
        
        Args:
            connection: Snowflake connection object
            month_date: Target month (YYYY-MM format), defaults to current month
        
        Returns:
            dict: ARR data
        """
        mrr = RevenueMetrics.calculate_mrr(connection, month_date)
        if mrr:
            mrr['arr_total'] = mrr.get('mrr_total', 0) * 12
            mrr['arr_annual'] = mrr.get('mrr_annual', 0) * 12
            mrr['arr_monthly'] = mrr.get('mrr_monthly', 0) * 12
        return mrr
    
    @staticmethod
    def calculate_growth_rate(connection, months_back=12):
        """
        Calculate monthly revenue growth rate.
        
        Args:
            connection: Snowflake connection object
            months_back: Number of months to look back
        
        Returns:
            list: Monthly growth rates
        """
        query = f"""
        WITH monthly_arr AS (
            SELECT 
                DATE_TRUNC('month', start_date) as month,
                SUM(monthly_value * 12) as arr
            FROM subscriptions
            WHERE DATE_TRUNC('month', start_date) >= DATEADD('month', -{months_back}, CURRENT_DATE())
                AND status = 'active'
            GROUP BY DATE_TRUNC('month', start_date)
        )
        SELECT 
            month,
            arr,
            LAG(arr) OVER (ORDER BY month) as prev_arr,
            ROUND(((arr - LAG(arr) OVER (ORDER BY month)) / LAG(arr) OVER (ORDER BY month)) * 100, 2) as growth_rate_pct
        FROM monthly_arr
        ORDER BY month
        """
        
        results = connection.execute_query_dict(query)
        return results
    
    @staticmethod
    def calculate_churn_rate(connection, month_date=None):
        """
        Calculate monthly churn rate.
        
        Args:
            connection: Snowflake connection object
            month_date: Target month (YYYY-MM format)
        
        Returns:
            dict: Churn metrics
        """
        if month_date is None:
            month_date = datetime.now().strftime('%Y-%m')
        
        query = f"""
        SELECT 
            '{month_date}' as period,
            COUNT(DISTINCT CASE 
                WHEN end_date IS NOT NULL 
                AND DATE_TRUNC('month', end_date) = '{month_date}' 
                THEN customer_id 
            END) as churned_customers,
            COUNT(DISTINCT CASE 
                WHEN DATE_TRUNC('month', start_date) < '{month_date}' 
                AND (end_date IS NULL OR DATE_TRUNC('month', end_date) >= '{month_date}') 
                THEN customer_id 
            END) as starting_customers,
            ROUND(
                COUNT(DISTINCT CASE 
                    WHEN end_date IS NOT NULL 
                    AND DATE_TRUNC('month', end_date) = '{month_date}' 
                    THEN customer_id 
                END) * 100.0 / 
                COUNT(DISTINCT CASE 
                    WHEN DATE_TRUNC('month', start_date) < '{month_date}' 
                    AND (end_date IS NULL OR DATE_TRUNC('month', end_date) >= '{month_date}') 
                    THEN customer_id 
                END), 
                2
            ) as churn_rate_pct
        FROM subscriptions
        """
        
        results = connection.execute_query_dict(query)
        return results[0] if results else {}
