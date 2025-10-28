# Warehouse Data Generator

Generator data realistis untuk sistem warehouse management dengan distribusi Pareto, seasonal patterns, dan data quality issues.

## 🚀 Quick Start

### 1. Installation

```bash
# Clone atau extract project
cd data_generator

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Edit `config.yaml` untuk customize data generation:

```yaml
data_volume:
  num_products: 5000
  num_stock_movements: 500000
  # ... other parameters

time_range:
  start_date: "2023-01-01"
  end_date: "2025-10-28"
```

### 3. Generate Data

```bash
# Run dengan config.yaml
python generate_data.py

# Output akan tersimpan di folder output/
```

### 4. Hasil

Setelah selesai, Anda akan mendapatkan:
- ✅ 11 CSV files dengan data realistis
- ✅ `summary.json` dengan statistik generation
- ✅ Data siap import ke database

---

## ⚙️ Configuration Guide

### Data Volume

Sesuaikan volume data di `config.yaml`:

```yaml
data_volume:
  num_warehouses: 10          # Jumlah gudang
  num_products: 5000          # Produk unik
  num_categories: 50          # Kategori
  num_suppliers: 200          # Supplier
  num_purchase_orders: 100000 # Purchase orders
  num_sales_orders: 200000    # Sales orders
  num_stock_movements: 500000 # Movement history
```

### Business Rules

```yaml
business_rules:
  pareto_products_pct: 0.20        # 20% hot products
  pareto_movement_pct: 0.80        # Generate 80% movements
  data_quality_issue_rate: 0.05    # 5% data quality issues
```

### Seasonal Patterns

```yaml
seasonal_patterns:
  Gaming: [6, 7, 12]              # Peak di Juni, Juli, Desember
  "Office Equipment": [1, 8, 9]   # Peak di tahun ajaran
  Electronics: [11, 12]           # Peak di Black Friday/Natal
```

### Output Configuration

```yaml
output:
  output_dir: "output"    # Output directory name
  format: "csv"           # csv, sql, atau json
  generate_summary: true  # Generate summary.json
```

---

## 📊 Output Files

### Master Data
| File | Records | Description |
|------|---------|-------------|
| `warehouses.csv` | 10 | Data gudang dengan lokasi |
| `categories.csv` | 50 | Kategori produk dengan hierarki |
| `suppliers.csv` | 200 | Data supplier |
| `products.csv` | 5,000 | Master produk dengan pricing |

### Transactional Data
| File | Records | Description |
|------|---------|-------------|
| `purchase_orders.csv` | 100,000 | Header purchase orders |
| `purchase_order_details.csv` | ~350,000 | Detail items PO |
| `sales_orders.csv` | 200,000 | Header sales orders |
| `sales_order_details.csv` | ~600,000 | Detail items SO |

### Inventory Data
| File | Records | Description |
|------|---------|-------------|
| `stock.csv` | ~46,000 | Current stock per warehouse |
| `stock_movements.csv` | 500,000 | Movement history 2 tahun |

### Audit Data
| File | Records | Description |
|------|---------|-------------|
| `audit_log.csv` | 1,000 | Sample audit trail |
| `summary.json` | 1 | Generation statistics |

---

## 🗄️ Import to Database

### Option 1: MySQL LOAD DATA (Recommended - Fastest)

```sql
-- Disable foreign key checks
SET FOREIGN_KEY_CHECKS = 0;

-- Load master data first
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

LOAD DATA LOCAL INFILE 'output/suppliers.csv'
INTO TABLE suppliers
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE 'output/products.csv'
INTO TABLE products
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

-- Load transactional data
LOAD DATA LOCAL INFILE 'output/purchase_orders.csv'
INTO TABLE purchase_orders
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE 'output/purchase_order_details.csv'
INTO TABLE purchase_order_details
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE 'output/sales_orders.csv'
INTO TABLE sales_orders
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE 'output/sales_order_details.csv'
INTO TABLE sales_order_details
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

-- Load inventory data
LOAD DATA LOCAL INFILE 'output/stock.csv'
INTO TABLE stock
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE 'output/stock_movements.csv'
INTO TABLE stock_movements
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE 'output/audit_log.csv'
INTO TABLE audit_log
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

-- Re-enable foreign keys
SET FOREIGN_KEY_CHECKS = 1;
```

### Option 2: Bash Script untuk Batch Import

Buat file `import_data.sh`:

```bash
#!/bin/bash

DB_USER="root"
DB_PASS="your_password"
DB_NAME="warehouse_db"
DATA_DIR="output"

echo "🚀 Starting data import..."

# Array of tables in dependency order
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

Jalankan:
```bash
chmod +x import_data.sh
./import_data.sh
```

### Option 3: Python Script untuk Import

```python
import mysql.connector
import csv
import os

def import_csv_to_mysql(csv_file, table_name, db_config):
    """Import CSV file to MySQL table"""
    print(f"📥 Importing {table_name}...")
    
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor()
    
    # Disable foreign key checks
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        
        for row in reader:
            # Handle None values
            values = [None if v == '' else v for v in row.values()]
            
            placeholders = ', '.join(['%s'] * len(values))
            columns_str = ', '.join(columns)
            query = f"INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders})"
            
            try:
                cursor.execute(query, values)
            except Exception as e:
                print(f"Error inserting row: {e}")
                continue
    
    # Enable foreign key checks
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print(f"✅ {table_name} imported")

# Configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'your_password',
    'database': 'warehouse_db'
}

# Import tables in order
tables = [
    'warehouses', 'categories', 'suppliers', 'products',
    'purchase_orders', 'purchase_order_details',
    'sales_orders', 'sales_order_details',
    'stock', 'stock_movements', 'audit_log'
]

for table in tables:
    csv_file = f"output/{table}.csv"
    if os.path.exists(csv_file):
        import_csv_to_mysql(csv_file, table, db_config)
    else:
        print(f"⚠️  {csv_file} not found")

print("🎉 Import completed!")
```

---

## 📈 Data Validation

### Check Data Distribution

```sql
-- 1. Verify Pareto distribution (20/80 rule)
SELECT 
    COUNT(DISTINCT product_id) as total_products,
    COUNT(*) as total_movements
FROM stock_movements;

-- 2. Check seasonal patterns
SELECT 
    MONTH(occurred_at) as month,
    COUNT(*) as movement_count
FROM stock_movements sm
JOIN products p ON sm.product_id = p.id
JOIN categories c ON p.category_id = c.id
WHERE c.name LIKE '%Gaming%'
GROUP BY month
ORDER BY movement_count DESC;

-- 3. Products below reorder point
SELECT 
    COUNT(*) as critical_count,
    COUNT(*) * 100.0 / (SELECT COUNT(*) FROM stock) as percentage
FROM stock
WHERE quantity < reorder_point;

-- 4. Data quality issues
SELECT 
    COUNT(*) as products_without_category,
    COUNT(*) * 100.0 / (SELECT COUNT(*) FROM products) as percentage
FROM products
WHERE category_id IS NULL;

-- 5. Movement type distribution
SELECT 
    movement_type,
    COUNT(*) as count,
    COUNT(*) * 100.0 / (SELECT COUNT(*) FROM stock_movements) as percentage
FROM stock_movements
GROUP BY movement_type
ORDER BY count DESC;
```

---

## 🔧 Troubleshooting

### Problem: Memory Error

**Solution:** Kurangi volume data di `config.yaml`

```yaml
data_volume:
  num_stock_movements: 100000  # Reduce from 500000
```

### Problem: Import Fails - Foreign Key Constraint

**Solution:** Import dalam urutan yang benar:
1. Master tables (warehouses, categories, suppliers)
2. Products
3. Orders & Details
4. Stock & Movements

### Problem: CSV Encoding Issues

**Solution:** Pastikan file CSV dalam UTF-8:

```python
# In config.yaml
output:
  csv:
    encoding: "utf-8"
```

### Problem: Datetime Format Error

**Solution:** MySQL datetime format harus `YYYY-MM