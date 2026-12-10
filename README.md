# Sales Performance Dashboard

End-to-end retail analytics project using **Python (Pandas), Oracle SQL, and Power BI**.

## Business objective
Turn retail order-line data into trusted sales, product, customer, and regional insights. The pipeline preserves an auditable cleaning log and reconciles row counts and sales totals across CSV, Oracle, and Power BI.

## Dataset
The project targets the classic **Kaggle Sample Superstore** dataset (`Sample - Superstore.csv`, commonly distributed with 9,994 order-line rows). Its expected fields include Row ID, Order ID, Order Date, Ship Date, Ship Mode, Customer ID, Customer Name, Segment, Country/Region, City, State, Postal Code, Region, Product ID, Category, Sub-Category, Product Name, Sales, Quantity, Discount, and Profit.

- Kaggle dataset page: https://www.kaggle.com/datasets/vivek468/superstore-dataset-final
- Download the CSV and place it at `data/raw/Sample - Superstore.csv`.
- A small **synthetic demo CSV** is included so the code can be tested immediately. It is not the Kaggle source data and must not be used to claim real-world findings.

## Quick start (Windows)
```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements-local.txt
python python/data_cleaning.py
streamlit run streamlit_app.py
```
The script reads the Kaggle file when present; otherwise it uses `data/raw/demo_superstore.csv`. Cleaned output is written to `data/processed/superstore_clean.csv`, rejected records to `data/processed/rejected_rows.csv`, and quality metrics to `outputs/data_quality_report.csv`.

## Vercel deployment

The Vercel deployment is a lightweight dashboard served by the ASGI entry point in `app.py`; the existing Streamlit app remains available for local use. From the Vercel dashboard, import this Git repository and deploy from the repository root. The root route serves `index.html`, and `/api/data` returns the dashboard data. No environment variables or build command are required.

The repository includes a small **synthetic demo dataset** for safe, out-of-the-box deployment. For the dashboard, its seed rows are expanded into clearly labeled synthetic snapshots spanning 2020–2025; these are illustrative, not historical business results. The full cleaned dataset and original Kaggle CSV are intentionally excluded from Vercel deployments by default. To deploy real data, remove `data/processed` from `.vercelignore`, intentionally add `data/processed/superstore_clean.csv` to Git, and redeploy; the endpoint automatically prefers it over the demo file. Do not publish datasets you do not have permission to share.

The web dashboard supports region, category, and year filters, sales/profit/order KPIs, monthly and group breakdowns, a 100-row preview, and CSV export of all filtered rows. The synthetic-data badge makes the demo dataset explicit.

## Oracle setup
1. Create/connect to an Oracle schema in SQL Developer.
2. Run `oracle_sql/01_create_tables.sql`.
3. Import `data/processed/superstore_clean.csv` into `STG_SUPERSTORE` using SQL Developer's Import Data wizard (map columns as listed in `oracle_sql/02_load_instructions.md`). For repeatable command-line loading, adapt `oracle_sql/superstore.ctl` and use SQL*Loader.
4. Run `oracle_sql/03_build_star_schema.sql`.
5. Run `oracle_sql/04_views_and_analysis.sql`.
6. Run `oracle_sql/05_reconciliation.sql` and save the output.

The staging table is deliberately flat to make CSV loading straightforward. The star schema is built from staging after import.

## Power BI setup
1. Get Data → Oracle database; enter your service name and credentials.
2. Load `VW_POWERBI_SALES` from the Oracle schema (or use the cleaned CSV for a local demo).
3. Import `powerbi/DateTable_DAX.txt` as a calculated table and create the relationship described in `powerbi/Model_and_Dashboard_Guide.md`.
4. Add measures from `powerbi/Measures.dax`.
5. Build visuals and slicers using the guide. Save as `powerbi/Sales_Performance_Dashboard.pbix`.

**PBIX note:** a valid `.pbix` is authored and saved by Power BI Desktop. This repository includes the import-ready SQL view, DAX measures, model design, Power Query M starter, and a precise build guide; it does not contain a fabricated/invalid PBIX binary.

## Reconciliation rule
Use the same valid row population in every layer. `Sales` is the line-level amount, not order-level deduplicated revenue. Reconciliation variance:
`ABS(source_sales - target_sales) / NULLIF(ABS(source_sales), 0) * 100`.
Acceptance threshold: <= 0.1%. Investigate differences rather than forcing totals to match.

## Project structure
- `python/` — cleaning and quality report
- `oracle_sql/` — DDL, star-schema build, views, analysis, reconciliation
- `powerbi/` — DAX, Power Query M, model and dashboard guide
- `documentation/` — problem statement, KPI definitions, test plan, insights template
- `data/` — raw input and processed outputs
- `outputs/` — generated data-quality report

## GitHub
Create a repository named `Sales-Performance-Dashboard`, then:
```bash
git init
git add .
git commit -m "Build Sales Performance Dashboard project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/Sales-Performance-Dashboard.git
git push -u origin main
```
Do not commit database passwords, wallet files, or private connection strings.
