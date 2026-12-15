#!/usr/bin/env python3
"""Build self-contained live interactive dashboard (index.html & Canvas deliverable)."""

import json
import pathlib
import shutil

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
DATA_JSON = BASE_DIR / "outputs" / "dashboard_data.json"
REPO_HTML = BASE_DIR / "index.html"

CONV_ROOT = pathlib.Path.cwd()
OUT_HTML = CONV_ROOT / "artifacts" / "file_generation" / "ttl=63d" / "output" / "gta_wholesale_dashboard.html"


def main() -> None:
    data_str = DATA_JSON.read_text(encoding="utf-8")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>MapleLeaf Wholesale Supply Inc. — Operations &amp; Finance Dashboard</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
  <style>
    body {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }}
    .tab-btn.active {{ background-color: #1E3A5F; color: #FFFFFF; }}
    .tabular-nums {{ font-variant-numeric: tabular-nums; }}
  </style>
</head>
<body class="bg-slate-50 text-slate-800 min-h-screen">
  <!-- Top Header -->
  <header class="bg-[#1E3A5F] text-white shadow-md">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
      <div>
        <div class="text-xs font-semibold uppercase tracking-wider text-teal-300">GTA Operations &amp; Finance Analytics</div>
        <h1 class="text-xl sm:text-2xl font-bold tracking-tight">MapleLeaf Wholesale Supply Inc.</h1>
        <p class="text-xs text-slate-300 mt-0.5">12-Month SQLite Pipeline (Dec 2025 – Nov 2026) &bull; Snapshot: <span id="hdr-snapshot">2026-12-15</span></p>
      </div>
      <div class="flex flex-wrap gap-2" id="nav-tabs">
        <button data-tab="overview" class="tab-btn active px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold bg-slate-700/60 hover:bg-slate-700 transition">Overview</button>
        <button data-tab="finance" class="tab-btn px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold bg-slate-700/60 hover:bg-slate-700 transition">Finance &amp; P&amp;L</button>
        <button data-tab="crm" class="tab-btn px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold bg-slate-700/60 hover:bg-slate-700 transition">CRM Call List</button>
        <button data-tab="procurement" class="tab-btn px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold bg-slate-700/60 hover:bg-slate-700 transition">Procurement</button>
        <button data-tab="admin" class="tab-btn px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold bg-slate-700/60 hover:bg-slate-700 transition">Admin &amp; Pipeline</button>
      </div>
    </div>
  </header>

  <!-- Toast Banner -->
  <div id="toast" class="fixed bottom-4 right-4 z-50 hidden bg-slate-900 text-white text-sm px-4 py-2.5 rounded-lg shadow-lg"></div>

  <main class="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
    <!-- TAB 1: OVERVIEW -->
    <section id="tab-overview" class="tab-panel space-y-6">
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4" id="kpi-cards"></div>

      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
          <div class="flex items-center justify-between mb-3">
            <h2 class="text-base font-bold text-slate-900">Monthly Net Revenue &amp; Net Income (+ 3-Mo Forecast)</h2>
            <span class="text-xs px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-medium">Amber = Forecast</span>
          </div>
          <div class="relative h-72"><canvas id="chart-overview-pnl"></canvas></div>
        </div>
        <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
          <h2 class="text-base font-bold text-slate-900 mb-3">Category Gross Margin %</h2>
          <div class="relative h-72"><canvas id="chart-overview-cat"></canvas></div>
        </div>
      </div>

      <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
          <h2 class="text-base font-bold text-slate-900">Top 15 Products by Net Revenue</h2>
          <div class="flex gap-2">
            <input id="sku-search" type="text" placeholder="Search SKU or product..." class="px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-600">
            <select id="sku-cat-filter" class="px-3 py-1.5 text-sm border border-slate-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-teal-600">
              <option value="ALL">All Categories</option>
            </select>
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm text-left">
            <thead class="bg-slate-100 text-slate-700 text-xs uppercase">
              <tr>
                <th class="px-3 py-2.5">SKU</th>
                <th class="px-3 py-2.5">Product</th>
                <th class="px-3 py-2.5">Category</th>
                <th class="px-3 py-2.5 text-right">Orders</th>
                <th class="px-3 py-2.5 text-right">Units</th>
                <th class="px-3 py-2.5 text-right">Net Revenue</th>
                <th class="px-3 py-2.5 text-right">GM %</th>
              </tr>
            </thead>
            <tbody id="top-skus-body" class="divide-y divide-slate-100"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 2: FINANCE & P&L -->
    <section id="tab-finance" class="tab-panel hidden space-y-6">
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4" id="margin-leak-cards"></div>

      <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
        <h2 class="text-base font-bold text-slate-900 mb-3">Cumulative Cash Flow Trend (Actual + 3-Month Forecast)</h2>
        <div class="relative h-72"><canvas id="chart-cashflow"></canvas></div>
      </div>

      <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
          <h2 class="text-base font-bold text-slate-900">Monthly P&amp;L Statement (CAD)</h2>
          <div class="flex gap-2">
            <button data-pnl-filter="ALL" class="pnl-filter-btn px-3 py-1 text-xs font-semibold rounded-lg bg-[#1E3A5F] text-white">All (15 Mo)</button>
            <button data-pnl-filter="Actual" class="pnl-filter-btn px-3 py-1 text-xs font-semibold rounded-lg bg-slate-100 text-slate-700">Actuals (12 Mo)</button>
            <button data-pnl-filter="Forecast" class="pnl-filter-btn px-3 py-1 text-xs font-semibold rounded-lg bg-slate-100 text-slate-700">Forecast (3 Mo)</button>
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm text-left">
            <thead class="bg-slate-100 text-slate-700 text-xs uppercase">
              <tr>
                <th class="px-3 py-2.5">Month</th>
                <th class="px-3 py-2.5">Type</th>
                <th class="px-3 py-2.5 text-right">Orders</th>
                <th class="px-3 py-2.5 text-right">Net Revenue</th>
                <th class="px-3 py-2.5 text-right">COGS</th>
                <th class="px-3 py-2.5 text-right">Gross Profit</th>
                <th class="px-3 py-2.5 text-right">GM %</th>
                <th class="px-3 py-2.5 text-right">OpEx</th>
                <th class="px-3 py-2.5 text-right">Net Income</th>
                <th class="px-3 py-2.5 text-right">Cum. Cash</th>
              </tr>
            </thead>
            <tbody id="pnl-table-body" class="divide-y divide-slate-100"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 3: CRM CALL LIST -->
    <section id="tab-crm" class="tab-panel hidden space-y-6">
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
          <h2 class="text-base font-bold text-slate-900 mb-3">LTV by CRM Segment</h2>
          <div class="relative h-72"><canvas id="chart-crm-ltv"></canvas></div>
        </div>
        <div class="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-4" id="crm-segment-cards"></div>
      </div>

      <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
          <div>
            <h2 class="text-base font-bold text-slate-900">Priority Follow-Up Call List (Top 40 by LTV)</h2>
            <p class="text-xs text-slate-500">At-Risk (90–179 days inactive) &amp; Dormant (180+ days inactive) B2B accounts</p>
          </div>
          <div class="flex flex-wrap gap-2">
            <input id="crm-search" type="text" placeholder="Search company or city..." class="px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-600">
            <select id="crm-tier-filter" class="px-3 py-1.5 text-sm border border-slate-300 rounded-lg bg-white">
              <option value="ALL">All Inactive Tiers</option>
              <option value="At-Risk">At-Risk (90-179d)</option>
              <option value="Dormant">Dormant (180+d)</option>
            </select>
            <button id="btn-export-crm" class="px-3 py-1.5 text-xs font-semibold bg-teal-700 text-white rounded-lg hover:bg-teal-800 transition">Export CSV</button>
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm text-left">
            <thead class="bg-slate-100 text-slate-700 text-xs uppercase">
              <tr>
                <th class="px-3 py-2.5">Rank</th>
                <th class="px-3 py-2.5">Company</th>
                <th class="px-3 py-2.5">City</th>
                <th class="px-3 py-2.5">Contact &amp; Phone</th>
                <th class="px-3 py-2.5">Tier</th>
                <th class="px-3 py-2.5">Last Order</th>
                <th class="px-3 py-2.5 text-right">Days</th>
                <th class="px-3 py-2.5 text-right">Lifetime Value</th>
                <th class="px-3 py-2.5 text-center">Outreach</th>
              </tr>
            </thead>
            <tbody id="crm-call-body" class="divide-y divide-slate-100"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 4: PROCUREMENT -->
    <section id="tab-procurement" class="tab-panel hidden space-y-6">
      <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 class="text-base font-bold text-slate-900">Weekly Reorder Action List ("Order This Week")</h2>
          <p class="text-xs text-slate-500">Check or uncheck SKUs to simulate this week's Purchase Order batch</p>
        </div>
        <div class="flex flex-wrap items-center gap-4">
          <div class="text-right">
            <div class="text-xs text-slate-500">Selected PO Total (<span id="po-selected-count">0</span> SKUs)</div>
            <div class="text-xl font-extrabold text-[#1E3A5F] tabular-nums" id="po-selected-cost">$0.00</div>
          </div>
          <button id="btn-export-po" class="px-3.5 py-2 text-xs font-semibold bg-teal-700 text-white rounded-lg hover:bg-teal-800 transition">Export PO CSV</button>
        </div>
      </div>

      <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
        <div class="flex flex-wrap gap-2 mb-4">
          <select id="proc-urgency-filter" class="px-3 py-1.5 text-sm border border-slate-300 rounded-lg bg-white">
            <option value="ALL">All Urgency Levels</option>
            <option value="Critical">Critical (Below Safety Stock)</option>
            <option value="Urgent">Urgent (Below Reorder Point)</option>
          </select>
          <select id="proc-cat-filter" class="px-3 py-1.5 text-sm border border-slate-300 rounded-lg bg-white">
            <option value="ALL">All Categories</option>
          </select>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm text-left">
            <thead class="bg-slate-100 text-slate-700 text-xs uppercase">
              <tr>
                <th class="px-3 py-2.5 text-center">Include</th>
                <th class="px-3 py-2.5">SKU</th>
                <th class="px-3 py-2.5">Product</th>
                <th class="px-3 py-2.5">Supplier (Lead)</th>
                <th class="px-3 py-2.5 text-right">Avail</th>
                <th class="px-3 py-2.5 text-right">Reorder Pt</th>
                <th class="px-3 py-2.5 text-right">Order Qty</th>
                <th class="px-3 py-2.5 text-right">Est. Cost</th>
                <th class="px-3 py-2.5">Urgency</th>
              </tr>
            </thead>
            <tbody id="proc-table-body" class="divide-y divide-slate-100"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 5: ADMIN & DATA PIPELINE -->
    <section id="tab-admin" class="tab-panel hidden space-y-6">
      <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
        <h2 class="text-base font-bold text-slate-900 mb-3">Data Cleaning Audit</h2>
        <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3" id="dq-cards"></div>
      </div>

      <div class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
          <h2 class="text-base font-bold text-slate-900">Office Administration &amp; Compliance Tracker</h2>
          <select id="admin-status-filter" class="px-3 py-1.5 text-sm border border-slate-300 rounded-lg bg-white">
            <option value="ALL">All Statuses</option>
            <option value="In Progress">In Progress</option>
            <option value="Ready to Issue">Ready to Issue</option>
            <option value="Pending Review">Pending Review</option>
            <option value="Completed">Completed</option>
          </select>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm text-left">
            <thead class="bg-slate-100 text-slate-700 text-xs uppercase">
              <tr>
                <th class="px-3 py-2.5">ID</th>
                <th class="px-3 py-2.5">Document / Task</th>
                <th class="px-3 py-2.5">Category</th>
                <th class="px-3 py-2.5">Owner</th>
                <th class="px-3 py-2.5">Due Date</th>
                <th class="px-3 py-2.5">Priority</th>
                <th class="px-3 py-2.5">Status (Click to Toggle)</th>
              </tr>
            </thead>
            <tbody id="admin-table-body" class="divide-y divide-slate-100"></tbody>
          </table>
        </div>
      </div>
    </section>
  </main>

  <script>
    const DATA = {data_str};

    const fmtCAD = (v) => new Intl.NumberFormat('en-CA', {{ style: 'currency', currency: 'CAD' }}).format(v);
    const fmtInt = (v) => new Intl.NumberFormat('en-CA').format(v);

    const state = {{
      activeTab: 'overview',
      pnlFilter: 'ALL',
      contactedIds: new Set(),
      selectedPoSkus: new Set(DATA.procurement_list.map(x => x.sku)),
      adminTasks: DATA.admin_tracker.map(t => ({{ ...t }})),
    }};

    function showToast(msg) {{
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.remove('hidden');
      clearTimeout(window._toastTimer);
      window._toastTimer = setTimeout(() => el.classList.add('hidden'), 2600);
    }}

    function downloadCSV(filename, rows) {{
      if (!rows.length) return;
      const keys = Object.keys(rows[0]);
      const csv = [keys.join(','), ...rows.map(r => keys.map(k => `"${{String(r[k] ?? '').replace(/"/g, '""')}}"`).join(','))].join('\\n');
      const blob = new Blob([csv], {{ type: 'text/csv;charset=utf-8;' }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      showToast(`Exported ${{filename}}`);
    }}

    // Tab switching
    document.getElementById('nav-tabs').addEventListener('click', (e) => {{
      const btn = e.target.closest('button[data-tab]');
      if (!btn) return;
      state.activeTab = btn.dataset.tab;
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b === btn));
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('hidden', p.id !== `tab-${{state.activeTab}}`));
    }});

    // Render KPI Cards
    function renderKPIs() {{
      const k = DATA.kpis;
      const cards = [
        {{ lbl: '12-Mo Net Revenue', val: fmtCAD(k.net_revenue), sub: `${{fmtInt(k.total_orders)}} cleaned orders`, border: 'border-t-[#1E3A5F]' }},
        {{ lbl: 'Gross Profit & Margin', val: fmtCAD(k.gross_profit), sub: `${{k.gross_margin_pct}}% gross margin`, border: 'border-t-teal-600' }},
        {{ lbl: 'Net Operating Income', val: fmtCAD(k.net_income), sub: `${{k.net_margin_pct}}% net margin`, border: 'border-t-emerald-600' }},
        {{ lbl: 'Weekly Reorder PO', val: fmtCAD(k.reorder_est_cost), sub: `${{k.reorder_sku_count}} SKUs below reorder pt`, border: 'border-t-amber-600' }},
      ];
      document.getElementById('kpi-cards').innerHTML = cards.map(c => `
        <div class="bg-white rounded-xl border border-slate-200 border-t-4 ${{c.border}} p-4 shadow-sm">
          <div class="text-xs font-bold uppercase tracking-wider text-slate-500">${{c.lbl}}</div>
          <div class="text-2xl font-extrabold text-slate-900 mt-1 tabular-nums">${{c.val}}</div>
          <div class="text-xs font-medium text-teal-700 mt-1">${{c.sub}}</div>
        </div>
      `).join('');
    }}

    // Render Top SKUs
    function initFilters() {{
      const cats = [...new Set(DATA.category_performance.map(c => c.category))];
      ['sku-cat-filter', 'proc-cat-filter'].forEach(id => {{
        const sel = document.getElementById(id);
        cats.forEach(c => {{
          const opt = document.createElement('option');
          opt.value = c;
          opt.textContent = c;
          sel.appendChild(opt);
        }});
      }});
    }}

    function renderTopSkus() {{
      const q = document.getElementById('sku-search').value.toLowerCase();
      const cat = document.getElementById('sku-cat-filter').value;
      const rows = DATA.top_products.filter(p =>
        (cat === 'ALL' || p.category === cat) &&
        (p.product_name.toLowerCase().includes(q) || p.sku.toLowerCase().includes(q))
      );
      document.getElementById('top-skus-body').innerHTML = rows.map(p => `
        <tr class="hover:bg-slate-50">
          <td class="px-3 py-2 font-mono text-xs text-slate-600">${{p.sku}}</td>
          <td class="px-3 py-2 font-medium text-slate-900">${{p.product_name}}</td>
          <td class="px-3 py-2 text-slate-600">${{p.category}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{fmtInt(p.order_count)}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{fmtInt(p.units_sold)}}</td>
          <td class="px-3 py-2 text-right font-semibold tabular-nums">${{fmtCAD(p.net_revenue)}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{p.gross_margin_pct.toFixed(1)}}%</td>
        </tr>
      `).join('') || '<tr><td colspan="7" class="px-3 py-4 text-center text-slate-500">No matching products.</td></tr>';
    }}

    // Render Finance Tab
    function renderFinance() {{
      document.getElementById('margin-leak-cards').innerHTML = DATA.margin_leaks.map(lk => `
        <div class="bg-white rounded-xl border border-red-200 bg-red-50/30 p-4 shadow-sm">
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold px-2 py-0.5 rounded bg-red-100 text-red-800">${{lk.leak_id}} &bull; ${{lk.category}}</span>
            <span class="text-sm font-extrabold text-red-700 tabular-nums">${{fmtCAD(lk.estimated_annual_impact)}}</span>
          </div>
          <h3 class="text-sm font-bold text-slate-900 mt-2">${{lk.issue}}</h3>
          <p class="text-xs text-slate-600 mt-1">${{lk.observed_metric}} across ${{fmtInt(lk.affected_orders)}} orders.</p>
          <p class="text-xs font-semibold text-teal-800 mt-2">Fix: ${{lk.recommended_fix}}</p>
        </div>
      `).join('');

      const rows = DATA.monthly_pnl.filter(r => state.pnlFilter === 'ALL' || r.record_type === state.pnlFilter);
      document.getElementById('pnl-table-body').innerHTML = rows.map(r => `
        <tr class="${{r.record_type === 'Forecast' ? 'bg-amber-50/60' : 'hover:bg-slate-50'}}">
          <td class="px-3 py-2 font-medium">${{r.year_month}}</td>
          <td class="px-3 py-2"><span class="text-xs px-2 py-0.5 rounded font-semibold ${{r.record_type === 'Forecast' ? 'bg-amber-100 text-amber-800' : 'bg-slate-100 text-slate-700'}}">${{r.record_type}}</span></td>
          <td class="px-3 py-2 text-right tabular-nums">${{fmtInt(r.order_count)}}</td>
          <td class="px-3 py-2 text-right font-semibold tabular-nums">${{fmtCAD(r.net_revenue)}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{fmtCAD(r.cogs)}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{fmtCAD(r.gross_profit)}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{r.gross_margin_pct.toFixed(1)}}%</td>
          <td class="px-3 py-2 text-right tabular-nums">${{fmtCAD(r.operating_expenses)}}</td>
          <td class="px-3 py-2 text-right font-bold text-teal-700 tabular-nums">${{fmtCAD(r.net_income)}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{fmtCAD(r.cumulative_cash_flow)}}</td>
        </tr>
      `).join('');
    }}

    document.querySelectorAll('.pnl-filter-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        state.pnlFilter = btn.dataset.pnlFilter;
        document.querySelectorAll('.pnl-filter-btn').forEach(b => {{
          const active = b === btn;
          b.className = `pnl-filter-btn px-3 py-1 text-xs font-semibold rounded-lg ${{active ? 'bg-[#1E3A5F] text-white' : 'bg-slate-100 text-slate-700'}}`;
        }});
        renderFinance();
      }});
    }});

    // Render CRM Tab
    function renderCRM() {{
      const tierColors = {{
        'Repeat': 'border-l-teal-600',
        'One-Time': 'border-l-slate-500',
        'At-Risk': 'border-l-amber-500',
        'Dormant': 'border-l-red-600'
      }};
      document.getElementById('crm-segment-cards').innerHTML = DATA.crm_summary.map(s => `
        <div class="bg-white rounded-xl border border-slate-200 border-l-4 ${{tierColors[s.crm_segment] || ''}} p-4 shadow-sm flex flex-col justify-between">
          <div class="flex justify-between items-center">
            <span class="text-sm font-bold text-slate-900">${{s.crm_segment}}</span>
            <span class="text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">${{s.customer_count}} accts (${{s.share_pct}}%)</span>
          </div>
          <div class="mt-2">
            <div class="text-xl font-extrabold text-[#1E3A5F] tabular-nums">${{fmtCAD(s.total_lifetime_value)}}</div>
            <div class="text-xs text-slate-500 mt-0.5">Avg LTV: ${{fmtCAD(s.avg_lifetime_value)}} &bull; Avg ${{s.avg_orders}} orders</div>
          </div>
        </div>
      `).join('');

      const q = document.getElementById('crm-search').value.toLowerCase();
      const tier = document.getElementById('crm-tier-filter').value;
      const rows = DATA.crm_call_list.filter(c =>
        (tier === 'ALL' || c.crm_tier === tier) &&
        (c.company_name.toLowerCase().includes(q) || c.city.toLowerCase().includes(q))
      );
      document.getElementById('crm-call-body').innerHTML = rows.map(c => {{
        const done = state.contactedIds.has(c.customer_id);
        return `
        <tr class="${{done ? 'bg-emerald-50/60' : 'hover:bg-slate-50'}}">
          <td class="px-3 py-2 text-slate-500 tabular-nums">#${{c.priority_rank}}</td>
          <td class="px-3 py-2 font-semibold text-slate-900">${{c.company_name}}<div class="text-xs text-slate-500 font-normal">${{c.business_segment}}</div></td>
          <td class="px-3 py-2 text-slate-600">${{c.city}}</td>
          <td class="px-3 py-2 text-xs"><div>${{c.contact_name}}</div><div class="text-slate-500">${{c.phone}}</div></td>
          <td class="px-3 py-2"><span class="text-xs px-2 py-0.5 rounded font-semibold ${{c.crm_tier === 'Dormant' ? 'bg-red-100 text-red-800' : 'bg-amber-100 text-amber-800'}}">${{c.crm_tier}}</span></td>
          <td class="px-3 py-2 text-xs tabular-nums">${{c.last_order_date}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{c.days_since_last_order}}d</td>
          <td class="px-3 py-2 text-right font-bold tabular-nums">${{fmtCAD(c.lifetime_value)}}</td>
          <td class="px-3 py-2 text-center">
            <button data-crm-id="${{c.customer_id}}" class="crm-toggle-btn px-2.5 py-1 rounded text-xs font-semibold ${{done ? 'bg-emerald-600 text-white' : 'bg-slate-200 text-slate-700 hover:bg-slate-300'}}">${{done ? 'Contacted' : 'Log Call'}}</button>
          </td>
        </tr>`;
      }}).join('') || '<tr><td colspan="9" class="px-3 py-4 text-center text-slate-500">No matching accounts.</td></tr>';
    }}

    document.getElementById('crm-call-body').addEventListener('click', (e) => {{
      const btn = e.target.closest('.crm-toggle-btn');
      if (!btn) return;
      const id = btn.dataset.crmId;
      if (state.contactedIds.has(id)) state.contactedIds.delete(id);
      else state.contactedIds.add(id);
      renderCRM();
      showToast(`Updated outreach status for ${{id}}`);
    }});

    // Render Procurement Tab
    function renderProcurement() {{
      const urg = document.getElementById('proc-urgency-filter').value;
      const cat = document.getElementById('proc-cat-filter').value;
      const rows = DATA.procurement_list.filter(p =>
        (urg === 'ALL' || p.urgency.startsWith(urg)) &&
        (cat === 'ALL' || p.category === cat)
      );
      document.getElementById('proc-table-body').innerHTML = rows.map(p => {{
        const checked = state.selectedPoSkus.has(p.sku);
        const isCrit = p.urgency.startsWith('Critical');
        return `
        <tr class="hover:bg-slate-50">
          <td class="px-3 py-2 text-center"><input type="checkbox" data-po-sku="${{p.sku}}" class="po-chk h-4 w-4 accent-teal-700" ${{checked ? 'checked' : ''}}></td>
          <td class="px-3 py-2 font-mono text-xs">${{p.sku}}</td>
          <td class="px-3 py-2 font-medium text-slate-900">${{p.product_name}}<div class="text-xs text-slate-500 font-normal">${{p.category}}</div></td>
          <td class="px-3 py-2 text-xs text-slate-700">${{p.supplier_name}} (${{p.lead_time_days}}d)</td>
          <td class="px-3 py-2 text-right tabular-nums">${{p.available_qty}}</td>
          <td class="px-3 py-2 text-right tabular-nums">${{p.reorder_point}}</td>
          <td class="px-3 py-2 text-right font-semibold tabular-nums">${{p.order_qty}}</td>
          <td class="px-3 py-2 text-right font-bold tabular-nums">${{fmtCAD(p.estimated_cost)}}</td>
          <td class="px-3 py-2"><span class="text-xs px-2 py-0.5 rounded font-semibold ${{isCrit ? 'bg-red-100 text-red-800' : 'bg-amber-100 text-amber-800'}}">${{isCrit ? 'Critical' : 'Urgent'}}</span></td>
        </tr>`;
      }}).join('');

      const selected = DATA.procurement_list.filter(p => state.selectedPoSkus.has(p.sku));
      document.getElementById('po-selected-count').textContent = selected.length;
      document.getElementById('po-selected-cost').textContent = fmtCAD(selected.reduce((s, x) => s + x.estimated_cost, 0));
    }}

    document.getElementById('proc-table-body').addEventListener('change', (e) => {{
      const chk = e.target.closest('.po-chk');
      if (!chk) return;
      if (chk.checked) state.selectedPoSkus.add(chk.dataset.poSku);
      else state.selectedPoSkus.delete(chk.dataset.poSku);
      renderProcurement();
    }});

    // Render Admin & Pipeline Tab
    function renderAdmin() {{
      const tables = DATA.data_quality.tables;
      document.getElementById('dq-cards').innerHTML = Object.entries(tables).map(([name, info]) => `
        <div class="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div class="text-xs font-bold uppercase text-slate-500">${{name}}</div>
          <div class="text-lg font-extrabold text-[#1E3A5F] mt-1 tabular-nums">${{fmtInt(info.cleaned_rows)}} clean</div>
          <div class="text-xs text-slate-600">Raw: ${{fmtInt(info.raw_rows)}} (${{info.duplicates_removed || 0}} dups)</div>
        </div>
      `).join('');

      const st = document.getElementById('admin-status-filter').value;
      const rows = state.adminTasks.filter(t => st === 'ALL' || t.status === st);
      document.getElementById('admin-table-body').innerHTML = rows.map(t => `
        <tr class="hover:bg-slate-50">
          <td class="px-3 py-2 font-mono text-xs">${{t.task_id}}</td>
          <td class="px-3 py-2 font-medium text-slate-900">${{t.document_or_task}}</td>
          <td class="px-3 py-2 text-slate-600">${{t.category}}</td>
          <td class="px-3 py-2 text-slate-600">${{t.owner}}</td>
          <td class="px-3 py-2 text-xs tabular-nums">${{t.due_date}}</td>
          <td class="px-3 py-2"><span class="text-xs px-2 py-0.5 rounded font-semibold ${{t.priority === 'Critical' ? 'bg-red-100 text-red-800' : (t.priority === 'High' ? 'bg-amber-100 text-amber-800' : 'bg-slate-100 text-slate-700')}}">${{t.priority}}</span></td>
          <td class="px-3 py-2"><button data-task-id="${{t.task_id}}" class="adm-status-btn text-xs px-2.5 py-1 rounded font-semibold ${{t.status === 'Completed' ? 'bg-emerald-100 text-emerald-800' : 'bg-blue-100 text-blue-800'}}">${{t.status}}</button></td>
        </tr>
      `).join('');
    }}

    document.getElementById('admin-table-body').addEventListener('click', (e) => {{
      const btn = e.target.closest('.adm-status-btn');
      if (!btn) return;
      const t = state.adminTasks.find(x => x.task_id === btn.dataset.taskId);
      if (!t) return;
      t.status = t.status === 'Completed' ? 'In Progress' : 'Completed';
      renderAdmin();
      showToast(`${{t.task_id}} marked ${{t.status}}`);
    }});

    // Filter event listeners
    document.getElementById('sku-search').addEventListener('input', renderTopSkus);
    document.getElementById('sku-cat-filter').addEventListener('change', renderTopSkus);
    document.getElementById('crm-search').addEventListener('input', renderCRM);
    document.getElementById('crm-tier-filter').addEventListener('change', renderCRM);
    document.getElementById('proc-urgency-filter').addEventListener('change', renderProcurement);
    document.getElementById('proc-cat-filter').addEventListener('change', renderProcurement);
    document.getElementById('admin-status-filter').addEventListener('change', renderAdmin);
    document.getElementById('btn-export-crm').addEventListener('click', () => downloadCSV('crm_followup_call_list.csv', DATA.crm_call_list));
    document.getElementById('btn-export-po').addEventListener('click', () => {{
      const selected = DATA.procurement_list.filter(p => state.selectedPoSkus.has(p.sku));
      downloadCSV('procurement_order_this_week.csv', selected);
    }});

    // Charts
    function renderCharts() {{
      const pnl = DATA.monthly_pnl;
      new Chart(document.getElementById('chart-overview-pnl'), {{
        type: 'bar',
        data: {{
          labels: pnl.map(r => r.year_month),
          datasets: [
            {{
              label: 'Net Revenue',
              data: pnl.map(r => r.net_revenue),
              backgroundColor: pnl.map(r => r.record_type === 'Forecast' ? '#D97706' : '#1E3A5F'),
              borderRadius: 4,
              yAxisID: 'y',
            }},
            {{
              label: 'Net Income',
              type: 'line',
              data: pnl.map(r => r.net_income),
              borderColor: '#0F766E',
              backgroundColor: '#0F766E',
              tension: 0.3,
              yAxisID: 'y1',
            }}
          ]
        }},
        options: {{
          responsive: true,
          maintainAspectRatio: false,
          scales: {{
            y: {{ position: 'left', ticks: {{ callback: v => '$' + (v/1000).toFixed(0) + 'K' }} }},
            y1: {{ position: 'right', grid: {{ drawOnChartArea: false }}, ticks: {{ callback: v => '$' + (v/1000).toFixed(0) + 'K' }} }}
          }}
        }}
      }});

      new Chart(document.getElementById('chart-overview-cat'), {{
        type: 'bar',
        data: {{
          labels: DATA.category_performance.map(c => c.category.split(' & ')[0]),
          datasets: [{{
            label: 'Gross Margin %',
            data: DATA.category_performance.map(c => c.gross_margin_pct),
            backgroundColor: DATA.category_performance.map(c => c.gross_margin_pct >= 28 ? '#0F766E' : '#D97706'),
            borderRadius: 4,
          }}]
        }},
        options: {{
          indexAxis: 'y',
          responsive: true,
          maintainAspectRatio: false,
          plugins: {{ legend: {{ display: false }} }},
          scales: {{ x: {{ max: 40, ticks: {{ callback: v => v + '%' }} }} }}
        }}
      }});

      new Chart(document.getElementById('chart-cashflow'), {{
        type: 'line',
        data: {{
          labels: pnl.map(r => r.year_month),
          datasets: [{{
            label: 'Cumulative Cash Flow',
            data: pnl.map(r => r.cumulative_cash_flow),
            borderColor: '#1E3A5F',
            backgroundColor: 'rgba(30, 58, 95, 0.12)',
            fill: true,
            tension: 0.3,
          }}]
        }},
        options: {{
          responsive: true,
          maintainAspectRatio: false,
          scales: {{ y: {{ ticks: {{ callback: v => '$' + (v/1000).toFixed(0) + 'K' }} }} }}
        }}
      }});

      new Chart(document.getElementById('chart-crm-ltv'), {{
        type: 'doughnut',
        data: {{
          labels: DATA.crm_summary.map(s => s.crm_segment),
          datasets: [{{
            data: DATA.crm_summary.map(s => s.total_lifetime_value),
            backgroundColor: ['#0F766E', '#64748B', '#D97706', '#DC2626'],
          }}]
        }},
        options: {{ responsive: true, maintainAspectRatio: false }}
      }});
    }}

    initFilters();
    renderKPIs();
    renderTopSkus();
    renderFinance();
    renderCRM();
    renderProcurement();
    renderAdmin();
    renderCharts();
  </script>
</body>
</html>
"""
    REPO_HTML.write_text(html, encoding="utf-8")
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO_HTML, OUT_HTML)
    print(f"Dashboard written to {REPO_HTML} and {OUT_HTML}")


if __name__ == "__main__":
    main()
