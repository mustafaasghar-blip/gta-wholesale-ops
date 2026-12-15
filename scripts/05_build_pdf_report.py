#!/usr/bin/env python3
"""Generate high-DPI charts and HTML for the PDF Findings Report."""

import json
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
DATA_JSON = BASE_DIR / "outputs" / "dashboard_data.json"
CONV_ROOT = pathlib.Path.cwd()
INTER_DIR = CONV_ROOT / "artifacts" / "file_generation" / "ttl=63d" / "intermediate"
INTER_DIR.mkdir(parents=True, exist_ok=True)


def make_charts(data: dict) -> tuple[str, str]:
    plt.rcParams["font.size"] = 10
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"
    plt.rcParams["axes.linewidth"] = 0.8

    # Chart 1: Monthly Net Revenue & Net Income (Actual + Forecast)
    pnl = data["monthly_pnl"]
    months = [r["year_month"][2:] for r in pnl]
    net_rev = [r["net_revenue"] / 1000.0 for r in pnl]
    net_inc = [r["net_income"] / 1000.0 for r in pnl]
    is_fc = [r["record_type"] == "Forecast" for r in pnl]

    fig, ax = plt.subplots(figsize=(7.0, 2.7), dpi=220, constrained_layout=True)
    x = np.arange(len(months))
    colors = ["#1E3A5F" if not fc else "#D97706" for fc in is_fc]
    ax.bar(x, net_rev, color=colors, alpha=0.88, width=0.62, label="Net Revenue ($K)")
    ax2 = ax.twinx()
    ax2.plot(x, net_inc, color="#0F766E", marker="o", linewidth=2.2, markersize=4.5, label="Net Income ($K)")

    ax.set_xticks(x)
    ax.set_xticklabels(months, rotation=35, ha="right", fontsize=8.5)
    ax.set_ylabel("Net Revenue ($K CAD)", color="#1E3A5F", fontweight="bold")
    ax2.set_ylabel("Net Income ($K CAD)", color="#0F766E", fontweight="bold")
    ax.set_ylim(0, max(net_rev) * 1.18)
    ax2.set_ylim(0, max(net_inc) * 1.25)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_title("12-Month Actuals (Navy) + 3-Month Forecast (Amber): Revenue & Net Income", fontweight="bold", pad=10)

    # Combined legend
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, facecolor="white", framealpha=0.9, fontsize=8.5)

    c1_path = str((INTER_DIR / "pdf_chart_pnl.png").resolve())
    fig.savefig(c1_path, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Category Margin % vs CRM Segment LTV (2-panel figure)
    fig, (axL, axR) = plt.subplots(1, 2, figsize=(7.0, 2.5), dpi=220, constrained_layout=True)

    cats = data["category_performance"]
    c_names = [c["category"].split(" & ")[0] for c in cats]
    c_gms = [c["gross_margin_pct"] for c in cats]
    y_pos = np.arange(len(c_names))
    bar_cols = ["#0F766E" if gm >= 28 else "#D97706" for gm in c_gms]
    axL.barh(y_pos, c_gms, color=bar_cols, height=0.55)
    axL.set_yticks(y_pos)
    axL.set_yticklabels(c_names, fontsize=8.5)
    axL.invert_yaxis()
    axL.set_xlabel("Gross Margin (%)")
    axL.set_xlim(0, 42)
    axL.set_title("Gross Margin % by Category", fontweight="bold", fontsize=10)
    for idx, val in enumerate(c_gms):
        axL.text(val + 0.8, idx, f"{val:.1f}%", va="center", fontsize=8.5, fontweight="bold")

    crm = data["crm_summary"]
    s_names = [s["crm_segment"] for s in crm]
    s_ltv = [s["total_lifetime_value"] / 1000.0 for s in crm]
    s_cols = ["#0F766E", "#64748B", "#D97706", "#DC2626"]
    axR.bar(s_names, s_ltv, color=s_cols, width=0.55)
    axR.set_ylabel("Total Lifetime Value ($K)")
    axR.set_title("CRM Segment Lifetime Value", fontweight="bold", fontsize=10)
    axR.tick_params(axis="x", labelsize=8.5)
    axR.set_ylim(0, max(s_ltv) * 1.18)
    for idx, val in enumerate(s_ltv):
        axR.text(idx, val + max(s_ltv) * 0.03, f"${val:,.0f}K", ha="center", fontsize=8, fontweight="bold")

    c2_path = str((INTER_DIR / "pdf_chart_margin_crm.png").resolve())
    fig.savefig(c2_path, bbox_inches="tight")
    plt.close(fig)

    return c1_path, c2_path


def main() -> None:
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    c1_path, c2_path = make_charts(data)
    k = data["kpis"]
    dq = data["data_quality"]["tables"]

    leak_rows_html = "".join(
        f"""<tr>
            <td><strong>{lk['leak_id']}</strong></td>
            <td>{lk['category']}</td>
            <td>{lk['issue']}</td>
            <td class="num">{lk['affected_orders']:,}</td>
            <td class="num">${lk['estimated_annual_impact']:,.2f}</td>
            <td>{lk['recommended_fix']}</td>
        </tr>"""
        for lk in data["margin_leaks"]
    )

    crm_rows_html = "".join(
        f"""<tr>
            <td><strong>{s['crm_segment']}</strong></td>
            <td class="num">{s['customer_count']:,}</td>
            <td class="num">{s['share_pct']:.1f}%</td>
            <td class="num">${s['total_lifetime_value']:,.2f}</td>
            <td class="num">${s['avg_lifetime_value']:,.2f}</td>
            <td class="num">{s['avg_orders']:.1f}</td>
        </tr>"""
        for s in data["crm_summary"]
    )

    top_proc_html = "".join(
        f"""<tr>
            <td>{p['sku']}</td>
            <td>{p['product_name']}</td>
            <td>{p['supplier_name']}</td>
            <td class="num">{p['lead_time_days']}d</td>
            <td class="num">{p['available_qty']}</td>
            <td class="num">{p['reorder_point']}</td>
            <td class="num">{p['order_qty']}</td>
            <td class="num">${p['estimated_cost']:,.2f}</td>
        </tr>"""
        for p in data["procurement_list"][:10]
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>MapleLeaf Wholesale Supply Inc. — Operations &amp; Finance Findings Report</title>
  <style>
    :root {{
      --primary: #1E3A5F;
      --accent: #0F766E;
      --surface: #F4F7FB;
      --border: #CBD5E1;
      --text: #1E293B;
      --muted: #475569;
      --bg: #FFFFFF;
    }}
    @page {{
      size: letter;
      margin: 18mm 18mm 20mm;
      background: var(--bg);
      @bottom-left {{
        content: "MapleLeaf Wholesale Supply Inc. | Operations & Finance Findings";
        font-family: 'Inter', -apple-system, sans-serif;
        font-size: 9pt;
        color: var(--muted);
      }}
      @bottom-right {{
        content: "Page " counter(page) " of " counter(pages);
        font-family: 'Inter', -apple-system, sans-serif;
        font-size: 9pt;
        color: var(--muted);
      }}
    }}
    @page :first {{
      @bottom-left {{ content: none; }}
      @bottom-right {{ content: none; }}
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: transparent; }}
    body {{
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      font-size: 10.5pt;
      line-height: 1.55;
      color: var(--text);
    }}
    @media screen {{
      html, body {{ background: var(--bg); }}
      body {{ max-width: 850px; margin: 0 auto; padding: 28px 36px; }}
    }}
    main.document-flow {{ width: 100%; }}
    .report-header {{
      border-bottom: 3px solid var(--primary);
      padding-bottom: 12px;
      margin-bottom: 18px;
    }}
    .kicker {{
      font-size: 9.5pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--accent);
      margin-bottom: 4px;
    }}
    h1 {{
      font-size: 22pt;
      font-weight: 800;
      line-height: 1.2;
      margin: 0 0 6px 0;
      color: var(--primary);
    }}
    .meta {{ font-size: 10pt; color: var(--muted); margin: 0; }}
    h2 {{
      font-size: 15pt;
      font-weight: 700;
      margin: 22px 0 8px 0;
      padding-bottom: 4px;
      border-bottom: 1.5px solid var(--border);
      color: var(--primary);
      break-after: avoid;
    }}
    p {{ margin: 0 0 10px 0; }}
    ul {{ margin: 0 0 10px 0; padding-inline-start: 20px; }}
    li {{ margin-bottom: 4px; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 10px;
      margin: 14px 0 18px 0;
      break-inside: avoid;
    }}
    .kpi-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-top: 3px solid var(--primary);
      border-radius: 5px;
      padding: 10px 12px;
    }}
    .kpi-lbl {{ font-size: 9pt; font-weight: 700; color: var(--muted); text-transform: uppercase; }}
    .kpi-val {{ font-size: 15pt; font-weight: 800; color: var(--primary); margin: 2px 0; }}
    .kpi-sub {{ font-size: 9pt; color: var(--accent); font-weight: 600; }}
    .callout {{
      background: var(--surface);
      border-inline-start: 4px solid var(--accent);
      border-radius: 5px;
      padding: 11px 14px;
      margin: 14px 0;
      break-inside: avoid;
    }}
    .callout-title {{ font-weight: 700; color: var(--primary); margin-bottom: 4px; font-size: 10.5pt; }}
    table {{ width: 100%; border-collapse: collapse; margin: 12px 0 16px 0; }}
    th, td {{ padding: 7px 9px; font-size: 9.8pt; text-align: left; vertical-align: top; }}
    th.num, td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    th {{ background: var(--primary); color: #FFFFFF; font-weight: 700; }}
    td {{ border-bottom: 1px solid var(--border); }}
    tbody tr:nth-child(even) {{ background: var(--surface); }}
    figure {{ margin: 14px 0; break-inside: avoid; }}
    figure img {{ width: 100%; height: auto; display: block; border: 1px solid var(--border); border-radius: 4px; }}
    figcaption {{ font-size: 9pt; color: var(--muted); margin-top: 5px; text-align: center; }}
  </style>
</head>
<body>
<main class="document-flow">
  <div class="report-header">
    <div class="kicker">Operations &amp; Finance Analytics Portfolio Report</div>
    <h1>MapleLeaf Wholesale Supply Inc. — 12-Month Findings</h1>
    <p class="meta">Region: Greater Toronto Area (GTA), ON | Period: {data['period']} | Snapshot: {data['snapshot_date']}</p>
  </div>

  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-lbl">12-Mo Net Revenue</div>
      <div class="kpi-val">${k['net_revenue']/1e6:.2f}M</div>
      <div class="kpi-sub">{k['total_orders']:,} Cleaned Orders</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-lbl">Gross Profit</div>
      <div class="kpi-val">${k['gross_profit']/1e6:.2f}M</div>
      <div class="kpi-sub">{k['gross_margin_pct']}% Gross Margin</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-lbl">Net Income</div>
      <div class="kpi-val">${k['net_income']/1e3:,.0f}K</div>
      <div class="kpi-sub">{k['net_margin_pct']}% Net Margin</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-lbl">Margin Leaks Flagged</div>
      <div class="kpi-val">${k['total_margin_leak']/1e3:,.0f}K</div>
      <div class="kpi-sub">3 Recoverable Drivers</div>
    </div>
  </div>

  <h2>1. Data Pipeline &amp; Quality Audit (Phases 1–2)</h2>
  <p>Raw operational exports across 6 tables contained deliberate real-world defects: <strong>{dq['orders']['duplicates_removed']} duplicate order rows</strong>, {dq['orders']['invalid_qty_removed']} negative/zero-quantity error lines, 12 near-duplicate customer records with inconsistent casing/whitespace, mixed date formats, and missing unit costs. The automated Python/SQLite pipeline standardized all dates (ISO-8601), normalized GTA city names and phone numbers, imputed missing catalog costs, and loaded <strong>5,000 verified orders</strong> into a normalized relational SQLite database.</p>

  <h2>2. Financial Performance &amp; Margin Leak Analysis</h2>
  <p>Across Dec 2025 – Nov 2026, MapleLeaf generated <strong>${k['net_revenue']:,.2f}</strong> in net revenue and <strong>${k['net_income']:,.2f}</strong> in net operating income after ${k['operating_expenses']:,.2f} in operating expenses. Trailing 3-month trend forecasting projects <strong>$398K–$432K/month</strong> in net revenue through Feb 2027.</p>

  <figure>
    <img src="{c1_path}" alt="Monthly Revenue and Net Income Trend">
    <figcaption>Figure 1: 12-month actual net revenue and net income with 3-month trailing forecast (Dec 2026 – Feb 2027).</figcaption>
  </figure>

  <table>
    <colgroup><col style="width:9%"><col style="width:16%"><col style="width:23%"><col style="width:8%"><col style="width:13%"><col style="width:31%"></colgroup>
    <thead>
      <tr>
        <th>ID</th><th>Category</th><th>Margin Leak Driver</th><th class="num">Orders</th><th class="num">Impact</th><th>Recommended Fix</th>
      </tr>
    </thead>
    <tbody>{leak_rows_html}</tbody>
  </table>

  <h2>3. CRM Retention &amp; Dormant Account Recovery</h2>
  <p>RFM segmentation of 300 GTA B2B accounts identified <strong>{k['at_risk_dormant_count']} At-Risk and Dormant accounts</strong> representing <strong>${k['at_risk_dormant_ltv']:,.2f}</strong> in historical lifetime value. Re-engaging the top 25 dormant/at-risk accounts via targeted win-back offers represents the fastest near-term revenue lever.</p>

  <figure>
    <img src="{c2_path}" alt="Category Margin and CRM Segment LTV">
    <figcaption>Figure 2: Gross margin percentage by product category (left) and total customer lifetime value by CRM tier (right).</figcaption>
  </figure>

  <table>
    <thead>
      <tr>
        <th>CRM Segment</th><th class="num">Accounts</th><th class="num">Share</th><th class="num">Total LTV</th><th class="num">Avg LTV</th><th class="num">Avg Orders</th>
      </tr>
    </thead>
    <tbody>{crm_rows_html}</tbody>
  </table>

  <h2>4. Procurement &amp; Weekly Reorder Priorities</h2>
  <p>Inventory monitoring against SKU-level reorder points and supplier lead times (2–12 days) flagged <strong>{k['reorder_sku_count']} SKUs</strong> requiring replenishment this week at an estimated PO cost of <strong>${k['reorder_est_cost']:,.2f}</strong>. The top 10 most urgent items are listed below.</p>

  <table>
    <colgroup><col style="width:10%"><col style="width:27%"><col style="width:21%"><col style="width:6%"><col style="width:7%"><col style="width:7%"><col style="width:8%"><col style="width:14%"></colgroup>
    <thead>
      <tr>
        <th>SKU</th><th>Product</th><th>Supplier</th><th class="num">Lead</th><th class="num">Avail</th><th class="num">ROP</th><th class="num">Order</th><th class="num">Est. Cost</th>
      </tr>
    </thead>
    <tbody>{top_proc_html}</tbody>
  </table>

  <div class="callout">
    <div class="callout-title">Immediate 7-Day Action Plan</div>
    <ul>
      <li><strong>Procurement:</strong> Issue POs for {k['reorder_sku_count']} low-stock SKUs (${k['reorder_est_cost']:,.2f}) by Dec 17, prioritizing 12-day lead-time Safety &amp; PPE suppliers.</li>
      <li><strong>Finance Governance:</strong> Enforce a 10% sales rep discount cap in Foodservice Supplies to recover up to ${data['margin_leaks'][0]['estimated_annual_impact']:,.0f}/year.</li>
      <li><strong>CRM &amp; Admin:</strong> Launch outreach to top 25 At-Risk/Dormant accounts by Dec 19; complete WSIB filing (Dec 22) and Q4 HST return (Dec 31).</li>
    </ul>
  </div>
</main>
</body>
</html>
"""
    html_path = INTER_DIR / "findings_report.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"PDF HTML written to {html_path}")


if __name__ == "__main__":
    main()
