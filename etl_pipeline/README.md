# Inventory Analytics ETL Pipeline

A comprehensive Python-based ETL (Extract, Transform, Load) pipeline for inventory analytics and statistics generation. This system processes inventory data, calculates various metrics, and generates automated reports.

## 📋 Features

### Data Extraction
- ✅ Multiple data source support (CSV, Database)
- ✅ Incremental loading based on timestamps
- ✅ Comprehensive data quality checks
- ✅ Automatic error handling and logging

### Data Transformation & Analytics

#### 1. **Inventory Metrics**
- Stock turnover ratio per product/category
- Days of inventory on hand
- Stock accuracy (physical vs system)
- Dead stock identification (no movement >180 days)
- Slow-moving stock detection
- Reorder point calculations
- Safety stock recommendations

#### 2. **Movement Analytics**
- Average daily movement per product
- Peak periods identification (hourly, daily, weekly, monthly)
- Movement trends analysis
- Seasonal patterns detection
- Movement velocity calculations
- Demand forecasting

#### 3. **Warehouse Performance**
- Utilization rate per warehouse
- Inbound/Outbound efficiency
- Transfer patterns between warehouses
- Geographic distribution optimization
- Capacity analysis
- Throughput metrics
- Overall performance scoring

#### 4. **Financial Metrics**
- Inventory value tracking over time
- Holding cost calculations
- Stock-out cost estimation
- ABC analysis (Pareto classification)
- Inventory ROI
- Carrying costs breakdown

### Data Loading
- Summary tables generation
- Export to Parquet format (optimized storage)
- Export to CSV format
- Direct database loading
- Automated archiving

### Reporting
- HTML reports with interactive tables
- PDF reports (via reportlab)
- Excel workbooks with multiple sheets
- Executive summaries
- Visual dashboards

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/your-repo/inventory-etl-pipeline.git
cd inventory-etl-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Edit `config.yaml` to set your data sources and preferences:

```yaml
extract:
  source_type: 'csv'  # or 'database'
  csv_path: 'data/raw/'
  
load:
  export_parquet: true
  export_csv: false
  
reports:
  generate_html: true
  generate_excel: true
```

### Running the Pipeline

```bash
# Run complete pipeline
python main.py

# Run with custom config
python main.py --config custom_config.yaml

# Skip extraction (use cached data)
python main.py --skip-extract

# Run only transformation
python main.py --skip-extract --skip-load --skip-report

# Dry run (validate configuration)
python main.py --dry-run
```

## 📁 Project Structure

```
inventory-etl-pipeline/
├── main.py                      # Main pipeline orchestrator
├── data_extractor.py            # Data extraction module
├── inventory_metrics.py         # Inventory metrics calculations
├── movement_analytics.py        # Movement analytics calculations
├── warehouse_performance.py     # Warehouse performance metrics
├── financial_metrics.py         # Financial metrics calculations
├── data_loader.py               # Data loading module
├── report_generator.py          # Report generation module
├── test_transformations.py      # Unit tests
├── config.yaml                  # Configuration file
├── requirements.txt             # Python dependencies
├── README.md                    # This file
│
├── data/                        # Data directories
│   ├── raw/                     # Raw input data (CSV files)
│   ├── cache/                   # Cached extracted data
│   ├── output/                  # Processed output
│   │   ├── parquet/            # Parquet exports
│   │   ├── csv/                # CSV exports
│   │   └── summary/            # Summary tables
│   └── archive/                # Archived old data
│
├── reports/                     # Generated reports
│   ├── *.html                  # HTML reports
│   ├── *.pdf                   # PDF reports
│   └── *.xlsx                  # Excel reports
│
└── logs/                        # Log files
    └── *.log
```

## 📊 Input Data Requirements

### Required CSV Files

Place these files in `data/raw/` directory:

1. **inventory.csv**
   ```
   product_id, warehouse_id, quantity, value, updated_at
   ```

2. **movements.csv**
   ```
   movement_id, product_id, warehouse_id, quantity, movement_type, timestamp
   ```

3. **warehouses.csv**
   ```
   warehouse_id, warehouse_name, capacity, location
   ```

4. **products.csv**
   ```
   product_id, product_name, category, unit_cost, unit_price
   ```

5. **stock_transactions.csv** (optional)
   ```
   transaction_id, product_id, transaction_type, quantity, timestamp
   ```

## 🔧 Configuration Options

### Extract Configuration
- `source_type`: Data source type ('csv' or 'database')
- `incremental`: Enable incremental loading
- `data_quality`: Data quality check parameters

### Metrics Configuration
- `inventory`: Inventory metrics thresholds
- `warehouse`: Warehouse performance parameters
- `financial`: Financial calculation parameters

### Load Configuration
- `export_parquet`: Export to Parquet format
- `export_csv`: Export to CSV format
- `load_to_database`: Load to database

### Reports Configuration
- `generate_html`: Generate HTML reports
- `generate_pdf`: Generate PDF reports
- `generate_excel`: Generate Excel reports

## 🧪 Testing

Run unit tests to verify transformation logic:

```bash
# Run all tests
python test_transformations.py

# Run specific test class
python -m unittest test_transformations.TestInventoryMetrics

# Run with coverage
pytest --cov=. test_transformations.py
```

## 📅 Scheduling

### Using Cron (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Run daily at 2 AM
0 2 * * * /path/to/venv/bin/python /path/to/main.py >> /path/to/logs/cron.log 2>&1
```

### Using Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., Daily at 2:00 AM)
4. Action: Start a program
5. Program: `python.exe`
6. Arguments: `C:\path\to\main.py`

### Using Apache Airflow

```python
from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'analytics',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'retries': 3,
    'retry_delay': timedelta(minutes=30)
}

dag = DAG(
    'inventory_etl',
    default_args=default_args,
    schedule_interval='0 2 * * *',  # Daily at 2 AM
    catchup=False
)

run_etl = BashOperator(
    task_id='run_inventory_etl',
    bash_command='cd /path/to/pipeline && python main.py',
    dag=dag
)
```

## 📈 Performance Optimization

### For Large Datasets

1. **Enable chunking in config:**
   ```yaml
   performance:
     chunk_size: 10000
     optimize_memory: true
   ```

2. **Use Parquet format:**
   ```yaml
   load:
     export_parquet: true
     export_csv: false
   ```

3. **Enable incremental loading:**