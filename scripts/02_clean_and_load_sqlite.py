#!/usr/bin/env python3
"""Clean raw messy CSVs, log data quality metrics, and load into SQLite.

Pipeline: data/raw/*.csv -> cleaning & standardization -> data/cleaned/*.csv -> db/gta_wholesale.db
"""

import csv
import datetime as dt
import json
import pathlib
import re
import sqlite3

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
DB_PATH = BASE_DIR / "db" / "gta_wholesale.db"
SCHEMA_PATH = BASE_DIR / "sql" / "01_schema.sql"
QUERIES_PATH = BASE_DIR / "sql" / "02_analysis_queries.sql"

CLEAN_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

CITY_MAP = {
    "toronto": "Toronto",
    "tor.": "Toronto",
    "mississauga": "Mississauga",
    "sauga": "Mississauga",
    "brampton": "Brampton",
    "markham": "Markham",
    "vaughan": "Vaughan",
    "oakville": "Oakville",
    "richmond hill": "Richmond Hill",
    "r. hill": "Richmond Hill",
    "north york": "North York",
    "n. york": "North York",
    "scarborough": "Scarborough",
    "etobicoke": "Etobicoke",
    "pickering": "Pickering",
    "ajax": "Ajax",
    "hamilton": "Hamilton",
}


def parse_date(val: str) -> str:
    s = (val or "").strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d", "%d-%b-%Y"):
        try:
            return dt.datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"Unparseable date: {val!r}")


def parse_money(val: str) -> float:
    s = (val or "").strip().replace("$", "").replace(",", "")
    return round(float(s), 2) if s else 0.0


def clean_city(val: str) -> str:
    s = " ".join((val or "").strip().split()).lower()
    return CITY_MAP.get(s, s.title())


def clean_phone(val: str) -> str:
    digits = re.sub(r"\D", "", val or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return (val or "").strip()


def write_csv(path: pathlib.Path, rows: list[dict]) -> None:
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    audit = {"timestamp": dt.datetime.now().isoformat(timespec="seconds"), "tables": {}}

    # 1. Clean Suppliers
    with open(RAW_DIR / "suppliers_raw.csv", encoding="utf-8") as f:
        raw_sup = list(csv.DictReader(f))
    seen_sup = set()
    clean_sup = []
    for r in raw_sup:
        sid = r["supplier_id"].strip()
        if sid in seen_sup:
            continue
        seen_sup.add(sid)
        clean_sup.append({
            "supplier_id": sid,
            "supplier_name": " ".join(r["supplier_name"].split()),
            "city": clean_city(r["city"]),
            "province": r["province"].strip().upper(),
            "category_focus": r["category_focus"].strip(),
            "lead_time_days": int(r["lead_time_days"]),
            "payment_terms": r["payment_terms"].strip(),
            "on_time_rate": float(r["on_time_rate"]),
        })
    write_csv(CLEAN_DIR / "suppliers.csv", clean_sup)
    audit["tables"]["suppliers"] = {
        "raw_rows": len(raw_sup),
        "cleaned_rows": len(clean_sup),
        "duplicates_removed": len(raw_sup) - len(clean_sup),
    }

    # 2. Clean Products
    with open(RAW_DIR / "products_raw.csv", encoding="utf-8") as f:
        raw_prod = list(csv.DictReader(f))
    # First pass to compute median markup for missing unit_cost imputation
    valid_costs = {}
    seen_prod = set()
    clean_prod = []
    imputed_costs = 0
    for r in raw_prod:
        pid = r["product_id"].strip()
        if pid in seen_prod:
            continue
        seen_prod.add(pid)
        lp = parse_money(r["list_price"])
        if r["unit_cost"].strip():
            uc = parse_money(r["unit_cost"])
        else:
            uc = round(lp / 1.52, 2)  # Impute using standard wholesale markup
            imputed_costs += 1
        valid_costs[pid] = uc
        clean_prod.append({
            "product_id": pid,
            "sku": r["sku"].strip().upper(),
            "product_name": " ".join(r["product_name"].split()),
            "category": " ".join(r["category"].split()).title().replace("Ppe", "PPE").replace("&", "&"),
            "supplier_id": r["supplier_id"].strip(),
            "unit_cost": uc,
            "list_price": lp,
            "uom": r["uom"].strip().title(),
        })
    # Normalize category casing accurately
    cat_fix = {
        "Packaging & Disposables": "Packaging & Disposables",
        "Janitorial & Sanitation": "Janitorial & Sanitation",
        "Foodservice Supplies": "Foodservice Supplies",
        "Office & Breakroom": "Office & Breakroom",
        "Safety & Ppe": "Safety & PPE",
    }
    for p in clean_prod:
        p["category"] = cat_fix.get(p["category"], p["category"])
    write_csv(CLEAN_DIR / "products.csv", clean_prod)
    audit["tables"]["products"] = {
        "raw_rows": len(raw_prod),
        "cleaned_rows": len(clean_prod),
        "duplicates_removed": len(raw_prod) - len(clean_prod),
        "missing_unit_cost_imputed": imputed_costs,
    }

    # 3. Clean Customers
    with open(RAW_DIR / "customers_raw.csv", encoding="utf-8") as f:
        raw_cust = list(csv.DictReader(f))
    seen_cust = set()
    clean_cust = []
    missing_emails = 0
    for r in raw_cust:
        cid = r["customer_id"].strip()
        if cid in seen_cust:
            continue
        seen_cust.add(cid)
        email = r["email"].strip().lower()
        if not email:
            missing_emails += 1
            email = None
        clean_cust.append({
            "customer_id": cid,
            "company_name": " ".join(r["company_name"].split()).title(),
            "segment": r["segment"].strip(),
            "city": clean_city(r["city"]),
            "postal_prefix": r["postal_prefix"].strip().upper(),
            "contact_name": " ".join(r["contact_name"].split()).title(),
            "email": email or "",
            "phone": clean_phone(r["phone"]),
            "account_created": parse_date(r["account_created"]),
            "credit_limit": parse_money(r["credit_limit"]),
        })
    write_csv(CLEAN_DIR / "customers.csv", clean_cust)
    audit["tables"]["customers"] = {
        "raw_rows": len(raw_cust),
        "cleaned_rows": len(clean_cust),
        "duplicates_removed": len(raw_cust) - len(clean_cust),
        "missing_emails_flagged": missing_emails,
    }

    # 4. Clean Inventory
    with open(RAW_DIR / "inventory_raw.csv", encoding="utf-8") as f:
        raw_inv = list(csv.DictReader(f))
    seen_inv = set()
    clean_inv = []
    imputed_alloc = 0
    for r in raw_inv:
        pid = r["product_id"].strip()
        if pid in seen_inv:
            continue
        seen_inv.add(pid)
        alloc = r["allocated_qty"].strip()
        if not alloc:
            imputed_alloc += 1
            alloc_val = 0
        else:
            alloc_val = int(alloc)
        clean_inv.append({
            "product_id": pid,
            "on_hand_qty": int(r["on_hand_qty"]),
            "allocated_qty": alloc_val,
            "reorder_point": int(r["reorder_point"]),
            "safety_stock": int(r["safety_stock"]),
            "target_stock": int(r["target_stock"]),
            "last_restocked": parse_date(r["last_restocked"]),
            "warehouse_zone": r["warehouse_zone"].strip(),
        })
    write_csv(CLEAN_DIR / "inventory.csv", clean_inv)
    audit["tables"]["inventory"] = {
        "raw_rows": len(raw_inv),
        "cleaned_rows": len(clean_inv),
        "duplicates_removed": len(raw_inv) - len(clean_inv),
        "missing_allocated_imputed_zero": imputed_alloc,
    }

    # 5. Clean Orders
    with open(RAW_DIR / "orders_raw.csv", encoding="utf-8") as f:
        raw_ord = list(csv.DictReader(f))
    seen_ord = set()
    clean_ord = []
    dups_removed = 0
    invalid_qty_removed = 0
    imputed_disc = 0
    imputed_status = 0
    for r in raw_ord:
        oid = r["order_id"].strip()
        if oid in seen_ord:
            dups_removed += 1
            continue
        qty = int(r["quantity"])
        if qty <= 0:
            invalid_qty_removed += 1
            continue
        seen_ord.add(oid)
        unit_price = parse_money(r["unit_price"])
        unit_cost = parse_money(r["unit_cost"])
        freight = parse_money(r["freight_cost"])
        if r["discount_pct"].strip():
            disc = float(r["discount_pct"])
        else:
            disc = 0.0
            imputed_disc += 1
        status = r["payment_status"].strip().title()
        if not status:
            status = "Pending"
            imputed_status += 1
        gross_rev = round(qty * unit_price, 2)
        net_rev = round(gross_rev * (1.0 - disc), 2)
        cogs = round(qty * unit_cost + freight, 2)
        clean_ord.append({
            "order_id": oid,
            "order_date": parse_date(r["order_date"]),
            "customer_id": r["customer_id"].strip(),
            "product_id": r["product_id"].strip(),
            "quantity": qty,
            "unit_price": unit_price,
            "discount_pct": disc,
            "unit_cost": unit_cost,
            "freight_cost": freight,
            "gross_revenue": gross_rev,
            "net_revenue": net_rev,
            "cogs": cogs,
            "gross_profit": round(net_rev - cogs, 2),
            "payment_status": status,
        })
    clean_ord.sort(key=lambda x: (x["order_date"], x["order_id"]))
    write_csv(CLEAN_DIR / "orders.csv", clean_ord)
    audit["tables"]["orders"] = {
        "raw_rows": len(raw_ord),
        "cleaned_rows": len(clean_ord),
        "duplicates_removed": dups_removed,
        "invalid_qty_removed": invalid_qty_removed,
        "missing_discount_imputed_zero": imputed_disc,
        "missing_status_imputed_pending": imputed_status,
    }

    # 6. Clean Expenses
    with open(RAW_DIR / "expenses_raw.csv", encoding="utf-8") as f:
        raw_exp = list(csv.DictReader(f))
    seen_exp = set()
    clean_exp = []
    for r in raw_exp:
        eid = r["expense_id"].strip()
        if eid in seen_exp:
            continue
        seen_exp.add(eid)
        clean_exp.append({
            "expense_id": eid,
            "expense_month": r["expense_month"].strip(),
            "category": r["category"].strip(),
            "description": r["description"].strip(),
            "amount": parse_money(r["amount"]),
            "payment_method": r["payment_method"].strip(),
            "is_fixed": int(r["is_fixed"]),
        })
    write_csv(CLEAN_DIR / "expenses.csv", clean_exp)
    audit["tables"]["expenses"] = {
        "raw_rows": len(raw_exp),
        "cleaned_rows": len(clean_exp),
        "duplicates_removed": len(raw_exp) - len(clean_exp),
    }

    with open(CLEAN_DIR / "data_quality_report.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    # 7. Load into SQLite
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    def load_table(table: str, rows: list[dict]) -> None:
        cols = list(rows[0].keys())
        placeholders = ",".join(["?"] * len(cols))
        sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({placeholders})"
        conn.executemany(sql, [[r[c] for c in cols] for r in rows])

    load_table("suppliers", clean_sup)
    load_table("customers", clean_cust)
    load_table("products", clean_prod)
    load_table("inventory", clean_inv)
    load_table("orders", clean_ord)
    load_table("expenses", clean_exp)
    conn.commit()

    # Verify analytical queries run cleanly
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*), ROUND(SUM(net_revenue),2), ROUND(SUM(gross_profit),2) FROM orders")
    ord_cnt, tot_rev, tot_gp = cur.fetchone()
    conn.close()

    print(f"Step 2 complete: Cleaned data loaded into {DB_PATH}")
    print(f"  Orders: {ord_cnt:,} | Net Revenue: ${tot_rev:,.2f} | Gross Profit: ${tot_gp:,.2f}")
    print(f"  Data Quality Report: {CLEAN_DIR / 'data_quality_report.json'}")


if __name__ == "__main__":
    main()
