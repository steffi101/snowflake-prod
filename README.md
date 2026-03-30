# SaaS Revenue & Metrics Automation Framework

A comprehensive Python automation framework for tracking key SaaS financial and operational metrics. Designed for product finance teams to automate monthly metrics calculations with Snowflake as the data source.

## Features

### Revenue Metrics
- **MRR/ARR Calculation**: Monthly and Annual Recurring Revenue
- **Growth Rate**: Month-over-month revenue growth tracking
- **Churn Analysis**: Customer churned and churn rates
- **Revenue Breakdown**: By plan type (annual vs. monthly subscriptions)

### Customer Economics
- **Customer Lifetime Value (LTV)**: Average, median, and percentile analysis
- **Customer Acquisition Cost (CAC)**: By channel and overall
- **CAC Payback Period**: Time to recover acquisition costs
- **Customer Profitability**: Per-customer value metrics

### Usage & Engagement Metrics
- **DAU/MAU**: Daily and Monthly Active Users tracking
- **Feature Adoption**: Adoption rate by feature
- **Engagement Segments**: Customer segmentation by engagement level
- **Usage Trends**: Event frequency and engagement patterns

### Cohort Analysis
- **Retention Cohorts**: Month-by-month retention curves
- **Revenue Cohorts**: Revenue trajectory by acquisition cohort
- **Expansion Analysis**: Upsell and multi-product adoption rates

### Automated Export
- **CSV Export**: For Excel/Sheets analysis
- **JSON Export**: For integration with dashboards/tools
- **Manifest Reports**: Summary of all exported metrics
- **Monthly Scheduling**: Compatible with cron/scheduler automation

---

## Project Structure

```
snowflake-prod-fin/
├── src/                          # Core metric calculation modules
│   ├── snowflake_connector.py    # Snowflake connection manager
│   ├── revenue_metrics.py        # ARR, MRR, growth, churn metrics
│   ├── customer_economics.py     # LTV, CAC, payback period metrics
│   ├── usage_metrics.py          # DAU, MAU, engagement metrics
│   ├── cohort_analysis.py        # Cohort retention and revenue analysis
│   └── export_utils.py           # Export to CSV/JSON utilities
├── config/
│   └── config.py                 # Configuration loader
├── output/                        # Generated metric exports (CSV/JSON)
├── logs/                          # Execution logs
├── run_metrics.py                # Main orchestration script
├── requirements.txt              # Python dependencies
├── .env.template                 # Environment configuration template
└── README.md                      # This file
```

---

## Setup Instructions

### 1. Prerequisites
- Python 3.8+
- Snowflake account with appropriate database/schema access
- Existing tables for: `CUSTOMERS`, `SUBSCRIPTIONS`, `TRANSACTIONS`, `USAGE_EVENTS`

### 2. Installation

```bash
# Clone or navigate to the project directory
cd snowflake-prod-fin

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

```bash
# Copy the environment template
cp .env.template .env

# Edit .env with your Snowflake credentials
# ⚠️ IMPORTANT: Add .env to .gitignore to avoid committing credentials!
```

**Required environment variables:**
- `SNOWFLAKE_USER`: Your Snowflake username
- `SNOWFLAKE_PASSWORD`: Your Snowflake password
- `SNOWFLAKE_ACCOUNT`: Your Snowflake account identifier
- `SNOWFLAKE_DATABASE`: Target database name
- `SNOWFLAKE_SCHEMA`: Target schema (default: PUBLIC)

**Optional configuration:**
- `CURRENT_MONTH`: Specific month to calculate (YYYY-MM), defaults to current month
- `LOOKBACK_MONTHS`: Historical data for trend analysis (default: 12)
- `OUTPUT_FORMAT`: Export format - csv or json (default: csv)
- `INCLUDE_JSON`: Also export to JSON format (default: true)

### 4. Database Schema Requirements

Your Snowflake database should contain these tables:

#### CUSTOMERS
```sql
CREATE TABLE CUSTOMERS (
    customer_id VARCHAR,
    acquisition_date DATE,
    acquisition_cost DECIMAL,
    acquisition_channel VARCHAR,
    status VARCHAR,
    PRIMARY KEY (customer_id)
);
```

#### SUBSCRIPTIONS
```sql
CREATE TABLE SUBSCRIPTIONS (
    subscription_id VARCHAR,
    customer_id VARCHAR,
    start_date DATE,
    end_date DATE,
    monthly_value DECIMAL,
    plan_type VARCHAR,
    status VARCHAR,
    PRIMARY KEY (subscription_id),
    FOREIGN KEY (customer_id) REFERENCES CUSTOMERS
);
```

#### TRANSACTIONS
```sql
CREATE TABLE TRANSACTIONS (
    transaction_id VARCHAR,
    customer_id VARCHAR,
    transaction_date DATE,
    transaction_amount DECIMAL,
    PRIMARY KEY (transaction_id),
    FOREIGN KEY (customer_id) REFERENCES CUSTOMERS
);
```

#### USAGE_EVENTS
```sql
CREATE TABLE USAGE_EVENTS (
    event_id VARCHAR,
    customer_id VARCHAR,
    event_date TIMESTAMP,
    feature_name VARCHAR,
    PRIMARY KEY (event_id),
    FOREIGN KEY (customer_id) REFERENCES CUSTOMERS
);
```

---

## Usage

### Run Monthly Metrics

```bash
python run_metrics.py
```

This will:
1. Connect to Snowflake
2. Calculate all metrics for the current month (or specified month)
3. Export results to CSV and JSON files
4. Generate a summary report and manifest
5. Log all operations to `logs/metrics_run.log`

### Output Files

After running, check the `output/` directory for:
- `saas_metrics_YYYY-MM_*.csv` - Metric data in CSV format
- `saas_metrics_YYYY-MM_*.json` - Metric data in JSON format
- `summary_YYYY-MM.csv` - Summary report in CSV
- `summary_YYYY-MM.json` - Summary report in JSON
- `manifest_*.json` - Export manifest with file listing

### Example Output

```json
{
  "run_date": "2024-03-30T10:30:00.123456",
  "target_period": "2024-03",
  "metrics_calculated": [
    "mrr", "arr", "growth_rate", "churn",
    "ltv", "cac", "payback_period",
    "dau", "mau", "feature_adoption",
    "cohort_retention", "cohort_revenue"
  ],
  "output_directory": "./output",
  "exported_files": {
    "mrr": { "csv": "saas_metrics_2024-03_mrr_*.csv" },
    "arr": { "csv": "saas_metrics_2024-03_arr_*.csv" },
    ...
  }
}
```

---

## Scheduling

### Option 1: Cron (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Add monthly run on the 1st at 9 AM
0 9 1 * * cd /path/to/snowflake-prod-fin && /path/to/venv/bin/python run_metrics.py

# Or with environment variables
0 9 1 * * cd /path/to/snowflake-prod-fin && source venv/bin/activate && python run_metrics.py >> logs/cron.log 2>&1
```

### Option 2: Python Scheduler (Cross-platform)

Create `schedule_metrics.py`:
```python
import schedule
import time
import os
os.system('python run_metrics.py')

schedule.every().month.do(lambda: os.system('python run_metrics.py'))

while True:
    schedule.run_pending()
    time.sleep(60)
```

### Option 3: Cloud Scheduling
- AWS Lambda + EventBridge
- Google Cloud Scheduler
- Azure Logic Apps
- Airflow/Prefect for orchestration

---

## Key Metrics Explained

### Revenue Metrics

**MRR (Monthly Recurring Revenue)**
- Sum of all active subscriptions' monthly value
- Indicates predictable monthly revenue

**ARR (Annual Recurring Revenue)**
- MRR × 12
- Annualized metric for board reporting

**Churn Rate**
- Percentage of customers lost in a period
- Formula: (Churned Customers / Starting Customers) × 100

**Growth Rate**
- Month-over-month ARR change
- Formula: ((Current ARR - Previous ARR) / Previous ARR) × 100

### Customer Economics

**LTV (Lifetime Value)**
- Total revenue expected from a customer
- Calculated as average or median across cohort

**CAC (Customer Acquisition Cost)**
- Total acquisition spend divided by new customers
- Includes marketing, sales, and onboarding costs

**CAC Payback Period**
- Months to recover acquisition cost from customer revenue
- Formula: CAC / Monthly Revenue per Customer
- Industry benchmark: < 12 months

### Usage Metrics

**DAU/MAU (Daily/Monthly Active Users)**
- Count of distinct customers using product in period
- Indicates engagement and stickiness

**Feature Adoption**
- Percentage of customers using specific features
- Identifies high-value and unused features

**Engagement Segments**
- Categorizes customers by activity level
- Identifies at-risk churners

---

## Customization

### Add Custom Metrics

1. Create a new method in the appropriate metrics class
2. Add SQL query to calculate metric
3. Return results as dictionary or list
4. Add to `all_metrics` dict in `run_metrics.py`

Example:
```python
@staticmethod
def calculate_custom_metric(connection):
    query = """SELECT ... FROM ..."""
    results = connection.execute_query_dict(query)
    return results
```

### Modify Table Names

Update `config/.env`:
```
TABLE_CUSTOMERS=MY_CUSTOM_CUSTOMERS_TABLE
TABLE_SUBSCRIPTIONS=MY_SUBSCRIPTIONS_TABLE
```

### Change Export Formats

In `run_metrics.py`:
```python
export_formats = ['json']  # Only JSON
# or
export_formats = ['csv', 'json']  # Both
```

---

## Troubleshooting

### Connection Error
- Verify Snowflake credentials in `.env`
- Check account identifier format (e.g., `xy12345.us-east-1`)
- Ensure warehouse is available and running

### Query Errors
- Verify table names match your schema
- Check column names in SELECT statements
- Review SQL syntax for Snowflake compatibility

### Missing Data
- Ensure tables are populated with test data
- Check date formats (YYYY-MM-DD)
- Verify subscription status values

### Export Issues
- Ensure `output/` directory is writable
- Check disk space for large exports
- Verify pandas installation: `pip install --upgrade pandas`

---

## Performance Tips

1. **Optimize Queries**: Add date filters to limit data scanned
2. **Warehouse Sizing**: Use appropriate warehouse size for query complexity
3. **Materialized Views**: Pre-calculate frequently used metrics
4. **Incremental Updates**: Modify queries to fetch only new data
5. **Caching**: Store previous results to avoid redundant calculations

---

## Contributing

To extend or improve this framework:
1. Follow existing code style and structure
2. Add docstrings to new functions
3. Test queries in Snowflake before committing
4. Update README for new metrics
5. Create example output files

---

## Security Best Practices

⚠️ **IMPORTANT**:
1. Never commit `.env` file - add to `.gitignore`
2. Use Snowflake key-pair authentication in production
3. Rotate credentials regularly
4. Limit database permissions to minimum needed
5. Encrypt sensitive data at rest and in transit
6. Audit access logs regularly

---

## Support & Resources

- [Snowflake Python Connector Docs](https://docs.snowflake.com/en/user-guide/python-connector.html)
- [SaaS Metrics Guide](https://www.opensaas.sh/blog/saas-metrics)
- [Retention Cohort Analysis](https://www.amplitude.com/blog/cohort-analysis)

---

## License

This project is for internal use by the Product Finance team.

---

## Changelog

### v1.0.0 (Initial Release)
- Revenue metrics (MRR, ARR, growth, churn)
- Customer economics (LTV, CAC, payback)
- Usage metrics (DAU, MAU, adoption)
- Cohort analysis (retention, revenue, expansion)
- CSV/JSON export
- Monthly automation support
