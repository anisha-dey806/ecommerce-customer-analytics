# Generated reports

Run `python src/analyze.py` from the repository root to generate:

- `summary_metrics.json` — key project metrics for the README.
- `data_quality_summary.csv` — row counts, duplicates and missingness.
- `monthly_trends.csv` — monthly orders, product revenue and customer counts.
- `category_performance.csv` — category revenue, units and average item price.
- `customer_purchase_frequency.csv` and `customer_segments.csv`.
- `delivery_summary.csv` and `delivery_order_detail.csv`.
- `review_score_distribution.csv` and `reviews_by_delivery_status.csv`.
- `state_performance.csv`.
- `figures/` — high-resolution PNG charts for the README.

All figures and summaries are generated from the locally supplied Olist CSV files.
