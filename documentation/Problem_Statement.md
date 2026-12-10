# Problem Statement and Scope

## Problem
Retail teams need a reliable view of sales, order volume, product contribution, customer activity, and regional performance. Raw order-line files can contain missing values, duplicate rows, malformed dates, and invalid numeric values, making manual reporting slow and error-prone.

## Objective
Build a repeatable analytics pipeline that cleans retail transactions in Python, stores them in Oracle using a star schema, and exposes a Power BI dashboard for business users.

## Scope
- Ingest Kaggle Sample Superstore CSV.
- Profile, clean, validate, and log rejected records.
- Model customer, product, geography, date, and sales facts in Oracle.
- Query KPIs, monthly trends, top products, and regional performance.
- Build an interactive Power BI report with at least five KPI cards and three slicers.
- Reconcile row counts and sales totals across all layers.

## Grain
One row in the source represents one product line on an order. Sales is summed at this line-item grain; do not deduplicate by Order ID when summing Sales.

## Out of scope
Live e-commerce integration, inventory replenishment, forecasting, and automated cloud refresh.
