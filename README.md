# 🏭 Multi-Warehouse Inventory Management System

A comprehensive, production-ready inventory management system designed for e-commerce companies operating multiple warehouses. This system handles complex inventory operations including multi-location stock management, purchase/sales order processing, inter-warehouse transfers, and comprehensive audit trails.

## 📋 Table of Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [System Architecture](#system-architecture)
- [Features](#features)
- [Setup Instructions](#setup-instructions)
- [How to Run](#how-to-run)
- [Sample Outputs](#sample-outputs)
- [Performance Considerations](#performance-considerations)
- [Future Improvements](#future-improvements)
- [Challenges & Solutions](#challenges--solutions)
- [Contributing](#contributing)

---

## 🎯 Overview

This project implements an end-to-end inventory management solution that includes:

1. **Robust Database Design** - Normalized schema (3NF) with comprehensive constraints
2. **Realistic Data Generation** - 500K+ records with Pareto distribution and seasonal patterns
3. **Business Logic Layer** - PostgreSQL functions and triggers for inventory operations
4. **Analytics Pipeline** - Python-based ETL for metrics calculation and reporting

### Key Capabilities

- ✅ Multi-warehouse stock tracking with real-time accuracy
- ✅ Purchase order and sales order management
- ✅ Inter-warehouse stock transfers
- ✅ Automatic reorder point alerts
- ✅ Comprehensive audit trails
- ✅ Inventory valuation (FIFO, LIFO, Average)
- ✅ Performance analytics and forecasting
- ✅ Automated reporting (HTML, PDF, Excel)

### Business Impact

- **Reduced Stockouts:** Automatic reorder alerts prevent revenue loss
- **Optimized Inventory:** ABC analysis identifies high-value items
- **Cost Savings:** Dead stock detection reduces holding costs
- **Better Decisions:** Real-time analytics enable data-driven planning
- **Audit Compliance:** Complete transaction history for regulatory needs

---

## 🛠️ Tech Stack

### Database Layer
- **MySQL 8.0+** / **PostgreSQL 12+** - Primary database engine
- **InnoDB Engine** - ACID compliance and referential integrity
- **UTF8MB4** - Full Unicode support for international operations

### Data Generation
- **Python 3.8+** - Data generator script
- **Pandas 1.5+** - Data manipulation
- **NumPy 1.23+** - Statistical distributions (Pareto, seasonal patterns)
- **Faker 19.0+** - Realistic dummy data
- **PyYAML 6.0+** - Configuration management

### Business Logic
- **PL/pgSQL** - Stored procedures and functions
- **Database Triggers** - Automatic audit logging
- **JSON** - Flexible data structures for responses

### Analytics & Reporting
- **Python 3.8+** - ETL pipeline
- **Pandas** - Data transformation and aggregation
- **Pyarrow 13.0+** - Parquet file handling (85% compression)
- **ReportLab 4.0+** - PDF generation
- **Openpyxl 3.1+** - Excel export
- **SQLAlchemy 2.0+** - Database connectivity

### DevOps & Scheduling
- **Apache Airflow** - Workflow orchestration (optional)
- **Cron** - Task scheduling
- **Git** - Version control
- **Docker** - Containerization (optional)

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    CLIENT APPLICATIONS                           │
│         (Web App, Mobile App, API Consumers, BI Tools)          │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│              DATABASE LAYER (MySQL/PostgreSQL)                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │ Master Data  │  │ Transactions │  │ Audit Logs   │         │
│  │ - Warehouses │  │ - PO/SO      │  │ - Movements  │         │
│  │ - Products   │  │ - Transfers  │  │ - Changes    │         │
│  │ - Suppliers  │  │ - Movements  │  │ - History    │         │
│  │ - Categories │  │ - Stock      │  │              │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │         Stored Procedures & Functions                       │ │
│  │  - record_stock_movement()    - Stock in/out/adjust        │ │
│  │  - transfer_stock()           - Inter-warehouse transfer   │ │
│  │  - check_reorder_points()     - Low stock alerts           │ │
│  │  - calculate_stock_value()    - FIFO/LIFO/AVG valuation   │ │
│  │  - get_stock_summary()        - Product stock overview     │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │         Triggers (Automated)                                │ │
│  │  - audit_log_trigger          - Track all changes          │ │
│  │  - prevent_negative_stock     - Validation                 │ │
│  │  - update_timestamp           - Auto-update timestamps     │ │
│  └────────────────────────────────────────────────────────────┘ │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│              ETL & ANALYTICS PIPELINE (Python)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ Extract  │→ │Transform │→ │  Load    │→ │ Reports  │       │
│  │          │  │          │  │          │  │          │       │
│  │ • CSV    │  │ • Metrics│  │ • Parquet│  │ • HTML   │       │
│  │ • DB     │  │ • Trend  │  │ • CSV    │  │ • Excel  │       │
│  │ • API    │  │ • Predict│  │ • DB     │  │ • PDF    │       │
│  │          │  │ • Score  │  │ • Cache  │  │ • Email  │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
│                                                                  │
│  Metrics Calculated:                                            │
│  • Inventory turnover, days on hand, stock accuracy            │
│  • Movement velocity, seasonal patterns, forecasting           │
│  • Warehouse utilization, efficiency, performance scoring      │
│  • ABC analysis, holding costs, ROI calculations               │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Operational Data** → Database via application/API calls
2. **Database Functions** → Handle business logic with transaction safety
3. **Triggers** → Automatic audit logging for compliance
4. **ETL Pipeline** → Scheduled extraction and transformation
5. **Reports** → Delivered to stakeholders via email/dashboard

---

## ✨ Features

### 1. Database Design (See: `database_design.md`)

#### Schema Highlights
- **3rd Normal Form (3NF)** compliance for data integrity
- **11 core tables** with clear separation of concerns
- **Composite indexes** for O(1) stock lookups
- **CHECK constraints** for business rule enforcement
- **Hierarchical categories** with unlimited nesting depth
- **Dual-system architecture** (current state + movement history)

#### Key Tables
```
Master Data:
├── warehouses (10 locations)
├── categories (50, hierarchical)
├── suppliers (200)
└── products (5,000 SKUs)

Transactional:
├── purchase_orders + details (100K orders, 350K items)
├── sales_orders + details (200K orders, 600K items)
└── stock_transfers (inter-warehouse)

Inventory:
├── stock (current state: 46K records)
└── stock_movements (history: 500K records)

Audit:
└── audit_log (complete change history)
```

#### Design Principles
- **Normalization:** Eliminates redundancy, ensures integrity
- **Separation of Concerns:** Clear boundaries between data types
- **Performance:** Denormalized current stock for fast reads
- **Auditability:** Immutable append-only movement history
- **Scalability:** Ready for horizontal partitioning

---

### 2. Data Generation (See: `data_generator/README.md`)

#### Realistic Data Characteristics

**Pareto Distribution (80/20 Rule)**
- 20% of products generate 80% of movements
- Mimics real-world "hot" and "slow-moving" items
- Configurable via `pareto_products_pct`

**Seasonal Patterns**
```yaml
Gaming: [6, 7, 12]        # Peak: Jun, Jul, Dec (holidays)
Office Equipment: [1, 8]  # Peak: Jan, Aug (school year)
Electronics: [11, 12]     # Peak: Black Friday, Christmas
```

**Data Quality Issues (5% injection)**
- Missing category references
- Null supplier data
- Simulates real-world data imperfections
- Tests data validation logic

#### Configuration Options
```yaml
data_volume:
  num_warehouses: 10           # Adjust for your needs
  num_products: 5000           # SKU count
  num_stock_movements: 500000  # 2-year history

business_rules:
  pareto_products_pct: 0.20    # Hot products ratio
  pareto_movement_pct: 0.80    # Movement concentration
  data_quality_issue_rate: 0.05

time_range:
  start_date: "2023-01-01"
  end_date: "2025-10-28"
```

#### Generated Data Volume
| File | Records | Size (CSV) | Description |
|------|---------|-----------|-------------|
| warehouses.csv | 10 | 2 KB | Warehouse locations |
| categories.csv | 50 | 8 KB | Product categories |
| suppliers.csv | 200 | 35 KB | Supplier info |
| products.csv | 5,000 | 850 KB | Product master |
| purchase_orders.csv | 100,000 | 12 MB | PO headers |
| purchase_order_details.csv | 350,000 | 45 MB | PO line items |
| sales_orders.csv | 200,000 | 25 MB | SO headers |
| sales_order_details.csv | 600,000 | 78 MB | SO line items |
| stock.csv | 46,000 | 6 MB | Current stock levels |
| stock_movements.csv | 500,000 | 85 MB | Movement history |
| audit_log.csv | 1,000 | 150 KB | Sample audit trail |

**Total:** ~252 MB CSV → ~45 MB Parquet (85% compression)

---

### 3. Business Logic Functions (See: `database_functions/README.md`)

#### Stock Movement Function
```sql
record_stock_movement(
    product_id, warehouse_id, movement_type,
    quantity, reference_type, reference_id, notes
) → JSON response
```

**Features:**
- Atomic updates (transaction-safe)
- Automatic current stock adjustment
- Movement history recording
- Comprehensive validation
- JSON response with full details

**Movement Types:**
- `IN` - Purchase, returns, adjustments up
- `OUT` - Sales, damages, adjustments down
- `ADJUSTMENT` - Physical count corrections
- `TRANSFER_IN/OUT` - Inter-warehouse movements

**Validations:**
- ✅ Product/warehouse existence
- ✅ Positive quantities only
- ✅ Sufficient stock for OUT movements
- ✅ Valid movement types
- ✅ Required reference info

#### Stock Transfer Function
```sql
transfer_stock(
    product_id, from_warehouse_id, 
    to_warehouse_id, quantity, notes
) → JSON response
```

**Features:**
- Single transaction for both sides
- Creates transfer record
- Dual movement entries (OUT + IN)
- Source stock validation
- Prevents same-warehouse transfers

**What Happens Internally:**
1. Validate source stock availability
2. Create `stock_transfers` record
3. Record `TRANSFER_OUT` in source
4. Record `TRANSFER_IN` in destination
5. Update both warehouse stock levels
6. All in one atomic transaction

#### Reorder Alert Function
```sql
check_reorder_points(warehouse_id?) 
→ TABLE (product, warehouse, priority, days_until_stockout)
```

**Priority Classification:**
- **CRITICAL** - Out of stock (quantity = 0)
- **HIGH** - Below 50% of reorder point
- **MEDIUM** - Below reorder point
- **LOW** - At or above reorder point

**Includes:**
- Current stock levels
- Stock deficit calculation
- Days until stockout estimate
- Recommended reorder quantity
- Product and warehouse details

#### Stock Valuation Function
```sql
calculate_stock_value(method: 'FIFO'|'LIFO'|'AVG')
→ TABLE (product, quantity, unit_cost, total_value)
```

**Valuation Methods:**
- **FIFO** (First In, First Out) - Oldest costs first
- **LIFO** (Last In, First Out) - Newest costs first
- **AVG** (Average Cost) - Weighted average

**Use Cases:**
- Financial reporting
- Tax calculations
- Profitability analysis
- Method comparison

---

### 4. Analytics Pipeline (See: `etl_pipeline/README.md`)

#### Inventory Metrics Module

**Stock Turnover Analysis**
```python
turnover_ratio = cost_of_goods_sold / average_inventory
days_on_hand = 365 / turnover_ratio
```

**Dead Stock Detection**
- No movement in 180+ days
- Identifies obsolete inventory
- Recommends clearance actions

**Stock Accuracy**
```python
accuracy = (1 - |physical_count - system_count| / physical_count) * 100
```

**Reorder Point Optimization**
```python
reorder_point = (lead_time_days * avg_daily_demand) + safety_stock
safety_stock = z_score * std_dev * sqrt(lead_time)
```

#### Movement Analytics Module

**Velocity Calculations**
- Average daily movement per product
- Movement acceleration/deceleration
- Trend identification (up/down/stable)

**Peak Period Detection**
- Hourly patterns (10 AM peak typical)
- Daily patterns (Tuesday peak typical)
- Weekly patterns (mid-week peaks)
- Monthly patterns (seasonal effects)
- Yearly patterns (holiday seasonality)

**Demand Forecasting**
```python
# Simple moving average
forecast = mean(last_n_periods)

# Exponential smoothing
forecast = alpha * actual + (1-alpha) * previous_forecast

# Seasonal adjustment
seasonal_forecast = trend * seasonal_index
```

#### Warehouse Performance Module

**Utilization Rate**
```python
utilization = current_inventory_value / warehouse_capacity * 100
```

**Efficiency Metrics**
- Inbound efficiency (receiving speed)
- Outbound efficiency (picking/shipping speed)
- Transfer accuracy (error rate)

**Performance Scoring**
```python
score = (
    utilization_score * 0.3 +
    inbound_efficiency * 0.25 +
    outbound_efficiency * 0.25 +
    accuracy_score * 0.2
) * 100
```

**Grades:** A (90+), B (80-89), C (70-79), D (60-69), F (<60)

#### Financial Metrics Module

**ABC Analysis (Pareto Classification)**
- **A-items:** Top 20% of products = 80% of value
- **B-items:** Next 30% of products = 15% of value
- **C-items:** Bottom 50% of products = 5% of value

**Holding Cost Calculation**
```python
annual_holding_cost = inventory_value * holding_cost_rate
# Typical rate: 20-30% per year
# Includes: storage, insurance, obsolescence, capital cost
```

**Stock-out Cost Estimation**
```python
stockout_cost = lost_sales * avg_profit_margin + 
                customer_loss_cost + 
                expedite_cost
```

**Inventory ROI**
```python
roi = (gross_profit - inventory_costs) / avg_inventory_value * 100
```

---

## 🚀 Setup Instructions

### Prerequisites

#### System Requirements
- **CPU:** 4+ cores recommended
- **RAM:** 8GB minimum, 16GB recommended
- **Disk:** 20GB free space
- **OS:** Linux, macOS, or Windows 10+

#### Software Requirements

1. **Database Server** (Choose one)
   - MySQL 8.0+ OR
   - PostgreSQL 12+
   - Minimum 4GB RAM allocated
   - InnoDB engine (MySQL) / default engine (PostgreSQL)

2. **Python Environment**
   - Python 3.8 or higher
   - pip package manager
   - virtualenv or venv

3. **Optional Tools**
   - Git for version control
   - Docker for containerization
   - pgAdmin/MySQL Workbench for database management

### Step-by-Step Setup

#### Step 1: Clone Repository

```bash
# Clone the project
git clone https://github.com/your-username/inventory-management-system.git
cd inventory-management-system

# Check directory structure
ls -la
# You should see: data_generator/, database_functions/, etl_pipeline/, database/
```

#### Step 2: Database Installation & Setup

**Option A: MySQL Installation**

**On Ubuntu/Debian:**
```bash
# Install MySQL
sudo apt update
sudo apt install mysql-server

# Secure installation
sudo mysql_secure_installation

# Start service
sudo systemctl start mysql
sudo systemctl enable mysql
```

**On macOS:**
```bash
# Using Homebrew
brew install mysql

# Start service
brew services start mysql
```

**On Windows:**
- Download MySQL Installer from https://dev.mysql.com/downloads/installer/
- Run installer and select "Developer Default"
- Follow setup wizard

**Create Database:**
```bash
# Login to MySQL
mysql -u root -p

# Run the following SQL
CREATE DATABASE warehouse_db 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

# Create dedicated user (recommended)
CREATE USER 'warehouse_user'@'localhost' IDENTIFIED BY 'SecurePassword123!';
GRANT ALL PRIVILEGES ON warehouse_db.* TO 'warehouse_user'@'localhost';
FLUSH PRIVILEGES;

# Verify
SHOW DATABASES;
SELECT user, host FROM mysql.user WHERE user = 'warehouse_user';

# Exit
exit;
```

**Import Schema:**
```bash
# Import the database schema
mysql -u warehouse_user -p warehouse_db < database/schema.sql

# Verify tables created
mysql -u warehouse_user -p warehouse_db -e "SHOW TABLES;"
```

---

**Option B: PostgreSQL Installation**

**On Ubuntu/Debian:**
```bash
# Install PostgreSQL
sudo apt update
sudo apt install postgresql postgresql-contrib

# Start service
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

**On macOS:**
```bash
# Using Homebrew
brew install postgresql

# Start service
brew services start postgresql
```

**On Windows:**
- Download installer from https://www.postgresql.org/download/windows/
- Run installer (includes pgAdmin)
- Remember your superuser password

**Create Database:**
```bash
# Switch to postgres user
sudo -u postgres psql

# Or on Windows/Mac:
psql -U postgres

# Run the following SQL
CREATE DATABASE warehouse_db 
WITH ENCODING 'UTF8' 
LC_COLLATE='en_US.UTF-8' 
LC_CTYPE='en_US.UTF-8';

# Create user
CREATE USER warehouse_user WITH PASSWORD 'SecurePassword123!';
GRANT ALL PRIVILEGES ON DATABASE warehouse_db TO warehouse_user;

# Exit
\q
```

**Import Schema:**
```bash
# Import schema
psql -U warehouse_user -d warehouse_db -f database/schema.sql

# Verify
psql -U warehouse_user -d warehouse_db -c "\dt"
```

#### Step 3: Python Environment Setup

```bash
# Navigate to project root
cd inventory-management-system

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate

# On Windows (Command Prompt):
venv\Scripts\activate.bat

# On Windows (PowerShell):
venv\Scripts\Activate.ps1

# Verify activation (you should see (venv) in prompt)
which python  # Linux/Mac
where python  # Windows

# Upgrade pip
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt

# Verify installation
pip list | grep -E "pandas|numpy|faker"  # Linux/Mac
pip list | findstr "pandas numpy faker"  # Windows
```

#### Step 4: Configuration Files

**Data Generator Configuration:**

```bash
cd data_generator

# Copy example config
cp config.yaml.example config.yaml

# Edit configuration
nano config.yaml  # Linux/Mac
notepad config.yaml  # Windows
```

**Example `config.yaml`:**
```yaml
# Data Volume Configuration
data_volume:
  num_warehouses: 10
  num_products: 5000
  num_categories: 50
  num_suppliers: 200
  num_purchase_orders: 100000
  num_sales_orders: 200000
  num_stock_movements: 500000

# Time Range
time_range:
  start_date: "2023-01-01"
  end_date: "2025-10-28"

# Business Rules
business_rules:
  pareto_products_pct: 0.20
  pareto_movement_pct: 0.80
  data_quality_issue_rate: 0.05

# Seasonal Patterns
seasonal_patterns:
  Gaming: [6, 7, 12]
  "Office Equipment": [1, 8, 9]
  Electronics: [11, 12]
  Fashion: [3, 4, 9, 10]

# Output Configuration
output:
  output_dir: "output"
  format: "csv"
  generate_summary: true
```

**ETL Pipeline Configuration:**

```bash
cd ../etl_pipeline

# Copy example config
cp config.yaml.example config.yaml

# Edit configuration
nano config.yaml  # Linux/Mac
```

**Example `config.yaml`:**
```yaml
# Database Configuration
database:
  type: "mysql"  # or "postgresql"
  host: "localhost"
  port: 3306     # 5432 for PostgreSQL
  database: "warehouse_db"
  user: "warehouse_user"
  password: "SecurePassword123!"
  charset: "utf8mb4"

# Extract Configuration
extract:
  source_type: "csv"  # or "database"
  csv_path: "../data_generator/output/"
  incremental: false
  
  data_quality:
    check_missing_values: true
    check_duplicates: true
    check_data_types: true
    max_missing_pct: 10.0

# Transform Configuration
transform:
  inventory:
    dead_stock_days: 180
    slow_moving_days: 90
    turnover_period_days: 365
  
  warehouse:
    utilization_weight: 0.30
    inbound_weight: 0.25
    outbound_weight: 0.25
    accuracy_weight: 0.20
  
  financial:
    holding_cost_rate: 0.25
    abc_class_a_pct: 0.20
    abc_class_b_pct: 0.30

# Load Configuration
load:
  export_parquet: true
  export_csv: false
  load_to_database: false
  archive_old_data: true

# Reports Configuration
reports:
  generate_html: true
  generate_pdf: false
  generate_excel: true
  
  email:
    enabled: false
    smtp_host: "smtp.gmail.com"
    smtp_port: 587
    from_email: "your-email@example.com"
    to_emails: ["manager@example.com"]

# Performance Configuration
performance:
  chunk_size: 10000
  optimize_memory: true
  parallel_processing: false
```

#### Step 5: Environment Variables (Optional)

For sensitive information, use environment variables:

```bash
# Create .env file
cat > .env << EOF
DB_HOST=localhost
DB_PORT=3306
DB_NAME=warehouse_db
DB_USER=warehouse_user
DB_PASSWORD=SecurePassword123!
EOF

# Load in Python (install python-dotenv)
pip install python-dotenv
```

**In your Python code:**
```python
from dotenv import load_dotenv
import os

load_dotenv()

db_config = {
    'host': os.getenv('DB_HOST'),
    'port': int(os.getenv('DB_PORT')),
    'database': os.getenv('DB_NAME'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD')
}
```

#### Step 6: Verify Installation

```bash
# Test Python environment
python -c "import pandas; import numpy; import faker; print('✓ All packages imported successfully')"

# Test database connection (MySQL)
mysql -u warehouse_user -p warehouse_db -e "SELECT 'Connection successful' AS status;"

# Test database connection (PostgreSQL)
psql -U warehouse_user -d warehouse_db -c "SELECT 'Connection successful' AS status;"

# Check disk space
df -h  # Linux/Mac
wmic logicaldisk get size,freespace,caption  # Windows
```

---

## 🎮 How to Run

### Component 1: Generate Sample Data

#### Quick Start
```bash
cd data_generator

# Generate with default settings (recommended for first run)
python generate_data.py

# This will create output/ directory with 11 CSV files
# Generation time: ~2-5 minutes depending on your system
```

#### Advanced Usage

**Custom Configuration:**
```bash
# Use custom config file
python generate_data.py --config custom_config.yaml

# Quick test with smaller dataset
python generate_data.py --quick-test
# Generates: 100 products, 10K movements (for testing)
```

**Configuration Override:**
```bash
# Override specific parameters via CLI
python generate_data.py \
  --num-products 10000 \
  --num-movements 1000000 \
  --start-date 2022-01-01
```

#### Output Verification

```bash
# Check output directory
ls -lh output/

# Expected files:
# - warehouses.csv (10 records)
# - categories.csv (50 records)
# - suppliers.csv (200 records)
# - products.csv (5,000 records)
# - purchase_orders.csv (100,000 records)
# - purchase_order_details.csv (~350,000 records)
# - sales_orders.csv (200,000 records)
# - sales_order_details.csv (~600,000 records)
# - stock.csv (~46,000 records)
# - stock_movements.csv (500,000 records)
# - audit_log.csv (1,000 records)
# - summary.json (generation statistics)

# View summary
cat output/summary.json | python -m json.tool
```

**Sample Output:**
```json
{
  "generation_date": "2025-10-28T10:30:00",
  "duration_seconds": 127.5,
  "records_generated": {
    "warehouses": 10,
    "products": 5000,
    "stock_movements": 500000
  },
  "data_characteristics": {
    "pareto_products_used": 1000,
    "hot_products_movement_pct": 80.2
  }
}
```

---

### Component 2: Import Data to Database

#### Method 1: MySQL LOAD DATA (Fastest - Recommended)

```bash
cd data_generator

# Enable local_infile in MySQL config first
mysql -u root -p -e "SET GLOBAL local_infile = 1;"

# Run import script
./import_mysql.sh

# Or manually:
mysql -u warehouse_user -p warehouse_db --local-infile=1 << EOF
SET FOREIGN_KEY_CHECKS = 0;

LOAD DATA LOCAL INFILE 'output/warehouses.csv'
INTO TABLE warehouses
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE 'output/categories.csv'
INTO TABLE categories
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

-- Repeat for all tables...
SET FOREIGN_KEY_CHECKS = 1;
EOF
```

**Import Script (`import_mysql.sh`):**
```bash
#!/bin/bash

DB_USER="warehouse_user"
DB_PASS="SecurePassword123!"
DB_NAME="warehouse_db"
DATA_DIR="output"

echo "🚀 Starting data import to MySQL..."

# Tables in dependency order
tables=(
    "warehouses"
    "categories"
    "suppliers"
    "products"
    "purchase_orders"
    "purchase_order_details"
    "sales_orders"
    "sales_order_details"
    "stock"
    "stock_movements"
    "audit_log"
)

# Import each table
for table in "${tables[@]}"
do
    echo "📥 Importing $table..."
    mysql -u $DB_USER -p$DB_PASS $DB_NAME --local-infile=1 <<EOF
SET FOREIGN_KEY_CHECKS = 0;
LOAD DATA LOCAL INFILE '$DATA_DIR/$table.csv'
INTO TABLE $table
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;
SET FOREIGN_KEY_CHECKS = 1;
EOF
    
    if [ $? -eq 0 ]; then
        echo "✅ $table imported successfully"
    else
        echo "❌ Error importing $table"
        exit 1
    fi
done

echo "🎉 All data imported successfully!"
```

**Make executable and run:**
```bash
chmod +x import_mysql.sh
./import_mysql.sh
```

#### Method 2: PostgreSQL COPY (Fastest for PostgreSQL)

```bash
# Import script for PostgreSQL
./import_postgresql.sh

# Or manually:
psql -U warehouse_user -d warehouse_db << EOF
\COPY warehouses FROM 'output/warehouses.csv' WITH (FORMAT CSV, HEADER true);
\COPY categories FROM 'output/categories.csv' WITH (FORMAT CSV, HEADER true);
\COPY suppliers FROM 'output/suppliers.csv' WITH (FORMAT CSV, HEADER true);
\COPY products FROM 'output/products.csv' WITH (FORMAT CSV, HEADER true);
-- Continue for all tables...
EOF
```

#### Method 3: Python Import Script (Cross-platform)

```bash
# Run Python import script
python import_to_db.py --config config.yaml

# With progress bar
python import_to_db.py --config config.yaml --verbose

# Dry run (validate files only)
python import_to_db.py --config config.yaml --dry-run
```

**Python Import Script (`import_to_db.py`):**
```python
import mysql.connector  # or psycopg2 for PostgreSQL
import pandas as pd
import os
from tqdm import tqdm
import yaml

def load_config(config_file):
    with open(config_file, 'r') as f:
        return yaml.safe_load(f)

def import_csv_to_db(csv_file, table_name, db_config):
    """Import CSV to database with progress bar"""
    print(f"📥 Importing {table_name}...")
    
    # Read CSV
    df = pd.read_csv(csv_file)
    
    # Connect to database
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor()
    
    # Disable foreign key checks
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    
    # Prepare insert statement
    columns = ', '.join(df.columns)
    placeholders = ', '.join(['%s'] * len(df.columns))
    query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
    
    # Insert with progress bar
    for _, row in tqdm(df.iterrows(), total=len(df), desc=table_name):
        try:
            cursor.execute(query, tuple(row))
        except Exception as e:
            print(f"❌ Error inserting row: {e}")
            continue
    
    # Re-enable foreign keys and commit
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    conn.commit()
    
    cursor.close()
    conn.close()
    
    print(f"✅ {table_name} imported ({len(df)} records)")

# Main execution
if __name__ == "__main__":
    config = load_config('config.yaml')
    db_config = config['database']
    
    # Tables in correct order
    tables = [
        'warehouses', 'categories', 'suppliers', 'products',
        'purchase_orders', 'purchase_order_details',
        'sales_orders', 'sales_order_details',
        'stock', 'stock_movements', 'audit_log'
    ]
    
    for table in tables:
        csv_file = f"output/{table}.csv"
        if os.path.exists(csv_file):
            import_csv_to_db(csv_file, table, db_config)
        else:
            print(f"⚠️  {csv_file} not found")
    
    print("🎉 Import completed!")
```

#### Import Verification

```sql
-- Check record counts
SELECT 
    'warehouses' AS table_name, COUNT(*) AS record_count FROM warehouses
UNION ALL
SELECT 'categories', COUNT(*) FROM categories
UNION ALL
SELECT 'suppliers', COUNT(*) FROM suppliers
UNION ALL
SELECT 'products', COUNT(*) FROM products
UNION ALL
SELECT 'purchase_orders', COUNT(*) FROM purchase_orders
UNION ALL
SELECT 'purchase_order_details', COUNT(*) FROM purchase_order_details
UNION ALL
SELECT 'sales_orders', COUNT(*) FROM sales_orders
UNION ALL
SELECT 'sales_order_details', COUNT(*) FROM sales_order_details
UNION ALL
SELECT 'stock', COUNT(*) FROM stock
UNION ALL
SELECT 'stock_movements', COUNT(*) FROM stock_movements
UNION ALL
SELECT 'audit_log', COUNT(*) FROM audit_log;

-- Check data quality
SELECT 
    COUNT(*) as total_products,
    COUNT(DISTINCT category_id) as categories_used,
    COUNT(DISTINCT supplier_id) as suppliers_used,
    AVG(unit_price) as avg_price
FROM products;

-- Verify stock movements
SELECT 
    movement_type,
    COUNT(*) as count,
    SUM(quantity) as total_quantity
FROM stock_movements
GROUP BY movement_type;
```

---

### Component 3: Install Database Functions & Triggers

#### For PostgreSQL

```bash
cd database_functions

# Install functions
psql -U warehouse_user -d warehouse_db -f functions.sql

# Install triggers
psql -U warehouse_user -d warehouse_db -f triggers.sql

# Run test suite
psql -U warehouse_user -d warehouse_db -f test_cases.sql
```

**Expected Output:**
```
✓ TEST 1 PASSED: Stock movement recorded successfully
✓ TEST 2 PASSED: Outbound movement recorded
✓ TEST 3 PASSED: Insufficient stock correctly prevented
✓ TEST 4 PASSED: Stock transferred successfully
✓ TEST 5 PASSED: Same warehouse transfer prevented
✓ TEST 6 PASSED: Reorder alerts generated
✓ TEST 7 PASSED: FIFO valuation calculated
✓ TEST 8 PASSED: Average valuation calculated
✓ TEST 9 PASSED: Audit trail recorded
✓ TEST 10 PASSED: Stock summary retrieved
✓ TEST 11 PASSED: Negative stock prevented

TEST SUITE COMPLETED: 11/11 tests passed
```

#### Verify Functions Installed

```sql
-- List all custom functions
SELECT 
    routine_name,
    routine_type,
    data_type
FROM information_schema.routines
WHERE routine_schema = 'public'
  AND routine_name LIKE '%stock%'
ORDER BY routine_name;

-- Expected functions:
-- record_stock_movement (FUNCTION)
-- transfer_stock (FUNCTION)
-- check_reorder_points (FUNCTION)
-- calculate_stock_value (FUNCTION)
-- get_stock_summary (FUNCTION)
```

#### Test Individual Functions

```sql
-- Test 1: Record incoming stock
SELECT record_stock_movement(
    p_product_id := 1,
    p_warehouse_id := 1,
    p_movement_type := 'IN',
    p_quantity := 100,
    p_reference_type := 'PURCHASE_ORDER',
    p_reference_id := 1,
    p_notes := 'Test incoming stock'
);

-- Test 2: Check reorder alerts
SELECT * FROM check_reorder_points()
WHERE priority IN ('CRITICAL', 'HIGH')
LIMIT 10;

-- Test 3: Calculate stock valuation
SELECT 
    product_name,
    total_quantity,
    unit_cost,
    total_value
FROM calculate_stock_value('AVG')
ORDER BY total_value DESC
LIMIT 10;

-- Test 4: Transfer stock between warehouses
SELECT transfer_stock(
    p_product_id := 1,
    p_from_warehouse_id := 1,
    p_to_warehouse_id := 2,
    p_quantity := 50,
    p_notes := 'Test transfer'
);
```

---

### Component 4: Run Analytics Pipeline

#### Basic Execution

```bash
cd etl_pipeline

# Activate virtual environment if not already active
source ../venv/bin/activate  # Linux/Mac
# or
..\venv\Scripts\activate  # Windows

# Run complete pipeline (Extract → Transform → Load → Report)
python main.py

# Expected execution time: 5-10 minutes for 500K records
```

**Console Output:**
```
🚀 Starting Inventory Analytics ETL Pipeline
============================================

[2025-10-28 14:30:00] Phase 1: EXTRACT
-------------------------------------------
📂 Loading data from CSV files...
  ✓ warehouses.csv (10 records)
  ✓ products.csv (5,000 records)
  ✓ stock.csv (46,000 records)
  ✓ stock_movements.csv (500,000 records)

📊 Data Quality Checks:
  ✓ Missing values: 0.43% (within threshold)
  ✓ Duplicate records: 0
  ✓ Invalid dates: 0
  ✓ Negative quantities: 0
  Quality Score: 99.57% ✅

[2025-10-28 14:32:15] Phase 2: TRANSFORM
-------------------------------------------
⚙️  Calculating inventory metrics...
  ✓ Stock turnover (8.5x annually)
  ✓ Days on hand (42.9 days avg)
  ✓ Dead stock detection (327 products)
  ✓ Reorder point analysis

⚙️  Analyzing movement patterns...
  ✓ Velocity calculations
  ✓ Peak period detection
  ✓ Trend analysis
  ✓ Seasonal patterns

⚙️  Evaluating warehouse performance...
  ✓ Utilization rates (78.5% avg)
  ✓ Efficiency scores
  ✓ Performance grading

⚙️  Computing financial metrics...
  ✓ ABC analysis (Pareto classification)
  ✓ Inventory valuation ($125.7M)
  ✓ Holding costs ($6.3M annually)

[2025-10-28 14:35:30] Phase 3: LOAD
-------------------------------------------
💾 Exporting results...
  ✓ inventory_metrics.parquet (2.3 MB)
  ✓ movement_analytics.parquet (15.7 MB)
  ✓ warehouse_performance.parquet (0.5 MB)
  ✓ financial_metrics.parquet (1.8 MB)
  Total size: 20.3 MB (85% compression)

[2025-10-28 14:36:45] Phase 4: REPORT
-------------------------------------------
📄 Generating reports...
  ✓ inventory_analytics_report.html
  ✓ inventory_metrics.xlsx (5 sheets)
  ✓ executive_summary.html

🎉 Pipeline completed successfully!
Total execution time: 6 minutes 45 seconds

📊 Key Findings:
  • 27 products out of stock (CRITICAL)
  • 52 products below reorder point (HIGH)
  • Dead stock increased 15% vs last month
  • Jakarta Main warehouse at 95% capacity
  • Total inventory value: $125.7M
```

#### Advanced Usage

```bash
# Skip extraction (use cached data)
python main.py --skip-extract

# Skip loading (transformation only)
python main.py --skip-load

# Skip reporting (just process data)
python main.py --skip-report

# Custom configuration
python main.py --config production_config.yaml

# Dry run (validate configuration)
python main.py --dry-run

# Verbose logging
python main.py --verbose

# Debug mode
python main.py --debug

# Process specific date range
python main.py --start-date 2025-01-01 --end-date 2025-10-28

# Run specific modules only
python main.py --modules inventory,warehouse
```

#### Incremental Loading

```bash
# First run (full load)
python main.py

# Subsequent runs (incremental - only new data)
python main.py --incremental

# This processes only records newer than last run
# Significantly faster for daily updates
```

#### Output Files Location

```bash
# Check generated files
ls -lh reports/
ls -lh data/output/parquet/
ls -lh logs/

# Reports directory structure:
reports/
├── inventory_analytics_report.html  # Interactive HTML report
├── inventory_metrics.xlsx            # Excel workbook
├── warehouse_performance.pdf         # PDF report (if enabled)
└── executive_summary.html            # Executive dashboard

# Data output directory:
data/output/
├── parquet/                          # Compressed data files
│   ├── inventory_metrics.parquet
│   ├── movement_analytics.parquet
│   ├── warehouse_performance.parquet
│   └── financial_metrics.parquet
├── csv/                              # CSV exports (if enabled)
└── summary/                          # Summary tables
    ├── daily_summary.csv
    ├── monthly_summary.csv
    └── product_summary.csv

# Logs directory:
logs/
├── etl_2025-10-28_143000.log        # Detailed execution log
├── errors_2025-10-28.log            # Error log (if any)
└── performance_2025-10-28.log       # Performance metrics
```

---

### Component 5: Schedule Automated Runs

#### Option 1: Linux/Mac Cron

```bash
# Edit crontab
crontab -e

# Add daily run at 2 AM
0 2 * * * cd /path/to/etl_pipeline && /path/to/venv/bin/python main.py >> logs/cron.log 2>&1

# Add weekly full report on Monday at 8 AM
0 8 * * 1 cd /path/to/etl_pipeline && /path/to/venv/bin/python main.py --full-report >> logs/cron_weekly.log 2>&1

# List scheduled jobs
crontab -l
```

**Cron Schedule Examples:**
```bash
# Every day at 2 AM
0 2 * * * /path/to/script.sh

# Every Monday at 8 AM
0 8 * * 1 /path/to/script.sh

# Every hour
0 * * * * /path/to/script.sh

# Every 6 hours
0 */6 * * * /path/to/script.sh

# First day of month at 9 AM
0 9 1 * * /path/to/script.sh
```

#### Option 2: Windows Task Scheduler

**Via GUI:**
1. Open Task Scheduler (Win + R → `taskschd.msc`)
2. Action → Create Basic Task
3. Name: "Inventory ETL Pipeline"
4. Trigger: Daily at 2:00 AM
5. Action: Start a program
   - Program: `C:\path\to\venv\Scripts\python.exe`
   - Arguments: `C:\path\to\etl_pipeline\main.py`
   - Start in: `C:\path\to\etl_pipeline`
6. Finish

**Via PowerShell:**
```powershell
# Create scheduled task
$action = New-ScheduledTaskAction -Execute "C:\path\to\venv\Scripts\python.exe" -Argument "C:\path\to\etl_pipeline\main.py" -WorkingDirectory "C:\path\to\etl_pipeline"

$trigger = New-ScheduledTaskTrigger -Daily -At 2am

$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest

Register-ScheduledTask -TaskName "InventoryETL" -Action $action -Trigger $trigger -Principal $principal -Description "Daily inventory analytics pipeline"
```

#### Option 3: Apache Airflow (Production-Grade)

**DAG Definition (`inventory_etl_dag.py`):**
```python
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import timedelta
import os

# Default arguments
default_args = {
    'owner': 'data-team',
    'depends_on_past': False,
    'email': ['alerts@company.com'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=30),
    'execution_timeout': timedelta(hours=2)
}

# Define DAG
dag = DAG(
    'inventory_etl_pipeline',
    default_args=default_args,
    description='Daily inventory analytics ETL',
    schedule_interval='0 2 * * *',  # Daily at 2 AM
    start_date=days_ago(1),
    catchup=False,
    tags=['inventory', 'analytics', 'etl']
)

# Task 1: Data validation
validate_data = BashOperator(
    task_id='validate_data',
    bash_command='cd /path/to/etl_pipeline && python main.py --dry-run',
    dag=dag
)

# Task 2: Run ETL
run_etl = BashOperator(
    task_id='run_etl_pipeline',
    bash_command='cd /path/to/etl_pipeline && python main.py --incremental',
    dag=dag
)

# Task 3: Send report
def send_report_email(**context):
    """Send report via email"""
    from airflow.utils.email import send_email
    
    subject = f"Inventory Analytics Report - {context['ds']}"
    html_content = open('/path/to/reports/executive_summary.html').read()
    
    send_email(
        to=['manager@company.com'],
        subject=subject,
        html_content=html_content,
        files=['/path/to/reports/inventory_metrics.xlsx']
    )

send_report = PythonOperator(
    task_id='send_report',
    python_callable=send_report_email,
    provide_context=True,
    dag=dag
)

# Task 4: Archive old data (monthly)
archive_data = BashOperator(
    task_id='archive_old_data',
    bash_command='cd /path/to/etl_pipeline && python archive_old_data.py',
    dag=dag,
    trigger_rule='all_success'
)

# Define task dependencies
validate_data >> run_etl >> send_report >> archive_data
```

**Start Airflow:**
```bash
# Initialize database
airflow db init

# Create user
airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@company.com

# Start web server
airflow webserver --port 8080

# Start scheduler (in another terminal)
airflow scheduler

# Access UI at http://localhost:8080
```

---

## 📊 Sample Outputs

### 1. HTML Analytics Report

**Features:**
- Interactive tables with sorting/filtering
- Charts and visualizations
- Executive summary dashboard
- Drill-down capabilities

**Screenshot Description:**
```
┌─────────────────────────────────────────────────┐
│     Inventory Analytics Dashboard               │
├─────────────────────────────────────────────────┤
│  📊 Key Metrics                                 │
│  • Total Inventory Value: $125,750,000         │
│  • Stock Turnover: 8.5x                        │
│  • Average Days on Hand: 42.9 days             │
│  • Fill Rate: 94.3%                            │
├─────────────────────────────────────────────────┤
│  ⚠️  Critical Alerts                           │
│  • 27 products OUT OF STOCK                    │
│  • 52 products BELOW REORDER POINT             │
│  • Jakarta warehouse at 95% capacity           │
├─────────────────────────────────────────────────┤
│  📈 Top Performers (by value)                  │
│  1. Gaming Laptop GTX-9000    $8,500,000      │
│  2. 4K Monitor Ultra HD       $6,200,000      │
│  3. Office Desk Executive     $4,800,000      │
├─────────────────────────────────────────────────┤
│  📉 Dead Stock (180+ days no movement)        │
│  • 327 products (6.5% of total)               │
│  • Total value: $2,150,000                    │
│  • Recommended: Clearance sale                │
└─────────────────────────────────────────────────┘
```

### 2. Excel Workbook (inventory_metrics.xlsx)

**Sheet 1: Summary**
| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Inventory Value | $125.7M | N/A | ✅ |
| Stock Turnover | 8.5x | 10x | ⚠️ |
| Days on Hand | 42.9 | 36.5 | ⚠️ |
| Fill Rate | 94.3% | 95% | ⚠️ |
| Accuracy | 98.7% | 99% | ⚠️ |

**Sheet 2: ABC Analysis**
| Class | Products | % Products | Value | % Value |
|-------|----------|------------|-------|---------|
| A | 1,000 | 20% | $100.6M | 80% |
| B | 1,500 | 30% | $18.9M | 15% |
| C | 2,500 | 50% | $6.3M | 5% |

**Sheet 3: Warehouse Performance**
| Warehouse | Utilization | Efficiency | Score | Grade |
|-----------|-------------|------------|-------|-------|
| Jakarta Main | 85.5% | 90.5% | 88.8 | A |
| Surabaya DC | 78.2% | 85.3% | 82.1 | B |
| Bandung Regional | 72.1% | 80.7% | 76.8 | C |

**Sheet 4: Reorder Alerts**
| Product | Warehouse | Stock | Reorder | Priority |
|---------|-----------|-------|---------|----------|
| Gaming Laptop | Jakarta | 0 | 50 | CRITICAL |
| Office Chair | Surabaya | 15 | 100 | HIGH |

**Sheet 5: Movement Trends**
| Month | Inbound | Outbound | Net | Turnover |
|-------|---------|----------|-----|----------|
| Jan 2025 | 45,230 | 42,180 | +3,050 | 8.2x |
| Feb 2025 | 38,920 | 40,150 | -1,230 | 8.8x |
| Mar 2025 | 52,340 | 48,920 | +3,420 | 9.1x |

### 3. Reorder Alert Output (Console/Email)

```
╔══════════════════════════════════════════════════════════════╗
║         🚨 INVENTORY REORDER ALERTS - URGENT ACTION REQUIRED ║
╠══════════════════════════════════════════════════════════════╣
║ Generated: 2025-10-28 02:00:00                              ║
║ Critical Items: 27 | High Priority: 52 | Total: 79          ║
╠══════════════════════════════════════════════════════════════╣

CRITICAL PRIORITY (OUT OF STOCK)
────────────────────────────────────────────────────────────
Product: Gaming Laptop GTX-9000
SKU: LAP-GTX-9000
Warehouse: Jakarta Main Warehouse
Current Stock: 0 units
Reorder Point: 50 units
Recommended Order: 200 units
Last Sale: 2 days ago
Estimated Stockout: NOW
────────────────────────────────────────────────────────────
Product: 4K Monitor Ultra HD
SKU: MON-4K-ULTRA
Warehouse: Surabaya Distribution Center
Current Stock: 0 units
Reorder Point: 30 units
Recommended Order: 120 units
Last Sale: 1 day ago
Estimated Stockout: NOW
────────────────────────────────────────────────────────────
[... 25 more critical items ...]

HIGH PRIORITY (BELOW 50% OF REORDER POINT)
────────────────────────────────────────────────────────────
Product: Office Chair Ergonomic Pro
SKU: CHAIR-ERG-PRO
Warehouse: Surabaya Distribution Center
Current Stock: 15 units
Reorder Point: 100 units
Stock Deficit: 85 units
Days Until Stockout: 3 days
Recommended Action: URGENT REORDER
────────────────────────────────────────────────────────────
[... 51 more high priority items ...]

╠══════════════════════════════════════════════════════════════╣
║ 📊 SUMMARY STATISTICS                                        ║
╠══════════════════════════════════════════════════════════════╣
║ Total Affected Warehouses: 8 out of 10                      ║
║ Total Affected Categories: 15                                ║
║ Estimated Lost Sales (if not restocked): $2,350,000         ║
║ Recommended Total Purchase Value: $5,600,000                ║
╚══════════════════════════════════════════════════════════════╝

Action Required:
✓ Review and approve purchase orders
✓ Contact suppliers for expedited delivery
✓ Consider inter-warehouse transfers
✓ Update sales forecasts

Next Alert: Tomorrow 02:00 AM
```

### 4. Stock Valuation Comparison

```sql
-- Query to compare valuation methods
SELECT 
    p.name as product_name,
    p.sku,
    fifo.unit_cost as fifo_cost,
    lifo.unit_cost as lifo_cost,
    avg.unit_cost as avg_cost,
    fifo.total_value as fifo_value,
    lifo.total_value as lifo_value,
    avg.total_value as avg_value,
    (fifo.total_value - avg.total_value) as fifo_vs_avg_diff
FROM products p
LEFT JOIN calculate_stock_value('FIFO') fifo ON fifo.product_id = p.product_id
LEFT JOIN calculate_stock_value('LIFO') lifo ON lifo.product_id = p.product_id
LEFT JOIN calculate_stock_value('AVG') avg ON avg.product_id = p.product_id
WHERE p.is_active = true
ORDER BY fifo.total_value DESC
LIMIT 10;
```

**Output:**
```
┌────────────────────┬────────┬──────┬──────┬──────┬─────────┬──────────┬──────────┬─────────┐
│ Product            │ SKU    │ FIFO │ LIFO │ AVG  │ FIFO    │ LIFO Val │ AVG Val  │ Diff    │
│                    │        │ Cost │ Cost │ Cost │ Value   │          │          │         │
├────────────────────┼────────┼──────┼──────┼──────┼─────────┼──────────┼──────────┼─────────┤
│ Gaming Laptop      │ GTX900 │ 1850 │ 1920 │ 1885 │ 8500000 │ 8832000  │ 8662500  │ -162500 │
│ 4K Monitor         │ MON4K  │ 620  │ 645  │ 632  │ 6200000 │ 6450000  │ 6320000  │ -120000 │
│ Office Desk        │ DESK01 │ 480  │ 495  │ 488  │ 4800000 │ 4950000  │ 4880000  │  -80000 │
└────────────────────┴────────┴──────┴──────┴──────┴─────────┴──────────┴──────────┴─────────┘

Summary:
• FIFO Total: $125,750,000
• LIFO Total: $130,200,000 (+3.5%)
• AVG Total:  $127,800,000 (+1.6%)

Recommendation: Use AVG method for consistent reporting
Impact: LIFO shows $4.45M higher inventory value (inflationary period)
```

### 5. Warehouse Performance Dashboard

```
╔════════════════════════════════════════════════════════╗
║       WAREHOUSE PERFORMANCE SCORECARD - Q4 2025       ║
╠════════════════════════════════════════════════════════╣

🏆 TOP PERFORMER: Jakarta Main Warehouse
────────────────────────────────────────────────────────
Overall Score: 88.8/100 (Grade: A)

Performance Breakdown:
├─ Utilization Rate: 85.5%      [████████░░] 8.5/10
├─ Inbound Efficiency: 92.3%    [█████████░] 9.2/10
├─ Outbound Efficiency: 88.7%   [████████░░] 8.9/10
└─ Accuracy Rate: 98.2%         [█████████░] 9.8/10

Key Metrics:
• Total Inventory Value: $45.2M
• Daily Throughput: 2,450 units
• Average Pick Time: 3.2 minutes
• Order Accuracy: 98.2%
• Space Utilization: 85.5%

Strengths:
✓ Excellent inbound processing speed
✓ High accuracy rate
✓ Optimal space utilization

Areas for Improvement:
⚠ Outbound picking routes (optimize with WMS)
⚠ Peak hour congestion (10-11 AM)

────────────────────────────────────────────────────────

📊 WAREHOUSE COMPARISON
────────────────────────────────────────────────────────
Warehouse          | Score | Grade | Utilization | Efficiency
──────────────────|-------|-------|-------------|------------
Jakarta Main      | 88.8  |   A   |    85.5%    |    90.5%
Surabaya DC       | 82.1  |   B   |    78.2%    |    85.3%
Bandung Regional  | 76.8  |   C   |    72.1%    |    80.7%
Yogya Branch      | 74.5  |   C   |    68.9%    |    78.2%
Medan Regional    | 72.3  |   C   |    65.3%    |    75.8%

📈 TRENDS (vs Last Quarter)
────────────────────────────────────────────────────────
Overall Performance:     +3.2%  ↑
Average Utilization:     +2.8%  ↑
Inbound Efficiency:      +5.1%  ↑
Outbound Efficiency:     -1.2%  ↓ (needs attention)
Accuracy:               +0.8%  ↑

🎯 RECOMMENDATIONS
────────────────────────────────────────────────────────
1. Deploy WMS at all locations (Est. +15% efficiency)
2. Optimize picking routes in Surabaya (Est. +8% speed)
3. Add staff during peak hours (10-11 AM, 2-3 PM)
4. Rebalance inventory (transfer slow items from Medan)
5. Conduct quarterly training on accuracy protocols

╚════════════════════════════════════════════════════════╝
```

---

## ⚡ Performance Considerations

### Database Performance

#### Indexing Strategy

**Critical Indexes:**
```sql
-- Composite indexes for common queries
CREATE INDEX idx_stock_product_warehouse ON stock(product_id, warehouse_id);
CREATE INDEX idx_movements_product_date ON stock_movements(product_id, occurred_at DESC);
CREATE INDEX idx_movements_warehouse_date ON stock_movements(warehouse_id, occurred_at DESC);

-- Covering indexes for reporting
CREATE INDEX idx_products_category_active ON products(category_id, is_active) 
INCLUDE (name, sku, unit_price);

-- Foreign key indexes (automatic in some databases)
CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_products_supplier ON products(supplier_id);
CREATE INDEX idx_po_details_order ON purchase_order_details(purchase_order_id);
