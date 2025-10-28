SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- WAREHOUSES
CREATE TABLE warehouses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE COMMENT 'Kode unik gudang',
    name VARCHAR(200) NOT NULL COMMENT 'Nama gudang',
    `address` TEXT,
    city VARCHAR(100),
    province VARCHAR(100),
    phone VARCHAR(50),
    manager VARCHAR(100),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100),
    updated_at DATETIME NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
    updated_by VARCHAR(100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Master data untuk gudang penyimpanan barang';

-- Index: search by city/manager
CREATE INDEX idx_warehouses_city ON warehouses(city);
CREATE INDEX idx_warehouses_manager ON warehouses(manager);

-- CATEGORIES
CREATE TABLE categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) UNIQUE,
    name VARCHAR(150) NOT NULL,
    `description` TEXT,
    parent_category_id INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_categories_parent FOREIGN KEY (parent_category_id)
        REFERENCES categories(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Kategori produk dan hierarkinya';

CREATE INDEX idx_categories_code ON categories(code);

-- SUPPLIERS
CREATE TABLE suppliers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) UNIQUE,
    name VARCHAR(200) NOT NULL,
    contact_person VARCHAR(150),
    phone VARCHAR(50),
    email VARCHAR(150),
    `address` TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Master data supplier';

CREATE INDEX idx_suppliers_name ON suppliers(name);

-- PRODUCTS
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sku VARCHAR(100) NOT NULL UNIQUE COMMENT 'Kode unik produk',
    name VARCHAR(300) NOT NULL,
    category_id INT NULL,
    supplier_id INT NULL,
    unit VARCHAR(50) NOT NULL,
    weight DECIMAL(18,4) DEFAULT NULL,
    `length` DECIMAL(18,4) DEFAULT NULL,
    `width` DECIMAL(18,4) DEFAULT NULL,
    height DECIMAL(18,4) DEFAULT NULL,
    purchase_price DECIMAL(20,4) DEFAULT NULL,
    sell_price DECIMAL(20,4) DEFAULT NULL,
    active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_category FOREIGN KEY (category_id)
        REFERENCES categories(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT fk_products_supplier FOREIGN KEY (supplier_id)
        REFERENCES suppliers(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CHECK (weight IS NULL OR weight >= 0),
    CHECK (purchase_price IS NULL OR purchase_price >= 0),
    CHECK (sell_price IS NULL OR sell_price >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Data master produk';

CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_products_supplier ON products(supplier_id);
CREATE INDEX idx_products_sku_name ON products(sku, name);

-- STOCK (saldo per produk per gudang)
CREATE TABLE stock (
    product_id INT NOT NULL,
    warehouse_id INT NOT NULL,
    quantity DECIMAL(20,4) NOT NULL DEFAULT 0,
    reorder_point DECIMAL(20,4) NOT NULL DEFAULT 0,
    safety_stock DECIMAL(20,4) NOT NULL DEFAULT 0,
    last_restock_at DATETIME DEFAULT NULL,
    PRIMARY KEY (product_id, warehouse_id),
    CONSTRAINT fk_stock_product FOREIGN KEY (product_id)
        REFERENCES products(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_stock_warehouse FOREIGN KEY (warehouse_id)
        REFERENCES warehouses(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CHECK (quantity >= 0),
    CHECK (reorder_point >= 0),
    CHECK (safety_stock >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Saldo stok per produk per gudang';

CREATE INDEX idx_stock_product ON stock(product_id);
CREATE INDEX idx_stock_warehouse ON stock(warehouse_id);

-- PURCHASE ORDERS
-- status: DRAFT, ORDERED, RECEIVED, CLOSED, CANCELLED
CREATE TABLE purchase_orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    po_number VARCHAR(100) NOT NULL UNIQUE,
    supplier_id INT NULL,
    warehouse_id INT NULL COMMENT 'destination warehouse',
    status ENUM('DRAFT','ORDERED','RECEIVED','CLOSED','CANCELLED') NOT NULL DEFAULT 'DRAFT',
    ordered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expected_arrival_date DATE DEFAULT NULL,
    total_amount DECIMAL(20,4) DEFAULT NULL,
    created_by VARCHAR(100),
    CONSTRAINT fk_po_supplier FOREIGN KEY (supplier_id)
        REFERENCES suppliers(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT fk_po_warehouse FOREIGN KEY (warehouse_id)
        REFERENCES warehouses(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CHECK (total_amount IS NULL OR total_amount >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Transaksi pembelian ke supplier';

CREATE INDEX idx_po_supplier ON purchase_orders(supplier_id);
CREATE INDEX idx_po_warehouse ON purchase_orders(warehouse_id);
CREATE INDEX idx_po_status ON purchase_orders(status);

-- PURCHASE ORDER DETAILS
CREATE TABLE purchase_order_details (
    id INT AUTO_INCREMENT PRIMARY KEY,
    purchase_order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity DECIMAL(20,4) NOT NULL,
    unit_price DECIMAL(20,4) DEFAULT NULL,
    received_quantity DECIMAL(20,4) NOT NULL DEFAULT 0,
    CONSTRAINT fk_pod_po FOREIGN KEY (purchase_order_id)
        REFERENCES purchase_orders(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_pod_product FOREIGN KEY (product_id)
        REFERENCES products(id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CHECK (quantity > 0),
    CHECK (unit_price IS NULL OR unit_price >= 0),
    CHECK (received_quantity >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Detail item per PO';

CREATE INDEX idx_pod_po ON purchase_order_details(purchase_order_id);
CREATE INDEX idx_pod_product ON purchase_order_details(product_id);

-- SALES ORDERS
-- status: DRAFT, CONFIRMED, SHIPPED, CLOSED, CANCELLED
CREATE TABLE sales_orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    so_number VARCHAR(100) NOT NULL UNIQUE,
    customer_name VARCHAR(300),
    warehouse_id INT NULL COMMENT 'fulfillment warehouse',
    status ENUM('DRAFT','CONFIRMED','SHIPPED','CLOSED','CANCELLED') NOT NULL DEFAULT 'DRAFT',
    ordered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(20,4) DEFAULT NULL,
    created_by VARCHAR(100),
    CONSTRAINT fk_so_warehouse FOREIGN KEY (warehouse_id)
        REFERENCES warehouses(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CHECK (total_amount IS NULL OR total_amount >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Transaksi penjualan ke customer';

CREATE INDEX idx_so_warehouse ON sales_orders(warehouse_id);
CREATE INDEX idx_so_status ON sales_orders(status);

-- SALES ORDER DETAILS
CREATE TABLE sales_order_details (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sales_order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity DECIMAL(20,4) NOT NULL,
    unit_price DECIMAL(20,4) DEFAULT NULL,
    shipped_quantity DECIMAL(20,4) NOT NULL DEFAULT 0,
    CONSTRAINT fk_sod_so FOREIGN KEY (sales_order_id)
        REFERENCES sales_orders(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_sod_product FOREIGN KEY (product_id)
        REFERENCES products(id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CHECK (quantity > 0),
    CHECK (unit_price IS NULL OR unit_price >= 0),
    CHECK (shipped_quantity >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Detail item penjualan';

CREATE INDEX idx_sod_sales ON sales_order_details(sales_order_id);
CREATE INDEX idx_sod_product ON sales_order_details(product_id);

-- STOCK MOVEMENTS
-- movement_type: IN, OUT, TRANSFER, ADJUSTMENT
CREATE TABLE stock_movements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    movement_type ENUM('IN','OUT','TRANSFER','ADJUSTMENT') NOT NULL,
    product_id INT NOT NULL,
    qty DECIMAL(20,4) NOT NULL,
    from_warehouse_id INT DEFAULT NULL,
    to_warehouse_id INT DEFAULT NULL,
    reference_type VARCHAR(50) DEFAULT NULL,
    reference_id INT DEFAULT NULL,
    related_po_id INT DEFAULT NULL,
    related_so_id INT DEFAULT NULL,
    notes TEXT,
    occurred_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100),
    CONSTRAINT fk_sm_product FOREIGN KEY (product_id)
        REFERENCES products(id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT fk_sm_from_wh FOREIGN KEY (from_warehouse_id)
        REFERENCES warehouses(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT fk_sm_to_wh FOREIGN KEY (to_warehouse_id)
        REFERENCES warehouses(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT fk_sm_related_po FOREIGN KEY (related_po_id)
        REFERENCES purchase_orders(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT fk_sm_related_so FOREIGN KEY (related_so_id)
        REFERENCES sales_orders(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CHECK (qty <> 0),
    -- Ensure transfers include both from and to; IN/OUT/ADJUSTMENT may have NULL warehouses
    CHECK (
        (movement_type = 'TRANSFER' AND from_warehouse_id IS NOT NULL AND to_warehouse_id IS NOT NULL)
        OR (movement_type IN ('IN','OUT','ADJUSTMENT'))
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Jejak pergerakan stok';

CREATE INDEX idx_sm_product ON stock_movements(product_id);
CREATE INDEX idx_sm_from_wh ON stock_movements(from_warehouse_id);
CREATE INDEX idx_sm_to_wh ON stock_movements(to_warehouse_id);
CREATE INDEX idx_sm_occurred_at ON stock_movements(occurred_at);

-- AUDIT LOG
CREATE TABLE audit_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    table_name VARCHAR(100) NOT NULL,
    record_id VARCHAR(100),
    action ENUM('INSERT','UPDATE','DELETE') NOT NULL,
    changed_by VARCHAR(100),
    changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    old_data JSON DEFAULT NULL,
    new_data JSON DEFAULT NULL,
    notes TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Audit perubahan data seluruh modul';

CREATE INDEX idx_audit_table ON audit_log(table_name);
CREATE INDEX idx_audit_changed_at ON audit_log(changed_at);

SET FOREIGN_KEY_CHECKS = 1;
assessment_imp