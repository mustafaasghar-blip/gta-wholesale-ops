# GTA Wholesale Operations Dashboard

A portfolio project I built to practice data analysis, SQL, and reporting.
The company (MapleLeaf Wholesale Supply) and all the data are simulated —
I generated a year of orders, customers, inventory, and expenses for a
fictional GTA wholesale supplier, then built the reporting on top of it
the way I would for a real small business.

**Live dashboard:** open `index.html`, or see the GitHub Pages link on
this repo.

## What's in here

- `scripts/01_generate_raw_data.py` — generates the raw dataset
  (~5,000 orders, 200 products, 300 customers, 18 suppliers). I added
  some realistic mess on purpose: duplicate rows, missing costs, mixed
  date formats, inconsistent city names.
- `scripts/02_clean_and_load_sqlite.py` — cleans that up and loads it
  into a SQLite database (`db/gta_wholesale.db`). Schema and example
  queries are in `sql/`.
- `scripts/03_run_analytics.py` — the actual analysis. Outputs land in
  `outputs/` as CSVs:
  - monthly P&L with a 3-month forecast
  - margin leaks (where discounting/freight is eating profit)
  - customer segments (repeat, one-time, at-risk, dormant) and a
    follow-up call list — similar to the dormant account work I do
    at my day job
  - a weekly reorder list based on stock levels and supplier lead times
  - a simple office admin tracker
- `scripts/04_build_excel_workbook.py` — builds the Excel version
  (`outputs/gta_wholesale_analysis.xlsx`) for people who'd rather work
  in a spreadsheet.
- `scripts/05_build_pdf_report.py` — builds the findings report PDF.
- `scripts/06_build_dashboard.py` — builds the dashboard page
  (`index.html`).

## A few findings from the sample data

- $4.86M net revenue over 12 months, 29.6% gross margin, 11.8% net margin
- About $211K/year in margin leaks, mostly from discounting over 15%
  in foodservice supplies
- 147 at-risk/dormant customers worth ~$769K in past business
- 45 products at or below reorder point in the final week

Since the data is simulated, the numbers themselves don't mean much —
the point was building the pipeline that produces them.

## Running it

Python 3.10+, no extra packages needed for the core pipeline:

```bash
python3 scripts/01_generate_raw_data.py
python3 scripts/02_clean_and_load_sqlite.py
python3 scripts/03_run_analytics.py
python3 scripts/06_build_dashboard.py
```

## Things I'd improve

- The forecast is just a trailing 3-month trend — a seasonal model
  would be better given the monthly swings.
- Customer segmentation is rule-based (days since last order). RFM
  scoring would be a good next step.
- No tests yet. The cleaning script especially should have a few.
