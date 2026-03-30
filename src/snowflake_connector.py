"""
Snowflake database connection and query execution module.
"""

import logging
import snowflake.connector
from config.config import SNOWFLAKE_CONFIG

logger = logging.getLogger(__name__)


class SnowflakeConnection:
    """Manages Snowflake database connections and queries."""
    
    def __init__(self):
        self.connection = None
        self.connect()
    
    def connect(self):
        """Establish connection to Snowflake."""
        try:
            self.connection = snowflake.connector.connect(
                user=SNOWFLAKE_CONFIG['user'],
                password=SNOWFLAKE_CONFIG['password'],
                account=SNOWFLAKE_CONFIG['account'],
                warehouse=SNOWFLAKE_CONFIG['warehouse'],
                database=SNOWFLAKE_CONFIG['database'],
                schema=SNOWFLAKE_CONFIG['schema'],
            )
            logger.info("Successfully connected to Snowflake")
        except Exception as e:
            logger.error(f"Failed to connect to Snowflake: {e}")
            raise
    
    def execute_query(self, query):
        """Execute a SQL query and return results."""
        try:
            cursor = self.connection.cursor()
            cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            return results
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise
    
    def execute_query_dict(self, query):
        """Execute a SQL query and return results as list of dicts."""
        try:
            cursor = self.connection.cursor()
            cursor.execute(query)
            # Get column names
            columns = [desc[0] for desc in cursor.description]
            # Fetch all results and convert to list of dicts
            results = cursor.fetchall()
            cursor.close()
            return [dict(zip(columns, row)) for row in results]
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise
    
    def close(self):
        """Close the database connection."""
        if self.connection:
            self.connection.close()
            logger.info("Snowflake connection closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
