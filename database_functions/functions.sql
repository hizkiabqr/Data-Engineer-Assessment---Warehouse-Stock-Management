-- ================================================================
-- INVENTORY MANAGEMENT SYSTEM - DATABASE FUNCTIONS
-- ================================================================
-- Description: Core functions for stock management operations
-- Version: 1.0
-- Author: Inventory Management System
-- ================================================================

-- ================================================================
-- 3.1 STOCK MOVEMENT FUNCTION
-- ================================================================
-- Purpose: Records stock movements and updates current stock levels
-- Returns: JSON with status, message, and movement details

CREATE OR REPLACE FUNCTION record_stock_movement(
    p_product_id INT,
    p_warehouse_id INT,
    p_movement_type VARCHAR(20),
    p_quantity INT,
    p_reference_type VARCHAR(20),
    p_reference_id INT,
    p_notes TEXT DEFAULT NULL
) RETURNS JSON
LANGUAGE plpgsql
AS $$
DECLARE
    v_movement_id INT;
    v_current_stock INT;
    v_new_stock INT;
    v_product_name VARCHAR(255);
    v_warehouse_name VARCHAR(255);
    v_result JSON;
BEGIN
    -- Validate movement type
    IF p_movement_type NOT IN ('IN', 'OUT', 'ADJUSTMENT', 'TRANSFER_IN', 'TRANSFER_OUT') THEN
        RETURN json_build_object(
            'success', false,
            'message', 'Invalid movement type. Must be IN, OUT, ADJUSTMENT, TRANSFER_IN, or TRANSFER_OUT',
            'movement_id', NULL
        );
    END IF;

    -- Validate quantity
    IF p_quantity <= 0 THEN
        RETURN json_build_object(
            'success', false,
            'message', 'Quantity must be greater than 0',
            'movement_id', NULL
        );
    END IF;

    -- Get product and warehouse info
    SELECT name INTO v_product_name FROM products WHERE product_id = p_product_id;
    SELECT name INTO v_warehouse_name FROM warehouses WHERE warehouse_id = p_warehouse_id;

    IF v_product_name IS NULL THEN
        RETURN json_build_object(
            'success', false,
            'message', 'Product not found',
            'movement_id', NULL
        );
    END IF;

    IF v_warehouse_name IS NULL THEN
        RETURN json_build_object(
            'success', false,
            'message', 'Warehouse not found',
            'movement_id', NULL
        );
    END IF;

    -- Get current stock
    SELECT quantity INTO v_current_stock 
    FROM current_stock 
    WHERE product_id = p_product_id AND warehouse_id = p_warehouse_id;

    IF v_current_stock IS NULL THEN
        v_current_stock := 0;
    END IF;

    -- Calculate new stock based on movement type
    CASE p_movement_type
        WHEN 'IN', 'TRANSFER_IN', 'ADJUSTMENT' THEN
            v_new_stock := v_current_stock + p_quantity;
        WHEN 'OUT', 'TRANSFER_OUT' THEN
            v_new_stock := v_current_stock - p_quantity;
            -- Check if sufficient stock
            IF v_new_stock < 0 THEN
                RETURN json_build_object(
                    'success', false,
                    'message', format('Insufficient stock. Current: %s, Requested: %s', v_current_stock, p_quantity),
                    'movement_id', NULL,
                    'current_stock', v_current_stock,
                    'requested', p_quantity
                );
            END IF;
    END CASE;

    -- Insert stock movement record
    INSERT INTO stock_movements (
        product_id,
        warehouse_id,
        movement_type,
        quantity,
        reference_type,
        reference_id,
        notes,
        created_at
    ) VALUES (
        p_product_id,
        p_warehouse_id,
        p_movement_type,
        p_quantity,
        p_reference_type,
        p_reference_id,
        p_notes,
        CURRENT_TIMESTAMP
    ) RETURNING movement_id INTO v_movement_id;

    -- Update or insert current stock
    INSERT INTO current_stock (product_id, warehouse_id, quantity, last_updated)
    VALUES (p_product_id, p_warehouse_id, v_new_stock, CURRENT_TIMESTAMP)
    ON CONFLICT (product_id, warehouse_id) 
    DO UPDATE SET 
        quantity = v_new_stock,
        last_updated = CURRENT_TIMESTAMP;

    -- Build success response
    v_result := json_build_object(
        'success', true,
        'message', 'Stock movement recorded successfully',
        'movement_id', v_movement_id,
        'product_name', v_product_name,
        'warehouse_name', v_warehouse_name,
        'movement_type', p_movement_type,
        'quantity', p_quantity,
        'previous_stock', v_current_stock,
        'new_stock', v_new_stock
    );

    RETURN v_result;

EXCEPTION
    WHEN OTHERS THEN
        RETURN json_build_object(
            'success', false,
            'message', format('Error: %s', SQLERRM),
            'movement_id', NULL
        );
END;
$$;

-- ================================================================
-- 3.2 STOCK TRANSFER FUNCTION
-- ================================================================
-- Purpose: Transfers stock between warehouses with transaction safety
-- Returns: JSON with status and transfer details

CREATE OR REPLACE FUNCTION transfer_stock(
    p_product_id INT,
    p_from_warehouse_id INT,
    p_to_warehouse_id INT,
    p_quantity INT,
    p_notes TEXT DEFAULT NULL
) RETURNS JSON
LANGUAGE plpgsql
AS $$
DECLARE
    v_transfer_id INT;
    v_movement_out_id INT;
    v_movement_in_id INT;
    v_current_stock INT;
    v_product_name VARCHAR(255);
    v_from_warehouse VARCHAR(255);
    v_to_warehouse VARCHAR(255);
    v_result JSON;
BEGIN
    -- Validate warehouses are different
    IF p_from_warehouse_id = p_to_warehouse_id THEN
        RETURN json_build_object(
            'success', false,
            'message', 'Source and destination warehouses must be different',
            'transfer_id', NULL
        );
    END IF;

    -- Validate quantity
    IF p_quantity <= 0 THEN
        RETURN json_build_object(
            'success', false,
            'message', 'Quantity must be greater than 0',
            'transfer_id', NULL
        );
    END IF;

    -- Get product and warehouse names
    SELECT name INTO v_product_name FROM products WHERE product_id = p_product_id;
    SELECT name INTO v_from_warehouse FROM warehouses WHERE warehouse_id = p_from_warehouse_id;
    SELECT name INTO v_to_warehouse FROM warehouses WHERE warehouse_id = p_to_warehouse_id;

    IF v_product_name IS NULL THEN
        RETURN json_build_object(
            'success', false,
            'message', 'Product not found',
            'transfer_id', NULL
        );
    END IF;

    IF v_from_warehouse IS NULL OR v_to_warehouse IS NULL THEN
        RETURN json_build_object(
            'success', false,
            'message', 'One or both warehouses not found',
            'transfer_id', NULL
        );
    END IF;

    -- Check stock availability in source warehouse
    SELECT quantity INTO v_current_stock 
    FROM current_stock 
    WHERE product_id = p_product_id AND warehouse_id = p_from_warehouse_id;

    IF v_current_stock IS NULL OR v_current_stock < p_quantity THEN
        RETURN json_build_object(
            'success', false,
            'message', format('Insufficient stock in source warehouse. Available: %s, Requested: %s', 
                COALESCE(v_current_stock, 0), p_quantity),
            'transfer_id', NULL,
            'available_stock', COALESCE(v_current_stock, 0)
        );
    END IF;

    -- Create transfer record
    INSERT INTO stock_transfers (
        product_id,
        from_warehouse_id,
        to_warehouse_id,
        quantity,
        status,
        notes,
        created_at
    ) VALUES (
        p_product_id,
        p_from_warehouse_id,
        p_to_warehouse_id,
        p_quantity,
        'COMPLETED',
        p_notes,
        CURRENT_TIMESTAMP
    ) RETURNING transfer_id INTO v_transfer_id;

    -- Record outbound movement from source warehouse
    INSERT INTO stock_movements (
        product_id,
        warehouse_id,
        movement_type,
        quantity,
        reference_type,
        reference_id,
        notes,
        created_at
    ) VALUES (
        p_product_id,
        p_from_warehouse_id,
        'TRANSFER_OUT',
        p_quantity,
        'TRANSFER',
        v_transfer_id,
        format('Transfer to %s - %s', v_to_warehouse, COALESCE(p_notes, '')),
        CURRENT_TIMESTAMP
    ) RETURNING movement_id INTO v_movement_out_id;

    -- Record inbound movement to destination warehouse
    INSERT INTO stock_movements (
        product_id,
        warehouse_id,
        movement_type,
        quantity,
        reference_type,
        reference_id,
        notes,
        created_at
    ) VALUES (
        p_product_id,
        p_to_warehouse_id,
        'TRANSFER_IN',
        p_quantity,
        'TRANSFER',
        v_transfer_id,
        format('Transfer from %s - %s', v_from_warehouse, COALESCE(p_notes, '')),
        CURRENT_TIMESTAMP
    ) RETURNING movement_id INTO v_movement_in_id;

    -- Update stock in source warehouse
    UPDATE current_stock 
    SET quantity = quantity - p_quantity,
        last_updated = CURRENT_TIMESTAMP
    WHERE product_id = p_product_id AND warehouse_id = p_from_warehouse_id;

    -- Update or insert stock in destination warehouse
    INSERT INTO current_stock (product_id, warehouse_id, quantity, last_updated)
    VALUES (p_product_id, p_to_warehouse_id, p_quantity, CURRENT_TIMESTAMP)
    ON CONFLICT (product_id, warehouse_id) 
    DO UPDATE SET 
        quantity = current_stock.quantity + p_quantity,
        last_updated = CURRENT_TIMESTAMP;

    -- Build success response
    v_result := json_build_object(
        'success', true,
        'message', 'Stock transfer completed successfully',
        'transfer_id', v_transfer_id,
        'product_name', v_product_name,
        'from_warehouse', v_from_warehouse,
        'to_warehouse', v_to_warehouse,
        'quantity', p_quantity,
        'movement_out_id', v_movement_out_id,
        'movement_in_id', v_movement_in_id
    );

    RETURN v_result;

EXCEPTION
    WHEN OTHERS THEN
        RETURN json_build_object(
            'success', false,
            'message', format('Error during transfer: %s', SQLERRM),
            'transfer_id', NULL
        );
END;
$$;

-- ================================================================
-- 3.3 REORDER ALERT FUNCTION
-- ================================================================
-- Purpose: Identifies products that need reordering based on minimum stock levels
-- Returns: Table of products below reorder point

CREATE OR REPLACE FUNCTION check_reorder_points(
    p_warehouse_id INT DEFAULT NULL
)
RETURNS TABLE(
    product_id INT,
    product_name VARCHAR(255),
    sku VARCHAR(100),
    warehouse_id INT,
    warehouse_name VARCHAR(255),
    current_stock INT,
    reorder_point INT,
    reorder_quantity INT,
    stock_deficit INT,
    days_until_stockout NUMERIC,
    priority VARCHAR(20)
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p.product_id,
        p.name AS product_name,
        p.sku,
        w.warehouse_id,
        w.name AS warehouse_name,
        COALESCE(cs.quantity, 0) AS current_stock,
        p.reorder_point,
        p.reorder_quantity,
        (p.reorder_point - COALESCE(cs.quantity, 0)) AS stock_deficit,
        CASE 
            WHEN COALESCE(cs.quantity, 0) > 0 THEN
                ROUND(COALESCE(cs.quantity, 0)::NUMERIC / NULLIF(p.reorder_point, 0) * 30, 1)
            ELSE 0
        END AS days_until_stockout,
        CASE 
            WHEN COALESCE(cs.quantity, 0) = 0 THEN 'CRITICAL'
            WHEN COALESCE(cs.quantity, 0) < (p.reorder_point * 0.5) THEN 'HIGH'
            WHEN COALESCE(cs.quantity, 0) < p.reorder_point THEN 'MEDIUM'
            ELSE 'LOW'
        END AS priority
    FROM products p
    CROSS JOIN warehouses w
    LEFT JOIN current_stock cs ON cs.product_id = p.product_id 
        AND cs.warehouse_id = w.warehouse_id
    WHERE 
        p.is_active = true
        AND (p_warehouse_id IS NULL OR w.warehouse_id = p_warehouse_id)
        AND COALESCE(cs.quantity, 0) < p.reorder_point
    ORDER BY 
        CASE 
            WHEN COALESCE(cs.quantity, 0) = 0 THEN 1
            WHEN COALESCE(cs.quantity, 0) < (p.reorder_point * 0.5) THEN 2
            ELSE 3
        END,
        p.name;
END;
$$;

-- ================================================================
-- 3.4 STOCK VALUATION FUNCTION
-- ================================================================
-- Purpose: Calculates total stock value using FIFO, LIFO, or Average cost methods
-- Returns: Table with product valuations

CREATE OR REPLACE FUNCTION calculate_stock_value(
    p_method VARCHAR(10) DEFAULT 'AVG'
)
RETURNS TABLE(
    product_id INT,
    product_name VARCHAR(255),
    sku VARCHAR(100),
    total_quantity BIGINT,
    unit_cost NUMERIC(12,2),
    total_value NUMERIC(15,2),
    valuation_method VARCHAR(10)
)
LANGUAGE plpgsql
AS $$
BEGIN
    -- Validate method
    IF p_method NOT IN ('FIFO', 'LIFO', 'AVG') THEN
        RAISE EXCEPTION 'Invalid valuation method. Use FIFO, LIFO, or AVG';
    END IF;

    RETURN QUERY
    WITH stock_summary AS (
        SELECT 
            p.product_id,
            p.name,
            p.sku,
            SUM(cs.quantity) AS total_qty
        FROM products p
        LEFT JOIN current_stock cs ON cs.product_id = p.product_id
        GROUP BY p.product_id, p.name, p.sku
    ),
    cost_calculation AS (
        SELECT 
            ss.product_id,
            ss.name,
            ss.sku,
            ss.total_qty,
            CASE 
                -- FIFO: Use oldest costs
                WHEN p_method = 'FIFO' THEN (
                    SELECT COALESCE(AVG(sm.unit_cost), p.cost_price)
                    FROM stock_movements sm
                    WHERE sm.product_id = ss.product_id
                        AND sm.movement_type IN ('IN', 'TRANSFER_IN')
                        AND sm.unit_cost IS NOT NULL
                    ORDER BY sm.created_at ASC
                    LIMIT (ss.total_qty / NULLIF(
                        (SELECT COUNT(*) FROM stock_movements 
                         WHERE product_id = ss.product_id 
                         AND movement_type IN ('IN', 'TRANSFER_IN')), 
                        0
                    ))::INT
                )
                -- LIFO: Use newest costs
                WHEN p_method = 'LIFO' THEN (
                    SELECT COALESCE(AVG(sm.unit_cost), p.cost_price)
                    FROM stock_movements sm
                    WHERE sm.product_id = ss.product_id
                        AND sm.movement_type IN ('IN', 'TRANSFER_IN')
                        AND sm.unit_cost IS NOT NULL
                    ORDER BY sm.created_at DESC
                    LIMIT (ss.total_qty / NULLIF(
                        (SELECT COUNT(*) FROM stock_movements 
                         WHERE product_id = ss.product_id 
                         AND movement_type IN ('IN', 'TRANSFER_IN')), 
                        0
                    ))::INT
                )
                -- AVG: Average of all costs
                WHEN p_method = 'AVG' THEN (
                    SELECT COALESCE(AVG(sm.unit_cost), p.cost_price)
                    FROM stock_movements sm
                    WHERE sm.product_id = ss.product_id
                        AND sm.movement_type IN ('IN', 'TRANSFER_IN')
                        AND sm.unit_cost IS NOT NULL
                )
            END AS calculated_cost
        FROM stock_summary ss
        JOIN products p ON p.product_id = ss.product_id
    )
    SELECT 
        cc.product_id,
        cc.name::VARCHAR(255),
        cc.sku::VARCHAR(100),
        cc.total_qty,
        ROUND(COALESCE(cc.calculated_cost, 0), 2) AS unit_cost,
        ROUND(COALESCE(cc.total_qty * cc.calculated_cost, 0), 2) AS total_value,
        p_method AS valuation_method
    FROM cost_calculation cc
    WHERE cc.total_qty > 0
    ORDER BY total_value DESC;
END;
$$;

-- ================================================================
-- HELPER FUNCTION: Get Stock Summary
-- ================================================================
-- Purpose: Get comprehensive stock summary for a product

CREATE OR REPLACE FUNCTION get_stock_summary(
    p_product_id INT
)
RETURNS TABLE(
    product_id INT,
    product_name VARCHAR(255),
    warehouse_id INT,
    warehouse_name VARCHAR(255),
    current_stock INT,
    reorder_point INT,
    stock_status VARCHAR(20),
    last_movement_date TIMESTAMP,
    total_in INT,
    total_out INT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p.product_id,
        p.name AS product_name,
        w.warehouse_id,
        w.name AS warehouse_name,
        COALESCE(cs.quantity, 0) AS current_stock,
        p.reorder_point,
        CASE 
            WHEN COALESCE(cs.quantity, 0) = 0 THEN 'OUT_OF_STOCK'
            WHEN COALESCE(cs.quantity, 0) < p.reorder_point THEN 'LOW_STOCK'
            ELSE 'IN_STOCK'
        END AS stock_status,
        cs.last_updated AS last_movement_date,
        COALESCE((
            SELECT SUM(quantity) 
            FROM stock_movements 
            WHERE product_id = p.product_id 
                AND warehouse_id = w.warehouse_id
                AND movement_type IN ('IN', 'TRANSFER_IN')
        ), 0)::INT AS total_in,
        COALESCE((
            SELECT SUM(quantity) 
            FROM stock_movements 
            WHERE product_id = p.product_id 
                AND warehouse_id = w.warehouse_id
                AND movement_type IN ('OUT', 'TRANSFER_OUT')
        ), 0)::INT AS total_out
    FROM products p
    CROSS JOIN warehouses w
    LEFT JOIN current_stock cs ON cs.product_id = p.product_id 
        AND cs.warehouse_id = w.warehouse_id
    WHERE p.product_id = p_product_id
    ORDER BY w.name;
END;
$$;

COMMENT ON FUNCTION record_stock_movement IS 'Records stock movements and updates current stock levels';
COMMENT ON FUNCTION transfer_stock IS 'Transfers stock between warehouses with transaction safety';
COMMENT ON FUNCTION check_reorder_points IS 'Identifies products below reorder point';
COMMENT ON FUNCTION calculate_stock_value IS 'Calculates stock value using FIFO, LIFO, or Average method';
COMMENT ON FUNCTION get_stock_summary IS 'Returns comprehensive stock summary for a product';