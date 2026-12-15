# Data Pipeline Architecture (Phases 1–2)

## Overview
The pipeline transforms messy, real-world-style CSV exports from **MapleLeaf Wholesale Supply Inc.** (Greater Toronto Area) into a normalized SQLite relational database (`db/gta_wholesale.db`) and downstream analytical outputs (`outputs/`).

```
data/raw/*.csv  ──▶  scripts/02_clean_and_load_sqlite.py  ──▶  data/cleaned/*.csv  ──▶  db/gta_wholesale.db
                                  │
                                  ▼
                 data/cleaned/data_quality_report.json
```

## Stage 1: Raw Ingestion (`data/raw/`)
- `orders_raw.csv` (5,103 raw rows): mixed date formats (`YYYY-MM-DD`, `MM/DD/YYYY`, `YYYY/MM/DD`, `DD-Mon-YYYY`), currency strings (`$1,234.50`), 85 duplicate rows, 18 negative/zero quantity error rows, missing `discount_pct` and `payment_status`.
- `customers_raw.csv` (312 raw rows): 12 near-duplicate business records with leading/trailing whitespace and lowercase names, inconsistent GTA city abbreviations (`Tor.`, `Sauga`, `N. York`, `R. Hill`), mixed phone formats, and missing emails.
- `products_raw.csv` (202 raw rows): 2 duplicate SKUs, missing `unit_cost` fields, currency-formatted list prices, inconsistent category casing.
- `suppliers_raw.csv`, `inventory_raw.csv`, `expenses_raw.csv`: duplicate rows, mixed date/currency formats, missing `allocated_qty`.

## Stage 2: Cleaning & Standardization (`scripts/02_clean_and_load_sqlite.py`)
1. **Deduplication:** Removes exact and near-duplicate primary keys (`order_id`, `customer_id`, `product_id`, `supplier_id`, `expense_id`).
2. **Validity Filtering:** Drops 18 invalid order lines with `quantity <= 0`.
3. **Format Standardization:** Parses all dates to ISO-8601 (`YYYY-MM-DD`), strips currency symbols/commas to `float`, normalizes GTA city names via `CITY_MAP`, and formats phones to `(XXX) XXX-XXXX`.
4. **Imputation:** Imputes missing product `unit_cost` using standard wholesale markup (`list_price / 1.52`), missing `discount_pct` as `0.0`, missing `allocated_qty` as `0`, and missing `payment_status` as `Pending`.
5. **Audit Trail:** Writes exact before/after row counts and remediation counts to `data/cleaned/data_quality_report.json`.

## Stage 3: Relational Load (`sql/01_schema.sql` → `db/gta_wholesale.db`)
Loads all 6 cleaned tables with `PRAGMA foreign_keys = ON`, primary keys, check constraints, and indexes on `order_date`, `customer_id`, `product_id`, `supplier_id`, and `expense_month`.
