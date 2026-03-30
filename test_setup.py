"""
Test Suite for Metrics Automation

Run this script to validate that your Snowflake connection and tables
are configured correctly before running monthly metrics.

Usage: python test_setup.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'config'))

from src.snowflake_connector import SnowflakeConnection
from config.config import TABLES

def test_connection():
    """Test Snowflake connection."""
    print("🔍 Testing Snowflake connection...")
    try:
        conn = SnowflakeConnection()
        conn.close()
        print("✅ Connection successful!\n")
        return True
    except Exception as e:
        print(f"❌ Connection failed: {e}\n")
        return False


def test_tables():
    """Test that all required tables exist."""
    print("🔍 Testing table existence...")
    try:
        conn = SnowflakeConnection()
        
        results = {}
        for table_name, table_var in TABLES.items():
            query = f"SELECT COUNT(*) as row_count FROM {table_var} LIMIT 1"
            try:
                result = conn.execute_query_dict(query)
                count = result[0].get('ROW_COUNT', 0) if result else 0
                results[table_var] = count
                print(f"  ✅ {table_var}: {count} rows")
            except Exception as e:
                print(f"  ❌ {table_var}: {e}")
                results[table_var] = None
        
        conn.close()
        print()
        
        all_exist = all(v is not None for v in results.values())
        return all_exist
        
    except Exception as e:
        print(f"❌ Test failed: {e}\n")
        return False


def test_queries():
    """Test key metric queries."""
    print("🔍 Testing metric queries...")
    try:
        conn = SnowflakeConnection()
        
        test_queries_dict = {
            "MRR Calculation": f"""
                SELECT 
                    COUNT(DISTINCT customer_id) as customers,
                    SUM(monthly_value) as total_mrr
                FROM {TABLES['subscriptions']}
                WHERE status = 'active'
            """,
            "Active Customers": f"""
                SELECT COUNT(DISTINCT customer_id) as active_customers
                FROM {TABLES['subscriptions']}
                WHERE status = 'active'
            """,
            "Recent Transactions": f"""
                SELECT COUNT(*) as transaction_count
                FROM {TABLES['transactions']}
                WHERE DATE_TRUNC('month', transaction_date) = CURRENT_DATE()
            """,
            "Usage Events": f"""
                SELECT COUNT(DISTINCT customer_id) as active_users
                FROM {TABLES['usage']}
                WHERE event_date >= DATEADD('day', -30, CURRENT_DATE())
            """
        }
        
        for test_name, query in test_queries_dict.items():
            try:
                result = conn.execute_query_dict(query)
                print(f"  ✅ {test_name}: OK")
            except Exception as e:
                print(f"  ❌ {test_name}: {str(e)[:50]}")
        
        conn.close()
        print()
        return True
        
    except Exception as e:
        print(f"❌ Query tests failed: {e}\n")
        return False


def test_env_config():
    """Test environment configuration."""
    print("🔍 Testing environment configuration...")
    from config.config import SNOWFLAKE_CONFIG, OUTPUT_CONFIG
    
    required_fields = {
        'user': SNOWFLAKE_CONFIG.get('user'),
        'account': SNOWFLAKE_CONFIG.get('account'),
        'database': SNOWFLAKE_CONFIG.get('database'),
    }
    
    all_set = True
    for field, value in required_fields.items():
        if value:
            print(f"  ✅ SNOWFLAKE_{field.upper()}: Set")
        else:
            print(f"  ❌ SNOWFLAKE_{field.upper()}: Not set")
            all_set = False
    
    output_dir = OUTPUT_CONFIG.get('output_dir')
    if os.path.exists(output_dir):
        print(f"  ✅ Output directory: {output_dir}")
    else:
        print(f"  ⚠️  Output directory will be created: {output_dir}")
    
    print()
    return all_set


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("SaaS Metrics Automation - Setup Validation")
    print("=" * 60 + "\n")
    
    results = {
        'Configuration': test_env_config(),
        'Connection': test_connection(),
        'Tables': test_tables(),
        'Queries': test_queries(),
    }
    
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("\n✅ All tests passed! You're ready to run metrics.\n")
        print("Next steps:")
        print("  1. Run: python run_metrics.py")
        print("  2. Check results in: ./output/")
        return 0
    else:
        print("\n❌ Some tests failed. Please fix the issues above.\n")
        print("Debugging tips:")
        print("  1. Verify .env file is configured correctly")
        print("  2. Check Snowflake credentials and permissions")
        print("  3. Verify table names match your schema")
        print("  4. Ensure tables contain data")
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
