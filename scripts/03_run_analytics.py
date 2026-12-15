#!/usr/bin/env python3
"""Phases 3, 4, 5, 6 Analytics Engine.

Reads from db/gta_wholesale.db and outputs:
- outputs/monthly_pnl_and_forecast.csv (Finance P&L + 3-month forecast)
- outputs/margin_leaks.csv (Top margin leaks flagged)
- outputs/crm_segments_summary.csv (CRM segmentation summary)
- outputs/crm_followup_call_list.csv (At-risk & dormant call list)
- outputs/procurement_order_this_week.csv (Auto-generated weekly PO list)
- outputs/office_admin_tracker.csv (Office admin tracker)
- outputs/dashboard_data.json (Consolidated JSON for live dashboard)
"""

import csv
import datetime as dt
import json
import pathlib
import sqlite3

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "db" / "gta_wholesale.db"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
OUT_DIR = BASE_DIR / "outputs"
DOCS_DIR = BASE_DIR / "docs"
OUT_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

SNAPSHOT_DATE = "2026-12-15"


def write_csv(path: pathlib.Path, rows: list[dict]) -> None:
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # FINANCE MODULE (Monthly P&L, Cash-Flow, 3-Mo Forecast, Margin Leaks)
    # ------------------------------------------------------------------
    cur.execute("""
        WITH rev AS (
            SELECT
                SUBSTR(order_date, 1, 7) AS ym,
                COUNT(*) AS order_count,
                ROUND(SUM(gross_revenue), 2) AS gross_revenue,
                ROUND(SUM(gross_revenue - net_revenue), 2) AS discounts_given,
                ROUND(SUM(net_revenue), 2) AS net_revenue,
                ROUND(SUM(cogs), 2) AS cogs,
                ROUND(SUM(gross_profit), 2) AS gross_profit
            FROM orders
            GROUP BY SUBSTR(order_date, 1, 7)
        ),
        exp AS (
            SELECT
                expense_month AS ym,
                ROUND(SUM(amount), 2) AS operating_expenses
            FROM expenses
            GROUP BY expense_month
        )
        SELECT
            rev.ym AS year_month,
            'Actual' AS record_type,
            rev.order_count,
            rev.gross_revenue,
            rev.discounts_given,
            rev.net_revenue,
            rev.cogs,
            rev.gross_profit,
            ROUND(rev.gross_profit * 100.0 / rev.net_revenue, 2) AS gross_margin_pct,
            COALESCE(exp.operating_expenses, 0) AS operating_expenses,
            ROUND(rev.gross_profit - COALESCE(exp.operating_expenses, 0), 2) AS net_income,
            ROUND((rev.gross_profit - COALESCE(exp.operating_expenses, 0)) * 100.0 / rev.net_revenue, 2) AS net_margin_pct
        FROM rev
        LEFT JOIN exp ON rev.ym = exp.ym
        ORDER BY rev.ym ASC
    """)
    pnl_rows = [dict(r) for r in cur.fetchall()]

    cum_cash = 0.0
    for r in pnl_rows:
        cum_cash = round(cum_cash + r["net_income"], 2)
        r["cumulative_cash_flow"] = cum_cash

    # Simple 3-month forecast (Dec 2026, Jan 2027, Feb 2027) using trailing 3-month average + seasonal factor
    last3 = pnl_rows[-3:]
    avg_rev = sum(r["net_revenue"] for r in last3) / 3.0
    avg_gross_rev = sum(r["gross_revenue"] for r in last3) / 3.0
    avg_disc = sum(r["discounts_given"] for r in last3) / 3.0
    avg_cogs_ratio = sum(r["cogs"] for r in last3) / sum(r["net_revenue"] for r in last3)
    avg_opex = sum(r["operating_expenses"] for r in last3) / 3.0
    avg_orders = round(sum(r["order_count"] for r in last3) / 3.0)

    forecast_specs = [
        ("2026-12", 1.04),  # Holiday packaging bump
        ("2027-01", 0.96),  # Post-holiday normalization
        ("2027-02", 0.99),  # Late-winter baseline
    ]
    for f_ym, factor in forecast_specs:
        f_net_rev = round(avg_rev * factor, 2)
        f_gross_rev = round(avg_gross_rev * factor, 2)
        f_disc = round(avg_disc * factor, 2)
        f_cogs = round(f_net_rev * avg_cogs_ratio, 2)
        f_gp = round(f_net_rev - f_cogs, 2)
        f_gm_pct = round(f_gp * 100.0 / f_net_rev, 2)
        f_opex = round(avg_opex, 2)
        f_net_inc = round(f_gp - f_opex, 2)
        f_nm_pct = round(f_net_inc * 100.0 / f_net_rev, 2)
        cum_cash = round(cum_cash + f_net_inc, 2)
        pnl_rows.append({
            "year_month": f_ym,
            "record_type": "Forecast",
            "order_count": round(avg_orders * factor),
            "gross_revenue": f_gross_rev,
            "discounts_given": f_disc,
            "net_revenue": f_net_rev,
            "cogs": f_cogs,
            "gross_profit": f_gp,
            "gross_margin_pct": f_gm_pct,
            "operating_expenses": f_opex,
            "net_income": f_net_inc,
            "net_margin_pct": f_nm_pct,
            "cumulative_cash_flow": cum_cash,
        })

    write_csv(OUT_DIR / "monthly_pnl_and_forecast.csv", pnl_rows)

    # Flag Top 3 Margin Leaks
    cur.execute("""
        SELECT
            COUNT(*) AS order_count,
            ROUND(SUM(gross_revenue - net_revenue), 2) AS discount_leak,
            ROUND(AVG(discount_pct) * 100.0, 1) AS avg_disc_pct,
            ROUND(SUM(gross_profit) * 100.0 / SUM(net_revenue), 1) AS gm_pct
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        WHERE p.category = 'Foodservice Supplies' AND o.discount_pct > 0.15
    """)
    leak1 = dict(cur.fetchone())

    cur.execute("""
        SELECT
            COUNT(*) AS order_count,
            ROUND(SUM(freight_cost - 10.0), 2) AS excess_freight,
            ROUND(AVG(freight_cost), 2) AS avg_freight,
            ROUND(SUM(gross_profit) * 100.0 / SUM(net_revenue), 1) AS gm_pct
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        WHERE p.category = 'Safety & PPE' AND o.freight_cost > 25.0
    """)
    leak2 = dict(cur.fetchone())

    cur.execute("""
        SELECT
            COUNT(*) AS order_count,
            ROUND(SUM(gross_revenue - net_revenue), 2) AS discount_leak,
            ROUND(AVG(discount_pct) * 100.0, 1) AS avg_disc_pct,
            ROUND(SUM(gross_profit) * 100.0 / SUM(net_revenue), 1) AS gm_pct
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        WHERE p.category = 'Packaging & Disposables' AND o.discount_pct >= 0.12
    """)
    leak3 = dict(cur.fetchone())

    margin_leaks = [
        {
            "leak_id": "LEAK-01",
            "category": "Foodservice Supplies",
            "issue": "Unapproved Sales Rep Discounting (>15% off list)",
            "affected_orders": leak1["order_count"],
            "estimated_annual_impact": leak1["discount_leak"],
            "observed_metric": f"Avg {leak1['avg_disc_pct']}% discount (GM {leak1['gm_pct']}%)",
            "recommended_fix": "Cap rep discretion at 10%; require manager approval above 12%.",
        },
        {
            "leak_id": "LEAK-02",
            "category": "Safety & PPE",
            "issue": "Expedited LTL Freight Surcharges (>$25/order)",
            "affected_orders": leak2["order_count"],
            "estimated_annual_impact": leak2["excess_freight"],
            "observed_metric": f"Avg ${leak2['avg_freight']:.2f}/order freight (GM {leak2['gm_pct']}%)",
            "recommended_fix": "Consolidate weekly supplier POs and pass rush-delivery fees to buyer.",
        },
        {
            "leak_id": "LEAK-03",
            "category": "Packaging & Disposables",
            "issue": "High-Volume Promo Over-Discounting (>=12% off)",
            "affected_orders": leak3["order_count"],
            "estimated_annual_impact": leak3["discount_leak"],
            "observed_metric": f"Avg {leak3['avg_disc_pct']}% discount (GM {leak3['gm_pct']}%)",
            "recommended_fix": "Replace flat % promo with tiered case-quantity rebates.",
        },
    ]
    write_csv(OUT_DIR / "margin_leaks.csv", margin_leaks)

    # Category P&L breakdown
    cur.execute("""
        SELECT
            p.category,
            COUNT(o.order_id) AS orders,
            SUM(o.quantity) AS units_sold,
            ROUND(SUM(o.net_revenue), 2) AS net_revenue,
            ROUND(SUM(o.cogs), 2) AS cogs,
            ROUND(SUM(o.gross_profit), 2) AS gross_profit,
            ROUND(SUM(o.gross_profit) * 100.0 / SUM(o.net_revenue), 2) AS gross_margin_pct
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        GROUP BY p.category
        ORDER BY net_revenue DESC
    """)
    category_perf = [dict(r) for r in cur.fetchall()]

    # Top 15 products
    cur.execute("""
        SELECT
            p.product_id,
            p.sku,
            p.product_name,
            p.category,
            COUNT(o.order_id) AS order_count,
            SUM(o.quantity) AS units_sold,
            ROUND(SUM(o.net_revenue), 2) AS net_revenue,
            ROUND(SUM(o.gross_profit), 2) AS gross_profit,
            ROUND(SUM(o.gross_profit) * 100.0 / SUM(o.net_revenue), 2) AS gross_margin_pct
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        GROUP BY p.product_id
        ORDER BY net_revenue DESC
        LIMIT 15
    """)
    top_products = [dict(r) for r in cur.fetchall()]

    # ------------------------------------------------------------------
    # CRM MODULE (Segmentation & Follow-Up Call List)
    # ------------------------------------------------------------------
    cur.execute(f"""
        WITH rfm AS (
            SELECT
                c.customer_id,
                c.company_name,
                c.segment,
                c.city,
                c.contact_name,
                c.phone,
                c.email,
                COUNT(o.order_id) AS total_orders,
                ROUND(COALESCE(SUM(o.net_revenue), 0), 2) AS lifetime_value,
                ROUND(COALESCE(AVG(o.net_revenue), 0), 2) AS avg_order_value,
                MAX(o.order_date) AS last_order_date,
                CAST(julianday('{SNAPSHOT_DATE}') - julianday(MAX(o.order_date)) AS INTEGER) AS days_since_last_order
            FROM customers c
            LEFT JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.customer_id
        )
        SELECT
            *,
            CASE
                WHEN total_orders = 0 THEN 'Dormant'
                WHEN days_since_last_order >= 180 THEN 'Dormant'
                WHEN days_since_last_order >= 90 THEN 'At-Risk'
                WHEN total_orders = 1 THEN 'One-Time'
                ELSE 'Repeat'
            END AS crm_tier
        FROM rfm
        ORDER BY lifetime_value DESC
    """)
    all_customers_rfm = [dict(r) for r in cur.fetchall()]

    tier_order = ["Repeat", "One-Time", "At-Risk", "Dormant"]
    crm_summary = []
    for t in tier_order:
        grp = [c for c in all_customers_rfm if c["crm_tier"] == t]
        total_ltv = round(sum(c["lifetime_value"] for c in grp), 2)
        avg_ltv = round(total_ltv / len(grp), 2) if grp else 0.0
        avg_orders = round(sum(c["total_orders"] for c in grp) / len(grp), 1) if grp else 0.0
        crm_summary.append({
            "crm_segment": t,
            "customer_count": len(grp),
            "share_pct": round(len(grp) * 100.0 / len(all_customers_rfm), 1),
            "total_lifetime_value": total_ltv,
            "avg_lifetime_value": avg_ltv,
            "avg_orders": avg_orders,
        })
    write_csv(OUT_DIR / "crm_segments_summary.csv", crm_summary)

    call_list = []
    for c in all_customers_rfm:
        if c["crm_tier"] in ("At-Risk", "Dormant"):
            action = (
                "Win-Back Offer (10% next order)"
                if c["crm_tier"] == "Dormant"
                else "Account Check-In & Reorder Nudge"
            )
            call_list.append({
                "priority_rank": len(call_list) + 1,
                "customer_id": c["customer_id"],
                "company_name": c["company_name"],
                "business_segment": c["segment"],
                "city": c["city"],
                "contact_name": c["contact_name"],
                "phone": c["phone"],
                "email": c["email"],
                "crm_tier": c["crm_tier"],
                "last_order_date": c["last_order_date"] or "Never",
                "days_since_last_order": c["days_since_last_order"] or 999,
                "total_orders": c["total_orders"],
                "lifetime_value": c["lifetime_value"],
                "recommended_action": action,
            })
    write_csv(OUT_DIR / "crm_followup_call_list.csv", call_list)

    # ------------------------------------------------------------------
    # PROCUREMENT MODULE (Order This Week List)
    # ------------------------------------------------------------------
    cur.execute("""
        SELECT
            p.product_id,
            p.sku,
            p.product_name,
            p.category,
            s.supplier_id,
            s.supplier_name,
            s.lead_time_days,
            s.on_time_rate,
            i.warehouse_zone,
            i.on_hand_qty,
            i.allocated_qty,
            (i.on_hand_qty - i.allocated_qty) AS available_qty,
            i.reorder_point,
            i.safety_stock,
            i.target_stock,
            p.unit_cost,
            MAX(0, i.target_stock - (i.on_hand_qty - i.allocated_qty)) AS order_qty,
            ROUND(MAX(0, i.target_stock - (i.on_hand_qty - i.allocated_qty)) * p.unit_cost, 2) AS estimated_cost
        FROM inventory i
        JOIN products p ON i.product_id = p.product_id
        JOIN suppliers s ON p.supplier_id = s.supplier_id
        WHERE (i.on_hand_qty - i.allocated_qty) <= i.reorder_point
        ORDER BY (i.on_hand_qty - i.allocated_qty) - i.safety_stock ASC, estimated_cost DESC
    """)
    reorder_items = []
    for r in cur.fetchall():
        d = dict(r)
        if d["available_qty"] <= d["safety_stock"]:
            d["urgency"] = "Critical (Below Safety Stock)"
        else:
            d["urgency"] = "Urgent (Below Reorder Point)"
        reorder_items.append(d)
    write_csv(OUT_DIR / "procurement_order_this_week.csv", reorder_items)

    # ------------------------------------------------------------------
    # OFFICE ADMIN TRACKER & WEEKLY SUMMARY
    # ------------------------------------------------------------------
    admin_tasks = [
        {"task_id": "ADM-001", "document_or_task": "Q4 Ontario HST Return & ITC Reconciliation", "category": "Tax & Compliance", "owner": "Finance Lead", "due_date": "2026-12-31", "priority": "High", "status": "In Progress"},
        {"task_id": "ADM-002", "document_or_task": "WSIB Quarterly Insurable Earnings Filing", "category": "Compliance", "owner": "Office Admin", "due_date": "2026-12-22", "priority": "High", "status": "Pending Review"},
        {"task_id": "ADM-003", "document_or_task": "Dormant & At-Risk CRM Outreach (Top 25 Accounts)", "category": "Sales Ops", "owner": "Account Manager", "due_date": "2026-12-19", "priority": "High", "status": "In Progress"},
        {"task_id": "ADM-004", "document_or_task": "Weekly Supplier Purchase Orders (40 Low-Stock SKUs)", "category": "Procurement", "owner": "Supply Chain", "due_date": "2026-12-17", "priority": "Critical", "status": "Ready to Issue"},
        {"task_id": "ADM-005", "document_or_task": "Foodservice Discount Policy Cap Memo (<10% Rep Limit)", "category": "Finance Governance", "owner": "Operations Dir.", "due_date": "2026-12-20", "priority": "High", "status": "Drafted"},
        {"task_id": "ADM-006", "document_or_task": "Safety & PPE LTL Freight Consolidation SOP", "category": "Logistics", "owner": "Warehouse Mgr.", "due_date": "2026-12-23", "priority": "Medium", "status": "In Progress"},
        {"task_id": "ADM-007", "document_or_task": "Mississauga Warehouse Lease Insurance Certificate Renewal", "category": "Facility", "owner": "Office Admin", "due_date": "2027-01-05", "priority": "Medium", "status": "Scheduled"},
        {"task_id": "ADM-008", "document_or_task": "Year-End Physical Inventory Cycle Count Schedule", "category": "Warehouse Ops", "owner": "Warehouse Mgr.", "due_date": "2026-12-28", "priority": "High", "status": "Approved"},
        {"task_id": "ADM-009", "document_or_task": "CoreLine PPE Imports Lead-Time SLA Review", "category": "Vendor Mgmt", "owner": "Procurement", "due_date": "2027-01-08", "priority": "Medium", "status": "Pending"},
        {"task_id": "ADM-010", "document_or_task": "Overdue A/R Aging Follow-Up Notices (5% of Orders)", "category": "Billing & A/R", "owner": "Office Admin", "due_date": "2026-12-18", "priority": "High", "status": "In Progress"},
        {"task_id": "ADM-011", "document_or_task": "2027 GTA Fleet Fuel Card & Maintenance Budget", "category": "Fleet Ops", "owner": "Finance Lead", "due_date": "2026-12-30", "priority": "Low", "status": "Completed"},
        {"task_id": "ADM-012", "document_or_task": "Customer Master Email Hygiene & Deduplication Audit", "category": "Data Governance", "owner": "Data Analyst", "due_date": "2026-12-24", "priority": "Medium", "status": "Completed"},
    ]
    write_csv(OUT_DIR / "office_admin_tracker.csv", admin_tasks)

    # Load data quality report for dashboard
    dq_report = json.loads((CLEAN_DIR / "data_quality_report.json").read_text(encoding="utf-8"))

    actual_pnl = [r for r in pnl_rows if r["record_type"] == "Actual"]
    tot_net_rev = round(sum(r["net_revenue"] for r in actual_pnl), 2)
    tot_gp = round(sum(r["gross_profit"] for r in actual_pnl), 2)
    tot_opex = round(sum(r["operating_expenses"] for r in actual_pnl), 2)
    tot_net_inc = round(sum(r["net_income"] for r in actual_pnl), 2)
    tot_orders = sum(r["order_count"] for r in actual_pnl)

    dashboard_data = {
        "company": "MapleLeaf Wholesale Supply Inc.",
        "region": "Greater Toronto Area (GTA), Ontario",
        "snapshot_date": SNAPSHOT_DATE,
        "period": "Dec 2025 – Nov 2026 (12 Months)",
        "kpis": {
            "net_revenue": tot_net_rev,
            "gross_profit": tot_gp,
            "gross_margin_pct": round(tot_gp * 100.0 / tot_net_rev, 1),
            "operating_expenses": tot_opex,
            "net_income": tot_net_inc,
            "net_margin_pct": round(tot_net_inc * 100.0 / tot_net_rev, 1),
            "total_orders": tot_orders,
            "active_customers": 300,
            "at_risk_dormant_count": len(call_list),
            "at_risk_dormant_ltv": round(sum(c["lifetime_value"] for c in call_list), 2),
            "reorder_sku_count": len(reorder_items),
            "reorder_est_cost": round(sum(x["estimated_cost"] for x in reorder_items), 2),
            "total_margin_leak": round(sum(m["estimated_annual_impact"] for m in margin_leaks), 2),
        },
        "monthly_pnl": pnl_rows,
        "category_performance": category_perf,
        "top_products": top_products,
        "margin_leaks": margin_leaks,
        "crm_summary": crm_summary,
        "crm_call_list": call_list[:40],  # Top 40 prioritized by LTV for UI table
        "crm_call_list_total_count": len(call_list),
        "procurement_list": reorder_items,
        "admin_tracker": admin_tasks,
        "data_quality": dq_report,
    }
    (OUT_DIR / "dashboard_data.json").write_text(json.dumps(dashboard_data, indent=2), encoding="utf-8")

    # One-page weekly summary report
    weekly_md = f"""# MapleLeaf Wholesale Supply Inc. — Weekly Operations & Finance Summary
**Week Ending:** {SNAPSHOT_DATE} | **Region:** Greater Toronto Area (GTA), ON

## Executive Snapshot (12-Month Trailing & Current Week)
- **12-Month Net Revenue:** ${tot_net_rev:,.2f} across {tot_orders:,} cleaned orders
- **Gross Profit / Margin:** ${tot_gp:,.2f} ({dashboard_data['kpis']['gross_margin_pct']}%)
- **Net Operating Income:** ${tot_net_inc:,.2f} ({dashboard_data['kpis']['net_margin_pct']}% net margin)
- **3-Month Forecast (Dec 2026 – Feb 2027):** Avg ${sum(r['net_revenue'] for r in pnl_rows if r['record_type']=='Forecast')/3:,.2f}/mo net revenue

## Priority Actions This Week
1. **Procurement (Issue POs by Dec 17):** {len(reorder_items)} SKUs are at or below reorder point (estimated PO total: **${dashboard_data['kpis']['reorder_est_cost']:,.2f}**). Top critical items include {', '.join(x['product_name'] for x in reorder_items[:3])}.
2. **CRM Retention Outreach (By Dec 19):** {len(call_list)} accounts are At-Risk (90–179 days) or Dormant (180+ days), representing **${dashboard_data['kpis']['at_risk_dormant_ltv']:,.2f}** in historical lifetime value. Top priority: **{call_list[0]['company_name']}** (${call_list[0]['lifetime_value']:,.2f} LTV, {call_list[0]['days_since_last_order']} days inactive).
3. **Margin Leak Remediation (${dashboard_data['kpis']['total_margin_leak']:,.2f} Annualized Impact):** Enforce 10% rep discount cap on Foodservice Supplies (${leak1['discount_leak']:,.2f} leak) and consolidate LTL freight on Safety & PPE (${leak2['excess_freight']:,.2f} excess freight).
4. **Office Administration:** {sum(1 for t in admin_tasks if t['priority'] in ('High', 'Critical') and t['status'] != 'Completed')} high/critical compliance and billing tasks due before Dec 31 (WSIB filing Dec 22, Q4 HST return Dec 31).
"""
    (DOCS_DIR / "weekly_summary_report.md").write_text(weekly_md, encoding="utf-8")
    conn.close()

    print("Phases 3-6 analytics complete:")
    print(f"  Monthly P&L + 3-mo forecast: {len(pnl_rows)} rows")
    print(f"  Margin leaks flagged: {len(margin_leaks)} (${dashboard_data['kpis']['total_margin_leak']:,.2f} total impact)")
    print(f"  CRM call list (At-Risk + Dormant): {len(call_list)} accounts (${dashboard_data['kpis']['at_risk_dormant_ltv']:,.2f} LTV)")
    print(f"  Procurement reorder list: {len(reorder_items)} SKUs (${dashboard_data['kpis']['reorder_est_cost']:,.2f} est. PO cost)")


if __name__ == "__main__":
    main()
