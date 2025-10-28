# Inventory Management System - Database Functions & Stored Procedures

## Overview

Complete set of PostgreSQL functions, stored procedures, and triggers for managing inventory operations including stock movements, transfers, reorder alerts, valuations, and comprehensive audit trails.

## 📁 File Structure

```
/database_functions/
├── functions.sql      # Core business logic functions
├── triggers.sql       # Audit and validation triggers
├── test_cases.sql     # Comprehensive test suite
└── README.md         # This documentation
```

## 🚀 Installation

### Prerequisites
- PostgreSQL 12 or higher
- Existing database schema with required tables (products, warehouses, stock_movements, current_stock, stock_transfers)

### Setup Steps

1. **Execute the functions file:**
```bash
psql -U your_user -d your_database -f functions.sql
```

2. **Execute the triggers file:**
```bash
psql -U your_user -d your_database -f triggers.sql
```

3. **Run test cases (optional but recommended):**
```bash
psql -U your_user -d your_database -f test_cases.sql
```

## 📚 Functions Documentation

### 1. Stock Movement Function

**Purpose:** Records stock movements and automatically updates current stock levels.

**Function Signature:**
```sql
record_stock_movement(
    p_product_id INT,
    p_warehouse_id INT,
    p_movement_type VARCHAR(20),
    p_quantity INT,
    p_reference_type VARCHAR(20),
    p_reference_id INT,
    p_notes TEXT DEFAULT NULL
) RETURNS JSON
```

**Parameters:**
- `p_product_id`: Product identifier
- `p_warehouse_id`: Warehouse identifier
- `p_movement_type`: Type of movement (`IN`, `OUT`, `ADJUSTMENT`, `TRANSFER_IN`, `TRANSFER_OUT`)
- `p_quantity`: Quantity to move (must be > 0)
- `p_reference_type`: Source document type (e.g., `PURCHASE_ORDER`, `SALES_ORDER`)
- `p_reference_id`: Source document ID
- `p_notes`: Optional notes

**Returns:** JSON object with:
```json
{
  "success": true,
  "message": "Stock movement recorded successfully",
  "movement_id": 123,
  "product_name": "Product ABC",
  "warehouse_name": "Main Warehouse",
  "movement_type": "IN",
  "quantity": 100,
  "previous_stock": 50,
  "new_stock": 150
}
```

**Example Usage:**
```sql
-- Record incoming stock
SELECT record_stock_movement(
    p_product_id := 1,
    p_warehouse_id := 1,
    p_movement_type := 'IN',
    p_quantity := 100,
    p_reference_type := 'PURCHASE_ORDER',
    p_reference_id := 5001,
    p_notes := 'Received from supplier XYZ'
);

-- Record outgoing stock (sales)
SELECT record_stock_movement(
    p_product_id := 1,
    p_warehouse_id := 1,
    p_movement_type := 'OUT',
    p_quantity := 25,
    p_reference_type := 'SALES_ORDER',
    p_reference_id := 3001,
    p_notes := 'Shipped to customer'
);
```

**Validations:**
- ✅ Prevents invalid movement types
- ✅ Prevents negative quantities
- ✅ Prevents insufficient stock for OUT movements
- ✅ Validates product and warehouse existence

---

### 2. Stock Transfer Function

**Purpose:** Safely transfers stock between warehouses with transaction integrity.

**Function Signature:**
```sql
transfer_stock(
    p_product_id INT,
    p_from_warehouse_id INT,
    p_to_warehouse_id INT,
    p_quantity INT,
    p_notes TEXT DEFAULT NULL
) RETURNS JSON
```

**Parameters:**
- `p_product_id`: Product to transfer
- `p_from_warehouse_id`: Source warehouse
- `p_to_warehouse_id`: Destination warehouse
- `p_quantity`: Quantity to transfer
- `p_notes`: Optional transfer notes

**Returns:** JSON object with transfer details

**Example Usage:**
```sql
-- Transfer stock between warehouses
SELECT transfer_stock(
    p_product_id := 1,
    p_from_warehouse_id := 1,
    p_to_warehouse_id := 2,
    p_quantity := 50,
    p_notes := 'Regional distribution'
);
```

**What Happens:**
1. Validates stock availability in source warehouse
2. Creates transfer record
3. Records TRANSFER_OUT movement in source
4. Records TRANSFER_IN movement in destination
5. Updates stock levels in both warehouses
6. All operations in a single transaction

**Validations:**
- ✅ Prevents transfers to same warehouse
- ✅ Checks sufficient stock in source
- ✅ Validates both warehouses exist
- ✅ Ensures atomic operation (all or nothing)

---

### 3. Reorder Alert Function

**Purpose:** Identifies products below reorder point with priority classification.

**Function Signature:**
```sql
check_reorder_points(
    p_warehouse_id INT DEFAULT NULL
) RETURNS TABLE(...)
```

**Parameters:**
- `p_warehouse_id`: Optional - filter by specific warehouse (NULL = all warehouses)

**Returns:** Table with columns:
- `product_id`, `product_name`, `sku`
- `warehouse_id`, `warehouse_name`
- `current_stock`, `reorder_point`, `reorder_quantity`
- `stock_deficit` - How much below reorder point
- `days_until_stockout` - Estimated days until out of stock
- `priority` - CRITICAL, HIGH, MEDIUM, LOW

**Example Usage:**
```sql
-- Check all warehouses
SELECT * FROM check_reorder_points()
ORDER BY priority, days_until_stockout;

-- Check specific warehouse
SELECT * FROM check_reorder_points(1)
WHERE priority IN ('CRITICAL', 'HIGH');

-- Get critical items only
SELECT product_name, warehouse_name, current_stock, stock_deficit
FROM check_reorder_points()
WHERE priority = 'CRITICAL';
```

**Priority Levels:**
- **CRITICAL**: Current stock = 0
- **HIGH**: Stock < 50% of reorder point
- **MEDIUM**: Stock < reorder point
- **LOW**: Stock at or above reorder point

---

### 4. Stock Valuation Function

**Purpose:** Calculates total inventory value using FIFO, LIFO, or Average cost methods.

**Function Signature:**
```sql
calculate_stock_value(
    p_method VARCHAR(10) DEFAULT 'AVG'
) RETURNS TABLE(...)
```

**Parameters:**
- `p_method`: Valuation method - `FIFO`, `LIFO`, or `AVG`

**Returns:** Table with:
- `product_id`, `product_name`, `sku`
- `total_quantity` - Total units in stock
- `unit_cost` - Calculated cost per unit
- `total_value` - Total inventory value
- `valuation_method` - Method used

**Example Usage:**
```sql
-- Calculate using FIFO (First In, First Out)
SELECT * FROM calculate_stock_value('FIFO')
ORDER BY total_value DESC;

-- Calculate using Average cost
SELECT * FROM calculate_stock_value('AVG');

-- Get total inventory value
SELECT 
    valuation_method,
    SUM(total_value) as total_inventory_value,
    COUNT(*) as product_count
FROM calculate_stock_value('AVG')
GROUP BY valuation_method;

-- Compare methods
SELECT 
    product_name,
    fifo.total_value as fifo_value,
    avg.total_value as avg_value,
    fifo.total_value - avg.total_value as difference
FROM calculate_stock_value('FIFO') fifo
JOIN calculate_stock_value('AVG') avg USING (product_id);
```

**Valuation Methods:**
- **FIFO**: Uses oldest purchase costs first
- **LIFO**: Uses newest purchase costs first
- **AVG**: Uses average of all purchase costs

---

### 5. Stock Summary Helper Function

**Purpose:** Get comprehensive stock information for a specific product.

**Function Signature:**
```sql
get_stock_summary(
    p_product_id INT
) RETURNS TABLE(...)
```

**Example Usage:**
```sql
-- Get complete stock summary for a product
SELECT * FROM get_stock_summary(1);

-- Find low stock across all warehouses for a product
SELECT warehouse_name, current_stock, stock_status
FROM get_stock_summary(1)
WHERE stock_status IN ('OUT_OF_STOCK', 'LOW_STOCK');
```

---

## 🔔 Triggers Documentation

### 1. Audit Triggers

**Purpose:** Automatically log all changes to critical tables for compliance and tracking.

**Monitored Tables:**
- `stock_movements` - All stock movement records
- `current_stock` - Stock level changes
- `stock_transfers` - Transfer operations

**Audit Log Table Structure:**
```sql
audit_log (
    audit_id SERIAL PRIMARY KEY,
    table_name VARCHAR(50),
    record_id INT,
    action VARCHAR(10),  -- INSERT, UPDATE, DELETE
    old_data JSONB,
    new_data JSONB,
    changed_fields TEXT[],
    changed_by VARCHAR(100),
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP
)
```

**Querying Audit Logs:**
```sql
-- Get audit history for specific record
SELECT * FROM get_audit_history('stock_movements', 123, 50);

-- Get recent activity (last 24 hours)
SELECT * FROM get_recent_audit_activity(24, 100);

-- Find who changed a record
SELECT changed_by, created_at, action, changed_fields
FROM audit_log
WHERE table_name = 'current_stock' 
  AND record_id = 5
ORDER BY created_at DESC;

-- Track changes to a product's stock
SELECT 
    a.created_at,
    a.action,
    a.old_data->>'quantity' as old_quantity,
    a.new_data->>'quantity' as new_quantity,
    a.changed_by
FROM audit_log a
JOIN current_stock cs ON cs.stock_id = a.record_id
WHERE a.table_name = 'current_stock'
  AND cs.product_id = 1
ORDER BY a.created_at DESC;
```

---

### 2. Validation Triggers

**Purpose:** Enforce business rules and data integrity.

#### Prevent Negative Stock
```sql
-- Trigger: trg_prevent_negative_stock
-- Prevents stock quantity from going negative
```

**Example:**
```sql
-- This will be rejected
UPDATE current_stock SET quantity = -10 WHERE stock_id = 1;
-- Error: Stock quantity cannot be negative
```

#### Auto-Update Last Modified
```sql
-- Trigger: trg_update_last_updated
-- Automatically updates last_updated timestamp
```

**Automatic behavior:**
```sql
-- last_updated is automatically set
UPDATE current_stock SET quantity = 100 WHERE stock_id = 1;
-- last_updated is now CURRENT_TIMESTAMP
```

---

## 🧪 Testing

### Running Tests

Execute the comprehensive test suite:
```bash
psql -U your_user -d your_database -f test_cases.sql
```

### Test Coverage

The test suite includes:

1. ✅ **Stock Movement - Inbound**: Tests IN movement type
2. ✅ **Stock Movement - Outbound**: Tests OUT movement type
3. ✅ **Insufficient Stock Validation**: Ensures stock checks work
4. ✅ **Stock Transfer**: Tests warehouse-to-warehouse transfers
5. ✅ **Same Warehouse Prevention**: Validates transfer rules
6. ✅ **Reorder Alerts**: Tests low stock detection
7. ✅ **FIFO Valuation**: Tests FIFO cost calculation
8. ✅ **Average Valuation**: Tests AVG cost calculation
9. ✅ **Audit Trail**: Verifies logging functionality
10. ✅ **Stock Summary**: Tests summary retrieval
11. ✅ **Negative Stock Prevention**: Tests trigger validation

### Expected Output

Successful tests will show:
```
✓ TEST PASSED: Stock movement recorded successfully
✓ TEST PASSED: Outbound movement recorded
✓ TEST PASSED: Insufficient stock correctly prevented
✓ TEST PASSED: Stock transferred successfully
...
TEST SUITE COMPLETED
```

---

## 📊 Common Usage Patterns

### Daily Operations

**1. Receive New Stock:**
```sql
SELECT record_stock_movement(
    p_product_id := 101,
    p_warehouse_id := 1,
    p_movement_type := 'IN',
    p_quantity := 500,
    p_reference_type := 'PURCHASE_ORDER',
    p_reference_id := 5001,
    p_notes := 'PO-5001: Supplier ABC Delivery'
);
```

**2. Process Sales Order:**
```sql
SELECT record_stock_movement(
    p_product_id := 101,
    p_warehouse_id := 1,
    p_movement_type := 'OUT',
    p_quantity := 50,
    p_reference_type := 'SALES_ORDER',
    p_reference_id := 3001,
    p_notes := 'SO-3001: Customer XYZ'
);
```

**3. Stock Adjustment (Physical Count):**
```sql
SELECT record_stock_movement(
    p_product_id := 101,
    p_warehouse_id := 1,
    p_movement_type := 'ADJUSTMENT',
    p_quantity := 5,
    p_reference_type := 'STOCK_COUNT',
    p_reference_id := 7001,
    p_notes := 'Physical count adjustment'
);
```

**4. Inter-Warehouse Transfer:**
```sql
SELECT transfer_stock(
    p_product_id := 101,
    p_from_warehouse_id := 1,
    p_to_warehouse_id := 2,
    p_quantity := 100,
    p_notes := 'Rebalancing inventory'
);
```

---

### Reporting Queries

**Daily Stock Report:**
```sql
SELECT 
    p.name as product,
    p.sku,
    w.name as warehouse,
    cs.quantity,
    CASE 
        WHEN cs.quantity = 0 THEN 'OUT OF STOCK'
        WHEN cs.quantity < p.reorder_point THEN 'LOW STOCK'
        ELSE 'OK'
    END as status
FROM products p
CROSS JOIN warehouses w
LEFT JOIN current_stock cs ON cs.product_id = p.product_id 
    AND cs.warehouse_id = w.warehouse_id
WHERE p.is_active = true
ORDER BY 
    CASE WHEN cs.quantity = 0 THEN 1 
         WHEN cs.quantity < p.reorder_point THEN 2 
         ELSE 3 END,
    p.name;
```

**Stock Movement Summary (Today):**
```sql
SELECT 
    p.name as product,
    w.name as warehouse,
    sm.movement_type,
    COUNT(*) as transactions,
    SUM(sm.quantity) as total_quantity
FROM stock_movements sm
JOIN products p ON p.product_id = sm.product_id
JOIN warehouses w ON w.warehouse_id = sm.warehouse_id
WHERE DATE(sm.created_at) = CURRENT_DATE
GROUP BY p.name, w.name, sm.movement_type
ORDER BY total_quantity DESC;
```

**Products Needing Reorder:**
```sql
SELECT 
    product_name,
    warehouse_name,
    current_stock,
    reorder_point,
    reorder_quantity,
    priority,
    days_until_stockout
FROM check_reorder_points()
WHERE priority IN ('CRITICAL', 'HIGH')
ORDER BY 
    CASE priority 
        WHEN 'CRITICAL' THEN 1 
        WHEN 'HIGH' THEN 2 
        ELSE 3 
    END,
    days_until_stockout;
```

**Inventory Valuation Report:**
```sql
WITH inventory_value AS (
    SELECT * FROM calculate_stock_value('AVG')
)
SELECT 
    product_name,
    sku,
    total_quantity,
    unit_cost,
    total_value,
    ROUND(total_value / SUM(total_value) OVER () * 100, 2) as pct_of_total
FROM inventory_value
ORDER BY total_value DESC
LIMIT 20;
```

**Stock Movement History:**
```sql
SELECT 
    sm.created_at,
    p.name as product,
    w.name as warehouse,
    sm.movement_type,
    sm.quantity,
    sm.reference_type,
    sm.notes,
    COALESCE(cs_after.quantity, 0) as stock_after
FROM stock_movements sm
JOIN products p ON p.product_id = sm.product_id
JOIN warehouses w ON w.warehouse_id = sm.warehouse_id
LEFT JOIN current_stock cs_after ON cs_after.product_id = sm.product_id 
    AND cs_after.warehouse_id = sm.warehouse_id
WHERE sm.created_at >= CURRENT_DATE - INTERVAL '7 days'
ORDER BY sm.created_at DESC;
```

---

## ⚠️ Important Notes

### Transaction Safety
- All functions use proper transaction handling
- Transfer operations are atomic (all or nothing)
- Rollback on any error to maintain data integrity

### Performance Considerations
- Add indexes on frequently queried columns:
```sql
CREATE INDEX idx_stock_movements_product ON stock_movements(product_id);
CREATE INDEX idx_stock_movements_warehouse ON stock_movements(warehouse_id);
CREATE INDEX idx_stock_movements_created ON stock_movements(created_at DESC);
CREATE INDEX idx_current_stock_product_warehouse ON current_stock(product_id, warehouse_id);
CREATE INDEX idx_audit_log_table_record ON audit_log(table_name, record_id);
```

### Audit Log Maintenance
- Audit logs can grow large over time
- Consider archiving old audit records:
```sql
-- Archive audit logs older than 1 year
CREATE TABLE audit_log_archive AS
SELECT * FROM audit_log
WHERE created_at < CURRENT_DATE - INTERVAL '1 year';

DELETE FROM audit_log
WHERE created_at < CURRENT_DATE - INTERVAL '1 year';
```

### Backup Recommendations
- Regular backups of the entire database
- Point-in-time recovery capability
- Test restore procedures regularly

---

## 🔧 Troubleshooting

### Common Issues

**Issue: Function not found**
```
ERROR: function record_stock_movement does not exist
```
**Solution:** Run `functions.sql` to create all functions

**Issue: Insufficient stock error**
```
{"success": false, "message": "Insufficient stock..."}
```
**Solution:** This is expected behavior. Check current stock before attempting OUT movements

**Issue: Negative stock despite trigger**
```
ERROR: Stock quantity cannot be negative
```
**Solution:** This is the trigger working correctly. Adjust your stock movements

**Issue: Audit log not recording**
```
No entries in audit_log table
```
**Solution:** Ensure triggers are installed: Run `triggers.sql`

---

## 📝 Best Practices

1. **Always use functions** for stock operations (don't manually update stock tables)
2. **Include descriptive notes** in all movements for better audit trails
3. **Run reorder checks daily** to prevent stockouts
4. **Monitor audit logs** for unusual activity
5. **Regular backups** before major operations
6. **Test in development** before production deployment
7. **Use transactions** when calling multiple functions
8. **Archive old data** periodically for performance

---

## 📞 Support & Maintenance

### Version History
- **v1.0** - Initial release with all core functions

### Contributing
When modifying functions:
1. Update function documentation
2. Add/update test cases
3. Update this README
4. Test thoroughly before deployment

### Contact
For issues or questions, refer to your development team's documentation.
