"""
Configuration module for SaaS metrics automation.
Load environment variables and database connection settings.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Snowflake Configuration
SNOWFLAKE_CONFIG = {
    'user': os.getenv('SNOWFLAKE_USER'),
    'password': os.getenv('SNOWFLAKE_PASSWORD'),
    'account': os.getenv('SNOWFLAKE_ACCOUNT'),
    'warehouse': os.getenv('SNOWFLAKE_WAREHOUSE', 'COMPUTE_WH'),
    'database': os.getenv('SNOWFLAKE_DATABASE'),
    'schema': os.getenv('SNOWFLAKE_SCHEMA', 'PUBLIC'),
}

# Output Configuration
OUTPUT_CONFIG = {
    'output_dir': os.getenv('OUTPUT_DIR', './output'),
    'format': os.getenv('OUTPUT_FORMAT', 'csv'),  # 'csv' or 'json'
    'include_json': os.getenv('INCLUDE_JSON', 'true').lower() == 'true',
}

# Metrics Configuration
METRICS_CONFIG = {
    'current_month': os.getenv('CURRENT_MONTH'),  # YYYY-MM format, optional
    'lookback_months': int(os.getenv('LOOKBACK_MONTHS', '12')),
    'currency': os.getenv('CURRENCY', 'USD'),
}

# Logging Configuration
LOGGING_CONFIG = {
    'log_dir': os.getenv('LOG_DIR', './logs'),
    'log_level': os.getenv('LOG_LEVEL', 'INFO'),
}

# Data Source Tables (customize based on your schema)
TABLES = {
    'customers': os.getenv('TABLE_CUSTOMERS', 'CUSTOMERS'),
    'subscriptions': os.getenv('TABLE_SUBSCRIPTIONS', 'SUBSCRIPTIONS'),
    'transactions': os.getenv('TABLE_TRANSACTIONS', 'TRANSACTIONS'),
    'usage': os.getenv('TABLE_USAGE', 'USAGE_EVENTS'),
}
