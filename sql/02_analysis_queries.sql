-- MapleLeaf Wholesale Supply Inc. — Core Analytical SQL Queries
-- Phase 2: Business Data Analysis & Big Data Technologies

-- 1. Top 15 Products by Net Revenue and Gross Profit
SELECT
    p.product_id,
    p.sku,
    p.product_name,
    p.category,
    COUNT(o.order_id) AS order_count,
    SUM(o.quantity) AS total_units_sold,
    ROUND(SUM(o.net_revenue), 2) AS total_net_revenue,
    ROUND(SUM(o.gross_profit), 2) AS total_gross_profit,
    ROUND(SUM(o.gross_profit) * 100.0 / NULLIF(SUM(o.net_revenue), 0), 2) AS gross_margin_pct
FROM orders o
JOIN products p ON o.product_id = p.product_id
GROUP BY p.product_id, p.sku, p.product_name, p.category
ORDER BY total_net_revenue DESC
LIMIT 15;

-- 2. Monthly Revenue, COGS, Gross Margin & Order Volume Trend
SELECT
    SUBSTR(order_date, 1, 7) AS year_month,
    COUNT(order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS active_customers,
    ROUND(SUM(gross_revenue), 2) AS gross_revenue,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(cogs), 2) AS total_cogs,
    ROUND(SUM(gross_profit), 2) AS gross_profit,
    ROUND(SUM(gross_profit) * 100.0 / NULLIF(SUM(net_revenue), 0), 2) AS gross_margin_pct
FROM orders
GROUP BY SUBSTR(order_date, 1, 7)
ORDER BY year_month ASC;

-- 3. Dormant & At-Risk Customers (Snapshot Date: 2026-12-15)
-- At-Risk: 90-179 days since last order | Dormant: 180+ days since last order
WITH customer_rfm AS (
    SELECT
        c.customer_id,
        c.company_name,
        c.segment,
        c.city,
        c.phone,
        c.email,
        COUNT(o.order_id) AS total_orders,
        ROUND(COALESCE(SUM(o.net_revenue), 0), 2) AS lifetime_value,
        MAX(o.order_date) AS last_order_date,
        CAST(julianday('2026-12-15') - julianday(MAX(o.order_date)) AS INTEGER) AS days_since_last_order
    FROM customers c
    LEFT JOIN orders o ON c.customer_id = o.customer_id
    GROUP BY c.customer_id
)
SELECT
    customer_id,
    company_name,
    segment,
    city,
    phone,
    email,
    total_orders,
    lifetime_value,
    last_order_date,
    days_since_last_order,
    CASE
        WHEN total_orders = 0 THEN 'Dormant (Never Ordered)'
        WHEN days_since_last_order >= 180 THEN 'Dormant (180+ Days)'
        WHEN days_since_last_order >= 90 THEN 'At-Risk (90-179 Days)'
        WHEN total_orders = 1 THEN 'One-Time Buyer'
        ELSE 'Repeat Buyer'
    END AS crm_segment
FROM customer_rfm
WHERE days_since_last_order >= 90 OR total_orders = 0
ORDER BY lifetime_value DESC;

-- 4. Low-Stock Items Requiring Reorder (Procurement View)
SELECT
    p.product_id,
    p.sku,
    p.product_name,
    p.category,
    s.supplier_name,
    s.lead_time_days,
    i.on_hand_qty,
    i.allocated_qty,
    (i.on_hand_qty - i.allocated_qty) AS available_qty,
    i.reorder_point,
    i.target_stock,
    MAX(0, i.target_stock - (i.on_hand_qty - i.allocated_qty)) AS recommended_order_qty,
    ROUND(MAX(0, i.target_stock - (i.on_hand_qty - i.allocated_qty)) * p.unit_cost, 2) AS estimated_order_cost
FROM inventory i
JOIN products p ON i.product_id = p.product_id
JOIN suppliers s ON p.supplier_id = s.supplier_id
WHERE (i.on_hand_qty - i.allocated_qty) <= i.reorder_point
ORDER BY (i.on_hand_qty - i.allocated_qty) - i.reorder_point ASC, estimated_order_cost DESC;
