"""
SQL Warehouse Construction Module
Automatically designs schema and loads data into DuckDB.
"""
import pandas as pd
import duckdb
from typing import Dict, List, Any, Optional
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WarehouseConstructionEngine:
    """
    Constructs SQL warehouse from cleaned datasets.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.warehouse_config = config.get('warehouse', {})
        self.db_path = self.warehouse_config.get('db_file', './data/warehouse/data_warehouse.duckdb')
        self.schema_name = self.warehouse_config.get('schema_name', 'integrated')
        self.connection = None
        self.tables_created = []
    
    def connect(self):
        """
        Connect to DuckDB database.
        """
        # Ensure directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Connecting to DuckDB at: {self.db_path}")
        self.connection = duckdb.connect(self.db_path)
        
        # Create schema
        self.connection.execute(f"CREATE SCHEMA IF NOT EXISTS {self.schema_name}")
        logger.info(f"✓ Connected to warehouse")
    
    def disconnect(self):
        """
        Close database connection.
        """
        if self.connection:
            self.connection.close()
            logger.info("Disconnected from warehouse")
    
    def infer_sql_type(self, dtype: str, semantic_type: str = 'OTHER') -> str:
        """
        Infer SQL type from pandas dtype and semantic type.
        """
        dtype_str = str(dtype).lower()
        
        # Use semantic type for better type inference
        if semantic_type in ['DATE', 'DATETIME']:
            return 'TIMESTAMP'
        elif semantic_type == 'BOOLEAN':
            return 'BOOLEAN'
        elif semantic_type in ['NUMERIC_MEASURE', 'CURRENCY']:
            if 'int' in dtype_str:
                return 'BIGINT'
            return 'DOUBLE'
        elif semantic_type == 'ID':
            if 'int' in dtype_str:
                return 'BIGINT'
            return 'VARCHAR'
        elif semantic_type == 'CATEGORY':
            return 'VARCHAR'
        
        # Fall back to dtype-based inference
        if 'int' in dtype_str:
            return 'BIGINT'
        elif 'float' in dtype_str or 'double' in dtype_str:
            return 'DOUBLE'
        elif 'bool' in dtype_str:
            return 'BOOLEAN'
        elif 'datetime' in dtype_str or 'timestamp' in dtype_str:
            return 'TIMESTAMP'
        elif 'date' in dtype_str:
            return 'DATE'
        else:
            return 'VARCHAR'
    
    def generate_create_table_sql(
        self,
        table_name: str,
        df: pd.DataFrame,
        semantic_types: Dict[str, Any],
        primary_key: Optional[str] = None
    ) -> str:
        """
        Generate CREATE TABLE SQL statement.
        """
        columns_sql = []
        
        for column in df.columns:
            # Skip metadata columns
            if column.startswith('_source') or column.startswith('_ingestion'):
                continue
            
            dtype = df[column].dtype
            semantic_type = semantic_types.get(column, {}).get('semantic_type', 'OTHER')
            
            sql_type = self.infer_sql_type(dtype, semantic_type)
            
            # Clean column name for SQL
            clean_col = column.replace(' ', '_').replace('-', '_')
            
            columns_sql.append(f'  "{clean_col}" {sql_type}')
        
        # Add primary key if specified
        if primary_key:
            columns_sql.append(f'  PRIMARY KEY ("{primary_key}")')
        
        columns_str = ',\n'.join(columns_sql)
        
        sql = f"""
CREATE TABLE IF NOT EXISTS {self.schema_name}.{table_name} (
{columns_str}
)
"""
        return sql.strip()
    
    def load_table(
        self,
        table_name: str,
        df: pd.DataFrame,
        semantic_types: Dict[str, Any],
        primary_key: Optional[str] = None
    ) -> None:
        """
        Load a DataFrame into the warehouse as a table.
        """
        logger.info(f"Loading table: {table_name}")
        
        # Remove metadata columns
        data_columns = [col for col in df.columns 
                       if not col.startswith('_source') and not col.startswith('_ingestion')]
        df_load = df[data_columns].copy()
        
        # Create table
        create_sql = self.generate_create_table_sql(table_name, df_load, semantic_types, primary_key)
        
        try:
            self.connection.execute(create_sql)
            logger.info(f"  ✓ Table {table_name} created")
        except Exception as e:
            logger.error(f"  Error creating table {table_name}: {e}")
            raise
        
        # Insert data
        try:
            qualified_table = f"{self.schema_name}.{table_name}"
            self.connection.execute(f"DELETE FROM {qualified_table}")  # Clear existing data
            self.connection.register('temp_df', df_load)
            self.connection.execute(f"INSERT INTO {qualified_table} SELECT * FROM temp_df")
            self.connection.unregister('temp_df')
            
            row_count = self.connection.execute(f"SELECT COUNT(*) FROM {qualified_table}").fetchone()[0]
            logger.info(f"  ✓ Loaded {row_count} rows into {table_name}")
            
            self.tables_created.append(table_name)
            
        except Exception as e:
            logger.error(f"  Error loading data into {table_name}: {e}")
            raise
    
    def create_joined_views(self, join_suggestions: List[Dict[str, Any]]) -> None:
        """
        Create views for suggested joins.
        """
        if not join_suggestions:
            logger.info("No join suggestions to create views for")
            return
        
        logger.info(f"Creating {len(join_suggestions)} joined views...")
        
        for i, suggestion in enumerate(join_suggestions[:5], 1):  # Limit to first 5
            table1 = suggestion['table1']
            col1 = suggestion['column1']
            table2 = suggestion['table2']
            col2 = suggestion['column2']
            join_type = suggestion['join_type'].upper()
            
            view_name = f"joined_{table1}_{table2}_{i}"
            
            sql = f"""
CREATE OR REPLACE VIEW {self.schema_name}.{view_name} AS
SELECT *
FROM {self.schema_name}.{table1} t1
{join_type} JOIN {self.schema_name}.{table2} t2
  ON t1.{col1} = t2.{col2}
"""
            
            try:
                self.connection.execute(sql)
                logger.info(f"  ✓ Created view: {view_name}")
            except Exception as e:
                logger.error(f"  Error creating view {view_name}: {e}")
    
    def build_warehouse(
        self,
        datasets: Dict[str, pd.DataFrame],
        semantic_types: Dict[str, Any],
        profiles: Dict[str, Any],
        join_suggestions: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        """
        Build the complete warehouse.
        """
        self.connect()
        
        # Load each dataset as a table
        for dataset_name, df in datasets.items():
            ds_types = semantic_types.get(dataset_name, {})
            profile = profiles.get(dataset_name, {})
            
            # Try to identify primary key
            potential_keys = profile.get('potential_key_columns', [])
            primary_key = potential_keys[0] if potential_keys else None
            
            self.load_table(dataset_name, df, ds_types, primary_key)
        
        # Create joined views if suggestions provided
        if join_suggestions:
            self.create_joined_views(join_suggestions)
        
        logger.info(f"✓ Warehouse built successfully with {len(self.tables_created)} tables")
    
    def get_connection(self):
        """
        Get database connection for queries.
        """
        if not self.connection:
            self.connect()
        return self.connection
    
    def query(self, sql: str) -> pd.DataFrame:
        """
        Execute SQL query and return results as DataFrame.
        """
        if not self.connection:
            self.connect()
        
        return self.connection.execute(sql).df()
    
    def get_table_list(self) -> List[str]:
        """
        Get list of tables in the warehouse.
        """
        sql = f"""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = '{self.schema_name}'
        AND table_type = 'BASE TABLE'
        """
        
        result = self.query(sql)
        return result['table_name'].tolist()
    
    def get_table_info(self, table_name: str) -> pd.DataFrame:
        """
        Get schema information for a table.
        """
        sql = f"""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_schema = '{self.schema_name}'
        AND table_name = '{table_name}'
        ORDER BY ordinal_position
        """
        
        return self.query(sql)

