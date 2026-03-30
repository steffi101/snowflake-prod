"""
Data export and reporting module.
Handles exporting metrics to CSV and JSON formats.
"""

import logging
import json
import pandas as pd
from datetime import datetime
import os

logger = logging.getLogger(__name__)


class MetricsExporter:
    """Export metrics to CSV and JSON formats."""
    
    def __init__(self, output_dir='./output'):
        """
        Initialize exporter.
        
        Args:
            output_dir: Directory to save exported files
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.export_summary = {}
    
    def export_to_csv(self, data, filename):
        """
        Export data to CSV file.
        
        Args:
            data: List of dicts or DataFrame
            filename: Output filename (without directory)
        
        Returns:
            str: Full path to exported file
        """
        try:
            if isinstance(data, list) and len(data) > 0:
                df = pd.DataFrame(data)
            elif isinstance(data, dict):
                df = pd.DataFrame([data])
            else:
                logger.warning(f"No data to export for {filename}")
                return None
            
            filepath = os.path.join(self.output_dir, filename)
            df.to_csv(filepath, index=False)
            logger.info(f"Exported to {filepath}")
            self.export_summary[filename] = {
                'format': 'csv',
                'rows': len(df),
                'path': filepath
            }
            return filepath
        except Exception as e:
            logger.error(f"Failed to export {filename} to CSV: {e}")
            raise
    
    def export_to_json(self, data, filename):
        """
        Export data to JSON file.
        
        Args:
            data: List of dicts or dict
            filename: Output filename (without directory)
        
        Returns:
            str: Full path to exported file
        """
        try:
            filepath = os.path.join(self.output_dir, filename)
            
            # Convert data to JSON-serializable format
            if isinstance(data, list):
                json_data = self._serialize_data(data)
                row_count = len(data)
            elif isinstance(data, dict):
                json_data = self._serialize_data(data)
                row_count = 1
            else:
                logger.warning(f"No data to export for {filename}")
                return None
            
            with open(filepath, 'w') as f:
                json.dump(json_data, f, indent=2, default=str)
            
            logger.info(f"Exported to {filepath}")
            self.export_summary[filename] = {
                'format': 'json',
                'rows': row_count,
                'path': filepath
            }
            return filepath
        except Exception as e:
            logger.error(f"Failed to export {filename} to JSON: {e}")
            raise
    
    def export_metrics_report(self, metrics_dict, report_name, formats=['csv', 'json']):
        """
        Export multiple metrics in different formats.
        
        Args:
            metrics_dict: Dict of {metric_name: data}
            report_name: Base name for report files
            formats: List of formats to export ('csv', 'json')
        
        Returns:
            dict: Summary of exported files
        """
        report_summary = {}
        
        for metric_name, data in metrics_dict.items():
            if data is None:
                logger.warning(f"Skipping empty metric: {metric_name}")
                continue
            
            base_filename = f"{report_name}_{metric_name}_{self.timestamp}"
            
            if 'csv' in formats:
                try:
                    self.export_to_csv(data, f"{base_filename}.csv")
                    report_summary[metric_name] = {'csv': f"{base_filename}.csv"}
                except Exception as e:
                    logger.error(f"Failed to export {metric_name} to CSV: {e}")
            
            if 'json' in formats:
                try:
                    self.export_to_json(data, f"{base_filename}.json")
                    if metric_name not in report_summary:
                        report_summary[metric_name] = {}
                    report_summary[metric_name]['json'] = f"{base_filename}.json"
                except Exception as e:
                    logger.error(f"Failed to export {metric_name} to JSON: {e}")
        
        return report_summary
    
    def save_export_manifest(self, manifest_data):
        """
        Save a manifest file listing all exported metrics.
        
        Args:
            manifest_data: Dict containing export manifest
        """
        try:
            manifest_path = os.path.join(self.output_dir, f"manifest_{self.timestamp}.json")
            with open(manifest_path, 'w') as f:
                json.dump(manifest_data, f, indent=2, default=str)
            logger.info(f"Saved manifest to {manifest_path}")
        except Exception as e:
            logger.error(f"Failed to save manifest: {e}")
    
    @staticmethod
    def _serialize_data(data):
        """Convert data to JSON-serializable format."""
        if isinstance(data, list):
            return [MetricsExporter._serialize_data(item) for item in data]
        elif isinstance(data, dict):
            return {k: MetricsExporter._serialize_data(v) for k, v in data.items()}
        elif isinstance(data, (pd.Timestamp, datetime)):
            return data.isoformat()
        elif pd.notna(data) if isinstance(data, float) else data is not None:
            return data
        else:
            return None


class ReportGenerator:
    """Generate summary reports from metrics."""
    
    @staticmethod
    def generate_monthly_summary(metrics_dict):
        """
        Generate monthly summary report.
        
        Args:
            metrics_dict: Dict containing all calculated metrics
        
        Returns:
            dict: Summary report
        """
        summary = {
            'report_date': datetime.now().isoformat(),
            'metrics': {}
        }
        
        # Add each metric to summary
        for metric_name, metric_data in metrics_dict.items():
            if isinstance(metric_data, dict):
                summary['metrics'][metric_name] = metric_data
            elif isinstance(metric_data, list) and len(metric_data) > 0:
                if len(metric_data) == 1:
                    summary['metrics'][metric_name] = metric_data[0]
                else:
                    summary['metrics'][metric_name] = {
                        'count': len(metric_data),
                        'data': metric_data
                    }
        
        return summary
    
    @staticmethod
    def generate_comparison_report(current_metrics, previous_metrics):
        """
        Generate period-over-period comparison report.
        
        Args:
            current_metrics: Current period metrics
            previous_metrics: Previous period metrics
        
        Returns:
            dict: Comparison report with changes
        """
        comparison = {
            'current': current_metrics,
            'previous': previous_metrics,
            'changes': {}
        }
        
        # Calculate changes for numeric metrics
        numeric_metrics = ['mrr_total', 'arr_total', 'active_customers', 'churn_rate_pct']
        
        for metric in numeric_metrics:
            current_val = current_metrics.get('metrics', {}).get(metric, 0)
            previous_val = previous_metrics.get('metrics', {}).get(metric, 0)
            
            if previous_val != 0:
                pct_change = ((current_val - previous_val) / previous_val) * 100
                comparison['changes'][metric] = {
                    'current': current_val,
                    'previous': previous_val,
                    'absolute_change': current_val - previous_val,
                    'pct_change': round(pct_change, 2)
                }
        
        return comparison
