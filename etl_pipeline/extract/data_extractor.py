import pandas as pd
import logging
from typing import Optional, Dict, List, Tuple
from datetime import datetime, timedelta
import yaml
import os
from pathlib import Path
import sqlite3
from sqlalchemy import create_engine, text
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataExtractor:
    """
    Handles data extraction from multiple sources with incremental loading capability
    """
    
    def __init__(self, config_path: str = 'config.yaml'):
        """
        Initialize DataExtractor with configuration
        
        Args:
            config_path: Path to configuration file
        """
        self.config = self._load_config(config_path)
        self.last_extract_file = self.config.get('extract', {}).get('last_extract_file', 'last_extract.yaml')
        self.data_quality_log = []
        
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Configuration loaded from {config_path}")
            return config
        except FileNotFoundError:
            logger.warning(f"Config file {config_path} not found. Using default configuration.")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """Return default configuration"""
        return {
            'extract': {
                'source_type': 'csv',
                'csv_path': 'data/raw/',
                'db_connection': None,
                'incremental': True,
                'last_extract_file': 'last_extract.yaml'
            },
            'data_quality': {
                'required_columns': ['product_id', 'warehouse_id', 'quantity', 'timestamp'],
                'null_threshold': 0.05,
                'duplicate_check': True
            }
        }
    
    def extract(self) -> Dict[str, pd.DataFrame]:
        """
        Main extraction method - routes to appropriate extractor
        
        Returns:
            Dictionary of DataFrames containing extracted data
        """
        source_type = self.config['extract']['source_type']
        
        logger.info(f"Starting data extraction from {source_type}")
        
        if source_type == 'csv':
            data = self._extract_from_csv()
        elif source_type == 'database':
            data = self._extract_from_database()
        else:
            raise ValueError(f"Unsupported source type: {source_type}")
        
        # Apply data quality checks
        data = self._apply_data_quality_checks(data)
        
        # Update last extract timestamp
        self._update_last_extract_timestamp()
        
        logger.info(f"Data extraction completed. Tables extracted: {list(data.keys())}")
        return data
    
    def _extract_from_csv(self) -> Dict[str, pd.DataFrame]:
        """
        Extract data from CSV files
        
        Returns:
            Dictionary of DataFrames
        """
        csv_path = Path(self.config['extract']['csv_path'])
        data = {}
        
        # Define expected CSV files and their purposes
        file_mappings = {
            'inventory.csv': 'inventory',
            'movements.csv': 'movements',
            'warehouses.csv': 'warehouses',
            'products.csv': 'products',
            'stock_transactions.csv': 'transactions'
        }
        
        for filename, table_name in file_mappings.items():
            file_path = csv_path / filename
            
            if not file_path.exists():
                logger.warning(f"File {filename} not found at {file_path}")
                continue
            
            try:
                # Read CSV with proper data types
                df = pd.read_csv(file_path)
                
                # Apply incremental load if enabled
                if self.config['extract']['incremental'] and 'timestamp' in df.columns:
                    last_extract = self._get_last_extract_timestamp(table_name)
                    if last_extract:
                        df['timestamp'] = pd.to_datetime(df['timestamp'])
                        original_count = len(df)
                        df = df[df['timestamp'] > last_extract]
                        logger.info(f"Incremental load for {table_name}: {len(df)} new records out of {original_count}")
                
                data[table_name] = df
                logger.info(f"Loaded {len(df)} records from {filename}")
                
            except Exception as e:
                logger.error(f"Error reading {filename}: {str(e)}")
                raise
        
        return data
    
    def _extract_from_database(self) -> Dict[str, pd.DataFrame]:
        """
        Extract data from database with incremental load support
        
        Returns:
            Dictionary of DataFrames
        """
        db_config = self.config['extract']['db_connection']
        
        if not db_config:
            raise ValueError("Database connection configuration not found")
        
        # Create database engine
        connection_string = self._build_connection_string(db_config)
        engine = create_engine(connection_string)
        
        data = {}
        tables = ['inventory', 'movements', 'warehouses', 'products', 'transactions']
        
        try:
            for table_name in tables:
                query = self._build_incremental_query(table_name)
                
                logger.info(f"Executing query for {table_name}")
                df = pd.read_sql(query, engine)
                
                data[table_name] = df
                logger.info(f"Extracted {len(df)} records from {table_name}")
                
        except Exception as e:
            logger.error(f"Database extraction error: {str(e)}")
            raise
        finally:
            engine.dispose()
        
        return data
    
    def _build_connection_string(self, db_config: Dict) -> str:
        """Build database connection string"""
        db_type = db_config.get('type', 'postgresql')
        user = db_config.get('user')
        password = db_config.get('password')
        host = db_config.get('host', 'localhost')
        port = db_config.get('port', 5432)
        database = db_config.get('database')
        
        if db_type == 'postgresql':
            return f"postgresql://{user}:{password}@{host}:{port}/{database}"
        elif db_type == 'mysql':
            return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        elif db_type == 'sqlite':
            return f"sqlite:///{database}"
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
    
    def _build_incremental_query(self, table_name: str) -> str:
        """
        Build SQL query with incremental load logic
        
        Args:
            table_name: Name of the table
            
        Returns:
            SQL query string
        """
        base_query = f"SELECT * FROM {table_name}"
        
        if not self.config['extract']['incremental']:
            return base_query
        
        last_extract = self._get_last_extract_timestamp(table_name)
        
        if last_extract:
            # Assume tables have a 'updated_at' or 'timestamp' column
            timestamp_col = 'updated_at' if table_name in ['inventory', 'products'] else 'timestamp'
            return f"{base_query} WHERE {timestamp_col} > '{last_extract}'"
        
        return base_query
    
    def _get_last_extract_timestamp(self, table_name: str) -> Optional[datetime]:
        """
        Get last extraction timestamp for a table
        
        Args:
            table_name: Name of the table
            
        Returns:
            Last extraction timestamp or None
        """
        try:
            if os.path.exists(self.last_extract_file):
                with open(self.last_extract_file, 'r') as f:
                    last_extracts = yaml.safe_load(f) or {}
                    
                if table_name in last_extracts:
                    return datetime.fromisoformat(last_extracts[table_name])
        except Exception as e:
            logger.warning(f"Could not read last extract timestamp: {str(e)}")
        
        return None
    
    def _update_last_extract_timestamp(self):
        """Update last extraction timestamp file"""
        try:
            timestamp = datetime.now().isoformat()
            
            # Load existing timestamps
            last_extracts = {}
            if os.path.exists(self.last_extract_file):
                with open(self.last_extract_file, 'r') as f:
                    last_extracts = yaml.safe_load(f) or {}
            
            # Update with current timestamp
            tables = ['inventory', 'movements', 'warehouses', 'products', 'transactions']
            for table in tables:
                last_extracts[table] = timestamp
            
            # Save updated timestamps
            with open(self.last_extract_file, 'w') as f:
                yaml.dump(last_extracts, f)
                
            logger.info(f"Updated last extract timestamp: {timestamp}")
            
        except Exception as e:
            logger.error(f"Failed to update last extract timestamp: {str(e)}")
    
    def _apply_data_quality_checks(self, data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """
        Apply data quality checks to extracted data
        
        Args:
            data: Dictionary of DataFrames
            
        Returns:
            Cleaned dictionary of DataFrames
        """
        logger.info("Starting data quality checks")
        
        dq_config = self.config.get('data_quality', {})
        
        for table_name, df in data.items():
            logger.info(f"Checking data quality for {table_name}")
            
            # Check for required columns
            df = self._check_required_columns(df, table_name, dq_config)
            
            # Check for null values
            df = self._check_null_values(df, table_name, dq_config)
            
            # Check for duplicates
            if dq_config.get('duplicate_check', True):
                df = self._remove_duplicates(df, table_name)
            
            # Data type validation
            df = self._validate_data_types(df, table_name)
            
            # Business rule validation
            df = self._validate_business_rules(df, table_name)
            
            data[table_name] = df
        
        # Log data quality issues
        self._log_data_quality_issues()
        
        return data
    
    def _check_required_columns(self, df: pd.DataFrame, table_name: str, dq_config: Dict) -> pd.DataFrame:
        """Check if required columns exist"""
        required_cols = dq_config.get('required_columns', [])
        
        if table_name == 'inventory':
            required_cols = ['product_id', 'warehouse_id', 'quantity', 'updated_at']
        elif table_name == 'movements':
            required_cols = ['movement_id', 'product_id', 'warehouse_id', 'quantity', 'timestamp']
        
        missing_cols = set(required_cols) - set(df.columns)
        
        if missing_cols:
            self.data_quality_log.append({
                'table': table_name,
                'issue': 'missing_columns',
                'details': f"Missing columns: {missing_cols}",
                'severity': 'high'
            })
            logger.warning(f"Missing required columns in {table_name}: {missing_cols}")
        
        return df
    
    def _check_null_values(self, df: pd.DataFrame, table_name: str, dq_config: Dict) -> pd.DataFrame:
        """Check and handle null values"""
        null_threshold = dq_config.get('null_threshold', 0.05)
        
        null_percentages = df.isnull().sum() / len(df)
        high_null_cols = null_percentages[null_percentages > null_threshold]
        
        if not high_null_cols.empty:
            self.data_quality_log.append({
                'table': table_name,
                'issue': 'high_null_percentage',
                'details': high_null_cols.to_dict(),
                'severity': 'medium'
            })
            logger.warning(f"High null percentage in {table_name}: {high_null_cols.to_dict()}")
        
        return df
    
    def _remove_duplicates(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """Remove duplicate records"""
        original_count = len(df)
        df = df.drop_duplicates()
        duplicates_removed = original_count - len(df)
        
        if duplicates_removed > 0:
            self.data_quality_log.append({
                'table': table_name,
                'issue': 'duplicates',
                'details': f"Removed {duplicates_removed} duplicate records",
                'severity': 'low'
            })
            logger.info(f"Removed {duplicates_removed} duplicates from {table_name}")
        
        return df
    
    def _validate_data_types(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """Validate and convert data types"""
        try:
            if table_name in ['inventory', 'movements', 'transactions']:
                # Convert numeric columns
                numeric_cols = ['quantity', 'price', 'value', 'cost']
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                
                # Convert datetime columns
                date_cols = ['timestamp', 'updated_at', 'created_at', 'transaction_date']
                for col in date_cols:
                    if col in df.columns:
                        df[col] = pd.to_datetime(df[col], errors='coerce')
                
                # Convert ID columns to string
                id_cols = [col for col in df.columns if col.endswith('_id')]
                for col in id_cols:
                    df[col] = df[col].astype(str)
                    
        except Exception as e:
            logger.error(f"Data type conversion error in {table_name}: {str(e)}")
        
        return df
    
    def _validate_business_rules(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """Validate business rules"""
        if table_name == 'inventory' and 'quantity' in df.columns:
            # Check for negative quantities
            negative_qty = df[df['quantity'] < 0]
            if not negative_qty.empty:
                self.data_quality_log.append({
                    'table': table_name,
                    'issue': 'negative_quantity',
                    'details': f"Found {len(negative_qty)} records with negative quantity",
                    'severity': 'high'
                })
                logger.warning(f"Found {len(negative_qty)} records with negative quantity in {table_name}")
        
        if table_name == 'movements' and 'quantity' in df.columns:
            # Check for zero quantity movements
            zero_qty = df[df['quantity'] == 0]
            if not zero_qty.empty:
                self.data_quality_log.append({
                    'table': table_name,
                    'issue': 'zero_quantity_movement',
                    'details': f"Found {len(zero_qty)} movements with zero quantity",
                    'severity': 'medium'
                })
        
        return df
    
    def _log_data_quality_issues(self):
        """Log all data quality issues to file"""
        if self.data_quality_log:
            log_file = 'logs/data_quality_log.yaml'
            os.makedirs('logs', exist_ok=True)
            
            try:
                with open(log_file, 'w') as f:
                    yaml.dump({
                        'timestamp': datetime.now().isoformat(),
                        'issues': self.data_quality_log
                    }, f)
                logger.info(f"Data quality log saved to {log_file}")
            except Exception as e:
                logger.error(f"Failed to save data quality log: {str(e)}")
    
    def get_extraction_summary(self) -> Dict:
        """
        Get summary of the extraction process
        
        Returns:
            Dictionary containing extraction statistics
        """
        summary = {
            'timestamp': datetime.now().isoformat(),
            'data_quality_issues': len(self.data_quality_log),
            'issues': self.data_quality_log
        }
        
        return summary


if __name__ == "__main__":
    # Example usage
    extractor = DataExtractor('config.yaml')
    
    try:
        # Extract data
        data = extractor.extract()
        
        # Print summary
        for table_name, df in data.items():
            print(f"\n{table_name}: {len(df)} records")
            print(df.head())
        
        # Get extraction summary
        summary = extractor.get_extraction_summary()
        print(f"\nExtraction Summary:")
        print(f"Data Quality Issues: {summary['data_quality_issues']}")
        
    except Exception as e:
        logger.error(f"Extraction failed: {str(e)}")
        raise