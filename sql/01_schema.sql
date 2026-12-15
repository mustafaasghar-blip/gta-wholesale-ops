-- MapleLeaf Wholesale Supply Inc. — SQLite Database Schema
-- Phase 2: Normalized Relational Schema

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS suppliers;
DROP TABLE IF EXISTS expenses;

CREATE TABLE suppliers (
    supplier_id     TEXT PRIMARY KEY,
    supplier_name   TEXT NOT NULL,
    city            TEXT NOT NULL,
    province        TEXT NOT NULL DEFAULT 'ON',
    category_focus  TEXT NOT NULL,
    lead_time_days  INTEGER NOT NULL CHECK (lead_time_days > 0),
    payment_terms   TEXT NOT NULL,
    on_time_rate    REAL NOT NULL CHECK (on_time_rate BETWEEN 0 AND 1)
);

CREATE TABLE customers (
    customer_id     TEXT PRIMARY KEY,
    company_name    TEXT NOT NULL,
    segment         TEXT NOT NULL,
    city            TEXT NOT NULL,
    postal_prefix   TEXT,
    contact_name    TEXT,
    email           TEXT,
    phone           TEXT,
    account_created TEXT NOT NULL,
    credit_limit    REAL NOT NULL DEFAULT 5000.0
);

CREATE TABLE products (
    product_id      TEXT PRIMARY KEY,
    sku             TEXT NOT NULL UNIQUE,
    product_name    TEXT NOT NULL,
    category        TEXT NOT NULL,
    supplier_id     TEXT NOT NULL,
    unit_cost       REAL NOT NULL CHECK (unit_cost >= 0),
    list_price      REAL NOT NULL CHECK (list_price >= 0),
    uom             TEXT NOT NULL,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
);

CREATE TABLE inventory (
    product_id      TEXT PRIMARY KEY,
    on_hand_qty     INTEGER NOT NULL CHECK (on_hand_qty >= 0),
    allocated_qty   INTEGER NOT NULL DEFAULT 0 CHECK (allocated_qty >= 0),
    reorder_point   INTEGER NOT NULL CHECK (reorder_point >= 0),
    safety_stock    INTEGER NOT NULL CHECK (safety_stock >= 0),
    target_stock    INTEGER NOT NULL CHECK (target_stock >= reorder_point),
    last_restocked  TEXT NOT NULL,
    warehouse_zone  TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE orders (
    order_id        TEXT PRIMARY KEY,
    order_date      TEXT NOT NULL,
    customer_id     TEXT NOT NULL,
    product_id      TEXT NOT NULL,
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    unit_price      REAL NOT NULL CHECK (unit_price >= 0),
    discount_pct    REAL NOT NULL DEFAULT 0.0 CHECK (discount_pct BETWEEN 0 AND 1),
    unit_cost       REAL NOT NULL CHECK (unit_cost >= 0),
    freight_cost    REAL NOT NULL DEFAULT 0.0,
    gross_revenue   REAL NOT NULL,
    net_revenue     REAL NOT NULL,
    cogs            REAL NOT NULL,
    gross_profit    REAL NOT NULL,
    payment_status  TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE expenses (
    expense_id      TEXT PRIMARY KEY,
    expense_month   TEXT NOT NULL,
    category        TEXT NOT NULL,
    description     TEXT NOT NULL,
    amount          REAL NOT NULL CHECK (amount >= 0),
    payment_method  TEXT NOT NULL,
    is_fixed        INTEGER NOT NULL CHECK (is_fixed IN (0, 1))
);

CREATE INDEX idx_orders_date ON orders(order_date);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_product ON orders(product_id);
CREATE INDEX idx_products_supplier ON products(supplier_id);
CREATE INDEX idx_expenses_month ON expenses(expense_month);
