"""
Data Loader Module
Handles loading transformed data to various destinations:
- Summary tables/materialized views
- Parquet files
- CSV exports
- Database tables
"""

import pandas as pd
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List
import yaml
from sqlalchemy import create_engine, text
import warnings

warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


class DataLoader:
    """
    Load transformed data to various destinations
    """
    
    def __init__(self, config: Dict):
        """
        Initialize Data Loader
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.load_config = config.get('load', {})
        
        # Output directories
        self.output_dir = Path(self.load_config.get('output_dir', 'data/output'))
        self.parquet_dir = self.output_dir / 'parquet'
        self.csv_dir = self.output_dir / 'csv'
        self.summary_dir = self.output_dir / 'summary'
        
        # Create directories
        self._create_directories()
        
        # Database connection
        self.db_engine = None
        
        logger.info("Data Loader initialized")
    
    def _create_directories(self):
        """Create output directories if they don't exist"""
        for directory in [self.output_dir, self.parquet_dir, self.csv_dir, self.summary_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directories created at {self.output_dir}")
    
    def create_summary_tables(self, data: Dict[str, pd.DataFrame]) -> Dict[str, str]:
        """
        Create summary tables from transformed data
        
        Args:
            data: Dictionary of transformed DataFrames
            
        Returns:
            Dictionary mapping table names to file paths
        """
        logger.info("Creating summary tables")
        
        summary_files = {}
        
        try:
            for table_name, df in data.items():
                if df.empty:
                    logger.warning(f"Skipping empty table: {table_name}")
                    continue
                
                # Create summary based on table type
                if 'inventory_metrics' in table_name:
                    summary = self._create_inventory_summary(df)
                elif 'movement_analytics' in table_name:
                    summary = self._create_movement_summary(df)
                elif 'warehouse_performance' in table_name:
                    summary = self._create_warehouse_summary(df)
                elif 'financial_metrics' in table_name:
                    summary = self._create_financial_summary(df)
                else:
                    summary = self._create_generic_summary(df)
                
                # Save summary
                summary_file = self.summary_dir / f"{table_name}_summary_{datetime.now().strftime('%Y%m%d')}.parquet"
                summary.to_parquet(summary_file, index=False)
                summary_files[table_name] = str(summary_file)
                
                logger.info(f"Created summary for {table_name}: {len(summary)} records")
            
            # Create overall summary
            overall_summary = self._create_overall_summary(data)
            overall_file = self.summary_dir / f"overall_summary_{datetime.now().strftime('%Y%m%d')}.parquet"
            overall_summary.to_parquet(overall_file, index=False)
            summary_files['overall'] = str(overall_file)
            
            logger.info(f"Summary tables created: {len(summary_files)} files")
            return summary_files
            
        except Exception as e:
            logger.error(f"Error creating summary tables: {str(e)}")
            raise
    
    def _create_inventory_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create inventory metrics summary"""
        summary_cols = [
            'product_id', 'stock_turnover_ratio', 'days_on_hand', 
            'stock_status', 'is_dead_stock', 'reorder_needed', 
            'utilization_rate_pct', 'calculation_date'
        ]
        
        available_cols = [col for col in summary_cols if col in df.columns]
        return df[available_cols].copy() if available_cols else df.copy()
    
    def _create_movement_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create movement analytics summary"""
        summary_cols = [
            'product_id', 'avg_daily_quantity', 'movement_volatility',
            'peak_day_of_week', 'overall_trend', 'forecast_next_month',
            'calculation_date'
        ]
        
        available_cols = [col for col in summary_cols if col in df.columns]
        return df[available_cols].copy() if available_cols else df.copy()
    
    def _create_warehouse_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create warehouse performance summary"""
        summary_cols = [
            'warehouse_id', 'utilization_rate_pct', 'efficiency_score',
            'balance_status', 'performance_grade', 'calculation_date'
        ]
        
        available_cols = [col for col in summary_cols if col in df.columns]
        return df[available_cols].copy() if available_cols else df.copy()
    
    def _create_financial_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create financial metrics summary"""
        summary_cols = [
            'product_id', 'inventory_cost_value', 'abc_class',
            'annual_holding_cost', 'roi_pct', 'stockout_risk',
            'calculation_date'
        ]
        
        available_cols = [col for col in summary_cols if col in df.columns]
        return df[available_cols].copy() if available_cols else df.copy()
    
    def _create_generic_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create generic summary for unknown table types"""
        # Take first 10 columns or all if less than 10
        n_cols = min(10, len(df.columns))
        return df.iloc[:, :n_cols].copy()
    
    def _create_overall_summary(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Create overall summary statistics"""
        summary_stats = []
        
        for table_name, df in data.items():
            if df.empty:
                continue
            
            stats = {
                'table_name': table_name,
                'record_count': len(df),
                'column_count': len(df.columns),
                'memory_usage_mb': df.memory_usage(deep=True).sum() / 1024 / 1024,
                'created_at': datetime.now()
            }
            
            # Add table-specific stats
            if 'product_id' in df.columns:
                stats['unique_products'] = df['product_id'].nunique()
            
            if 'warehouse_id' in df.columns:
                stats['unique_warehouses'] = df['warehouse_id'].nunique()
            
            summary_stats.append(stats)
        
        return pd.DataFrame(summary_stats)
    
    def export_to_parquet(self, data: Dict[str, pd.DataFrame]) -> Dict[str, str]:
        """
        Export data to Parquet format
        
        Args:
            data: Dictionary of DataFrames to export
            
        Returns:
            Dictionary mapping table names to file paths
        """
        logger.info("Exporting to Parquet format")
        
        parquet_files = {}
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        try:
            for table_name, df in data.items():
                if df.empty:
                    logger.warning(f"Skipping empty table: {table_name}")
                    continue
                
                # Create filename with timestamp
                filename = f"{table_name}_{timestamp}.parquet"
                filepath = self.parquet_dir / filename
                
                # Export to parquet with compression
                df.to_parquet(
                    filepath,
                    engine='pyarrow',
                    compression='snappy',
                    index=False
                )
                
                parquet_files[table_name] = str(filepath)
                logger.info(f"Exported {table_name} to Parquet: {len(df)} records, {filepath.stat().st_size / 1024 / 1024:.2f} MB")
            
            logger.info(f"Parquet export completed: {len(parquet_files)} files")
            return parquet_files
            
        except Exception as e:
            logger.error(f"Error exporting to Parquet: {str(e)}")
            raise
    
    def export_to_csv(self, data: Dict[str, pd.DataFrame]) -> Dict[str, str]:
        """
        Export data to CSV format
        
        Args:
            data: Dictionary of DataFrames to export
            
        Returns:
            Dictionary mapping table names to file paths
        """
        logger.info("Exporting to CSV format")
        
        csv_files = {}
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        try:
            for table_name, df in data.items():
                if df.empty:
                    logger.warning(f"Skipping empty table: {table_name}")
                    continue
                
                # Create filename with timestamp
                filename = f"{table_name}_{timestamp}.csv"
                filepath = self.csv_dir / filename
                
                # Export to CSV
                df.to_csv(
                    filepath,
                    index=False,
                    encoding='utf-8'
                )
                
                csv_files[table_name] = str(filepath)
                logger.info(f"Exported {table_name} to CSV: {len(df)} records")
            
            logger.info(f"CSV export completed: {len(csv_files)} files")
            return csv_files
            
        except Exception as e:
            logger.error(f"Error exporting to CSV: {str(e)}")
            raise
    
    def load_to_database(self, data: Dict[str, pd.DataFrame]) -> Dict[str, int]:
        """
        Load data to database
        
        Args:
            data: Dictionary of DataFrames to load
            
        Returns:
            Dictionary mapping table names to number of records loaded
        """
        logger.info("Loading data to database")
        
        load_results = {}
        
        try:
            # Get database configuration
            db_config = self.load_config.get('database', {})
            
            if not db_config:
                logger.warning("No database configuration found")
                return load_results
            
            # Create database engine if not exists
            if self.db_engine is None:
                connection_string = self._build_connection_string(db_config)
                self.db_engine = create_engine(connection_string)
                logger.info("Database connection established")
            
            # Load each table
            for table_name, df in data.items():
                if df.empty:
                    logger.warning(f"Skipping empty table: {table_name}")
                    continue
                
                try:
                    # Determine load strategy
                    if_exists = db_config.get('if_exists', 'replace')
                    
                    # Convert datetime columns to ensure compatibility
                    for col in df.select_dtypes(include=['datetime64']).columns:
                        df[col] = pd.to_datetime(df[col])
                    
                    # Load to database
                    df.to_sql(
                        name=table_name,
                        con=self.db_engine,
                        if_exists=if_exists,
                        index=False,
                        chunksize=1000,
                        method='multi'
                    )
                    
                    load_results[table_name] = len(df)
                    logger.info(f"Loaded {table_name} to database: {len(df)} records")
                    
                except Exception as e:
                    logger.error(f"Error loading {table_name} to database: {str(e)}")
                    load_results[table_name] = 0
            
            logger.info(f"Database load completed: {len(load_results)} tables")
            return load_results
            
        except Exception as e:
            logger.error(f"Error loading to database: {str(e)}")
            raise
        finally:
            if self.db_engine:
                self.db_engine.dispose()
    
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
    
    def create_indexes(self, table_names: List[str]):
        """
        Create indexes on loaded tables for better query performance
        
        Args:
            table_names: List of table names to create indexes on
        """
        logger.info("Creating database indexes")
        
        try:
            if self.db_engine is None:
                logger.warning("No database connection available")
                return
            
            with self.db_engine.connect() as conn:
                for table_name in table_names:
                    # Create index on product_id if exists
                    if 'product_id' in table_name or 'inventory' in table_name or 'movement' in table_name:
                        try:
                            index_name = f"idx_{table_name}_product_id"
                            sql = f"CREATE INDEX IF NOT EXISTS {index_name} ON {table_name} (product_id)"
                            conn.execute(text(sql))
                            logger.info(f"Created index on {table_name}.product_id")
                        except Exception as e:
                            logger.warning(f"Could not create index on {table_name}: {str(e)}")
                    
                    # Create index on warehouse_id if applicable
                    if 'warehouse' in table_name:
                        try:
                            index_name = f"idx_{table_name}_warehouse_id"
                            sql = f"CREATE INDEX IF NOT EXISTS {index_name} ON {table_name} (warehouse_id)"
                            conn.execute(text(sql))
                            logger.info(f"Created index on {table_name}.warehouse_id")
                        except Exception as e:
                            logger.warning(f"Could not create index on {table_name}: {str(e)}")
                
                conn.commit()
            
            logger.info("Index creation completed")
            
        except Exception as e:
            logger.error(f"Error creating indexes: {str(e)}")
    
    def archive_old_data(self, days_to_keep: int = 90):
        """
        Archive old output files
        
        Args:
            days_to_keep: Number of days of data to keep
        """
        logger.info(f"Archiving files older than {days_to_keep} days")
        
        archive_dir = self.output_dir / 'archive'
        archive_dir.mkdir(exist_ok=True)
        
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        archived_count = 0
        
        try:
            for directory in [self.parquet_dir, self.csv_dir, self.summary_dir]:
                for file_path in directory.glob('*'):
                    if file_path.is_file():
                        file_date = datetime.fromtimestamp(file_path.stat().st_mtime)
                        
                        if file_date < cutoff_date:
                            # Move to archive
                            archive_path = archive_dir / file_path.name
                            file_path.rename(archive_path)
                            archived_count += 1
            
            logger.info(f"Archived {archived_count} old files")
            
        except Exception as e:
            logger.error(f"Error archiving old data: {str(e)}")
    
    def get_load_summary(self) -> Dict:
        """
        Get summary of load operations
        
        Returns:
            Dictionary with load summary statistics
        """
        summary = {
            'output_directory': str(self.output_dir),
            'parquet_files': len(list(self.parquet_dir.glob('*.parquet'))),
            'csv_files': len(list(self.csv_dir.glob('*.csv'))),
            'summary_files': len(list(self.summary_dir.glob('*.parquet'))),
            'total_size_mb': sum(
                f.stat().st_size for f in self.output_dir.rglob('*') if f.is_file()
            ) / 1024 / 1024
        }
        
        return summary


if __name__ == "__main__":
    # Example usage for testing
    import yaml
    
    # Load config
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Create sample data
    sample_data = {
        'inventory_metrics': pd.DataFrame({
            'product_id': ['P001', 'P002', 'P003'],
            'stock_turnover_ratio': [4.5, 3.2, 2.1],
            'days_on_hand': [45, 60, 90],
            'calculation_date': [datetime.now()] * 3
        }),
        'movement_analytics': pd.DataFrame({
            'product_id': ['P001', 'P002', 'P003'],
            'avg_daily_quantity': [10, 8, 5],
            'movement_volatility': [25, 30, 40],
            'calculation_date': [datetime.now()] * 3
        })
    }
    
    # Initialize loader
    loader = DataLoader(config)
    
    # Test exports
    print("\nTesting data export...")
    parquet_files = loader.export_to_parquet(sample_data)
    print(f"Exported to Parquet: {parquet_files}")
    
    csv_files = loader.export_to_csv(sample_data)
    print(f"Exported to CSV: {csv_files}")
    
    summary_files = loader.create_summary_tables(sample_data)
    print(f"Created summaries: {summary_files}")
    
    # Get summary
    summary = loader.get_load_summary()
    print(f"\nLoad Summary: {summary}")