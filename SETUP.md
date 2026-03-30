"""
Database Setup Guide

This file contains SQL scripts to initialize your Snowflake database
with the required tables and sample data for the metrics automation.

IMPORTANT: Customize table names and columns to match your actual schema.
"""

# ============================================================================
# SCHEMA CREATION SCRIPTS
# ============================================================================

"""
Run these SQL commands in your Snowflake account to create the required tables.
"""

-- Create CUSTOMERS table
CREATE TABLE IF NOT EXISTS CUSTOMERS (
    customer_id VARCHAR(50) PRIMARY KEY,
    company_name VARCHAR(255),
    acquisition_date DATE NOT NULL,
    acquisition_cost DECIMAL(10, 2),
    acquisition_channel VARCHAR(50),
    status VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create SUBSCRIPTIONS table
CREATE TABLE IF NOT EXISTS SUBSCRIPTIONS (
    subscription_id VARCHAR(50) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    plan_name VARCHAR(100),
    plan_type VARCHAR(20), -- 'monthly', 'annual'
    start_date DATE NOT NULL,
    end_date DATE,
    monthly_value DECIMAL(10, 2) NOT NULL,
    status VARCHAR(20), -- 'active', 'cancelled', 'paused'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES CUSTOMERS(customer_id)
);

-- Create TRANSACTIONS table
CREATE TABLE IF NOT EXISTS TRANSACTIONS (
    transaction_id VARCHAR(50) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    subscription_id VARCHAR(50),
    transaction_date DATE NOT NULL,
    transaction_type VARCHAR(50), -- 'subscription', 'addon', 'refund'
    transaction_amount DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES CUSTOMERS(customer_id),
    FOREIGN KEY (subscription_id) REFERENCES SUBSCRIPTIONS(subscription_id)
);

-- Create USAGE_EVENTS table
CREATE TABLE IF NOT EXISTS USAGE_EVENTS (
    event_id VARCHAR(50) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    event_date TIMESTAMP NOT NULL,
    feature_name VARCHAR(100),
    event_type VARCHAR(50), -- 'view', 'click', 'create', 'export', etc.
    additional_data VARIANT, -- JSON data for flexibility
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES CUSTOMERS(customer_id)
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_subscriptions_customer_date 
    ON SUBSCRIPTIONS(customer_id, start_date);
    
CREATE INDEX IF NOT EXISTS idx_transactions_customer_date 
    ON TRANSACTIONS(customer_id, transaction_date);
    
CREATE INDEX IF NOT EXISTS idx_usage_events_customer_date 
    ON USAGE_EVENTS(customer_id, event_date);


# ============================================================================
# SAMPLE DATA INSERTION
# ============================================================================

"""
Uncomment and run to insert sample data for testing.
"""

-- Sample customers
INSERT INTO CUSTOMERS (customer_id, company_name, acquisition_date, acquisition_cost, acquisition_channel, status)
VALUES
    ('CUST001', 'Tech Startup Inc', '2024-01-15', 500.00, 'direct_sales', 'active'),
    ('CUST002', 'Enterprise Corp', '2024-01-20', 1000.00, 'partner', 'active'),
    ('CUST003', 'Mid-Market LLC', '2024-02-01', 300.00, 'inbound', 'active'),
    ('CUST004', 'Scale-Up Labs', '2024-02-10', 750.00, 'direct_sales', 'cancelled'),
    ('CUST005', 'Growth Co', '2024-03-01', 400.00, 'inbound', 'active');

-- Sample subscriptions
INSERT INTO SUBSCRIPTIONS (subscription_id, customer_id, plan_name, plan_type, start_date, end_date, monthly_value, status)
VALUES
    ('SUB001', 'CUST001', 'Pro', 'monthly', '2024-01-15', NULL, 99.00, 'active'),
    ('SUB002', 'CUST002', 'Enterprise', 'annual', '2024-01-20', NULL, 5000.00, 'active'),
    ('SUB003', 'CUST003', 'Standard', 'monthly', '2024-02-01', NULL, 199.00, 'active'),
    ('SUB004', 'CUST004', 'Pro', 'monthly', '2024-02-10', '2024-03-10', 99.00, 'cancelled'),
    ('SUB005', 'CUST005', 'Standard', 'monthly', '2024-03-01', NULL, 199.00, 'active'),
    ('SUB006', 'CUST001', 'Standard Add-on', 'monthly', '2024-02-01', NULL, 49.00, 'active');

-- Sample transactions
INSERT INTO TRANSACTIONS (transaction_id, customer_id, subscription_id, transaction_date, transaction_type, transaction_amount)
VALUES
    ('TXN001', 'CUST001', 'SUB001', '2024-01-15', 'subscription', 99.00),
    ('TXN002', 'CUST001', 'SUB001', '2024-02-15', 'subscription', 99.00),
    ('TXN003', 'CUST001', 'SUB006', '2024-02-01', 'addon', 49.00),
    ('TXN004', 'CUST002', 'SUB002', '2024-01-20', 'subscription', 5000.00),
    ('TXN005', 'CUST002', 'SUB002', '2024-02-20', 'subscription', 5000.00),
    ('TXN006', 'CUST003', 'SUB003', '2024-02-01', 'subscription', 199.00),
    ('TXN007', 'CUST003', 'SUB003', '2024-03-01', 'subscription', 199.00),
    ('TXN008', 'CUST004', 'SUB004', '2024-02-10', 'subscription', 99.00),
    ('TXN009', 'CUST004', 'SUB004', '2024-03-10', 'refund', -99.00),
    ('TXN010', 'CUST005', 'SUB005', '2024-03-01', 'subscription', 199.00);

-- Sample usage events
INSERT INTO USAGE_EVENTS (event_id, customer_id, event_date, feature_name, event_type, additional_data)
VALUES
    ('EVT001', 'CUST001', '2024-03-25 09:15:00', 'dashboard', 'view', {'session_duration_minutes': 30}),
    ('EVT002', 'CUST001', '2024-03-25 09:30:00', 'export', 'click', {'export_format': 'csv', 'rows': 1000}),
    ('EVT003', 'CUST001', '2024-03-25 10:00:00', 'report_builder', 'create', {'report_type': 'monthly'}),
    ('EVT004', 'CUST002', '2024-03-25 14:00:00', 'api_usage', 'view', {'api_calls': 500}),
    ('EVT005', 'CUST002', '2024-03-25 14:30:00', 'dashboard', 'view', {'session_duration_minutes': 45}),
    ('EVT006', 'CUST003', '2024-03-26 08:00:00', 'dashboard', 'view', {'session_duration_minutes': 15}),
    ('EVT007', 'CUST005', '2024-03-26 11:00:00', 'onboarding', 'view', {'step': 3}),
    ('EVT008', 'CUST005', '2024-03-26 11:30:00', 'dashboard', 'view', {'session_duration_minutes': 20});


# ============================================================================
# HELPFUL QUERIES FOR VERIFICATION
# ============================================================================

-- Verify customer count
SELECT COUNT(*) as customer_count FROM CUSTOMERS;

-- Verify active subscriptions
SELECT COUNT(*) as active_subscriptions FROM SUBSCRIPTIONS WHERE status = 'active';

-- Check total MRR
SELECT SUM(monthly_value) as total_mrr FROM SUBSCRIPTIONS WHERE status = 'active';

-- Check active users in last 30 days
SELECT COUNT(DISTINCT customer_id) as active_users_30d FROM USAGE_EVENTS
WHERE event_date >= DATEADD('day', -30, CURRENT_DATE());

-- View recent transactions
SELECT * FROM TRANSACTIONS ORDER BY transaction_date DESC LIMIT 10;

# ============================================================================
# NOTES FOR CUSTOMIZATION
# ============================================================================

/*
1. COLUMN NAMES: Update metrics modules if your columns have different names
   Example: If you use "total_monthly_value" instead of "monthly_value", 
   update all queries accordingly.

2. TABLE NAMES: If your tables have different names, update config/.env:
   - TABLE_CUSTOMERS
   - TABLE_SUBSCRIPTIONS
   - TABLE_TRANSACTIONS
   - TABLE_USAGE

3. FILTERS: Add WHERE clauses to exclude test customers or specific segments
   Example: WHERE status != 'test_customer'

4. GRANULARITY: Adjust time periods based on your business needs
   - Daily, weekly, or monthly calculations
   - Different lookback windows

5. ADDITIONAL FIELDS: Add custom fields to USAGE_EVENTS using VARIANT for JSON data
   - This allows flexible event tracking without schema changes

*/
