# Power BI model and dashboard build guide

## Connect
**Preferred:** Home → Get Data → Oracle database → enter server/service → select `VW_POWERBI_SALES` → Import.
For a local first run, Get Data → Text/CSV → `data/processed/superstore_clean.csv`.

## Model
- Create calculated table using `DateTable_DAX.txt`.
- Mark `Date` as the Date table.
- Relationship: `Date[Date]` (one) → `VW_POWERBI_SALES[ORDER_DATE]` (many), single direction.
- Sort `Date[Month]` by `Date[Month Number]`; use `Date[Year Month]` for chronological monthly charts.
- Add measures from `Measures.dax`. Format sales/profit/AOV as currency, margins and growth as percentage.

## One-page executive dashboard
Top row: 5 KPI cards — Total Sales, Total Orders, Total Customers, Units Sold, Average Order Value.
Middle row:
1. Line chart: Date[Year Month] vs Total Sales.
2. Horizontal bar chart: Product Name vs Total Sales; visual filter Top N = 10 by Total Sales (or use Product Sales Rank).
3. Clustered column chart: Region vs Total Sales and Total Profit.
Bottom row:
1. Donut: Category vs Total Sales.
2. Matrix: Category → Sub-Category with Total Sales, Total Profit, Profit Margin %.
Slicers: Region, Date (Between), Category. Add drill-down hierarchy Category → Sub-Category → Product Name.
Enable Edit interactions so slicers filter all visuals. Add report-page tooltip with Sales, Profit, and Margin.

## Suggested styling
Use a clean white/light canvas, navy titles, one accent colour, consistent currency units, clear labels, and no 3D charts. Add a footer with dataset coverage and last refresh date.

## Validation before publishing
- Compare card Total Sales with Python `clean_sales` and Oracle `SUM(SALES)`.
- Compare Total Orders with distinct `ORDER_ID` count.
- Top 10 product names and values should match Oracle query.
- Monthly line chart should match Oracle monthly aggregation.
- Test Region, Category, and Date slicers individually and together.
- Save the report as `Sales_Performance_Dashboard.pbix`.
