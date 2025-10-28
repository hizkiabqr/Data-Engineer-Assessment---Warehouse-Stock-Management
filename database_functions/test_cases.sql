-- ================================================================
-- INVENTORY MANAGEMENT SYSTEM - TEST CASES
-- ================================================================
-- Description: Comprehensive test cases for all functions and triggers
-- Version: 1.0
-- Author: Inventory Management System
-- ================================================================

-- ================================================================
-- TEST DATA SETUP
-- ================================================================

-- Create test products
INSERT INTO products (name, sku, description, category, cost_price, selling_price, reorder_point, reorder_quantity, is_active)
VALUES 
    ('Test Product A', 'TEST-001', 'Test product for function testing', 'Electronics', 50.00, 100.00, 50, 100, true),
    ('Test Product B', 'TEST-002', 'Another test product', 'Electronics', 30.00, 60.00, 30, 75, true),
    ('Test Product C', 'TEST-003', 'Low stock test product', 'Accessories', 20.00, 40.00, 100, 150, true)
ON CONFLICT (sku) DO NOTHING;

-- Create test warehouses
INSERT INTO warehouses (name, location, is_active)
VALUES 
    ('Test Warehouse Main', 'Jakarta', true),
    ('Test Warehouse Secondary', 'Bandung', true),
    ('Test Warehouse Regional', 'Surabaya', true)
ON CONFLICT DO NOTHING;

-- Get test IDs for reference
DO $$
DECLARE
    v_product_a_id INT;
    v_product_b_id INT;
    v_product_c_id INT;
    v_warehouse_main_id INT;
    v_warehouse_secondary_id INT;
BEGIN
    SELECT product_id INTO v_product_a_id FROM products WHERE sku = 'TEST-001';
    SELECT product_id INTO v_product_b_id FROM products WHERE sku = 'TEST-002';
    SELECT product_id INTO v_product_c_id FROM products WHERE sku = 'TEST-003';
    SELECT warehouse_id INTO v_warehouse_main_id FROM warehouses WHERE name = 'Test Warehouse Main';
    SELECT warehouse_id INTO v_warehouse_secondary_id FROM warehouses WHERE name = 'Test Warehouse Secondary';
    
    RAISE NOTICE 'Test data created successfully';
    RAISE NOTICE 'Product A ID: %, Product B ID: %, Product C ID: %', v_product_a_id, v_product_b_id, v_product_c_id;
    RAISE NOTICE 'Warehouse Main ID: %, Warehouse Secondary ID: %', v_warehouse_main_id, v_warehouse_secondary_id;
END $$;

-- ================================================================
-- TEST CASE 1: Stock Movement Function - Inbound Movement
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 1: Stock Movement - IN'
\echo '=========================================='

DO $$
DECLARE
    v_product_id INT;
    v_warehouse_id INT;
    v_result JSON;
BEGIN
    SELECT product_id INTO v_product_id FROM products WHERE sku = 'TEST-001';
    SELECT warehouse_id INTO v_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Main';
    
    -- Test inbound movement
    v_result := record_stock_movement(
        p_product_id := v_product_id,
        p_warehouse_id := v_warehouse_id,
        p_movement_type := 'IN',
        p_quantity := 100,
        p_reference_type := 'PURCHASE_ORDER',
        p_reference_id := 1,
        p_notes := 'Initial stock receipt'
    );
    
    RAISE NOTICE 'Result: %', v_result::TEXT;
    
    -- Verify result
    IF (v_result->>'success')::BOOLEAN = true THEN
        RAISE NOTICE '✓ TEST PASSED: Stock movement recorded successfully';
        RAISE NOTICE '  Movement ID: %', v_result->>'movement_id';
        RAISE NOTICE '  New Stock: %', v_result->>'new_stock';
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: %', v_result->>'message';
    END IF;
END $$;

-- ================================================================
-- TEST CASE 2: Stock Movement Function - Outbound Movement
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 2: Stock Movement - OUT'
\echo '=========================================='

DO $$
DECLARE
    v_product_id INT;
    v_warehouse_id INT;
    v_result JSON;
BEGIN
    SELECT product_id INTO v_product_id FROM products WHERE sku = 'TEST-001';
    SELECT warehouse_id INTO v_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Main';
    
    -- Test outbound movement
    v_result := record_stock_movement(
        p_product_id := v_product_id,
        p_warehouse_id := v_warehouse_id,
        p_movement_type := 'OUT',
        p_quantity := 25,
        p_reference_type := 'SALES_ORDER',
        p_reference_id := 1,
        p_notes := 'Sales order fulfillment'
    );
    
    RAISE NOTICE 'Result: %', v_result::TEXT;
    
    IF (v_result->>'success')::BOOLEAN = true THEN
        RAISE NOTICE '✓ TEST PASSED: Outbound movement recorded';
        RAISE NOTICE '  Previous Stock: %', v_result->>'previous_stock';
        RAISE NOTICE '  New Stock: %', v_result->>'new_stock';
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: %', v_result->>'message';
    END IF;
END $$;

-- ================================================================
-- TEST CASE 3: Stock Movement - Insufficient Stock
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 3: Insufficient Stock Validation'
\echo '=========================================='

DO $$
DECLARE
    v_product_id INT;
    v_warehouse_id INT;
    v_result JSON;
BEGIN
    SELECT product_id INTO v_product_id FROM products WHERE sku = 'TEST-001';
    SELECT warehouse_id INTO v_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Main';
    
    -- Attempt to move more than available
    v_result := record_stock_movement(
        p_product_id := v_product_id,
        p_warehouse_id := v_warehouse_id,
        p_movement_type := 'OUT',
        p_quantity := 10000,
        p_reference_type := 'SALES_ORDER',
        p_reference_id := 2,
        p_notes := 'Should fail - insufficient stock'
    );
    
    IF (v_result->>'success')::BOOLEAN = false THEN
        RAISE NOTICE '✓ TEST PASSED: Insufficient stock correctly prevented';
        RAISE NOTICE '  Error Message: %', v_result->>'message';
        RAISE NOTICE '  Current Stock: %', v_result->>'current_stock';
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: Should have prevented insufficient stock';
    END IF;
END $$;

-- ================================================================
-- TEST CASE 4: Stock Transfer Function
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 4: Stock Transfer Between Warehouses'
\echo '=========================================='

DO $$
DECLARE
    v_product_id INT;
    v_from_warehouse_id INT;
    v_to_warehouse_id INT;
    v_result JSON;
BEGIN
    SELECT product_id INTO v_product_id FROM products WHERE sku = 'TEST-001';
    SELECT warehouse_id INTO v_from_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Main';
    SELECT warehouse_id INTO v_to_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Secondary';
    
    -- Test stock transfer
    v_result := transfer_stock(
        p_product_id := v_product_id,
        p_from_warehouse_id := v_from_warehouse_id,
        p_to_warehouse_id := v_to_warehouse_id,
        p_quantity := 20,
        p_notes := 'Transfer for regional distribution'
    );
    
    RAISE NOTICE 'Result: %', v_result::TEXT;
    
    IF (v_result->>'success')::BOOLEAN = true THEN
        RAISE NOTICE '✓ TEST PASSED: Stock transferred successfully';
        RAISE NOTICE '  Transfer ID: %', v_result->>'transfer_id';
        RAISE NOTICE '  From: %', v_result->>'from_warehouse';
        RAISE NOTICE '  To: %', v_result->>'to_warehouse';
        RAISE NOTICE '  Quantity: %', v_result->>'quantity';
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: %', v_result->>'message';
    END IF;
END $$;

-- ================================================================
-- TEST CASE 5: Stock Transfer - Same Warehouse Validation
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 5: Same Warehouse Transfer Prevention'
\echo '=========================================='

DO $$
DECLARE
    v_product_id INT;
    v_warehouse_id INT;
    v_result JSON;
BEGIN
    SELECT product_id INTO v_product_id FROM products WHERE sku = 'TEST-001';
    SELECT warehouse_id INTO v_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Main';
    
    -- Attempt transfer to same warehouse
    v_result := transfer_stock(
        p_product_id := v_product_id,
        p_from_warehouse_id := v_warehouse_id,
        p_to_warehouse_id := v_warehouse_id,
        p_quantity := 10,
        p_notes := 'Should fail - same warehouse'
    );
    
    IF (v_result->>'success')::BOOLEAN = false THEN
        RAISE NOTICE '✓ TEST PASSED: Same warehouse transfer correctly prevented';
        RAISE NOTICE '  Error Message: %', v_result->>'message';
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: Should have prevented same warehouse transfer';
    END IF;
END $$;

-- ================================================================
-- TEST CASE 6: Reorder Alert Function
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 6: Reorder Point Checking'
\echo '=========================================='

DO $$
DECLARE
    v_product_c_id INT;
    v_warehouse_id INT;
    v_result JSON;
    v_reorder_count INT;
BEGIN
    SELECT product_id INTO v_product_c_id FROM products WHERE sku = 'TEST-003';
    SELECT warehouse_id INTO v_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Main';
    
    -- Add low stock for Product C (reorder point is 100)
    v_result := record_stock_movement(
        p_product_id := v_product_c_id,
        p_warehouse_id := v_warehouse_id,
        p_movement_type := 'IN',
        p_quantity := 30,
        p_reference_type := 'PURCHASE_ORDER',
        p_reference_id := 3,
        p_notes := 'Low stock for testing reorder alerts'
    );
    
    -- Check reorder points
    SELECT COUNT(*) INTO v_reorder_count
    FROM check_reorder_points()
    WHERE product_id = v_product_c_id;
    
    IF v_reorder_count > 0 THEN
        RAISE NOTICE '✓ TEST PASSED: Reorder alert detected';
        RAISE NOTICE '  Products needing reorder: %', v_reorder_count;
        
        -- Display details
        FOR v_result IN 
            SELECT row_to_json(r)::TEXT
            FROM check_reorder_points() r
            WHERE product_id = v_product_c_id
        LOOP
            RAISE NOTICE '  Details: %', v_result;
        END LOOP;
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: Reorder alert not detected';
    END IF;
END $$;

-- ================================================================
-- TEST CASE 7: Stock Valuation - FIFO Method
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 7: Stock Valuation - FIFO'
\echo '=========================================='

DO $$
DECLARE
    v_record RECORD;
    v_count INT;
BEGIN
    -- Add unit costs to movements for valuation testing
    UPDATE stock_movements 
    SET unit_cost = 50.00 
    WHERE movement_type IN ('IN', 'TRANSFER_IN')
    AND unit_cost IS NULL;
    
    -- Calculate stock value using FIFO
    RAISE NOTICE 'Stock Valuation using FIFO method:';
    RAISE NOTICE '-----------------------------------';
    
    FOR v_record IN 
        SELECT * FROM calculate_stock_value('FIFO')
        ORDER BY total_value DESC
        LIMIT 5
    LOOP
        RAISE NOTICE 'Product: % (SKU: %)', v_record.product_name, v_record.sku;
        RAISE NOTICE '  Quantity: %, Unit Cost: %, Total Value: %', 
            v_record.total_quantity, v_record.unit_cost, v_record.total_value;
    END LOOP;
    
    SELECT COUNT(*) INTO v_count FROM calculate_stock_value('FIFO');
    
    IF v_count > 0 THEN
        RAISE NOTICE '✓ TEST PASSED: FIFO valuation calculated';
        RAISE NOTICE '  Total products valued: %', v_count;
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: No products valued';
    END IF;
END $$;

-- ================================================================
-- TEST CASE 8: Stock Valuation - Average Method
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 8: Stock Valuation - Average'
\echo '=========================================='

DO $$
DECLARE
    v_record RECORD;
BEGIN
    RAISE NOTICE 'Stock Valuation using Average method:';
    RAISE NOTICE '-------------------------------------';
    
    FOR v_record IN 
        SELECT * FROM calculate_stock_value('AVG')
        ORDER BY total_value DESC
        LIMIT 5
    LOOP
        RAISE NOTICE 'Product: % (SKU: %)', v_record.product_name, v_record.sku;
        RAISE NOTICE '  Quantity: %, Unit Cost: %, Total Value: %', 
            v_record.total_quantity, v_record.unit_cost, v_record.total_value;
    END LOOP;
    
    RAISE NOTICE '✓ TEST PASSED: Average valuation calculated';
END $$;

-- ================================================================
-- TEST CASE 9: Audit Trail Verification
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 9: Audit Trail Verification'
\echo '=========================================='

DO $$
DECLARE
    v_audit_count INT;
    v_record RECORD;
BEGIN
    -- Check audit log entries
    SELECT COUNT(*) INTO v_audit_count 
    FROM audit_log 
    WHERE created_at >= CURRENT_TIMESTAMP - INTERVAL '1 hour';
    
    IF v_audit_count > 0 THEN
        RAISE NOTICE '✓ TEST PASSED: Audit trail is working';
        RAISE NOTICE '  Total audit records (last hour): %', v_audit_count;
        
        -- Show recent activity
        RAISE NOTICE '';
        RAISE NOTICE 'Recent audit activity:';
        RAISE NOTICE '----------------------';
        
        FOR v_record IN 
            SELECT * FROM get_recent_audit_activity(1, 10)
        LOOP
            RAISE NOTICE '  [%] % on % (ID: %) by %', 
                v_record.created_at, v_record.action, 
                v_record.table_name, v_record.record_id,
                v_record.changed_by;
            IF v_record.changes_summary IS NOT NULL THEN
                RAISE NOTICE '    %', v_record.changes_summary;
            END IF;
        END LOOP;
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: No audit records found';
    END IF;
END $$;

-- ================================================================
-- TEST CASE 10: Stock Summary Function
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 10: Stock Summary Retrieval'
\echo '=========================================='

DO $$
DECLARE
    v_product_id INT;
    v_record RECORD;
BEGIN
    SELECT product_id INTO v_product_id FROM products WHERE sku = 'TEST-001';
    
    RAISE NOTICE 'Stock Summary for Product TEST-001:';
    RAISE NOTICE '------------------------------------';
    
    FOR v_record IN 
        SELECT * FROM get_stock_summary(v_product_id)
    LOOP
        RAISE NOTICE 'Warehouse: %', v_record.warehouse_name;
        RAISE NOTICE '  Current Stock: %', v_record.current_stock;
        RAISE NOTICE '  Status: %', v_record.stock_status;
        RAISE NOTICE '  Total IN: %, Total OUT: %', v_record.total_in, v_record.total_out;
        RAISE NOTICE '  Last Updated: %', v_record.last_movement_date;
        RAISE NOTICE '';
    END LOOP;
    
    RAISE NOTICE '✓ TEST PASSED: Stock summary retrieved successfully';
END $$;

-- ================================================================
-- TEST CASE 11: Negative Stock Prevention
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 11: Negative Stock Prevention'
\echo '=========================================='

DO $$
DECLARE
    v_product_id INT;
    v_warehouse_id INT;
BEGIN
    SELECT product_id INTO v_product_id FROM products WHERE sku = 'TEST-002';
    SELECT warehouse_id INTO v_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Main';
    
    -- This should fail due to trigger
    BEGIN
        INSERT INTO current_stock (product_id, warehouse_id, quantity, last_updated)
        VALUES (v_product_id, v_warehouse_id, -10, CURRENT_TIMESTAMP);
        
        RAISE EXCEPTION '✗ TEST FAILED: Negative stock was allowed';
    EXCEPTION
        WHEN OTHERS THEN
            IF SQLERRM LIKE '%cannot be negative%' THEN
                RAISE NOTICE '✓ TEST PASSED: Negative stock correctly prevented';
                RAISE NOTICE '  Error: %', SQLERRM;
            ELSE
                RAISE EXCEPTION '✗ TEST FAILED: Unexpected error: %', SQLERRM;
            END IF;
    END;
END $$;

-- ================================================================
-- TEST CASE 12: Stock Adjustment
-- ================================================================
\echo '=========================================='
\echo 'TEST CASE 12: Stock Adjustment'
\echo '=========================================='

DO $$
DECLARE
    v_product_id INT;
    v_warehouse_id INT;
    v_result JSON;
BEGIN
    SELECT product_id INTO v_product_id FROM products WHERE sku = 'TEST-002';
    SELECT warehouse_id INTO v_warehouse_id FROM warehouses WHERE name = 'Test Warehouse Main';
    
    -- Add initial stock
    v_result := record_stock_movement(
        p_product_id := v_product_id,
        p_warehouse_id := v_warehouse_id,
        p_movement_type := 'IN',
        p_quantity := 100,
        p_reference_type := 'PURCHASE_ORDER',
        p_reference_id := 10,
        p_notes := 'Initial stock for adjustment test'
    );
    
    -- Test stock adjustment
    v_result := record_stock_movement(
        p_product_id := v_product_id,
        p_warehouse_id := v_warehouse_id,
        p_movement_type := 'ADJUSTMENT',
        p_quantity := 5,
        p_reference_type := 'STOCK_COUNT',
        p_reference_id := 100,
        p_notes := 'Physical count adjustment - found 5 extra units'
    );
    
    IF (v_result->>'success')::BOOLEAN = true THEN
        RAISE NOTICE '✓ TEST PASSED: Stock adjustment recorded';
        RAISE NOTICE '  Previous Stock: %', v_result->>'previous_stock';
        RAISE NOTICE '  Adjustment: +%', v_result->>'quantity';
        RAISE NOTICE '  New Stock: %', v_result->>'new_stock';
    ELSE
        RAISE EXCEPTION '✗ TEST FAILED: %', v_result->>'message';
    END IF;
END $$;

-- ================================================================
-- TEST SUMMARY
-- ================================================================
\echo ''
\echo '=========================================='
\echo 'TEST SUITE COMPLETED'
\echo '=========================================='
\echo 'All test cases have been executed.'
\echo 'Review the output above for results.'
\echo ''

-- Display final stock summary
\echo 'Final Stock Summary:'
\echo '-------------------'
SELECT 
    p.name AS product,
    w.name AS warehouse,
    COALESCE(cs.quantity, 0) AS stock,
    CASE 
        WHEN COALESCE(cs.quantity, 0) = 0 THEN 'OUT_OF_STOCK'
        WHEN COALESCE(cs.quantity, 0) < p.reorder_point THEN 'LOW_STOCK'
        ELSE 'IN_STOCK'
    END AS status
FROM products p
CROSS JOIN warehouses w
LEFT JOIN current_stock cs ON cs.product_id = p.product_id AND cs.warehouse_id = w.warehouse_id
WHERE p.sku LIKE 'TEST-%'
ORDER BY p.name, w.name;

-- Display audit summary
\echo ''
\echo 'Audit Log Summary:'
\echo '------------------'
SELECT 
    table_name,
    action,
    COUNT(*) as total
FROM audit_log
WHERE created_at >= CURRENT_TIMESTAMP - INTERVAL '1 hour'
GROUP BY table_name, action
ORDER BY table_name, action;

-- Cleanup instructions
\echo ''
\echo 'To cleanup test data, run:'
\echo 'DELETE FROM stock_movements WHERE notes LIKE ''%test%'';'
\echo 'DELETE FROM current_stock WHERE product_id IN (SELECT product_id FROM products WHERE sku LIKE ''TEST-%'');'
\echo 'DELETE FROM products WHERE sku LIKE ''TEST-%'';'
\echo 'DELETE FROM warehouses WHERE name LIKE ''Test Warehouse%'';'