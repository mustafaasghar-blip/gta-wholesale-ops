#!/usr/bin/env python3
"""Build formatted, formula-driven Excel workbook (gta_wholesale_analysis.xlsx)."""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries
from PIL import Image
import pypdfium2 as pdfium

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
DATA_JSON = BASE_DIR / "outputs" / "dashboard_data.json"
REPO_XLSX = BASE_DIR / "outputs" / "gta_wholesale_analysis.xlsx"

CONV_ROOT = pathlib.Path.cwd()
OUT_DIR = CONV_ROOT / "artifacts" / "file_generation" / "ttl=63d" / "output"
INTER_DIR = CONV_ROOT / "artifacts" / "file_generation" / "ttl=63d" / "intermediate"
OUT_XLSX = OUT_DIR / "gta_wholesale_analysis.xlsx"

PRIMARY = "1E3A5F"
ACCENT = "0F766E"
ALT_ROW = "F3F6FA"
BORDER_HEX = "CBD5E1"
WHITE = "FFFFFF"
DARK_TEXT = "1E293B"
MUTED_TEXT = "475569"

thin_side = Side(style="thin", color=BORDER_HEX)
med_top = Side(style="thin", color=PRIMARY)
double_bot = Side(style="double", color=PRIMARY)
cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
total_border = Border(top=med_top, bottom=double_bot)

hdr_fill = PatternFill("solid", fgColor=PRIMARY)
sub_fill = PatternFill("solid", fgColor="E2E8F0")
alt_fill = PatternFill("solid", fgColor=ALT_ROW)
card_hdr_fill = PatternFill("solid", fgColor=ACCENT)
card_body_fill = PatternFill("solid", fgColor="F8FAFC")

title_font = Font(name="Calibri", size=15, bold=True, color=WHITE)
sub_font = Font(name="Calibri", size=10, italic=True, color=DARK_TEXT)
hdr_font = Font(name="Calibri", size=10, bold=True, color=WHITE)
bold_font = Font(name="Calibri", size=10, bold=True, color=DARK_TEXT)
reg_font = Font(name="Calibri", size=10, color=DARK_TEXT)
kpi_lbl_font = Font(name="Calibri", size=9, bold=True, color=WHITE)
kpi_val_font = Font(name="Calibri", size=14, bold=True, color=PRIMARY)
kpi_sub_font = Font(name="Calibri", size=9, color=MUTED_TEXT)

STATUS_FILLS = {
    "Completed": PatternFill("solid", fgColor="D1FAE5"),
    "Approved": PatternFill("solid", fgColor="D1FAE5"),
    "In Progress": PatternFill("solid", fgColor="DBEAFE"),
    "Ready to Issue": PatternFill("solid", fgColor="FEF3C7"),
    "Pending Review": PatternFill("solid", fgColor="FEF3C7"),
    "Drafted": PatternFill("solid", fgColor="E0E7FF"),
    "Scheduled": PatternFill("solid", fgColor="F1F5F9"),
    "Pending": PatternFill("solid", fgColor="F1F5F9"),
    "Critical (Below Safety Stock)": PatternFill("solid", fgColor="FEE2E2"),
    "Urgent (Below Reorder Point)": PatternFill("solid", fgColor="FEF3C7"),
    "Dormant": PatternFill("solid", fgColor="FEE2E2"),
    "At-Risk": PatternFill("solid", fgColor="FEF3C7"),
    "Repeat": PatternFill("solid", fgColor="D1FAE5"),
    "One-Time": PatternFill("solid", fgColor="E0E7FF"),
}


def style_merged(ws, rng: str, font=None, fill=None, alignment=None, border=None):
    min_c, min_r, max_c, max_r = range_boundaries(rng)
    for row in ws.iter_rows(min_row=min_r, max_row=max_r, min_col=min_c, max_col=max_c):
        for c in row:
            if font:
                c.font = font
            if fill:
                c.fill = fill
            if alignment:
                c.alignment = alignment
            if border:
                c.border = border


def add_banner(ws, last_col: str, title: str, subtitle: str):
    ws.views.sheetView[0].showGridLines = True
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.merge_cells(f"A1:{last_col}1")
    ws["A1"] = title
    style_merged(ws, f"A1:{last_col}1", font=title_font, fill=hdr_fill,
                 alignment=Alignment(horizontal="left", vertical="center", indent=1))
    ws.row_dimensions[1].height = 28

    ws.merge_cells(f"A2:{last_col}2")
    ws["A2"] = subtitle
    style_merged(ws, f"A2:{last_col}2", font=sub_font, fill=sub_fill,
                 alignment=Alignment(horizontal="left", vertical="center", indent=1))
    ws.row_dimensions[2].height = 20


def autofit(ws, skip_rows=(1, 2)):
    merged_multi = {
        cell.coordinate
        for rng in ws.merged_cells.ranges
        if rng.min_col != rng.max_col
        for row in ws[rng.coord]
        for cell in row
    }
    for col in ws.columns:
        max_len = 0
        for cell in col:
            if cell.row in skip_rows or cell.coordinate in merged_multi:
                continue
            val = str(cell.value) if cell.value is not None else ""
            if not val.startswith("="):
                max_len = max(max_len, len(val))
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 38)


def main() -> None:
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    wb = openpyxl.Workbook()

    # ==================================================================
    # SHEET 1: Executive Summary
    # ==================================================================
    ws1 = wb.active
    ws1.title = "Executive Summary"
    add_banner(
        ws1, "H",
        "MapleLeaf Wholesale Supply Inc. — Operations & Finance Summary",
        f"Greater Toronto Area (GTA) | 12-Month Period: {data['period']} | Snapshot: {data['snapshot_date']}",
    )

    kpis = [
        ("A4:B4", "12-MO NET REVENUE", "A5:B5", "='Monthly P&L'!F17", "$#,##0", "A6:B6", "5,000 Cleaned Orders"),
        ("C4:D4", "GROSS PROFIT & MARGIN", "C5:D5", "='Monthly P&L'!H17", "$#,##0", "C6:D6", "='Monthly P&L'!I17"),
        ("E4:F4", "NET OPERATING INCOME", "E5:F5", "='Monthly P&L'!K17", "$#,##0", "E6:F6", "='Monthly P&L'!L17"),
        ("G4:H4", "WEEKLY REORDER PO EST.", "G5:H5", "='Procurement'!N50", "$#,##0", "G6:H6", "45 SKUs Below Reorder Pt"),
    ]
    for h_rng, h_txt, v_rng, v_val, v_fmt, s_rng, s_val in kpis:
        ws1.merge_cells(h_rng)
        ws1[h_rng.split(":")[0]] = h_txt
        style_merged(ws1, h_rng, font=kpi_lbl_font, fill=card_hdr_fill,
                     alignment=Alignment(horizontal="center", vertical="center"))

        ws1.merge_cells(v_rng)
        c_val = ws1[v_rng.split(":")[0]]
        c_val.value = v_val
        c_val.number_format = v_fmt
        style_merged(ws1, v_rng, font=kpi_val_font, fill=card_body_fill,
                     alignment=Alignment(horizontal="center", vertical="center"))

        ws1.merge_cells(s_rng)
        c_sub = ws1[s_rng.split(":")[0]]
        c_sub.value = s_val
        if "I17" in str(s_val) or "L17" in str(s_val):
            c_sub.number_format = '0.0%" Margin"'
        style_merged(ws1, s_rng, font=kpi_sub_font, fill=card_body_fill,
                     alignment=Alignment(horizontal="center", vertical="center"), border=cell_border)

    ws1.row_dimensions[4].height = 18
    ws1.row_dimensions[5].height = 24
    ws1.row_dimensions[6].height = 18

    # Category Performance Table (Rows 9-15)
    cat_headers = ["Product Category", "Orders", "Units Sold", "Net Revenue", "COGS", "Gross Profit", "Gross Margin %", "Share of Rev"]
    for idx, h in enumerate(cat_headers, 1):
        c = ws1.cell(row=9, column=idx, value=h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal="left" if idx == 1 else "right", vertical="center")
    ws1.row_dimensions[9].height = 22

    cats = data["category_performance"]
    start_r = 10
    for i, cat in enumerate(cats):
        r = start_r + i
        ws1.cell(r, 1, cat["category"])
        ws1.cell(r, 2, cat["orders"]).number_format = "#,##0"
        ws1.cell(r, 3, cat["units_sold"]).number_format = "#,##0"
        ws1.cell(r, 4, cat["net_revenue"]).number_format = "$#,##0.00"
        ws1.cell(r, 5, cat["cogs"]).number_format = "$#,##0.00"
        ws1.cell(r, 6, f"=D{r}-E{r}").number_format = "$#,##0.00"
        ws1.cell(r, 7, f"=F{r}/D{r}").number_format = "0.0%"
        ws1.cell(r, 8, f"=D{r}/$D$15").number_format = "0.0%"
        for col_i in range(1, 9):
            cell = ws1.cell(r, col_i)
            cell.font = reg_font
            cell.border = cell_border
            if r % 2 == 0:
                cell.fill = alt_fill
            cell.alignment = Alignment(horizontal="left" if col_i == 1 else "right", vertical="center")

    tot_r = start_r + len(cats)  # Row 15
    ws1.cell(tot_r, 1, "Total")
    ws1.cell(tot_r, 2, f"=SUM(B{start_r}:B{tot_r-1})").number_format = "#,##0"
    ws1.cell(tot_r, 3, f"=SUM(C{start_r}:C{tot_r-1})").number_format = "#,##0"
    ws1.cell(tot_r, 4, f"=SUM(D{start_r}:D{tot_r-1})").number_format = "$#,##0.00"
    ws1.cell(tot_r, 5, f"=SUM(E{start_r}:E{tot_r-1})").number_format = "$#,##0.00"
    ws1.cell(tot_r, 6, f"=SUM(F{start_r}:F{tot_r-1})").number_format = "$#,##0.00"
    ws1.cell(tot_r, 7, f"=F{tot_r}/D{tot_r}").number_format = "0.0%"
    ws1.cell(tot_r, 8, f"=SUM(H{start_r}:H{tot_r-1})").number_format = "0.0%"
    for col_i in range(1, 9):
        cell = ws1.cell(tot_r, col_i)
        cell.font = bold_font
        cell.border = total_border
        cell.alignment = Alignment(horizontal="left" if col_i == 1 else "right", vertical="center")

    # Chart below table with 2 blank rows (Row 18)
    chart1 = BarChart()
    chart1.type = "col"
    chart1.style = 10
    chart1.title = "Net Revenue vs Gross Profit by Category"
    chart1.y_axis.title = "CAD ($)"
    chart1.width = 20
    chart1.height = 10
    d_ref = Reference(ws1, min_col=4, min_row=9, max_col=4, max_row=tot_r - 1)
    gp_ref = Reference(ws1, min_col=6, min_row=9, max_col=6, max_row=tot_r - 1)
    cat_ref = Reference(ws1, min_col=1, min_row=start_r, max_row=tot_r - 1)
    chart1.add_data(d_ref, titles_from_data=True)
    chart1.add_data(gp_ref, titles_from_data=True)
    chart1.set_categories(cat_ref)
    ws1.add_chart(chart1, "A18")
    ws1.freeze_panes = "A4"
    autofit(ws1, skip_rows=(1, 2, 4, 5, 6))

    # ==================================================================
    # SHEET 2: Monthly P&L
    # ==================================================================
    ws2 = wb.create_sheet("Monthly P&L")
    add_banner(
        ws2, "M",
        "Monthly P&L, Cash-Flow & 3-Month Forecast",
        "12 Actual Months (Dec 2025 – Nov 2026) + 3-Month Trailing-Trend Forecast (Dec 2026 – Feb 2027)",
    )
    pnl_headers = [
        "Month", "Type", "Orders", "Gross Revenue", "Discounts", "Net Revenue",
        "COGS", "Gross Profit", "GM %", "Operating Exp.", "Net Income", "Net Margin %", "Cum. Cash Flow"
    ]
    for idx, h in enumerate(pnl_headers, 1):
        c = ws2.cell(4, idx, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal="center" if idx <= 2 else "right", vertical="center")
    ws2.row_dimensions[4].height = 22

    pnl = data["monthly_pnl"]
    p_start = 5
    for i, row in enumerate(pnl):
        r = p_start + i
        ws2.cell(r, 1, row["year_month"])
        ws2.cell(r, 2, row["record_type"])
        ws2.cell(r, 3, row["order_count"]).number_format = "#,##0"
        ws2.cell(r, 4, row["gross_revenue"]).number_format = "$#,##0.00"
        ws2.cell(r, 5, row["discounts_given"]).number_format = "$#,##0.00"
        ws2.cell(r, 6, f"=D{r}-E{r}").number_format = "$#,##0.00"
        ws2.cell(r, 7, row["cogs"]).number_format = "$#,##0.00"
        ws2.cell(r, 8, f"=F{r}-G{r}").number_format = "$#,##0.00"
        ws2.cell(r, 9, f"=H{r}/F{r}").number_format = "0.0%"
        ws2.cell(r, 10, row["operating_expenses"]).number_format = "$#,##0.00"
        ws2.cell(r, 11, f"=H{r}-J{r}").number_format = "$#,##0.00"
        ws2.cell(r, 12, f"=K{r}/F{r}").number_format = "0.0%"
        ws2.cell(r, 13, f"=K{r}" if i == 0 else f"=M{r-1}+K{r}").number_format = "$#,##0.00"
        for col_i in range(1, 14):
            cell = ws2.cell(r, col_i)
            cell.font = reg_font
            cell.border = cell_border
            if row["record_type"] == "Forecast":
                cell.fill = PatternFill("solid", fgColor="FEF9C3")
            elif r % 2 == 0:
                cell.fill = alt_fill
            cell.alignment = Alignment(horizontal="center" if col_i <= 2 else "right", vertical="center")

    # Row 17: 12-Month Actual Total (rows 5..16)
    # Row 20: 15-Month Total incl. Forecast (rows 5..19)
    act_tot_r = p_start + 12  # 17
    # Wait: Forecast rows are 17, 18, 19 if we put totals at bottom! Let's put totals at row 20 & 21,
    # Wait: KPI cards on Sheet 1 pointed to F17, H17, I17, K17, L17! Let's place 12-Mo Actual Total right after actuals?
    # Better: put all 15 months in rows 5..19, 12-Mo Actual Total in row 20 (using SUMIF or SUM(F5:F16)), and update Sheet 1 refs!
    # Let's update Sheet 1 refs cleanly to row 20!
    ws1["A5"] = "='Monthly P&L'!F20"
    ws1["C5"] = "='Monthly P&L'!H20"
    ws1["C6"] = "='Monthly P&L'!I20"
    ws1["E5"] = "='Monthly P&L'!K20"
    ws1["E6"] = "='Monthly P&L'!L20"

    ws2.cell(20, 1, "12-Mo Actual Total")
    ws2.cell(20, 2, "Actual")
    ws2.cell(20, 3, "=SUM(C5:C16)").number_format = "#,##0"
    for col_i, col_l in [(4, "D"), (5, "E"), (6, "F"), (7, "G"), (8, "H"), (10, "J"), (11, "K")]:
        ws2.cell(20, col_i, f"=SUM({col_l}5:{col_l}16)").number_format = "$#,##0.00"
    ws2.cell(20, 9, "=H20/F20").number_format = "0.0%"
    ws2.cell(20, 12, "=K20/F20").number_format = "0.0%"
    ws2.cell(20, 13, "=M16").number_format = "$#,##0.00"
    for col_i in range(1, 14):
        c = ws2.cell(20, col_i)
        c.font = bold_font
        c.border = total_border
        c.alignment = Alignment(horizontal="center" if col_i <= 2 else "right", vertical="center")

    chart2 = LineChart()
    chart2.title = "Monthly Net Revenue & Net Income Trend (Actual + 3-Mo Forecast)"
    chart2.y_axis.title = "CAD ($)"
    chart2.style = 10
    chart2.width = 24
    chart2.height = 10
    rev_ref = Reference(ws2, min_col=6, min_row=4, max_col=6, max_row=19)
    ni_ref = Reference(ws2, min_col=11, min_row=4, max_col=11, max_row=19)
    m_ref = Reference(ws2, min_col=1, min_row=5, max_row=19)
    chart2.add_data(rev_ref, titles_from_data=True)
    chart2.add_data(ni_ref, titles_from_data=True)
    chart2.set_categories(m_ref)
    ws2.add_chart(chart2, "A23")
    ws2.freeze_panes = "A5"
    autofit(ws2, skip_rows=(1, 2))

    # ==================================================================
    # SHEET 3: Margin Leaks & Top SKUs
    # ==================================================================
    ws3 = wb.create_sheet("Margin Leaks & Top SKUs")
    add_banner(
        ws3, "H",
        "Flagged Margin Leaks & Top 15 Products",
        "Quantified margin erosion drivers and highest-revenue SKUs from SQLite order-line audit",
    )
    leak_hdrs = ["Leak ID", "Category", "Root Cause Issue", "Orders", "Annualized Impact", "Observed Metric", "Recommended Fix"]
    for idx, h in enumerate(leak_hdrs, 1):
        c = ws3.cell(4, idx, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal="right" if idx in (4, 5) else "left", vertical="center")
    ws3.row_dimensions[4].height = 22

    for i, lk in enumerate(data["margin_leaks"]):
        r = 5 + i
        ws3.cell(r, 1, lk["leak_id"])
        ws3.cell(r, 2, lk["category"])
        ws3.cell(r, 3, lk["issue"])
        ws3.cell(r, 4, lk["affected_orders"]).number_format = "#,##0"
        ws3.cell(r, 5, lk["estimated_annual_impact"]).number_format = "$#,##0.00"
        ws3.cell(r, 6, lk["observed_metric"])
        ws3.cell(r, 7, lk["recommended_fix"])
        for col_i in range(1, 8):
            c = ws3.cell(r, col_i)
            c.font = reg_font
            c.border = cell_border
            c.alignment = Alignment(horizontal="right" if col_i in (4, 5) else "left", vertical="center")

    ws3.cell(8, 1, "Total Margin Leak")
    ws3.cell(8, 4, "=SUM(D5:D7)").number_format = "#,##0"
    ws3.cell(8, 5, "=SUM(E5:E7)").number_format = "$#,##0.00"
    for col_i in range(1, 8):
        c = ws3.cell(8, col_i)
        c.font = bold_font
        c.border = total_border
        c.alignment = Alignment(horizontal="right" if col_i in (4, 5) else "left", vertical="center")

    # Top 15 Products starting at Row 11
    sku_hdrs = ["Product ID", "SKU", "Product Name", "Category", "Orders", "Units Sold", "Net Revenue", "Gross Margin %"]
    for idx, h in enumerate(sku_hdrs, 1):
        c = ws3.cell(11, idx, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal="left" if idx <= 4 else "right", vertical="center")
    ws3.row_dimensions[11].height = 22

    for i, p in enumerate(data["top_products"]):
        r = 12 + i
        ws3.cell(r, 1, p["product_id"])
        ws3.cell(r, 2, p["sku"])
        ws3.cell(r, 3, p["product_name"])
        ws3.cell(r, 4, p["category"])
        ws3.cell(r, 5, p["order_count"]).number_format = "#,##0"
        ws3.cell(r, 6, p["units_sold"]).number_format = "#,##0"
        ws3.cell(r, 7, p["net_revenue"]).number_format = "$#,##0.00"
        ws3.cell(r, 8, p["gross_margin_pct"] / 100.0).number_format = "0.0%"
        for col_i in range(1, 9):
            c = ws3.cell(r, col_i)
            c.font = reg_font
            c.border = cell_border
            if r % 2 == 0:
                c.fill = alt_fill
            c.alignment = Alignment(horizontal="left" if col_i <= 4 else "right", vertical="center")

    ws3.cell(27, 1, "Top 15 Total")
    ws3.cell(27, 5, "=SUM(E12:E26)").number_format = "#,##0"
    ws3.cell(27, 6, "=SUM(F12:F26)").number_format = "#,##0"
    ws3.cell(27, 7, "=SUM(G12:G26)").number_format = "$#,##0.00"
    ws3.cell(27, 8, "=AVERAGE(H12:H26)").number_format = "0.0%"
    for col_i in range(1, 9):
        c = ws3.cell(27, col_i)
        c.font = bold_font
        c.border = total_border
        c.alignment = Alignment(horizontal="left" if col_i <= 4 else "right", vertical="center")

    ws3.freeze_panes = "A5"
    autofit(ws3, skip_rows=(1, 2))

    # ==================================================================
    # SHEET 4: CRM Call List
    # ==================================================================
    ws4 = wb.create_sheet("CRM Call List")
    add_banner(
        ws4, "J",
        "CRM Segmentation & Priority Dormant/At-Risk Call List",
        f"300 B2B Accounts Segmented | Top 40 At-Risk (90-179d) & Dormant (180+d) Accounts by Lifetime Value",
    )
    seg_hdrs = ["CRM Segment", "Accounts", "Share %", "Total LTV", "Avg LTV", "Avg Orders"]
    for idx, h in enumerate(seg_hdrs, 1):
        c = ws4.cell(4, idx, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal="center" if idx == 1 else "right", vertical="center")
    ws4.row_dimensions[4].height = 22

    for i, s in enumerate(data["crm_summary"]):
        r = 5 + i
        ws4.cell(r, 1, s["crm_segment"])
        ws4.cell(r, 2, s["customer_count"]).number_format = "#,##0"
        ws4.cell(r, 3, f"=B{r}/$B$9").number_format = "0.0%"
        ws4.cell(r, 4, s["total_lifetime_value"]).number_format = "$#,##0.00"
        ws4.cell(r, 5, f"=D{r}/B{r}").number_format = "$#,##0.00"
        ws4.cell(r, 6, s["avg_orders"]).number_format = "0.0"
        for col_i in range(1, 7):
            c = ws4.cell(r, col_i)
            c.font = reg_font
            c.border = cell_border
            if col_i == 1 and s["crm_segment"] in STATUS_FILLS:
                c.fill = STATUS_FILLS[s["crm_segment"]]
            c.alignment = Alignment(horizontal="center" if col_i == 1 else "right", vertical="center")

    ws4.cell(9, 1, "Total")
    ws4.cell(9, 2, "=SUM(B5:B8)").number_format = "#,##0"
    ws4.cell(9, 3, "=SUM(C5:C8)").number_format = "0.0%"
    ws4.cell(9, 4, "=SUM(D5:D8)").number_format = "$#,##0.00"
    ws4.cell(9, 5, "=D9/B9").number_format = "$#,##0.00"
    ws4.cell(9, 6, "=AVERAGE(F5:F8)").number_format = "0.0"
    for col_i in range(1, 7):
        c = ws4.cell(9, col_i)
        c.font = bold_font
        c.border = total_border
        c.alignment = Alignment(horizontal="center" if col_i == 1 else "right", vertical="center")

    # Side-by-side chart anchored at H4 (spacer col G)
    chart4 = BarChart()
    chart4.type = "col"
    chart4.title = "Lifetime Value by CRM Segment"
    chart4.y_axis.title = "CAD ($)"
    chart4.width = 14
    chart4.height = 8
    c4_data = Reference(ws4, min_col=4, min_row=4, max_row=8)
    c4_cats = Reference(ws4, min_col=1, min_row=5, max_row=8)
    chart4.add_data(c4_data, titles_from_data=True)
    chart4.set_categories(c4_cats)
    chart4.legend = None
    ws4.add_chart(chart4, "H4")

    # Call list starting at Row 21 (below chart clearance: 4 + 16 + 1 = 21)
    call_hdrs = [
        "Rank", "Customer ID", "Company Name", "City", "Contact", "Phone",
        "CRM Tier", "Last Order", "Days Inactive", "Lifetime Value"
    ]
    for idx, h in enumerate(call_hdrs, 1):
        c = ws4.cell(21, idx, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal="center" if idx in (1, 7, 8) else ("right" if idx >= 9 else "left"), vertical="center")
    ws4.row_dimensions[21].height = 22

    for i, c_row in enumerate(data["crm_call_list"]):
        r = 22 + i
        ws4.cell(r, 1, c_row["priority_rank"]).number_format = "#,##0"
        ws4.cell(r, 2, c_row["customer_id"])
        ws4.cell(r, 3, c_row["company_name"])
        ws4.cell(r, 4, c_row["city"])
        ws4.cell(r, 5, c_row["contact_name"])
        ws4.cell(r, 6, c_row["phone"])
        ws4.cell(r, 7, c_row["crm_tier"])
        ws4.cell(r, 8, c_row["last_order_date"])
        ws4.cell(r, 9, c_row["days_since_last_order"]).number_format = "#,##0"
        ws4.cell(r, 10, c_row["lifetime_value"]).number_format = "$#,##0.00"
        for col_i in range(1, 11):
            c = ws4.cell(r, col_i)
            c.font = reg_font
            c.border = cell_border
            if col_i == 7 and c_row["crm_tier"] in STATUS_FILLS:
                c.fill = STATUS_FILLS[c_row["crm_tier"]]
            elif r % 2 == 0:
                c.fill = alt_fill
            c.alignment = Alignment(horizontal="center" if col_i in (1, 7, 8) else ("right" if col_i >= 9 else "left"), vertical="center")

    tot_call_r = 22 + len(data["crm_call_list"])
    ws4.cell(tot_call_r, 1, "Top 40 Total")
    ws4.cell(tot_call_r, 9, f"=AVERAGE(I22:I{tot_call_r-1})").number_format = "0.0"
    ws4.cell(tot_call_r, 10, f"=SUM(J22:J{tot_call_r-1})").number_format = "$#,##0.00"
    for col_i in range(1, 11):
        c = ws4.cell(tot_call_r, col_i)
        c.font = bold_font
        c.border = total_border
        c.alignment = Alignment(horizontal="right" if col_i >= 9 else "left", vertical="center")

    ws4.freeze_panes = "A5"
    autofit(ws4, skip_rows=(1, 2))

    # ==================================================================
    # SHEET 5: Procurement
    # ==================================================================
    ws5 = wb.create_sheet("Procurement")
    add_banner(
        ws5, "O",
        "Weekly Procurement & Reorder Action List",
        "Auto-generated 'Order This Week' list for all SKUs at or below reorder point",
    )
    proc_hdrs = [
        "SKU", "Product Name", "Category", "Supplier", "Lead Time (d)",
        "On Hand", "Allocated", "Available", "Reorder Pt", "Safety Stock",
        "Target Stock", "Order Qty", "Unit Cost", "Est. PO Cost", "Urgency"
    ]
    for idx, h in enumerate(proc_hdrs, 1):
        c = ws5.cell(4, idx, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal="center" if idx == 15 else ("left" if idx <= 4 else "right"), vertical="center")
    ws5.row_dimensions[4].height = 22

    proc_items = data["procurement_list"]
    for i, item in enumerate(proc_items):
        r = 5 + i
        ws5.cell(r, 1, item["sku"])
        ws5.cell(r, 2, item["product_name"])
        ws5.cell(r, 3, item["category"])
        ws5.cell(r, 4, item["supplier_name"])
        ws5.cell(r, 5, item["lead_time_days"]).number_format = "#,##0"
        ws5.cell(r, 6, item["on_hand_qty"]).number_format = "#,##0"
        ws5.cell(r, 7, item["allocated_qty"]).number_format = "#,##0"
        ws5.cell(r, 8, f"=F{r}-G{r}").number_format = "#,##0"
        ws5.cell(r, 9, item["reorder_point"]).number_format = "#,##0"
        ws5.cell(r, 10, item["safety_stock"]).number_format = "#,##0"
        ws5.cell(r, 11, item["target_stock"]).number_format = "#,##0"
        ws5.cell(r, 12, f"=MAX(0,K{r}-H{r})").number_format = "#,##0"
        ws5.cell(r, 13, item["unit_cost"]).number_format = "$#,##0.00"
        ws5.cell(r, 14, f"=L{r}*M{r}").number_format = "$#,##0.00"
        ws5.cell(r, 15, item["urgency"])
        for col_i in range(1, 16):
            c = ws5.cell(r, col_i)
            c.font = reg_font
            c.border = cell_border
            if col_i == 15 and item["urgency"] in STATUS_FILLS:
                c.fill = STATUS_FILLS[item["urgency"]]
            elif r % 2 == 0:
                c.fill = alt_fill
            c.alignment = Alignment(horizontal="center" if col_i == 15 else ("left" if col_i <= 4 else "right"), vertical="center")

    p_tot_r = 5 + len(proc_items)  # Row 50
    ws5.cell(p_tot_r, 1, "Total Weekly PO")
    ws5.cell(p_tot_r, 12, f"=SUM(L5:L{p_tot_r-1})").number_format = "#,##0"
    ws5.cell(p_tot_r, 14, f"=SUM(N5:N{p_tot_r-1})").number_format = "$#,##0.00"
    for col_i in range(1, 16):
        c = ws5.cell(p_tot_r, col_i)
        c.font = bold_font
        c.border = total_border
        c.alignment = Alignment(horizontal="right" if col_i in (12, 14) else "left", vertical="center")

    # Update KPI card ref on Sheet 1 to exact p_tot_r
    ws1["G5"] = f"='Procurement'!N{p_tot_r}"
    ws5.freeze_panes = "A5"
    autofit(ws5, skip_rows=(1, 2))

    # ==================================================================
    # SHEET 6: Admin Tracker
    # ==================================================================
    ws6 = wb.create_sheet("Admin Tracker")
    add_banner(
        ws6, "G",
        "Office Administration & Compliance Tracker",
        "Documents, regulatory filings, operational deadlines, and cross-functional action items",
    )
    adm_hdrs = ["Task ID", "Document / Task", "Category", "Owner", "Due Date", "Priority", "Status"]
    for idx, h in enumerate(adm_hdrs, 1):
        c = ws6.cell(4, idx, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal="center" if idx >= 5 else "left", vertical="center")
    ws6.row_dimensions[4].height = 22

    for i, t in enumerate(data["admin_tracker"]):
        r = 5 + i
        ws6.cell(r, 1, t["task_id"])
        ws6.cell(r, 2, t["document_or_task"])
        ws6.cell(r, 3, t["category"])
        ws6.cell(r, 4, t["owner"])
        ws6.cell(r, 5, t["due_date"])
        ws6.cell(r, 6, t["priority"])
        ws6.cell(r, 7, t["status"])
        for col_i in range(1, 8):
            c = ws6.cell(r, col_i)
            c.font = reg_font
            c.border = cell_border
            if col_i == 7 and t["status"] in STATUS_FILLS:
                c.fill = STATUS_FILLS[t["status"]]
            elif r % 2 == 0:
                c.fill = alt_fill
            c.alignment = Alignment(horizontal="center" if col_i >= 5 else "left", vertical="center")

    ws6.freeze_panes = "A5"
    autofit(ws6, skip_rows=(1, 2))

    # Save workbook
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    INTER_DIR.mkdir(parents=True, exist_ok=True)
    wb.save(str(OUT_XLSX))

    # Recalculate formulas via LibreOffice
    recalc_dir = INTER_DIR / "recalc_tmp"
    recalc_dir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lo_profile_") as lo_profile:
        subprocess.run(
            [
                "libreoffice",
                f"-env:UserInstallation=file://{lo_profile}",
                "--headless", "--nologo", "--nolockcheck", "--norestore",
                "--calc", "--convert-to", "xlsx",
                "--outdir", str(recalc_dir), str(OUT_XLSX),
            ],
            env={**os.environ, "HOME": "/tmp", "TMPDIR": "/tmp"},
            timeout=45,
            check=True,
        )
    shutil.move(str(recalc_dir / OUT_XLSX.name), str(OUT_XLSX))
    shutil.rmtree(recalc_dir, ignore_errors=True)
    shutil.copy2(OUT_XLSX, REPO_XLSX)

    # Validate with bundled validator
    subprocess.run(
        ["python3", str(CONV_ROOT / "skills" / "excel-processing" / "scripts" / "validate_excel.py"), str(OUT_XLSX)],
        check=True,
    )

    # Render PDF & PNG contact sheet for visual critique
    with tempfile.TemporaryDirectory(prefix="lo_profile_") as lo_profile:
        subprocess.run(
            [
                "libreoffice",
                f"-env:UserInstallation=file://{lo_profile}",
                "--headless", "--nologo", "--nolockcheck", "--norestore",
                "--calc", "--convert-to", "pdf",
                "--outdir", str(INTER_DIR), str(OUT_XLSX),
            ],
            env={**os.environ, "HOME": "/tmp", "TMPDIR": "/tmp"},
            timeout=45,
            check=True,
        )
    pdf_path = INTER_DIR / f"{OUT_XLSX.stem}.pdf"
    doc = pdfium.PdfDocument(str(pdf_path))
    tiles = []
    try:
        n_pages = min(len(doc), 15)
        cols = 2 if n_pages <= 4 else 3
        tw = 900 if cols == 2 else 720
        for i in range(n_pages):
            im = doc[i].render(scale=2.0).to_pil().convert("RGB")
            img_path = (INTER_DIR / f"{OUT_XLSX.stem}_page_{i + 1}.png").resolve()
            im.save(str(img_path))
            tiles.append(im.resize((tw, max(1, int(round(im.height * tw / max(1, im.width)))))))
    finally:
        doc.close()

    if len(tiles) >= 2:
        th = max(t.height for t in tiles)
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (tw + 10) + 10, rows * (th + 10) + 10), (64, 64, 64))
        for idx, t in enumerate(tiles):
            sheet.paste(t, (10 + (idx % cols) * (tw + 10), 10 + (idx // cols) * (th + 10)))
        sheet_path = (INTER_DIR / f"{OUT_XLSX.stem}_contact_sheet.png").resolve()
        sheet.save(str(sheet_path))
        print(f"Contact sheet: {sheet_path} ({len(tiles)} pages)")


if __name__ == "__main__":
    main()
