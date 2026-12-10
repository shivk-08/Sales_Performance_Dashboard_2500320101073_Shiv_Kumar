# KPI definitions

| KPI | Definition | Calculation |
|---|---|---|
| Total Sales | Sum of line-item sales value | SUM(Sales) |
| Total Profit | Sum of line-item profit/loss | SUM(Profit) |
| Total Orders | Unique order count | DISTINCTCOUNT(Order ID) |
| Total Customers | Unique customer count | DISTINCTCOUNT(Customer ID) |
| Units Sold | Total units across lines | SUM(Quantity) |
| Average Order Value | Sales per unique order | Total Sales / Total Orders |
| Profit Margin | Profit as share of sales | Total Profit / Total Sales |
| Average Discount | Mean line discount | AVERAGE(Discount) |
| MoM Sales Growth | Change from previous month | (Current - Previous) / Previous |
| YoY Sales Growth | Change from same period prior year | (Current - Prior Year) / Prior Year |

Use the same date range and row population when comparing KPI results across tools. AOV is not average line sales.
