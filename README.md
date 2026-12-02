# E-Commerce Customer Analytics

An end-to-end analytics project built using the **Brazilian Olist e-commerce dataset**. The project explores sales performance, customer purchasing behaviour, delivery operations, and customer retention using Python, SQL, and a Power BI-ready data model.

## Project objectives

- Measure revenue, order volume, and average order value.
- Identify high-performing product categories and customer states.
- Analyse repeat purchasing and customer value using RFM segmentation.
- Evaluate delivery performance and late-delivery patterns.
- Measure customer retention through monthly cohort analysis.
- Prepare clean analytical tables for a Power BI dashboard.

## Tools and technologies

- **Python:** pandas, NumPy, Matplotlib
- **SQL:** SQLite, CTEs, aggregations, window functions
- **Power BI:** model guide, exported fact and dimension tables
- **Dataset:** Olist Brazilian E-Commerce Public Dataset

## Repository structure

```text
ecommerce-customer-analytics/
├── data/                  # Source Olist CSV files (not committed)
├── powerbi/
│   ├── data/              # Generated Power BI CSV tables
│   └── README.md          # Data model and dashboard guide
├── reports/
│   ├── figures/           # Generated charts
│   ├── summary_metrics.json
│   ├── monthly_trends.csv
│   ├── category_sales.csv
│   ├── rfm_customer_segments.csv
│   ├── rfm_segment_summary.csv
│   └── cohort_retention.csv
├── sql/
│   └── analysis_queries.sql
├── src/
│   └── analyze.py
├── requirements.txt
└── README.md
```

## Analysis and visualisations

### Sales and product performance

The analysis produces monthly revenue and order trends, along with category-level revenue and units sold.

![Monthly revenue](reports/figures/monthly_revenue.png)

![Monthly order volume](reports/figures/monthly_order_volume.png)

![Revenue by product category](reports/figures/top_categories_revenue.png)

### Customer and delivery analysis

The project includes customer segmentation, delivery performance, review-score analysis, and state-level revenue comparisons.

![Customer segments](reports/figures/customer_segments.png)

![Delivery performance](reports/figures/delivery_performance.png)

![Review score distribution](reports/figures/review_score_distribution.png)

![Reviews by delivery status](reports/figures/reviews_by_delivery_status.png)

![Revenue by state](reports/figures/state_revenue.png)

## Advanced analytics

### RFM customer segmentation

Customers are evaluated using:
- **Recency:** days since the customer's most recent purchase.
- **Frequency:** number of distinct orders.
- **Monetary:** total item value, excluding freight.

The pipeline assigns customer groups such as Champions, Loyal customers, At risk, Potential loyalists, and Others.

### Cohort retention

Customers are grouped by their first observed purchase month. Retention is calculated by tracking each cohort's activity in subsequent months.

## SQL analysis

The SQL script includes queries for:
1. Monthly revenue and order trends.
2. Category revenue and unit ranking using a window function.
3. Repeat-purchase rate.
4. Delivery time and late-delivery rate.
5. Review scores by delivery status.
6. Monthly cohort retention using CTEs.
7. Customer-state contribution.

## Run the project

1. Clone this repository.
2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Download the Olist dataset and place the required CSV files inside the `data/` directory. The analysis script requires:
   - `olist_orders_dataset.csv`
   - `olist_order_items_dataset.csv`
   - `olist_customers_dataset.csv`
   - `olist_products_dataset.csv`
   - `product_category_name_translation.csv`

4. Run the analysis:

   ```bash
   python src/analyze.py
   ```

The script generates analytical CSV files and summary metrics in `reports/`, charts in `reports/figures/`, and Power BI tables in `powerbi/data/`.

## Power BI

See [powerbi/README.md](powerbi/README.md) for the suggested relationships, DAX measures, and dashboard page layout. The repository provides Power BI-ready data exports and a build guide; it does **not** currently contain a finished `.pbix` dashboard file.


## Customer value and retention (advanced analysis)

The reproducible Python pipeline also calculates RFM scores for **96,096 unique customers**, grouping them into five actionable segments.

![RFM customer segments](reports/figures/rfm_segments.svg)

| Segment | Customers |
|---|---:|
| Loyal customers | 31,740 |
| Potential loyalists | 23,049 |
| At risk | 23,113 |
| Others | 11,496 |
| Champions | 6,698 |

The pipeline also calculates monthly cohort retention and exports the cohort table when run. See `reports/rfm_segment_summary.csv` for the segment-level summary.

## Reproduce the analysis

Install dependencies with `pip install -r requirements.txt`, place the five required Olist source CSV files in `data/`, then run:

```bash
python src/analyze.py
```

This regenerates the RFM customer-level file, cohort retention table, category and monthly summaries, visualisations, and Power BI-ready fact/dimension tables. Generated detailed datasets are reproducible outputs and are not all stored in Git to keep the repository lightweight.

## Notes

- Source dataset files are not included in this repository; download them separately from the Olist dataset source.
- Revenue refers to item prices and excludes freight unless stated otherwise.
- RFM and cohort outputs are generated when the Python pipeline is run.
