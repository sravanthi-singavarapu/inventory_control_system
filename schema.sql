-- Inventory & Stock Control System - SQLite Schema
-- Automatically executed on initial database setup, or runnable standalone.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    role TEXT NOT NULL CHECK (role IN ('ADMIN', 'STAFF')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(trim(sku)) > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    category TEXT NOT NULL CHECK (length(trim(category)) > 0),
    unit_price REAL NOT NULL CHECK (unit_price > 0),
    reorder_level INTEGER NOT NULL DEFAULT 0 CHECK (reorder_level >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    movement_type TEXT NOT NULL CHECK (movement_type IN ('IN', 'OUT')),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    movement_at TEXT NOT NULL,
    reference TEXT NOT NULL CHECK (length(trim(reference)) > 0),
    performed_by TEXT NOT NULL DEFAULT 'system' CHECK (length(trim(performed_by)) > 0),
    is_adjustment INTEGER NOT NULL DEFAULT 0 CHECK (is_adjustment IN (0, 1)),
    related_movement_id INTEGER REFERENCES stock_movements(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime')),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_products_sku ON products(sku);
CREATE INDEX IF NOT EXISTS idx_products_name ON products(name);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
CREATE INDEX IF NOT EXISTS idx_movements_product_id ON stock_movements(product_id);
CREATE INDEX IF NOT EXISTS idx_movements_at ON stock_movements(movement_at);
CREATE INDEX IF NOT EXISTS idx_movements_related_id ON stock_movements(related_movement_id);

-- Enforce append-only immutability of historical stock movements.
CREATE TRIGGER IF NOT EXISTS trg_stock_movements_no_update
BEFORE UPDATE ON stock_movements
BEGIN
    SELECT RAISE(ABORT, 'Historical stock movements are immutable and cannot be updated.');
END;

CREATE TRIGGER IF NOT EXISTS trg_stock_movements_no_delete
BEFORE DELETE ON stock_movements
BEGIN
    SELECT RAISE(ABORT, 'Historical stock movements are immutable and cannot be deleted.');
END;

-- View calculating real-time stock balance directly from recorded movements.
CREATE VIEW IF NOT EXISTS v_product_stock AS
SELECT
    p.id,
    p.sku,
    p.name,
    p.category,
    p.unit_price,
    p.reorder_level,
    p.is_active,
    p.created_at,
    p.updated_at,
    COALESCE(
        SUM(
            CASE
                WHEN m.movement_type = 'IN' THEN m.quantity
                WHEN m.movement_type = 'OUT' THEN -m.quantity
                ELSE 0
            END
        ),
        0
    ) AS current_stock
FROM products p
LEFT JOIN stock_movements m ON m.product_id = p.id
GROUP BY p.id;
