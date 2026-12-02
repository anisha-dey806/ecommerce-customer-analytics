# E-Commerce Customer Analytics

**A reproducible analysis of the Olist Brazilian marketplace dataset, focused on revenue performance, customer value, retention, delivery operations and customer experience.**

**Stack:** Python, Pandas, NumPy, SQL (SQLite), Matplotlib, Power BI-ready CSV model

## Project overview
This project transforms transactional marketplace data into decision-oriented analysis. The Python pipeline validates source tables, builds order-level metrics, segments customers with RFM, measures repeat purchasing and cohort retention, and exports clean tables for further exploration in Power BI.

## Verified project snapshot

| Metric | Result |
|---|---:|
| Orders | 99,441 |
| Unique customers | 96,096 |
| Item revenue (freight excluded) | R$ 13,591,643.70 |
| Freight value | R$ 2,251,909.54 |
| Average delivery time | 12.56 days |
| Late delivery rate | 8.11% |

Metrics are calculated from the supplied Olist files. Delivery metrics use delivered orders; late rate requires both actual and estimated delivery timestamps.

## Analytical scope
- Sales trends: monthly order volume and item revenue.
- Product performance: category revenue and units sold.
- Customer value: RFM scoring using recency, frequency and item-price monetary value.
- Retention: first-purchase cohorts and month-indexed repeat activity.
- Operations: delivery duration and late-delivery classification.
- Customer experience: review score analysis.

## Visual analysis

| Monthly orders | Monthly revenue |
|---|---|
| ![Monthly order volume](reports/figures/monthly_order_volume.png) | ![Monthly revenue](reports/figures/monthly_revenue.png) |

| Category revenue | Customer segments |
|---|---|
| ![Category revenue](reports/figures/top_categories_revenue.png) | ![Customer segments](reports/figures/customer_segments.png) |

| Delivery performance | Review scores |
|---|---|
| ![Delivery performance](reports/figures/delivery_performance.png) | ![Review score distribution](reports/figures/review_score_distribution.png) |

### New customer analytics
| RFM segments | Cohort retention |
|---|---|
| ![RFM customer segments](reports/figures/rfm_segments.png) | ![Cohort retention heatmap](reports/figures/cohort_retention_heatmap.png) |

## Analytical outputs
| Output | Description |
|---|---|
| `reports/rfm_customer_segments.csv` | Customer-level recency, frequency, monetary value, scores and segment |
| `reports/rfm_segment_summary.csv` | Customer counts and average value by RFM segment |
| `reports/cohort_retention.csv` | Cohort size, active customers and retention rate by cohort age |
| `reports/category_sales.csv` | Item revenue and units sold by product category |
| `reports/monthly_trends.csv` | Monthly orders, item revenue and unique customers |
| `reports/summary_metrics.json` | Key run-level metrics |

## Power BI data model
The pipeline exports Power BI-ready CSVs to `powerbi/data/`:
- `fact_orders.csv`: one row per order, including customer key, purchase timestamp, status, revenue, freight, item count and delivery measures.
- `dim_customers.csv`: customer identifiers and geography.
- `dim_date.csv`: daily calendar with year, quarter, month and year-month attributes.

Recommended relationships: `dim_customers[customer_id]` (one) to `fact_orders[customer_id]` (many); relate the date portion of `fact_orders[order_purchase_timestamp]` to `dim_date[date]`. Suggested report pages: Executive Overview, Sales & Products, Customer Segments, Retention Cohorts, Delivery & Reviews.

**The repository provides Power BI-ready data and a model guide, not a completed Power BI .pbix dashboard.**

## SQL analysis
`sql/analysis_queries.sql` includes monthly trends, category ranking with window functions, repeat-customer rate, delivery performance, review score by delivery status, cohort retention using CTEs, and state contribution.

## Repository structure
```text
.
├── data/                 # Downloaded raw CSVs (not committed)
├── powerbi/              # Power BI model guide and generated data
├── reports/              # Generated tables, metrics and figures
├── sql/                  # Reusable analytical SQL
├── src/                  # Reproducible Python pipeline
├── README.md
└── requirements.txt
```

## Setup and execution
1. Install dependencies: `pip install -r requirements.txt`.
2. Download the [Olist Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
3. Place the required CSVs (orders, order items, customers, products, reviews and category translation) in `data/`. Name the orders file `olist_orders_dataset.csv`.
4. Run:
```bash
python src/analyze.py
```
The pipeline writes tables to `reports/`, charts to `reports/figures/`, and Power BI-ready tables to `powerbi/data/`.

## Methodology and limitations
- Item revenue uses item prices and excludes freight unless shown separately.
- Customer identity for repeat purchase and RFM uses `customer_unique_id`, not order-specific `customer_id`.
- Cohorts use each customer's first observed purchase month; retention is descriptive, not causal.
- RFM scores are quintile-based and recalculated from the available dataset. Segment labels are analytical groupings, not externally validated personas.
- The dataset is observational and historical; results should not be interpreted as current marketplace performance.

## Author
**Anisha Dey**  
Data Analytics | Python | SQL | Business Intelligence
