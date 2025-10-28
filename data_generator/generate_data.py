import random
import csv
import os
import yaml
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
from pathlib import Path
import json

# Konfigurasi untuk progress tracking
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    print("Install tqdm untuk progress bar: pip install tqdm")

@dataclass
class Config:
    """Konfigurasi parameter data generation"""
    # Volume data
    num_warehouses: int = 10
    num_products: int = 5000
    num_categories: int = 50
    num_suppliers: int = 200
    num_stock_records: int = 100000
    num_stock_movements: int = 500000
    num_purchase_orders: int = 100000
    num_sales_orders: int = 200000
    
    # Time range
    start_date: datetime = datetime(2023, 1, 1)
    end_date: datetime = datetime(2025, 10, 28)
    
    # Data quality
    data_quality_issue_rate: float = 0.05  # 5% records dengan issues
    
    # Business rules
    pareto_products_pct: float = 0.20  # 20% produk hot
    pareto_movement_pct: float = 0.80  # 80% movements
    
    # Output
    output_dir: str = "output"
    output_format: str = "csv"  # csv atau sql
    
    # Database connection (opsional untuk direct insert)
    db_host: str = "localhost"
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "warehouse_db"
    
    @classmethod
    def from_yaml(cls, yaml_file: str = "config.yaml") -> "Config":
        """Load configuration from YAML file"""
        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            # Parse configuration
            config = cls()
            
            # Data volume
            if 'data_volume' in config_data:
                dv = config_data['data_volume']
                config.num_warehouses = dv.get('num_warehouses', 10)
                config.num_products = dv.get('num_products', 5000)
                config.num_categories = dv.get('num_categories', 50)
                config.num_suppliers = dv.get('num_suppliers', 200)
                config.num_stock_records = dv.get('num_stock_records', 100000)
                config.num_stock_movements = dv.get('num_stock_movements', 500000)
                config.num_purchase_orders = dv.get('num_purchase_orders', 100000)
                config.num_sales_orders = dv.get('num_sales_orders', 200000)
            
            # Time range
            if 'time_range' in config_data:
                tr = config_data['time_range']
                config.start_date = datetime.fromisoformat(tr.get('start_date', '2023-01-01'))
                config.end_date = datetime.fromisoformat(tr.get('end_date', '2025-10-28'))
            
            # Business rules
            if 'business_rules' in config_data:
                br = config_data['business_rules']
                config.data_quality_issue_rate = br.get('data_quality_issue_rate', 0.05)
                config.pareto_products_pct = br.get('pareto_products_pct', 0.20)
                config.pareto_movement_pct = br.get('pareto_movement_pct', 0.80)
            
            # Output
            if 'output' in config_data:
                out = config_data['output']
                config.output_dir = out.get('output_dir', 'output')
                config.output_format = out.get('format', 'csv')
            
            # Database (optional)
            if 'database' in config_data:
                db = config_data['database']
                config.db_host = db.get('host', 'localhost')
                config.db_user = db.get('username', 'root')
                config.db_password = db.get('password', '')
                config.db_name = db.get('database', 'warehouse_db')
            
            return config
            
        except FileNotFoundError:
            print(f"⚠️  Config file '{yaml_file}' not found. Using default configuration.")
            return cls()
        except Exception as e:
            print(f"⚠️  Error loading config: {e}. Using default configuration.")
            return cls()

class DataGenerator:
    """Main class untuk generate warehouse data"""
    
    def __init__(self, config: Config):
        self.config = config
        self.data = {}
        self.stats = defaultdict(int)
        
        # Indonesian names dan data
        self.indonesian_cities = [
            "Jakarta", "Surabaya", "Bandung", "Medan", "Semarang",
            "Makassar", "Palembang", "Tangerang", "Depok", "Bekasi",
            "Bogor", "Malang", "Yogyakarta", "Balikpapan", "Pontianak"
        ]
        
        self.indonesian_provinces = [
            "DKI Jakarta", "Jawa Barat", "Jawa Timur", "Jawa Tengah",
            "Sumatera Utara", "Banten", "Sulawesi Selatan", "Sumatera Selatan",
            "Kalimantan Timur", "DI Yogyakarta"
        ]
        
        self.product_prefixes = [
            "Laptop", "Mouse", "Keyboard", "Monitor", "Speaker",
            "Headset", "Webcam", "Printer", "Scanner", "Router",
            "Switch", "Cable", "Adaptor", "Charger", "Powerbank",
            "SSD", "HDD", "RAM", "Processor", "Motherboard"
        ]
        
        self.category_names = [
            "Electronics", "Computers", "Peripherals", "Networking",
            "Storage", "Audio", "Video", "Gaming", "Office Equipment",
            "Accessories", "Cables & Connectors", "Power Supply",
            "Cooling Systems", "Cases & Covers", "Smart Home",
            "Wearables", "Mobile Accessories", "Photography",
            "Software", "Services"
        ]
        
        # Seasonal categories (lebih laku di bulan tertentu)
        self.seasonal_patterns = {
            "Gaming": [6, 7, 12],  # Juni, Juli, Desember (liburan)
            "Office Equipment": [1, 8, 9],  # Tahun ajaran baru
            "Electronics": [11, 12],  # Black Friday, Natal
            "Smart Home": [1, 6, 12],  # Renovasi rumah
        }
        
        # Hot products (20% yang generate 80% movements)
        self.hot_product_ids = []
        
    def generate_all(self):
        """Generate semua data sesuai urutan dependency"""
        print("🚀 Memulai Data Generation...")
        print(f"📊 Target: {self.config.num_products:,} products, {self.config.num_stock_movements:,} movements")
        print("-" * 80)
        
        # Buat output directory
        os.makedirs(self.config.output_dir, exist_ok=True)
        
        # Generate master data dulu
        self.generate_warehouses()
        self.generate_categories()
        self.generate_suppliers()
        self.generate_products()
        
        # Generate transactional data
        self.generate_purchase_orders()
        self.generate_sales_orders()
        self.generate_stock_movements()
        self.generate_current_stock()
        
        # Generate audit log
        self.generate_audit_log()
        
        # Export data
        self.export_data()
        
        # Print summary
        self.print_summary()
        
    def generate_warehouses(self):
        """Generate data warehouses"""
        print("\n📦 Generating Warehouses...")
        warehouses = []
        
        for i in range(1, self.config.num_warehouses + 1):
            city = random.choice(self.indonesian_cities)
            warehouse = {
                'id': i,
                'code': f"WH{i:03d}",
                'name': f"Gudang {city} {i}",
                'address': f"Jl. Industri No. {random.randint(1, 999)}",
                'city': city,
                'province': random.choice(self.indonesian_provinces),
                'phone': f"021{random.randint(10000000, 99999999)}",
                'manager': self._generate_name(),
                'created_at': self._random_datetime(
                    self.config.start_date, 
                    self.config.start_date + timedelta(days=30)
                ),
                'created_by': 'system',
                'updated_at': None,
                'updated_by': None
            }
            warehouses.append(warehouse)
        
        self.data['warehouses'] = warehouses
        self.stats['warehouses'] = len(warehouses)
        print(f"✅ Generated {len(warehouses)} warehouses")
        
    def generate_categories(self):
        """Generate data categories dengan hierarki"""
        print("\n📁 Generating Categories...")
        categories = []
        
        # Parent categories (30%)
        num_parents = int(self.config.num_categories * 0.3)
        parent_ids = []
        
        for i in range(1, num_parents + 1):
            category = {
                'id': i,
                'code': f"CAT{i:03d}",
                'name': random.choice(self.category_names),
                'description': f"Kategori untuk {self.category_names[i % len(self.category_names)]}",
                'parent_category_id': None,
                'created_at': self._random_datetime(
                    self.config.start_date,
                    self.config.start_date + timedelta(days=30)
                )
            }
            categories.append(category)
            parent_ids.append(i)
        
        # Child categories (70%)
        for i in range(num_parents + 1, self.config.num_categories + 1):
            category = {
                'id': i,
                'code': f"CAT{i:03d}",
                'name': f"Sub-{random.choice(self.category_names)} {i}",
                'description': f"Sub-kategori untuk produk spesifik",
                'parent_category_id': random.choice(parent_ids),
                'created_at': self._random_datetime(
                    self.config.start_date,
                    self.config.start_date + timedelta(days=60)
                )
            }
            categories.append(category)
        
        self.data['categories'] = categories
        self.stats['categories'] = len(categories)
        print(f"✅ Generated {len(categories)} categories ({num_parents} parents)")
        
    def generate_suppliers(self):
        """Generate data suppliers"""
        print("\n🏭 Generating Suppliers...")
        suppliers = []
        
        for i in range(1, self.config.num_suppliers + 1):
            supplier = {
                'id': i,
                'code': f"SUP{i:04d}",
                'name': f"PT {self._generate_company_name()}",
                'contact_person': self._generate_name(),
                'phone': f"021{random.randint(10000000, 99999999)}",
                'email': f"supplier{i}@example.com",
                'address': f"Jl. Supplier {random.randint(1, 999)}",
                'created_at': self._random_datetime(
                    self.config.start_date,
                    self.config.start_date + timedelta(days=90)
                )
            }
            suppliers.append(supplier)
        
        self.data['suppliers'] = suppliers
        self.stats['suppliers'] = len(suppliers)
        print(f"✅ Generated {len(suppliers)} suppliers")
        
    def generate_products(self):
        """Generate data products dengan Pareto distribution"""
        print("\n📱 Generating Products...")
        products = []
        
        iterator = tqdm(range(1, self.config.num_products + 1)) if HAS_TQDM else range(1, self.config.num_products + 1)
        
        for i in iterator:
            # Data quality issue: 5% produk tanpa category/supplier
            has_issue = random.random() < self.config.data_quality_issue_rate
            
            product = {
                'id': i,
                'sku': f"SKU-{i:06d}",
                'name': f"{random.choice(self.product_prefixes)} {random.choice(['Pro', 'Plus', 'Elite', 'Standard', 'Basic'])} {i}",
                'category_id': None if has_issue else random.choice(self.data['categories'])['id'],
                'supplier_id': None if has_issue else random.choice(self.data['suppliers'])['id'],
                'unit': random.choice(['pcs', 'unit', 'box', 'pack']),
                'weight': round(random.uniform(0.1, 10.0), 2),
                'length': round(random.uniform(5, 50), 2),
                'width': round(random.uniform(5, 40), 2),
                'height': round(random.uniform(2, 30), 2),
                'purchase_price': round(random.uniform(50000, 5000000), 2),
                'sell_price': round(random.uniform(75000, 7500000), 2),
                'active': random.choice([True] * 95 + [False] * 5),  # 95% aktif
                'created_at': self._random_datetime(
                    self.config.start_date,
                    self.config.start_date + timedelta(days=180)
                )
            }
            products.append(product)
        
        # Tentukan hot products (20% produk untuk 80% movements)
        num_hot = int(self.config.num_products * self.config.pareto_products_pct)
        self.hot_product_ids = [p['id'] for p in random.sample(products, num_hot)]
        
        self.data['products'] = products
        self.stats['products'] = len(products)
        self.stats['hot_products'] = len(self.hot_product_ids)
        print(f"✅ Generated {len(products)} products ({len(self.hot_product_ids)} hot products)")
        
    def generate_purchase_orders(self):
        """Generate purchase orders dengan details"""
        print("\n🛒 Generating Purchase Orders...")
        
        purchase_orders = []
        purchase_order_details = []
        detail_id = 1
        
        iterator = tqdm(range(1, self.config.num_purchase_orders + 1)) if HAS_TQDM else range(1, self.config.num_purchase_orders + 1)
        
        for i in iterator:
            po_date = self._random_datetime(self.config.start_date, self.config.end_date)
            
            po = {
                'id': i,
                'po_number': f"PO-{po_date.year}{po_date.month:02d}-{i:05d}",
                'supplier_id': random.choice(self.data['suppliers'])['id'],
                'warehouse_id': random.choice(self.data['warehouses'])['id'],
                'status': random.choices(
                    ['DRAFT', 'ORDERED', 'RECEIVED', 'CLOSED', 'CANCELLED'],
                    weights=[5, 20, 40, 30, 5]
                )[0],
                'ordered_at': po_date,
                'expected_arrival_date': (po_date + timedelta(days=random.randint(3, 30))).date(),
                'total_amount': 0,  # Will calculate
                'created_by': random.choice(['admin', 'purchasing', 'manager'])
            }
            
            # Generate 2-5 detail lines per PO
            num_details = random.randint(2, 5)
            total = 0
            
            for _ in range(num_details):
                # 80% hot products, 20% random
                if random.random() < 0.8 and self.hot_product_ids:
                    product_id = random.choice(self.hot_product_ids)
                else:
                    product_id = random.choice(self.data['products'])['id']
                
                quantity = random.randint(10, 1000)
                unit_price = round(random.uniform(50000, 5000000), 2)
                
                detail = {
                    'id': detail_id,
                    'purchase_order_id': i,
                    'product_id': product_id,
                    'quantity': quantity,
                    'unit_price': unit_price,
                    'received_quantity': quantity if po['status'] in ['RECEIVED', 'CLOSED'] else random.randint(0, quantity)
                }
                
                purchase_order_details.append(detail)
                total += quantity * unit_price
                detail_id += 1
            
            po['total_amount'] = round(total, 2)
            purchase_orders.append(po)
        
        self.data['purchase_orders'] = purchase_orders
        self.data['purchase_order_details'] = purchase_order_details
        self.stats['purchase_orders'] = len(purchase_orders)
        self.stats['purchase_order_details'] = len(purchase_order_details)
        print(f"✅ Generated {len(purchase_orders):,} POs with {len(purchase_order_details):,} details")
        
    def generate_sales_orders(self):
        """Generate sales orders dengan details"""
        print("\n🛍️ Generating Sales Orders...")
        
        sales_orders = []
        sales_order_details = []
        detail_id = 1
        
        iterator = tqdm(range(1, self.config.num_sales_orders + 1)) if HAS_TQDM else range(1, self.config.num_sales_orders + 1)
        
        for i in iterator:
            so_date = self._random_datetime(self.config.start_date, self.config.end_date)
            
            so = {
                'id': i,
                'so_number': f"SO-{so_date.year}{so_date.month:02d}-{i:06d}",
                'customer_name': f"Customer {self._generate_name()}",
                'warehouse_id': random.choice(self.data['warehouses'])['id'],
                'status': random.choices(
                    ['DRAFT', 'CONFIRMED', 'SHIPPED', 'CLOSED', 'CANCELLED'],
                    weights=[5, 15, 35, 40, 5]
                )[0],
                'ordered_at': so_date,
                'total_amount': 0,
                'created_by': random.choice(['sales', 'customer_service', 'admin'])
            }
            
            # Generate 1-5 detail lines per SO (lebih sedikit dari PO)
            num_details = random.randint(1, 5)
            total = 0
            
            for _ in range(num_details):
                # Apply seasonal pattern
                month = so_date.month
                if random.random() < 0.7:  # 70% mengikuti pattern
                    product_id = self._get_seasonal_product(month)
                else:
                    product_id = random.choice(self.data['products'])['id']
                
                quantity = random.randint(1, 100)
                unit_price = round(random.uniform(75000, 7500000), 2)
                
                detail = {
                    'id': detail_id,
                    'sales_order_id': i,
                    'product_id': product_id,
                    'quantity': quantity,
                    'unit_price': unit_price,
                    'shipped_quantity': quantity if so['status'] in ['SHIPPED', 'CLOSED'] else random.randint(0, quantity)
                }
                
                sales_order_details.append(detail)
                total += quantity * unit_price
                detail_id += 1
            
            so['total_amount'] = round(total, 2)
            sales_orders.append(so)
        
        self.data['sales_orders'] = sales_orders
        self.data['sales_order_details'] = sales_order_details
        self.stats['sales_orders'] = len(sales_orders)
        self.stats['sales_order_details'] = len(sales_order_details)
        print(f"✅ Generated {len(sales_orders):,} SOs with {len(sales_order_details):,} details")
        
    def generate_stock_movements(self):
        """Generate stock movements dengan berbagai tipe"""
        print("\n📊 Generating Stock Movements...")
        
        movements = []
        movement_types = ['IN', 'OUT', 'TRANSFER', 'ADJUSTMENT']
        
        iterator = tqdm(range(1, self.config.num_stock_movements + 1)) if HAS_TQDM else range(1, self.config.num_stock_movements + 1)
        
        for i in iterator:
            movement_date = self._random_datetime(self.config.start_date, self.config.end_date)
            movement_type = random.choices(
                movement_types,
                weights=[40, 40, 15, 5]  # IN dan OUT dominan
            )[0]
            
            # 80% hot products
            if random.random() < 0.8 and self.hot_product_ids:
                product_id = random.choice(self.hot_product_ids)
            else:
                product_id = random.choice(self.data['products'])['id']
            
            movement = {
                'id': i,
                'movement_type': movement_type,
                'product_id': product_id,
                'qty': random.randint(1, 500) if movement_type != 'ADJUSTMENT' else random.randint(-50, 50),
                'from_warehouse_id': None,
                'to_warehouse_id': None,
                'reference_type': None,
                'reference_id': None,
                'related_po_id': None,
                'related_so_id': None,
                'notes': None,
                'occurred_at': movement_date,
                'created_by': random.choice(['system', 'warehouse_staff', 'manager'])
            }
            
            # Set warehouse berdasarkan tipe
            if movement_type == 'IN':
                movement['to_warehouse_id'] = random.choice(self.data['warehouses'])['id']
                movement['reference_type'] = 'PO'
                if self.data.get('purchase_orders'):
                    movement['related_po_id'] = random.choice(self.data['purchase_orders'])['id']
                    
            elif movement_type == 'OUT':
                movement['from_warehouse_id'] = random.choice(self.data['warehouses'])['id']
                movement['reference_type'] = 'SO'
                if self.data.get('sales_orders'):
                    movement['related_so_id'] = random.choice(self.data['sales_orders'])['id']
                    
            elif movement_type == 'TRANSFER':
                warehouses = random.sample(self.data['warehouses'], 2)
                movement['from_warehouse_id'] = warehouses[0]['id']
                movement['to_warehouse_id'] = warehouses[1]['id']
                movement['reference_type'] = 'TRANSFER'
                
            elif movement_type == 'ADJUSTMENT':
                movement['to_warehouse_id'] = random.choice(self.data['warehouses'])['id']
                movement['reference_type'] = 'ADJ'
                movement['notes'] = random.choice([
                    'Stock opname correction',
                    'Damaged goods',
                    'Expired items',
                    'System adjustment'
                ])
            
            movements.append(movement)
        
        self.data['stock_movements'] = movements
        self.stats['stock_movements'] = len(movements)
        print(f"✅ Generated {len(movements):,} stock movements")
        
    def generate_current_stock(self):
        """Generate current stock berdasarkan movements"""
        print("\n📦 Calculating Current Stock...")
        
        # Aggregate movements per product per warehouse
        stock_dict = defaultdict(lambda: {
            'quantity': 0,
            'last_restock_at': None
        })
        
        # Process all movements
        for movement in self.data['stock_movements']:
            product_id = movement['product_id']
            qty = movement['qty']
            
            if movement['movement_type'] == 'IN':
                wh_id = movement['to_warehouse_id']
                key = (product_id, wh_id)
                stock_dict[key]['quantity'] += qty
                stock_dict[key]['last_restock_at'] = movement['occurred_at']
                
            elif movement['movement_type'] == 'OUT':
                wh_id = movement['from_warehouse_id']
                key = (product_id, wh_id)
                stock_dict[key]['quantity'] -= qty
                
            elif movement['movement_type'] == 'TRANSFER':
                # Out from source
                key_from = (product_id, movement['from_warehouse_id'])
                stock_dict[key_from]['quantity'] -= qty
                
                # In to destination
                key_to = (product_id, movement['to_warehouse_id'])
                stock_dict[key_to]['quantity'] += qty
                stock_dict[key_to]['last_restock_at'] = movement['occurred_at']
                
            elif movement['movement_type'] == 'ADJUSTMENT':
                wh_id = movement['to_warehouse_id']
                key = (product_id, wh_id)
                stock_dict[key]['quantity'] += qty
        
        # Convert to stock records
        stock_records = []
        for (product_id, warehouse_id), data in stock_dict.items():
            # Ensure non-negative stock
            quantity = max(0, data['quantity'])
            
            # Set reorder point dan safety stock
            reorder_point = random.randint(10, 100)
            safety_stock = random.randint(5, 50)
            
            stock = {
                'product_id': product_id,
                'warehouse_id': warehouse_id,
                'quantity': quantity,
                'reorder_point': reorder_point,
                'safety_stock': safety_stock,
                'last_restock_at': data['last_restock_at']
            }
            stock_records.append(stock)
        
        self.data['stock'] = stock_records
        self.stats['stock_records'] = len(stock_records)
        self.stats['below_reorder_point'] = sum(1 for s in stock_records if s['quantity'] < s['reorder_point'])
        print(f"✅ Generated {len(stock_records):,} stock records")
        print(f"⚠️  {self.stats['below_reorder_point']} products below reorder point")
        
    def generate_audit_log(self):
        """Generate sample audit log"""
        print("\n📝 Generating Audit Log...")
        
        audit_logs = []
        tables = ['products', 'purchase_orders', 'sales_orders', 'stock']
        
        # Generate 1000 audit records
        for i in range(1, 1001):
            table = random.choice(tables)
            action = random.choice(['INSERT', 'UPDATE', 'DELETE'])
            
            audit = {
                'id': i,
                'table_name': table,
                'record_id': str(random.randint(1, 1000)),
                'action': action,
                'changed_by': random.choice(['admin', 'system', 'user1', 'user2']),
                'changed_at': self._random_datetime(self.config.start_date, self.config.end_date),
                'old_data': json.dumps({'field': 'old_value'}) if action != 'INSERT' else None,
                'new_data': json.dumps({'field': 'new_value'}) if action != 'DELETE' else None,
                'notes': f"Audit trail for {action} on {table}"
            }
            audit_logs.append(audit)
        
        self.data['audit_log'] = audit_logs
        self.stats['audit_logs'] = len(audit_logs)
        print(f"✅ Generated {len(audit_logs)} audit log records")
        
    def export_data(self):
        """Export data ke CSV files"""
        print("\n💾 Exporting Data to CSV...")
        
        for table_name, records in self.data.items():
            if not records:
                continue
                
            filename = os.path.join(self.config.output_dir, f"{table_name}.csv")
            
            # Get fieldnames from first record
            fieldnames = records[0].keys()
            
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(records)
            
            print(f"  ✓ {table_name}.csv ({len(records):,} records)")
        
        # Generate summary JSON dengan custom serializer untuk datetime
        summary = {
            'generated_at': datetime.now().isoformat(),
            'config': {
                'num_warehouses': self.config.num_warehouses,
                'num_products': self.config.num_products,
                'num_categories': self.config.num_categories,
                'num_suppliers': self.config.num_suppliers,
                'num_stock_records': self.config.num_stock_records,
                'num_stock_movements': self.config.num_stock_movements,
                'num_purchase_orders': self.config.num_purchase_orders,
                'num_sales_orders': self.config.num_sales_orders,
                'start_date': self.config.start_date.isoformat(),
                'end_date': self.config.end_date.isoformat(),
                'data_quality_issue_rate': self.config.data_quality_issue_rate,
                'pareto_products_pct': self.config.pareto_products_pct,
                'pareto_movement_pct': self.config.pareto_movement_pct,
                'output_dir': self.config.output_dir,
                'output_format': self.config.output_format
            },
            'statistics': dict(self.stats)
        }
        
        with open(os.path.join(self.config.output_dir, 'summary.json'), 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"\n✅ All data exported to: {self.config.output_dir}/")
        
    def print_summary(self):
        """Print generation summary"""
        print("\n" + "="*80)
        print("📊 DATA GENERATION SUMMARY")
        print("="*80)
        
        print("\n📦 Master Data:")
        print(f"  • Warehouses: {self.stats['warehouses']:,}")
        print(f"  • Categories: {self.stats['categories']:,}")
        print(f"  • Suppliers: {self.stats['suppliers']:,}")
        print(f"  • Products: {self.stats['products']:,} ({self.stats['hot_products']} hot products)")
        
        print("\n📋 Transactional Data:")
        print(f"  • Purchase Orders: {self.stats['purchase_orders']:,}")
        print(f"  • PO Details: {self.stats['purchase_order_details']:,}")
        print(f"  • Sales Orders: {self.stats['sales_orders']:,}")
        print(f"  • SO Details: {self.stats['sales_order_details']:,}")
        
        print("\n📊 Inventory Data:")
        print(f"  • Stock Movements: {self.stats['stock_movements']:,}")
        print(f"  • Current Stock Records: {self.stats['stock_records']:,}")
        print(f"  • Products Below Reorder Point: {self.stats['below_reorder_point']:,}")
        
        print("\n📝 Audit Data:")
        print(f"  • Audit Log Records: {self.stats['audit_logs']:,}")
        
        print("\n✅ Generation completed successfully!")
        print("="*80)
        
    # Helper methods
    def _random_datetime(self, start: datetime, end: datetime) -> datetime:
        """Generate random datetime between start and end"""
        delta = end - start
        random_seconds = random.randint(0, int(delta.total_seconds()))
        return start + timedelta(seconds=random_seconds)
    
    def _generate_name(self) -> str:
        """Generate random Indonesian name"""
        first_names = ["Budi", "Siti", "Ahmad", "Dewi", "Andi", "Fitri", "Hendra", "Rina", "Agus", "Maya"]
        last_names = ["Santoso", "Wijaya", "Kusuma", "Pratama", "Saputra", "Wati", "Lestari", "Putra", "Sari"]
        return f"{random.choice(first_names)} {random.choice(last_names)}"
    
    def _generate_company_name(self) -> str:
        """Generate random company name"""
        prefixes = ["Global", "Indo", "Multi", "Prima", "Mitra", "Sejahtera", "Jaya", "Makmur"]
        suffixes = ["Technology", "Trading", "Solutions", "Industries", "Group", "Corporation"]
        return f"{random.choice(prefixes)} {random.choice(suffixes)}"
    
    def _get_seasonal_product(self, month: int) -> int:
        """Get product based on seasonal pattern"""
        # Check seasonal categories
        for category, months in self.seasonal_patterns.items():
            if month in months and self.hot_product_ids:
                return random.choice(self.hot_product_ids)
        
        # Default random hot product
        return random.choice(self.hot_product_ids) if self.hot_product_ids else random.choice(self.data['products'])['id']


def main():
    """Main execution"""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║     WAREHOUSE MANAGEMENT SYSTEM - DATA GENERATOR             ║
    ║     Generate Realistic Fake Data for Testing & Demo         ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Konfigurasi default
    config = Config()
    
    # Custom configuration (opsional - uncomment untuk custom)
    # config.num_products = 10000
    # config.num_stock_movements = 1000000
    # config.output_dir = "custom_data"
    
    # Jalankan generator
    generator = DataGenerator(config)
    
    try:
        generator.generate_all()
        print("\n🎉 SUCCESS! Data generation completed.")
        print(f"📁 Check output directory: {config.output_dir}/")
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main() 