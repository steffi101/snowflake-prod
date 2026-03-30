"""
Customer Economics metrics calculation module.
Calculates LTV, CAC, payback period, and profitability metrics.
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class CustomerEconomics:
    """Calculate LTV, CAC, and customer profitability metrics."""
    
    @staticmethod
    def calculate_ltv(connection, months_back=12):
        """
        Calculate Lifetime Value (LTV) of customers.
        
        Args:
            connection: Snowflake connection object
            months_back: Months of historical data to use
        
        Returns:
            dict: LTV metrics
        """
        query = f"""
        WITH customer_lifetime AS (
            SELECT 
                c.customer_id,
                c.acquisition_date,
                SUM(t.transaction_amount) as total_revenue,
                COUNT(DISTINCT t.transaction_id) as transaction_count,
                DATEDIFF('month', c.acquisition_date, CURRENT_DATE()) as customer_age_months,
                CASE WHEN MAX(s.end_date) IS NOT NULL THEN 1 ELSE 0 END as churned
            FROM customers c
            LEFT JOIN transactions t ON c.customer_id = t.customer_id
            LEFT JOIN subscriptions s ON c.customer_id = s.customer_id
            WHERE c.acquisition_date >= DATEADD('month', -{months_back}, CURRENT_DATE())
            GROUP BY c.customer_id, c.acquisition_date
        )
        SELECT 
            COUNT(DISTINCT customer_id) as customers_analyzed,
            AVG(total_revenue) as avg_ltv,
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_revenue) as median_ltv,
            MAX(total_revenue) as max_ltv,
            MIN(total_revenue) as min_ltv,
            STDDEV(total_revenue) as ltv_stddev,
            AVG(CASE WHEN customer_age_months > 0 THEN total_revenue / customer_age_months ELSE 0 END) as avg_monthly_value,
            SUM(CASE WHEN churned = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as churn_pct
        FROM customer_lifetime
        """
        
        results = connection.execute_query_dict(query)
        return results[0] if results else {}
    
    @staticmethod
    def calculate_cac(connection, month_date=None):
        """
        Calculate Customer Acquisition Cost (CAC).
        
        Args:
            connection: Snowflake connection object
            month_date: Target month (YYYY-MM format)
        
        Returns:
            dict: CAC metrics
        """
        if month_date is None:
            month_date = datetime.now().strftime('%Y-%m')
        
        query = f"""
        SELECT 
            '{month_date}' as period,
            COUNT(DISTINCT c.customer_id) as new_customers,
            SUM(c.acquisition_cost) as total_acquisition_cost,
            AVG(c.acquisition_cost) as avg_cac,
            c.acquisition_channel,
            SUM(s.monthly_value * 12) as first_year_arr
        FROM customers c
        LEFT JOIN subscriptions s ON c.customer_id = s.customer_id 
            AND s.start_date = (
                SELECT MIN(start_date) FROM subscriptions WHERE customer_id = c.customer_id
            )
        WHERE DATE_TRUNC('month', c.acquisition_date) = '{month_date}'
        GROUP BY c.acquisition_channel
        """
        
        results = connection.execute_query_dict(query)
        
        # Calculate overall CAC with payback period
        overall_query = f"""
        SELECT 
            SUM(c.acquisition_cost) as total_acquisition_cost,
            COUNT(DISTINCT c.customer_id) as new_customers,
            ROUND(SUM(c.acquisition_cost) / COUNT(DISTINCT c.customer_id), 2) as avg_cac,
            ROUND(
                SUM(c.acquisition_cost) / 
                (SUM(s.monthly_value * 12) / 12),
                1
            ) as cac_payback_months
        FROM customers c
        LEFT JOIN subscriptions s ON c.customer_id = s.customer_id 
            AND s.start_date = (
                SELECT MIN(start_date) FROM subscriptions WHERE customer_id = c.customer_id
            )
        WHERE DATE_TRUNC('month', c.acquisition_date) = '{month_date}'
        """
        
        overall = connection.execute_query_dict(overall_query)
        return {
            'by_channel': results,
            'overall': overall[0] if overall else {}
        }
    
    @staticmethod
    def calculate_payback_period(connection):
        """
        Calculate CAC payback period (months).
        
        Args:
            connection: Snowflake connection object
        
        Returns:
            dict: Payback period metrics
        """
        query = """
        WITH customer_metrics AS (
            SELECT 
                c.customer_id,
                c.acquisition_cost,
                AVG(s.monthly_value) as avg_monthly_revenue,
                CASE 
                    WHEN AVG(s.monthly_value) > 0 
                    THEN ROUND(c.acquisition_cost / AVG(s.monthly_value), 1)
                    ELSE NULL 
                END as payback_months
            FROM customers c
            LEFT JOIN subscriptions s ON c.customer_id = s.customer_id
            WHERE c.acquisition_cost > 0
            GROUP BY c.customer_id, c.acquisition_cost
        )
        SELECT 
            COUNT(DISTINCT customer_id) as customers,
            ROUND(AVG(payback_months), 1) as avg_payback_months,
            ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY payback_months), 1) as median_payback_months,
            MAX(payback_months) as max_payback_months,
            MIN(payback_months) as min_payback_months,
            COUNT(CASE WHEN payback_months <= 12 THEN 1 END) as customers_payback_within_year
        FROM customer_metrics
        WHERE payback_months IS NOT NULL
        """
        
        results = connection.execute_query_dict(query)
        return results[0] if results else {}
