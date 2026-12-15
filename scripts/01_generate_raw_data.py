#!/usr/bin/env python3
"""Generate realistic 12-month messy dataset for MapleLeaf Wholesale Supply Inc. (GTA).

Produces raw CSVs in data/raw/ with deliberate data quality issues:
- Exact and near-duplicate rows (customers and orders)
- Missing fields (emails, cities, unit_cost, discount_pct, payment_status)
- Inconsistent date formats (YYYY-MM-DD, MM/DD/YYYY, DD-Mon-YYYY, YYYY/MM/DD)
- Inconsistent currency formatting ($1,234.50 vs 1234.50)
- Inconsistent city casing/abbreviations and phone formatting
- Invalid negative/zero order quantities
"""

import csv
import datetime as dt
import pathlib
import random

SEED = 42
rng = random.Random(SEED)

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

GTA_CITIES = [
    ("Toronto", "M5V"), ("Mississauga", "L5B"), ("Brampton", "L6T"),
    ("Markham", "L3R"), ("Vaughan", "L4K"), ("Oakville", "L6H"),
    ("Richmond Hill", "L4C"), ("North York", "M2N"), ("Scarborough", "M1P"),
    ("Etobicoke", "M9C"), ("Pickering", "L1V"), ("Ajax", "L1S"),
]

MESSY_CITY_VARIANTS = {
    "Toronto": ["toronto", "TORONTO", "Toronto ", "Tor."],
    "Mississauga": ["mississauga", "Mississauga ", "MISSISSAUGA", "Sauga"],
    "North York": ["N. York", "north york", "North York "],
    "Scarborough": ["scarborough", "Scarborough ", "SCARBOROUGH"],
    "Richmond Hill": ["richmond hill", "Richmond Hill ", "R. Hill"],
}

CUSTOMER_SEGMENTS = [
    "Independent Restaurant", "Cafe & Bakery", "Medical/Dental Clinic",
    "Corporate Office", "Logistics Warehouse", "Retail & Grocery", "Catering & Events"
]

FIRST_NAMES = [
    "Liam", "Olivia", "Noah", "Emma", "Priya", "Arjun", "Mei", "Wei",
    "Mateo", "Sofia", "Lucas", "Chloe", "Daniel", "Sarah", "Omar", "Fatima",
    "Ethan", "Hannah", "Kevin", "Nadia", "Marcus", "Elena", "Samir", "Grace"
]
LAST_NAMES = [
    "Patel", "Chen", "Smith", "Tremblay", "Nguyen", "Singh", "Kowalski",
    "Brown", "Al-Mansoor", "Rossi", "Kim", "Lee", "Campbell", "Bhatia",
    "MacDonald", "Silva", "Hassan", "Wong", "Martin", "Desai"
]

BIZ_PREFIXES = [
    "Harbourfront", "King West", "Yorkville", "Lakeshore", "Queen St",
    "Spadina", "Eglinton", "Dundas", "Yonge", "Bloor", "Peel", "Halton",
    "Credit Valley", "Rouge", "Don Mills", "Liberty", "Distillery", "Junction",
    "High Park", "Bayview", "Thornhill", "Unionville", "Port Credit", "Square One"
]
BIZ_SUFFIXES = [
    "Bistro", "Roasters", "Dental", "Physio", "Logistics", "Market",
    "Catering", "Bakery", "Kitchen", "Pharmacy", "Holdings", "Group",
    "Foods", "Cafe", "Grill", "Medical", "Supply", "Express"
]

CATEGORIES = {
    "Packaging & Disposables": [
        "Kraft Takeout Box", "Compostable Cup 12oz", "Compostable Cup 16oz",
        "Corrugated Shipping Box", "Stretch Wrap Roll 18in", "Packing Tape 2in",
        "Foil Pan Full Size", "Paper Bag w/ Handles", "Biodegradable Cutlery Kit",
        "Thermal Receipt Roll", "Bubble Mailer 10x13", "Cling Film 24in",
        "Deli Container 16oz", "Pizza Box 14in", "Napkin Dispenser Pack"
    ],
    "Janitorial & Sanitation": [
        "All-Purpose Cleaner 4L", "Disinfectant Wipes Tub", "Nitrile Gloves Box",
        "2-Ply Bath Tissue 48pk", "Hardwound Paper Towel", "Heavy Duty Trash Bag",
        "Neutral Floor Cleaner 4L", "Microfiber Cloth 24pk", "Foaming Hand Soap 1L",
        "Mop Head Cotton 24oz", "Glass Cleaner 4L", "Sanitizer Gel 1L",
        "Urinal Screen 12pk", "Broom Angled Commercial", "Degreaser Concentrate 4L"
    ],
    "Foodservice Supplies": [
        "Canola Frying Oil 16L", "Parchment Sheet 1000pk", "Aluminum Foil 18in",
        "Coffee Stirrer Wood 1000pk", "Espresso Cup Sleeve", "Portion Cup 2oz",
        "Apron Bib Black", "Chef Hairnet 100pk", "Food Prep Glove Vinyl",
        "Ketchup Packet 500pk", "Sugar Packet 2000pk", "Straws Paper 500pk",
        "Bamboo Skewer 500pk", "Thermometer Digital Probe", "Cutting Board NSF"
    ],
    "Office & Breakroom": [
        "Copy Paper 8.5x11 Case", "Medium Roast Coffee 2kg", "Sparkling Water 24pk",
        "Dry Erase Marker 12pk", "Ballpoint Pen 50pk", "Sticky Notes 24pk",
        "Printer Toner Cartridge", "File Folder Letter 100pk", "Tea Assortment 120ct",
        "Creamer Cups 360ct", "Paper Clip Box 1000ct", "Binder 2in 12pk",
        "Desk Organizer Mesh", "Shredder Oil 16oz", "Laminating Pouch 100pk"
    ],
    "Safety & PPE": [
        "Hi-Vis Safety Vest", "N95 Respirator 20pk", "Safety Glasses Clear",
        "First Aid Kit 50-Person", "Cut-Resistant Glove", "Earplugs Foam 200pr",
        "Steel Toe Overshoe", "Spill Kit Universal", "Caution Wet Floor Sign",
        "Hard Hat CSA Class E", "Disposable Coverall", "Eye Wash Station 500ml",
        "Reflective Traffic Cone", "Lockout Tagout Kit", "Back Support Belt"
    ],
}


def fmt_date_messy(d: dt.date) -> str:
    r = rng.random()
    if r < 0.72:
        return d.strftime("%Y-%m-%d")
    elif r < 0.84:
        return d.strftime("%m/%d/%Y")
    elif r < 0.93:
        return d.strftime("%Y/%m/%d")
    else:
        return d.strftime("%d-%b-%Y")


def fmt_phone_messy(area: str, mid: int, last: int) -> str:
    r = rng.random()
    if r < 0.55:
        return f"({area}) {mid:03d}-{last:04d}"
    elif r < 0.80:
        return f"{area}-{mid:03d}-{last:04d}"
    elif r < 0.92:
        return f"{area}{mid:03d}{last:04d}"
    else:
        return f"+1 {area} {mid:03d} {last:04d}"


def fmt_currency_messy(val: float) -> str:
    r = rng.random()
    if r < 0.75:
        return f"{val:.2f}"
    elif r < 0.90:
        return f"${val:,.2f}"
    else:
        return f" {val:.2f} "


def main() -> None:
    # 1. Generate 18 GTA/Ontario Suppliers
    suppliers = []
    supplier_names = [
        ("SUP-001", "Ontario Pack & Box Ltd.", "Mississauga", "Packaging & Disposables", 3, "Net 30", 0.96),
        ("SUP-002", "Great Lakes Paper Co.", "Brampton", "Packaging & Disposables", 4, "Net 30", 0.94),
        ("SUP-003", "EcoWrap Canada Inc.", "Vaughan", "Packaging & Disposables", 6, "Net 45", 0.91),
        ("SUP-004", "CleanPro Chemical Corp.", "Toronto", "Janitorial & Sanitation", 2, "Net 30", 0.97),
        ("SUP-005", "Sanitex Distribution", "Mississauga", "Janitorial & Sanitation", 5, "Net 30", 0.93),
        ("SUP-006", "Niagara Hygiene Supply", "Oakville", "Janitorial & Sanitation", 4, "Net 15", 0.95),
        ("SUP-007", "Metro Culinary Goods", "Toronto", "Foodservice Supplies", 3, "Net 30", 0.92),
        ("SUP-008", "Golden Horseshoe Foods", "Hamilton", "Foodservice Supplies", 5, "Net 30", 0.90),
        ("SUP-009", "Apex Kitchen Supply", "Markham", "Foodservice Supplies", 4, "Net 30", 0.94),
        ("SUP-010", "Bay Street Office Direct", "Toronto", "Office & Breakroom", 2, "Net 30", 0.98),
        ("SUP-011", "Canuck Coffee & Pantry", "North York", "Office & Breakroom", 3, "Net 15", 0.95),
        ("SUP-012", "Stationery Hub Ontario", "Richmond Hill", "Office & Breakroom", 5, "Net 30", 0.92),
        ("SUP-013", "ShieldGuard Safety Inc.", "Brampton", "Safety & PPE", 7, "Net 45", 0.86),
        ("SUP-014", "CSA Workwear & Gear", "Mississauga", "Safety & PPE", 10, "Net 30", 0.84),
        ("SUP-015", "Industrial FirstAid Co.", "Vaughan", "Safety & PPE", 6, "Net 30", 0.91),
        ("SUP-016", "Trillium Plastics", "Pickering", "Packaging & Disposables", 8, "Net 45", 0.89),
        ("SUP-017", "NorthStar Janitorial", "Scarborough", "Janitorial & Sanitation", 4, "Net 30", 0.93),
        ("SUP-018", "CoreLine PPE Imports", "Etobicoke", "Safety & PPE", 12, "Net 60", 0.82),
    ]
    for sid, name, city, cat, lt, terms, otr in supplier_names:
        suppliers.append({
            "supplier_id": sid,
            "supplier_name": name,
            "city": city,
            "province": "ON",
            "category_focus": cat,
            "lead_time_days": lt,
            "payment_terms": terms,
            "on_time_rate": otr,
        })

    # Write suppliers_raw.csv with 1 duplicate & messy whitespace
    with open(RAW_DIR / "suppliers_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(suppliers[0].keys()))
        w.writeheader()
        for s in suppliers:
            row = dict(s)
            if rng.random() < 0.2:
                row["city"] = row["city"].lower() + " "
            w.writerow(row)
        w.writerow(dict(suppliers[2]))  # deliberate duplicate

    # 2. Generate 200 Products
    products = []
    sku_counter = 1001
    cat_list = list(CATEGORIES.keys())
    sup_by_cat = {c: [s for s in suppliers if s["category_focus"] == c] for c in cat_list}

    for i in range(1, 201):
        cat = cat_list[(i - 1) % len(cat_list)]
        base_names = CATEGORIES[cat]
        base_name = base_names[(i // len(cat_list)) % len(base_names)]
        variant = ["Standard", "Heavy Duty", "Bulk Pack", "Eco", "Commercial", "Pro"][i % 6]
        pname = f"{base_name} ({variant})"
        sup = rng.choice(sup_by_cat[cat])

        # Realistic wholesale economics (target ~30-38% gross margin)
        unit_cost = round(rng.uniform(8.5, 92.0), 2)
        markup = rng.uniform(1.38, 1.68)
        list_price = round(unit_cost * markup, 2)
        uom = rng.choice(["Case", "Box", "Pack", "Carton", "Roll"])

        products.append({
            "product_id": f"PRD-{i:04d}",
            "sku": f"ML-{sku_counter}",
            "product_name": pname,
            "category": cat,
            "supplier_id": sup["supplier_id"],
            "unit_cost": unit_cost,
            "list_price": list_price,
            "uom": uom,
        })
        sku_counter += 1

    with open(RAW_DIR / "products_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(products[0].keys()))
        w.writeheader()
        for idx, p in enumerate(products):
            row = dict(p)
            if idx % 29 == 0:
                row["unit_cost"] = ""  # missing unit cost in raw
            elif rng.random() < 0.15:
                row["list_price"] = fmt_currency_messy(p["list_price"])
            if idx % 41 == 0:
                row["category"] = row["category"].lower()
            w.writerow(row)
        # 3 deliberate duplicate product rows
        w.writerow(dict(products[4]))
        w.writerow(dict(products[19]))

    # 3. Generate 300 Customers
    customers = []
    used_names = set()
    for i in range(1, 301):
        while True:
            name = f"{rng.choice(BIZ_PREFIXES)} {rng.choice(BIZ_SUFFIXES)}"
            if i > 180:
                name = f"{name} #{rng.randint(2, 9)}"
            if name not in used_names:
                used_names.add(name)
                break
        city, postal = rng.choice(GTA_CITIES)
        seg = rng.choice(CUSTOMER_SEGMENTS)
        fn = rng.choice(FIRST_NAMES)
        ln = rng.choice(LAST_NAMES)
        domain = name.lower().replace(" ", "").replace("#", "").replace("/", "")[:14] + ".ca"
        area = rng.choice(["416", "905", "647", "437"])
        phone = f"({area}) {rng.randint(200,999):03d}-{rng.randint(1000,9999):04d}"
        created = dt.date(2023, 1, 1) + dt.timedelta(days=rng.randint(0, 1000))
        credit = rng.choice([2500, 5000, 7500, 10000, 15000])

        customers.append({
            "customer_id": f"CUS-{i:04d}",
            "company_name": name,
            "segment": seg,
            "city": city,
            "postal_prefix": postal,
            "contact_name": f"{fn} {ln}",
            "email": f"{fn.lower()}.{ln.lower()}@{domain}",
            "phone": phone,
            "account_created": created.strftime("%Y-%m-%d"),
            "credit_limit": credit,
        })

    # Write customers_raw.csv with duplicates, missing emails, messy cities & phones
    with open(RAW_DIR / "customers_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(customers[0].keys()))
        w.writeheader()
        for idx, c in enumerate(customers):
            row = dict(c)
            if idx % 17 == 0:
                row["email"] = ""  # missing email
            if c["city"] in MESSY_CITY_VARIANTS and rng.random() < 0.35:
                row["city"] = rng.choice(MESSY_CITY_VARIANTS[c["city"]])
            # messy phone
            digits = "".join(ch for ch in c["phone"] if ch.isdigit())
            row["phone"] = fmt_phone_messy(digits[:3], int(digits[3:6]), int(digits[6:10]))
            if rng.random() < 0.2:
                row["account_created"] = fmt_date_messy(dt.date.fromisoformat(c["account_created"]))
            w.writerow(row)
        # Add 12 near-duplicate customer rows (whitespace/casing differences)
        for dup_idx in [5, 18, 33, 47, 62, 88, 104, 129, 155, 190, 215, 260]:
            dup = dict(customers[dup_idx])
            dup["company_name"] = " " + dup["company_name"].lower() + " "
            dup["email"] = ""
            w.writerow(dup)

    # 4. Generate ~5,000 Orders across 12 complete months (2025-12-01 to 2026-11-30)
    # Assign customer behavioral archetypes so CRM segmentation is realistic and rich:
    # - 145 Repeat Active Buyers (ordered recently within 90 days)
    # - 55 One-Time Buyers (1 order only)
    # - 55 At-Risk Buyers (last order 90-179 days ago -> June 20 - Sept 16, 2026)
    # - 45 Dormant Buyers (last order 180+ days ago -> Dec 2025 - June 18, 2026)
    cust_archetypes = {}
    for idx, c in enumerate(customers):
        cid = c["customer_id"]
        if idx < 145:
            cust_archetypes[cid] = "repeat"
        elif idx < 200:
            cust_archetypes[cid] = "onetime"
        elif idx < 255:
            cust_archetypes[cid] = "at_risk"
        else:
            cust_archetypes[cid] = "dormant"

    start_date = dt.date(2025, 12, 1)
    end_date = dt.date(2026, 11, 30)
    snapshot_date = dt.date(2026, 12, 15)

    orders = []
    order_seq = 10001

    def random_date_between(d1: dt.date, d2: dt.date) -> dt.date:
        delta = (d2 - d1).days
        return d1 + dt.timedelta(days=rng.randint(0, max(0, delta)))

    # First ensure every customer gets orders matching their archetype
    for c in customers:
        cid = c["customer_id"]
        arch = cust_archetypes[cid]
        if arch == "onetime":
            n_ord = 1
            d_min, d_max = start_date, dt.date(2026, 11, 10)
        elif arch == "dormant":
            n_ord = rng.randint(2, 8)
            d_min, d_max = start_date, snapshot_date - dt.timedelta(days=182)
        elif arch == "at_risk":
            n_ord = rng.randint(4, 14)
            d_min, d_max = start_date, snapshot_date - dt.timedelta(days=92)
        else:
            n_ord = rng.randint(15, 34)
            d_min, d_max = start_date, end_date

        # Guarantee at least one order in the target recency window for at_risk/repeat
        dates = [random_date_between(d_min, d_max) for _ in range(n_ord)]
        if arch == "at_risk":
            dates[0] = random_date_between(snapshot_date - dt.timedelta(days=175), snapshot_date - dt.timedelta(days=92))
        elif arch == "repeat":
            dates[0] = random_date_between(snapshot_date - dt.timedelta(days=45), end_date)

        for odate in dates:
            # Weight popular products slightly higher
            if rng.random() < 0.45:
                prod = products[rng.randint(0, 49)]
            else:
                prod = rng.choice(products)

            qty = rng.randint(2, 24)
            if prod["category"] == "Packaging & Disposables":
                qty = rng.randint(4, 32)

            # Intentional margin leaks:
            # Leak 1: Foodservice Supplies sales reps giving 18-28% unapproved discounts
            # Leak 2: Safety & PPE expedited freight surcharges ($35-$75 per order)
            # Leak 3: Packaging & Disposables high-volume low-margin promo orders
            if prod["category"] == "Foodservice Supplies" and rng.random() < 0.55:
                disc = round(rng.uniform(0.18, 0.28), 3)
            elif prod["category"] == "Packaging & Disposables" and rng.random() < 0.30:
                disc = round(rng.uniform(0.12, 0.20), 3)
            else:
                disc = round(rng.choice([0.0, 0.0, 0.0, 0.03, 0.05, 0.08]), 3)

            if prod["category"] == "Safety & PPE" and rng.random() < 0.60:
                freight = round(rng.uniform(35.0, 78.0), 2)
            else:
                freight = round(rng.uniform(4.0, 14.0), 2)

            unit_price = prod["list_price"]
            unit_cost = prod["unit_cost"]
            gross_rev = round(qty * unit_price, 2)
            net_rev = round(gross_rev * (1.0 - disc), 2)
            cogs = round(qty * unit_cost + freight, 2)
            gross_profit = round(net_rev - cogs, 2)
            p_status = rng.choices(["Paid", "Pending", "Overdue"], weights=[0.84, 0.11, 0.05])[0]

            orders.append({
                "order_id": f"ORD-{order_seq}",
                "order_date": odate.strftime("%Y-%m-%d"),
                "customer_id": cid,
                "product_id": prod["product_id"],
                "quantity": qty,
                "unit_price": unit_price,
                "discount_pct": disc,
                "unit_cost": unit_cost,
                "freight_cost": freight,
                "gross_revenue": gross_rev,
                "net_revenue": net_rev,
                "cogs": cogs,
                "gross_profit": gross_profit,
                "payment_status": p_status,
            })
            order_seq += 1

    # Pad up to ~5,000 clean orders by adding repeat-buyer orders
    repeat_custs = [c["customer_id"] for c in customers if cust_archetypes[c["customer_id"]] == "repeat"]
    while len(orders) < 5000:
        cid = rng.choice(repeat_custs)
        odate = random_date_between(start_date, end_date)
        prod = rng.choice(products)
        qty = rng.randint(3, 25)
        disc = round(rng.uniform(0.18, 0.28), 3) if (prod["category"] == "Foodservice Supplies" and rng.random() < 0.55) else round(rng.choice([0.0, 0.0, 0.05]), 3)
        freight = round(rng.uniform(35.0, 75.0), 2) if (prod["category"] == "Safety & PPE" and rng.random() < 0.60) else round(rng.uniform(4.0, 14.0), 2)
        gross_rev = round(qty * prod["list_price"], 2)
        net_rev = round(gross_rev * (1.0 - disc), 2)
        cogs = round(qty * prod["unit_cost"] + freight, 2)
        orders.append({
            "order_id": f"ORD-{order_seq}",
            "order_date": odate.strftime("%Y-%m-%d"),
            "customer_id": cid,
            "product_id": prod["product_id"],
            "quantity": qty,
            "unit_price": prod["list_price"],
            "discount_pct": disc,
            "unit_cost": prod["unit_cost"],
            "freight_cost": freight,
            "gross_revenue": gross_rev,
            "net_revenue": net_rev,
            "cogs": cogs,
            "gross_profit": round(net_rev - cogs, 2),
            "payment_status": rng.choices(["Paid", "Pending", "Overdue"], weights=[0.85, 0.10, 0.05])[0],
        })
        order_seq += 1

    # Sort chronologically and write orders_raw.csv with messy artifacts
    orders.sort(key=lambda x: x["order_date"])
    raw_order_rows = []
    for idx, o in enumerate(orders):
        row = dict(o)
        row["order_date"] = fmt_date_messy(dt.date.fromisoformat(o["order_date"]))
        if idx % 53 == 0:
            row["discount_pct"] = ""  # missing discount
        if idx % 67 == 0:
            row["payment_status"] = ""  # missing status
        elif rng.random() < 0.12:
            row["payment_status"] = row["payment_status"].lower()
        if rng.random() < 0.15:
            row["net_revenue"] = fmt_currency_messy(o["net_revenue"])
        raw_order_rows.append(row)

    # Inject 85 duplicate order rows & 18 invalid negative/zero qty rows
    for dup_i in rng.sample(range(len(raw_order_rows)), 85):
        raw_order_rows.append(dict(raw_order_rows[dup_i]))

    for bad_i in range(18):
        bad = dict(orders[bad_i * 50])
        bad["order_id"] = f"ORD-ERR-{bad_i+1:03d}"
        bad["quantity"] = rng.choice([0, -2, -5])
        raw_order_rows.append(bad)

    rng.shuffle(raw_order_rows)
    with open(RAW_DIR / "orders_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(orders[0].keys()))
        w.writeheader()
        w.writerows(raw_order_rows)

    # 5. Generate 200 Inventory rows (including ~38 low-stock / below-reorder-point items)
    inventory = []
    zones = ["Aisle-A (Dry)", "Aisle-B (Bulk)", "Aisle-C (Sanitation)", "Aisle-D (Cold/Dry)", "Aisle-E (Safety)"]
    for idx, p in enumerate(products):
        reorder_pt = rng.randint(25, 80)
        safety_stk = max(10, int(reorder_pt * 0.45))
        target_stk = reorder_pt * 2 + rng.randint(15, 40)
        if idx % 5 == 0:  # ~40 low-stock items
            on_hand = rng.randint(4, reorder_pt - 2)
            allocated = rng.randint(2, min(on_hand, 12))
        else:
            on_hand = rng.randint(reorder_pt + 10, target_stk + 30)
            allocated = rng.randint(0, 18)
        restocked = snapshot_date - dt.timedelta(days=rng.randint(3, 55))
        inventory.append({
            "product_id": p["product_id"],
            "on_hand_qty": on_hand,
            "allocated_qty": allocated,
            "reorder_point": reorder_pt,
            "safety_stock": safety_stk,
            "target_stock": target_stk,
            "last_restocked": restocked.strftime("%Y-%m-%d"),
            "warehouse_zone": zones[idx % len(zones)],
        })

    with open(RAW_DIR / "inventory_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(inventory[0].keys()))
        w.writeheader()
        for idx, inv in enumerate(inventory):
            row = dict(inv)
            if rng.random() < 0.2:
                row["last_restocked"] = fmt_date_messy(dt.date.fromisoformat(inv["last_restocked"]))
            if idx % 37 == 0:
                row["allocated_qty"] = ""
            w.writerow(row)
        w.writerow(dict(inventory[10]))  # duplicate

    # 6. Generate 12 Months of Operating Expenses (2025-12 to 2026-11)
    months = [
        "2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05",
        "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"
    ]
    expense_templates = [
        ("Warehouse Lease (Mississauga)", "Facility & Rent", 14500.0, "EFT", 1),
        ("Warehouse & Delivery Payroll", "Payroll & Benefits", 28500.0, "Direct Deposit", 1),
        ("Sales & Admin Salaries", "Payroll & Benefits", 16200.0, "Direct Deposit", 1),
        ("Fleet Fuel & Maintenance (GTA)", "Logistics & Fleet", 4800.0, "Corporate Card", 0),
        ("Utilities & Hydro", "Facility & Rent", 2150.0, "Auto-Debit", 0),
        ("Commercial Insurance", "Insurance & Legal", 1950.0, "EFT", 1),
        ("ERP, CRM & Cloud Software", "Software & IT", 1350.0, "Corporate Card", 1),
        ("Digital Marketing & Trade Shows", "Marketing", 2400.0, "Corporate Card", 0),
    ]
    expenses = []
    exp_seq = 1
    for m in months:
        for desc, cat, base_amt, method, is_fixed in expense_templates:
            amt = base_amt if is_fixed else round(base_amt * rng.uniform(0.88, 1.18), 2)
            expenses.append({
                "expense_id": f"EXP-{exp_seq:04d}",
                "expense_month": m,
                "category": cat,
                "description": desc,
                "amount": amt,
                "payment_method": method,
                "is_fixed": is_fixed,
            })
            exp_seq += 1

    with open(RAW_DIR / "expenses_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(expenses[0].keys()))
        w.writeheader()
        for idx, e in enumerate(expenses):
            row = dict(e)
            if rng.random() < 0.15:
                row["amount"] = fmt_currency_messy(e["amount"])
            w.writerow(row)
        w.writerow(dict(expenses[0]))  # duplicate

    print(f"Step 1 complete: Raw messy datasets written to {RAW_DIR}")
    print(f"  Suppliers: {len(suppliers)} (+1 dup)")
    print(f"  Products:  {len(products)} (+2 dups)")
    print(f"  Customers: {len(customers)} (+12 near-dups)")
    print(f"  Orders:    {len(raw_order_rows)} raw rows (5,000 valid + 85 dups + 18 invalid)")
    print(f"  Inventory: {len(inventory)} (+1 dup)")
    print(f"  Expenses:  {len(expenses)} (+1 dup)")


if __name__ == "__main__":
    main()
