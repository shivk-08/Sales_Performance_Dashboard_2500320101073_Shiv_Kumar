# Test plan and acceptance criteria

| ID | Scenario | Expected result |
|---|---|---|
| T01 | Exact duplicate row | Duplicate flagged and excluded once |
| T02 | Missing required key/date/sales | Row quarantined with reason |
| T03 | Negative sales amount | Flagged as negative_sales; excluded from clean output |
| T04 | Invalid Order Date | Row quarantined |
| T05 | Invalid Ship Date | Row quarantined |
| T06 | Zero/negative quantity | Row quarantined |
| T07 | Region slicer | All connected visuals respond |
| T08 | Date slicer | KPI and trend reflect selected dates |
| T09 | Category slicer | Product/category visuals update |
| T10 | Top 10 products | Names and sales match Oracle ranking |
| T11 | Monthly trend | Monthly totals match Oracle query |
| T12 | Cross-layer reconciliation | Row count exact; sales variance <= 0.1% |

## Reconciliation
Use the same cleaned dataset at each layer. Row count should match exactly between cleaned CSV, Oracle staging, and Power BI view. Total sales variance should be <= 0.1%. Record any intentional rejected rows and reconcile against the clean output, not the raw file.

## Execution record
Fill in test date, tester, actual result, evidence screenshot, and PASS/FAIL for each test before submission.
