"""
Main orchestration script for SaaS metrics automation.
Runs monthly metrics calculations and exports results.
"""

import logging
import sys
import json
from datetime import datetime
import os

# Add src and config to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'config'))

from src.snowflake_connector import SnowflakeConnection
from src.revenue_metrics import RevenueMetrics
from src.customer_economics import CustomerEconomics
from src.usage_metrics import UsageMetrics
from src.cohort_analysis import CohortAnalysis
from src.export_utils import MetricsExporter, ReportGenerator
from config.config import OUTPUT_CONFIG, LOGGING_CONFIG, METRICS_CONFIG

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOGGING_CONFIG['log_level']),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOGGING_CONFIG['log_dir'], 'metrics_run.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def run_monthly_metrics():
    """
    Execute monthly SaaS metrics calculation and export.
    """
    logger.info("=" * 80)
    logger.info("Starting SaaS Metrics Automation Run")
    logger.info("=" * 80)
    
    connection = None
    exporter = None
    
    try:
        # Initialize connection
        logger.info("Connecting to Snowflake...")
        connection = SnowflakeConnection()
        
        # Get target month
        target_month = METRICS_CONFIG.get('current_month') or datetime.now().strftime('%Y-%m')
        logger.info(f"Calculating metrics for: {target_month}")
        
        # Initialize exporter
        exporter = MetricsExporter(OUTPUT_CONFIG['output_dir'])
        
        # Calculate all metrics
        all_metrics = {}
        
        logger.info("Calculating Revenue Metrics...")
        all_metrics['mrr'] = RevenueMetrics.calculate_mrr(connection, target_month)
        all_metrics['arr'] = RevenueMetrics.calculate_arr(connection, target_month)
        all_metrics['growth_rate'] = RevenueMetrics.calculate_growth_rate(connection, 12)
        all_metrics['churn'] = RevenueMetrics.calculate_churn_rate(connection, target_month)
        
        logger.info("Calculating Customer Economics...")
        all_metrics['ltv'] = CustomerEconomics.calculate_ltv(connection)
        all_metrics['cac'] = CustomerEconomics.calculate_cac(connection, target_month)
        all_metrics['payback_period'] = CustomerEconomics.calculate_payback_period(connection)
        
        logger.info("Calculating Usage Metrics...")
        all_metrics['dau'] = UsageMetrics.calculate_daily_active_users(connection, 30)
        all_metrics['mau'] = UsageMetrics.calculate_monthly_active_users(connection, 12)
        all_metrics['feature_adoption'] = UsageMetrics.calculate_feature_adoption(connection)
        all_metrics['engagement_segments'] = UsageMetrics.calculate_engagement_segments(connection)
        
        logger.info("Calculating Cohort Analysis...")
        all_metrics['cohort_retention'] = CohortAnalysis.analyze_cohort_retention(connection)
        all_metrics['cohort_revenue'] = CohortAnalysis.analyze_cohort_revenue(connection)
        all_metrics['cohort_expansion'] = CohortAnalysis.analyze_cohort_expansion(connection)
        
        # Generate summary report
        logger.info("Generating summary report...")
        summary_report = ReportGenerator.generate_monthly_summary(all_metrics)
        
        # Export metrics
        logger.info("Exporting metrics...")
        export_formats = ['csv', 'json'] if OUTPUT_CONFIG['include_json'] else ['csv']
        export_summary = exporter.export_metrics_report(all_metrics, f"saas_metrics_{target_month}", export_formats)
        
        # Export summary report
        exporter.export_to_json(summary_report, f"summary_{target_month}.json")
        exporter.export_to_csv(summary_report.get('metrics', {}), f"summary_{target_month}.csv")
        
        # Save manifest
        manifest = {
            'run_date': datetime.now().isoformat(),
            'target_period': target_month,
            'metrics_calculated': list(all_metrics.keys()),
            'exported_files': export_summary,
            'output_directory': OUTPUT_CONFIG['output_dir']
        }
        exporter.save_export_manifest(manifest)
        
        logger.info("=" * 80)
        logger.info("Metrics calculation and export completed successfully!")
        logger.info(f"Results saved to: {OUTPUT_CONFIG['output_dir']}")
        logger.info("=" * 80)
        
        return manifest
        
    except Exception as e:
        logger.error(f"Error during metrics run: {e}", exc_info=True)
        raise
    
    finally:
        if connection:
            connection.close()


def main():
    """Entry point for the script."""
    try:
        manifest = run_monthly_metrics()
        print("\n✅ Metrics run completed successfully!")
        print(json.dumps(manifest, indent=2, default=str))
        return 0
    except Exception as e:
        print(f"\n❌ Metrics run failed: {e}")
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
