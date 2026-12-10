# Load CSV into Oracle staging

1. Run `01_create_tables.sql`.
2. Run `python python/data_cleaning.py`.
3. In SQL Developer, right-click `STG_SUPERSTORE` → Import Data.
4. Select `data/processed/superstore_clean.csv`.
5. Ensure header row is enabled and map in this exact order:
   `row_id, order_id, order_date, ship_date, ship_mode, customer_id, customer_name, segment, country, city, state, postal_code, region, product_id, category, sub_category, product_name, sales, quantity, discount, profit, order_year, order_month_num, order_month, shipping_days, profit_margin`.
6. Date format: `YYYY-MM-DD`; blank optional values should become NULL.
7. Confirm the import row count, then run `03_build_star_schema.sql`.

For SQL*Loader, see `superstore.ctl`. Depending on local Oracle client version, adjust file paths and date masks.
