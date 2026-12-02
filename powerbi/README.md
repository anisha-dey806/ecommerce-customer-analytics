# Power BI model guide

The Python pipeline exports three CSV tables to `powerbi/data/`: `fact_orders.csv`, `dim_customers.csv` and `dim_date.csv`.

## Relationships
- `dim_customers[customer_id]` (1) -> `fact_orders[customer_id]` (*).
- Create a date-only column from `fact_orders[order_purchase_timestamp]` and relate it to `dim_date[date]` (1:*).
- Mark `dim_date` as the date table.

## Suggested measures (DAX)
```dax
Total Item Revenue = SUM(fact_orders[item_revenue])
Total Freight = SUM(fact_orders[freight_value])
Orders = DISTINCTCOUNT(fact_orders[order_id])
Average Order Item Value = DIVIDE([Total Item Revenue], [Orders])
Late Orders = CALCULATE([Orders], fact_orders[delivery_status] = "Late")
Late Delivery Rate = DIVIDE([Late Orders], CALCULATE([Orders], fact_orders[delivery_status] <> "Unknown"))
```

## Suggested report pages
1. Executive Overview: revenue, orders, average order item value and monthly trends.
2. Product Performance: category revenue and units.
3. Customer Value: RFM segment distribution and segment monetary value.
4. Retention: cohort heatmap using `reports/cohort_retention.csv`.
5. Delivery & Experience: delivery time, late rate and review outcomes.

This repository provides a Power BI-ready data model and build guide; it does not claim to include a finished binary `.pbix` report.
