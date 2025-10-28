"""
Main ETL Pipeline Orchestrator
Coordinates Extract, Transform, and Load processes for inventory analytics
"""

import sys
import logging
from datetime import datetime
from pathlib import Path
import yaml
import argparse
import traceback
from typing import Dict, Optional
import pandas as pd

# Import ETL modules
from data_extractor import DataExtractor
from inventory_metrics import InventoryMetrics
from movement_analytics import MovementAnalytics
from warehouse_performance import WarehousePerformance
from financial_metrics import FinancialMetrics
from data_loader import DataLoader
from report_generator import ReportGenerator

# Configure logging
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / f'etl_pipeline_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class ETLPipeline:
    """
    Main ETL Pipeline orchestrator
    Manages the complete Extract-Transform-Load workflow
    """
    
    def __init__(self, config_path: str = 'config.yaml'):
        """
        Initialize ETL Pipeline
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.config = self._load_config(config_path)
        self.pipeline_stats = {
            'start_time': None,
            'end_time': None,
            'status': 'initialized',
            'records_extracted': {},
            'records_transformed': {},
            'records_loaded': {},
            'errors': []
        }
        
        # Initialize components
        self.extractor = None
        self.loader = None
        self.report_generator = None
        
        logger.info("ETL Pipeline initialized")
    
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Configuration loaded from {config_path}")
            return config
        except FileNotFoundError:
            logger.error(f"Configuration file {config_path} not found")
            raise
        except yaml.YAMLError as e:
            logger.error(f"Error parsing configuration file: {str(e)}")
            raise
    
    def run(self, skip_extract: bool = False, skip_transform: bool = False, 
            skip_load: bool = False, skip_report: bool = False):
        """
        Run the complete ETL pipeline
        
        Args:
            skip_extract: Skip extraction phase
            skip_transform: Skip transformation phase
            skip_load: Skip loading phase
            skip_report: Skip report generation
        """
        self.pipeline_stats['start_time'] = datetime.now()
        self.pipeline_stats['status'] = 'running'
        
        try:
            logger.info("="*80)
            logger.info("ETL PIPELINE STARTED")
            logger.info("="*80)
            
            # Phase 1: Extract
            extracted_data = {}
            if not skip_extract:
                extracted_data = self._run_extract_phase()
            else:
                logger.info("Skipping extraction phase - loading from cache")
                extracted_data = self._load_cached_data()
            
            # Phase 2: Transform
            transformed_data = {}
            if not skip_transform:
                transformed_data = self._run_transform_phase(extracted_data)
            else:
                logger.info("Skipping transformation phase")
            
            # Phase 3: Load
            if not skip_load and transformed_data:
                self._run_load_phase(transformed_data)
            else:
                logger.info("Skipping load phase")
            
            # Phase 4: Generate Reports
            if not skip_report and transformed_data:
                self._run_report_phase(transformed_data)
            else:
                logger.info("Skipping report generation")
            
            # Pipeline completed successfully
            self.pipeline_stats['status'] = 'completed'
            self.pipeline_stats['end_time'] = datetime.now()
            
            logger.info("="*80)
            logger.info("ETL PIPELINE COMPLETED SUCCESSFULLY")
            logger.info("="*80)
            
            self._print_pipeline_summary()
            
        except Exception as e:
            self.pipeline_stats['status'] = 'failed'
            self.pipeline_stats['end_time'] = datetime.now()
            self.pipeline_stats['errors'].append({
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'traceback': traceback.format_exc()
            })
            
            logger.error("="*80)
            logger.error("ETL PIPELINE FAILED")
            logger.error("="*80)
            logger.error(f"Error: {str(e)}")
            logger.error(traceback.format_exc())
            
            raise
    
    def _run_extract_phase(self) -> Dict[str, pd.DataFrame]:
        """
        Execute extraction phase
        
        Returns:
            Dictionary of extracted DataFrames
        """
        logger.info("-" * 80)
        logger.info("PHASE 1: DATA EXTRACTION")
        logger.info("-" * 80)
        
        try:
            self.extractor = DataExtractor(self.config_path)
            extracted_data = self.extractor.extract()
            
            # Record extraction stats
            for table_name, df in extracted_data.items():
                self.pipeline_stats['records_extracted'][table_name] = len(df)
                logger.info(f"Extracted {len(df)} records from {table_name}")
            
            # Cache extracted data
            self._cache_extracted_data(extracted_data)
            
            logger.info(f"Extraction phase completed - Total tables: {len(extracted_data)}")
            return extracted_data
            
        except Exception as e:
            logger.error(f"Extraction phase failed: {str(e)}")
            raise
    
    def _run_transform_phase(self, extracted_data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """
        Execute transformation phase
        
        Args:
            extracted_data: Dictionary of extracted DataFrames
            
        Returns:
            Dictionary of transformed DataFrames with analytics
        """
        logger.info("-" * 80)
        logger.info("PHASE 2: DATA TRANSFORMATION & ANALYTICS")
        logger.info("-" * 80)
        
        transformed_data = {}
        
        try:
            # 1. Inventory Metrics
            logger.info("\n[1/4] Calculating Inventory Metrics...")
            inventory_transformer = InventoryMetrics(self.config)
            inventory_metrics = inventory_transformer.calculate_all_metrics(extracted_data)
            transformed_data['inventory_metrics'] = inventory_metrics
            self.pipeline_stats['records_transformed']['inventory_metrics'] = len(inventory_metrics)
            logger.info(f"Generated {len(inventory_metrics)} inventory metric records")
            
            # 2. Movement Analytics
            logger.info("\n[2/4] Calculating Movement Analytics...")
            movement_transformer = MovementAnalytics(self.config)
            movement_analytics = movement_transformer.calculate_all_analytics(extracted_data)
            transformed_data['movement_analytics'] = movement_analytics
            self.pipeline_stats['records_transformed']['movement_analytics'] = len(movement_analytics)
            logger.info(f"Generated {len(movement_analytics)} movement analytic records")
            
            # 3. Warehouse Performance
            logger.info("\n[3/4] Calculating Warehouse Performance...")
            warehouse_transformer = WarehousePerformance(self.config)
            warehouse_performance = warehouse_transformer.calculate_all_metrics(extracted_data)
            transformed_data['warehouse_performance'] = warehouse_performance
            self.pipeline_stats['records_transformed']['warehouse_performance'] = len(warehouse_performance)
            logger.info(f"Generated {len(warehouse_performance)} warehouse performance records")
            
            # 4. Financial Metrics
            logger.info("\n[4/4] Calculating Financial Metrics...")
            financial_transformer = FinancialMetrics(self.config)
            financial_metrics = financial_transformer.calculate_all_metrics(extracted_data)
            transformed_data['financial_metrics'] = financial_metrics
            self.pipeline_stats['records_transformed']['financial_metrics'] = len(financial_metrics)
            logger.info(f"Generated {len(financial_metrics)} financial metric records")
            
            logger.info("\nTransformation phase completed")
            return transformed_data
            
        except Exception as e:
            logger.error(f"Transformation phase failed: {str(e)}")
            raise
    
    def _run_load_phase(self, transformed_data: Dict[str, pd.DataFrame]):
        """
        Execute load phase
        
        Args:
            transformed_data: Dictionary of transformed DataFrames
        """
        logger.info("-" * 80)
        logger.info("PHASE 3: DATA LOADING")
        logger.info("-" * 80)
        
        try:
            self.loader = DataLoader(self.config)
            
            # Load to different targets based on configuration
            load_config = self.config.get('load', {})
            
            if load_config.get('create_summary_tables', True):
                logger.info("Creating summary tables...")
                self.loader.create_summary_tables(transformed_data)
            
            if load_config.get('export_parquet', True):
                logger.info("Exporting to Parquet format...")
                self.loader.export_to_parquet(transformed_data)
            
            if load_config.get('export_csv', False):
                logger.info("Exporting to CSV format...")
                self.loader.export_to_csv(transformed_data)
            
            if load_config.get('load_to_database', False):
                logger.info("Loading to database...")
                self.loader.load_to_database(transformed_data)
            
            # Record load stats
            for table_name, df in transformed_data.items():
                self.pipeline_stats['records_loaded'][table_name] = len(df)
            
            logger.info("Load phase completed")
            
        except Exception as e:
            logger.error(f"Load phase failed: {str(e)}")
            raise
    
    def _run_report_phase(self, transformed_data: Dict[str, pd.DataFrame]):
        """
        Execute report generation phase
        
        Args:
            transformed_data: Dictionary of transformed DataFrames
        """
        logger.info("-" * 80)
        logger.info("PHASE 4: REPORT GENERATION")
        logger.info("-" * 80)
        
        try:
            self.report_generator = ReportGenerator(self.config)
            
            report_config = self.config.get('reports', {})
            
            if report_config.get('generate_html', True):
                logger.info("Generating HTML report...")
                html_path = self.report_generator.generate_html_report(transformed_data)
                logger.info(f"HTML report saved to: {html_path}")
            
            if report_config.get('generate_pdf', False):
                logger.info("Generating PDF report...")
                pdf_path = self.report_generator.generate_pdf_report(transformed_data)
                logger.info(f"PDF report saved to: {pdf_path}")
            
            if report_config.get('generate_excel', True):
                logger.info("Generating Excel report...")
                excel_path = self.report_generator.generate_excel_report(transformed_data)
                logger.info(f"Excel report saved to: {excel_path}")
            
            logger.info("Report generation completed")
            
        except Exception as e:
            logger.error(f"Report generation failed: {str(e)}")
            raise
    
    def _cache_extracted_data(self, data: Dict[str, pd.DataFrame]):
        """Cache extracted data for potential reuse"""
        try:
            cache_dir = Path('data/cache')
            cache_dir.mkdir(parents=True, exist_ok=True)
            
            for table_name, df in data.items():
                cache_file = cache_dir / f"{table_name}_cache.parquet"
                df.to_parquet(cache_file, index=False)
            
            logger.info(f"Cached extracted data to {cache_dir}")
        except Exception as e:
            logger.warning(f"Failed to cache data: {str(e)}")
    
    def _load_cached_data(self) -> Dict[str, pd.DataFrame]:
        """Load cached extracted data"""
        cache_dir = Path('data/cache')
        data = {}
        
        try:
            for cache_file in cache_dir.glob('*_cache.parquet'):
                table_name = cache_file.stem.replace('_cache', '')
                df = pd.read_parquet(cache_file)
                data[table_name] = df
                logger.info(f"Loaded {len(df)} records from cached {table_name}")
            
            return data
        except Exception as e:
            logger.error(f"Failed to load cached data: {str(e)}")
            raise
    
    def _print_pipeline_summary(self):
        """Print pipeline execution summary"""
        duration = (self.pipeline_stats['end_time'] - self.pipeline_stats['start_time']).total_seconds()
        
        logger.info("\n" + "="*80)
        logger.info("PIPELINE EXECUTION SUMMARY")
        logger.info("="*80)
        logger.info(f"Status: {self.pipeline_stats['status']}")
        logger.info(f"Start Time: {self.pipeline_stats['start_time']}")
        logger.info(f"End Time: {self.pipeline_stats['end_time']}")
        logger.info(f"Duration: {duration:.2f} seconds")
        
        logger.info("\nRecords Extracted:")
        for table, count in self.pipeline_stats['records_extracted'].items():
            logger.info(f"  {table}: {count:,}")
        
        logger.info("\nRecords Transformed:")
        for table, count in self.pipeline_stats['records_transformed'].items():
            logger.info(f"  {table}: {count:,}")
        
        logger.info("\nRecords Loaded:")
        for table, count in self.pipeline_stats['records_loaded'].items():
            logger.info(f"  {table}: {count:,}")
        
        if self.pipeline_stats['errors']:
            logger.info(f"\nErrors: {len(self.pipeline_stats['errors'])}")
        
        logger.info("="*80 + "\n")
    
    def get_pipeline_stats(self) -> Dict:
        """Get pipeline execution statistics"""
        return self.pipeline_stats


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='ETL Pipeline for Inventory Analytics',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run complete pipeline
  python main.py
  
  # Run with custom config
  python main.py --config custom_config.yaml
  
  # Skip extraction (use cached data)
  python main.py --skip-extract
  
  # Run only transformation
  python main.py --skip-extract --skip-load --skip-report
  
  # Run without reports
  python main.py --skip-report
        """
    )
    
    parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    
    parser.add_argument(
        '--skip-extract',
        action='store_true',
        help='Skip extraction phase (use cached data)'
    )
    
    parser.add_argument(
        '--skip-transform',
        action='store_true',
        help='Skip transformation phase'
    )
    
    parser.add_argument(
        '--skip-load',
        action='store_true',
        help='Skip load phase'
    )
    
    parser.add_argument(
        '--skip-report',
        action='store_true',
        help='Skip report generation'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Validate configuration without running pipeline'
    )
    
    return parser.parse_args()


def main():
    """Main entry point for ETL pipeline"""
    args = parse_arguments()
    
    try:
        # Initialize pipeline
        pipeline = ETLPipeline(config_path=args.config)
        
        # Dry run - just validate configuration
        if args.dry_run:
            logger.info("Dry run mode - configuration validated successfully")
            logger.info(f"Configuration: {args.config}")
            return 0
        
        # Run pipeline
        pipeline.run(
            skip_extract=args.skip_extract,
            skip_transform=args.skip_transform,
            skip_load=args.skip_load,
            skip_report=args.skip_report
        )
        
        return 0
        
    except KeyboardInterrupt:
        logger.warning("\nPipeline interrupted by user")
        return 130
        
    except Exception as e:
        logger.error(f"\nPipeline execution failed: {str(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())