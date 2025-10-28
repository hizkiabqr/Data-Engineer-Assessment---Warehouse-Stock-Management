-- ================================================================
-- INVENTORY MANAGEMENT SYSTEM - AUDIT TRIGGERS
-- ================================================================
-- Description: Audit trail triggers for tracking all changes
-- Version: 1.0
-- Author: Inventory Management System
-- ================================================================

-- ================================================================
-- CREATE AUDIT LOG TABLE
-- ================================================================
-- Purpose: Store audit trail of all stock-related changes

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id SERIAL PRIMARY KEY,
    table_name VARCHAR(50) NOT NULL,
    record_id INT NOT NULL,
    action VARCHAR(10) NOT NULL CHECK (action IN ('INSERT', 'UPDATE', 'DELETE')),
    old_data JSONB,
    new_data JSONB,
    changed_fields TEXT[],
    changed_by VARCHAR(100),
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes separately
CREATE INDEX IF NOT EXISTS idx_audit_table_record ON audit_log(table_name, record_id);
CREATE INDEX IF NOT EXISTS idx_audit_created_at ON audit_log(created_at DESC);

COMMENT ON TABLE audit_log IS 'Audit trail for all stock-related changes';

-- ================================================================
-- 3.5 AUDIT TRIGGER FUNCTION - Stock Movements
-- ================================================================
-- Purpose: Audit all changes to stock movements

CREATE OR REPLACE FUNCTION audit_stock_changes()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_old_data JSONB;
    v_new_data JSONB;
    v_changed_fields TEXT[];
    v_field TEXT;
BEGIN
    -- Build old and new data JSON
    IF (TG_OP = 'DELETE') THEN
        v_old_data := row_to_json(OLD)::JSONB;
        v_new_data := NULL;
    ELSIF (TG_OP = 'UPDATE') THEN
        v_old_data := row_to_json(OLD)::JSONB;
        v_new_data := row_to_json(NEW)::JSONB;
        
        -- Identify changed fields
        v_changed_fields := ARRAY[]::TEXT[];
        FOR v_field IN SELECT jsonb_object_keys(v_new_data)
        LOOP
            IF v_old_data->v_field IS DISTINCT FROM v_new_data->v_field THEN
                v_changed_fields := array_append(v_changed_fields, v_field);
            END IF;
        END LOOP;
    ELSIF (TG_OP = 'INSERT') THEN
        v_old_data := NULL;
        v_new_data := row_to_json(NEW)::JSONB;
    END IF;

    -- Insert audit record
    INSERT INTO audit_log (
        table_name,
        record_id,
        action,
        old_data,
        new_data,
        changed_fields,
        changed_by,
        created_at
    ) VALUES (
        TG_TABLE_NAME,
        CASE 
            WHEN TG_OP = 'DELETE' THEN (v_old_data->>'movement_id')::INT
            ELSE (v_new_data->>'movement_id')::INT
        END,
        TG_OP,
        v_old_data,
        v_new_data,
        v_changed_fields,
        CURRENT_USER,
        CURRENT_TIMESTAMP
    );

    -- Return appropriate value
    IF (TG_OP = 'DELETE') THEN
        RETURN OLD;
    ELSE
        RETURN NEW;
    END IF;
END;
$$;

-- ================================================================
-- AUDIT TRIGGER FUNCTION - Current Stock
-- ================================================================
-- Purpose: Audit changes to current stock levels

CREATE OR REPLACE FUNCTION audit_current_stock_changes()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_old_data JSONB;
    v_new_data JSONB;
    v_changed_fields TEXT[];
    v_field TEXT;
    v_record_id INT;
BEGIN
    -- Build old and new data JSON
    IF (TG_OP = 'DELETE') THEN
        v_old_data := row_to_json(OLD)::JSONB;
        v_new_data := NULL;
        v_record_id := OLD.stock_id;
    ELSIF (TG_OP = 'UPDATE') THEN
        v_old_data := row_to_json(OLD)::JSONB;
        v_new_data := row_to_json(NEW)::JSONB;
        v_record_id := NEW.stock_id;
        
        -- Identify changed fields
        v_changed_fields := ARRAY[]::TEXT[];
        FOR v_field IN SELECT jsonb_object_keys(v_new_data)
        LOOP
            IF v_old_data->v_field IS DISTINCT FROM v_new_data->v_field THEN
                v_changed_fields := array_append(v_changed_fields, v_field);
            END IF;
        END LOOP;
    ELSIF (TG_OP = 'INSERT') THEN
        v_old_data := NULL;
        v_new_data := row_to_json(NEW)::JSONB;
        v_record_id := NEW.stock_id;
    END IF;

    -- Insert audit record
    INSERT INTO audit_log (
        table_name,
        record_id,
        action,
        old_data,
        new_data,
        changed_fields,
        changed_by,
        created_at
    ) VALUES (
        TG_TABLE_NAME,
        v_record_id,
        TG_OP,
        v_old_data,
        v_new_data,
        v_changed_fields,
        CURRENT_USER,
        CURRENT_TIMESTAMP
    );

    -- Return appropriate value
    IF (TG_OP = 'DELETE') THEN
        RETURN OLD;
    ELSE
        RETURN NEW;
    END IF;
END;
$$;

-- ================================================================
-- AUDIT TRIGGER FUNCTION - Stock Transfers
-- ================================================================
-- Purpose: Audit stock transfer operations

CREATE OR REPLACE FUNCTION audit_stock_transfers()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_old_data JSONB;
    v_new_data JSONB;
    v_changed_fields TEXT[];
    v_field TEXT;
BEGIN
    -- Build old and new data JSON
    IF (TG_OP = 'DELETE') THEN
        v_old_data := row_to_json(OLD)::JSONB;
        v_new_data := NULL;
    ELSIF (TG_OP = 'UPDATE') THEN
        v_old_data := row_to_json(OLD)::JSONB;
        v_new_data := row_to_json(NEW)::JSONB;
        
        -- Identify changed fields
        v_changed_fields := ARRAY[]::TEXT[];
        FOR v_field IN SELECT jsonb_object_keys(v_new_data)
        LOOP
            IF v_old_data->v_field IS DISTINCT FROM v_new_data->v_field THEN
                v_changed_fields := array_append(v_changed_fields, v_field);
            END IF;
        END LOOP;
    ELSIF (TG_OP = 'INSERT') THEN
        v_old_data := NULL;
        v_new_data := row_to_json(NEW)::JSONB;
    END IF;

    -- Insert audit record
    INSERT INTO audit_log (
        table_name,
        record_id,
        action,
        old_data,
        new_data,
        changed_fields,
        changed_by,
        created_at
    ) VALUES (
        TG_TABLE_NAME,
        CASE 
            WHEN TG_OP = 'DELETE' THEN (v_old_data->>'transfer_id')::INT
            ELSE (v_new_data->>'transfer_id')::INT
        END,
        TG_OP,
        v_old_data,
        v_new_data,
        v_changed_fields,
        CURRENT_USER,
        CURRENT_TIMESTAMP
    );

    -- Return appropriate value
    IF (TG_OP = 'DELETE') THEN
        RETURN OLD;
    ELSE
        RETURN NEW;
    END IF;
END;
$$;

-- ================================================================
-- VALIDATION TRIGGER FUNCTIONS
-- ================================================================

-- Trigger to prevent negative stock
CREATE OR REPLACE FUNCTION prevent_negative_stock()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.quantity < 0 THEN
        RAISE EXCEPTION 'Stock quantity cannot be negative. Product ID: %, Warehouse ID: %, Attempted quantity: %',
            NEW.product_id, NEW.warehouse_id, NEW.quantity;
    END IF;
    RETURN NEW;
END;
$$;

-- Trigger to update last_updated timestamp
CREATE OR REPLACE FUNCTION update_last_updated()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.last_updated := CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;

-- ================================================================
-- HELPER FUNCTIONS FOR AUDIT QUERIES
-- ================================================================

-- Function to get audit history for a specific record
CREATE OR REPLACE FUNCTION get_audit_history(
    p_table_name VARCHAR(50),
    p_record_id INT,
    p_limit INT DEFAULT 100
)
RETURNS TABLE(
    audit_id INT,
    action VARCHAR(10),
    changed_fields TEXT[],
    old_values JSONB,
    new_values JSONB,
    changed_by VARCHAR(100),
    changed_at TIMESTAMP
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        a.audit_id,
        a.action,
        a.changed_fields,
        a.old_data AS old_values,
        a.new_data AS new_values,
        a.changed_by,
        a.created_at AS changed_at
    FROM audit_log a
    WHERE a.table_name = p_table_name
        AND a.record_id = p_record_id
    ORDER BY a.created_at DESC
    LIMIT p_limit;
END;
$$;

-- Function to get recent audit activity
CREATE OR REPLACE FUNCTION get_recent_audit_activity(
    p_hours INT DEFAULT 24,
    p_limit INT DEFAULT 100
)
RETURNS TABLE(
    audit_id INT,
    table_name VARCHAR(50),
    record_id INT,
    action VARCHAR(10),
    changed_by VARCHAR(100),
    created_at TIMESTAMP,
    changes_summary TEXT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        a.audit_id,
        a.table_name,
        a.record_id,
        a.action,
        a.changed_by,
        a.created_at,
        CASE 
            WHEN a.changed_fields IS NOT NULL AND array_length(a.changed_fields, 1) > 0 THEN
                'Changed: ' || array_to_string(a.changed_fields, ', ')
            ELSE
                a.action
        END AS changes_summary
    FROM audit_log a
    WHERE a.created_at >= CURRENT_TIMESTAMP - (p_hours || ' hours')::INTERVAL
    ORDER BY a.created_at DESC
    LIMIT p_limit;
END;
$$;

-- ================================================================
-- CREATE TRIGGERS
-- ================================================================

-- Trigger for stock_movements table
DROP TRIGGER IF EXISTS trg_audit_stock_movements ON stock_movements;
CREATE TRIGGER trg_audit_stock_movements
    AFTER INSERT OR UPDATE OR DELETE ON stock_movements
    FOR EACH ROW
    EXECUTE FUNCTION audit_stock_changes();

-- Trigger for current_stock table
DROP TRIGGER IF EXISTS trg_audit_current_stock ON current_stock;
CREATE TRIGGER trg_audit_current_stock
    AFTER INSERT OR UPDATE OR DELETE ON current_stock
    FOR EACH ROW
    EXECUTE FUNCTION audit_current_stock_changes();

-- Trigger for stock_transfers table
DROP TRIGGER IF EXISTS trg_audit_stock_transfers ON stock_transfers;
CREATE TRIGGER trg_audit_stock_transfers
    AFTER INSERT OR UPDATE OR DELETE ON stock_transfers
    FOR EACH ROW
    EXECUTE FUNCTION audit_stock_transfers();

-- Trigger to prevent negative stock
DROP TRIGGER IF EXISTS trg_prevent_negative_stock ON current_stock;
CREATE TRIGGER trg_prevent_negative_stock
    BEFORE INSERT OR UPDATE ON current_stock
    FOR EACH ROW
    EXECUTE FUNCTION prevent_negative_stock();

-- Trigger to update last_updated timestamp
DROP TRIGGER IF EXISTS trg_update_last_updated ON current_stock;
CREATE TRIGGER trg_update_last_updated
    BEFORE UPDATE ON current_stock
    FOR EACH ROW
    EXECUTE FUNCTION update_last_updated();

-- ================================================================
-- COMMENTS
-- ================================================================

COMMENT ON FUNCTION audit_stock_changes IS 'Audit trigger for stock movements table';
COMMENT ON FUNCTION audit_current_stock_changes IS 'Audit trigger for current stock table';
COMMENT ON FUNCTION audit_stock_transfers IS 'Audit trigger for stock transfers table';
COMMENT ON FUNCTION prevent_negative_stock IS 'Validation trigger to prevent negative stock';
COMMENT ON FUNCTION update_last_updated IS 'Automatically updates last_updated timestamp';
COMMENT ON FUNCTION get_audit_history IS 'Retrieves audit history for a specific record';
COMMENT ON FUNCTION get_recent_audit_activity IS 'Retrieves recent audit activity across all tables';