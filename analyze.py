"""Reproducible analytics pipeline for the Olist Brazilian e-commerce dataset."""
from pathlib import Path
import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
REPORTS.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)

REQUIRED_FILES = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "product_category_name_translation.csv",
    "olist_order_reviews_dataset.csv",
]

DATE_COLUMNS = [
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_carrier_date", "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

def load_csv(filename):
    path = DATA / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Required file not found: {path}\n"
            "Download the Olist Brazilian E-Commerce dataset from "
            "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce "
            "and place the required CSV files in the data/ folder."
        )
    return pd.read_csv(path)

def save_csv(df, filename):
    df.to_csv(REPORTS / filename, index=False)

def style_axes(ax, title, xlabel=None, ylabel=None):
    ax.set_title(title, fontsize=14, fontweight="bold", pad=14)
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.22)
    ax.set_axisbelow(True)
    sns.despine(ax=ax)

def save_figure(fig, filename):
    fig.tight_layout()
    fig.savefig(FIGURES / filename, dpi=180, bbox_inches="tight")
    plt.close(fig)

def main():
    sns.set_theme(style="whitegrid", context="notebook")
    orders = load_csv("olist_orders_dataset.csv")
    items = load_csv("olist_order_items_dataset.csv")
    customers = load_csv("olist_customers_dataset.csv")
    products = load_csv("olist_products_dataset.csv")
    translations = load_csv("product_category_name_translation.csv")
    reviews = load_csv("olist_order_reviews_dataset.csv")

    # Parse timestamps and report data quality.
    for col in DATE_COLUMNS:
        if col in orders.columns:
            orders[col] = pd.to_datetime(orders[col], errors="coerce")

    quality_rows = []
    tables = {
        "orders": orders, "order_items": items, "customers": customers,
        "products": products, "reviews": reviews, "category_translation": translations
    }
    for name, df in tables.items():
        quality_rows.append({
            "table": name,
            "rows": int(len(df)),
            "columns": int(df.shape[1]),
            "duplicate_rows": int(df.duplicated().sum()),
            "columns_with_missing_values": int(df.isna().any().sum()),
            "missing_cells": int(df.isna().sum().sum())
        })
    save_csv(pd.DataFrame(quality_rows), "data_quality_summary.csv")

    # Join customer identifiers to order facts.
    order_summary = orders.merge(
        customers[["customer_id", "customer_unique_id", "customer_state"]],
        on="customer_id", how="left", validate="many_to_one"
    )

    # Aggregate item facts at order level before joining to avoid fan-out.
    item_by_order = (
        items.groupby("order_id", as_index=False)
        .agg(item_revenue=("price", "sum"),
             freight_revenue=("freight_value", "sum"),
             items_count=("order_item_id", "count"))
    )
    order_summary = order_summary.merge(
        item_by_order, on="order_id", how="left", validate="one_to_one"
    )
    order_summary[["item_revenue", "freight_revenue", "items_count"]] = (
        order_summary[["item_revenue", "freight_revenue", "items_count"]].fillna(0)
    )
    order_summary["order_value_with_freight"] = (
        order_summary["item_revenue"] + order_summary["freight_revenue"]
    )
    order_summary["purchase_month"] = (
        order_summary["order_purchase_timestamp"].dt.to_period("M").astype("string")
    )

    # Monthly order and revenue trends.
    monthly = (
        order_summary.dropna(subset=["purchase_month"])
        .groupby("purchase_month", as_index=False)
        .agg(orders=("order_id", "nunique"),
             item_revenue=("item_revenue", "sum"),
             customers=("customer_unique_id", "nunique"))
    )
    monthly["average_order_value"] = monthly["item_revenue"].div(monthly["orders"].replace(0, pd.NA))
    save_csv(monthly, "monthly_trends.csv")

    # Product categories with English labels.
    product_lookup = products[["product_id", "product_category_name"]].merge(
        translations, on="product_category_name", how="left"
    )
    product_lookup["category"] = (
        product_lookup["product_category_name_english"]
        .fillna(product_lookup["product_category_name"])
        .fillna("Unknown")
    )
    category_items = items.merge(
        product_lookup[["product_id", "category"]],
        on="product_id", how="left", validate="many_to_one"
    )
    category = (
        category_items.groupby("category", as_index=False, dropna=False)
        .agg(item_revenue=("price", "sum"),
             units_sold=("order_item_id", "count"),
             average_item_price=("price", "mean"))
        .sort_values("item_revenue", ascending=False)
    )
    save_csv(category, "category_performance.csv")

    # Customer purchase frequency.
    customer_frequency = (
        order_summary.dropna(subset=["customer_unique_id"])
        .groupby("customer_unique_id", as_index=False)
        .agg(order_count=("order_id", "nunique"),
             lifetime_item_revenue=("item_revenue", "sum"))
    )
    customer_frequency["customer_type"] = customer_frequency["order_count"].gt(1).map(
        {True: "Repeat", False: "One-time"}
    )
    save_csv(customer_frequency, "customer_purchase_frequency.csv")
    customer_segments = (
        customer_frequency.groupby("customer_type", as_index=False)
        .agg(customers=("customer_unique_id", "count"),
             revenue=("lifetime_item_revenue", "sum"))
    )
    customer_segments["customer_share"] = (
        customer_segments["customers"] / customer_segments["customers"].sum()
    )
    save_csv(customer_segments, "customer_segments.csv")

    # Delivery metrics: only rows with both actual and estimated timestamps.
    delivered = order_summary[order_summary["order_status"].eq("delivered")].copy()
    delivered["delivery_days"] = (
        delivered["order_delivered_customer_date"] -
        delivered["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400
    valid_delivery = delivered.dropna(
        subset=["order_delivered_customer_date", "order_estimated_delivery_date"]
    ).copy()
    valid_delivery["delay_days"] = (
        valid_delivery["order_delivered_customer_date"] -
        valid_delivery["order_estimated_delivery_date"]
    ).dt.total_seconds() / 86400
    valid_delivery["delivery_status"] = valid_delivery["delay_days"].gt(0).map(
        {True: "Late", False: "On time or early"}
    )
    delivery_summary = pd.DataFrame([{
        "delivered_orders": int(len(delivered)),
        "orders_with_valid_actual_delivery": int(delivered["delivery_days"].notna().sum()),
        "average_delivery_days": delivered["delivery_days"].mean(),
        "median_delivery_days": delivered["delivery_days"].median(),
        "orders_with_actual_and_estimated_dates": int(len(valid_delivery)),
        "late_orders": int(valid_delivery["delay_days"].gt(0).sum()),
        "late_delivery_rate": valid_delivery["delay_days"].gt(0).mean()
    }])
    save_csv(delivery_summary, "delivery_summary.csv")
    save_csv(valid_delivery[["order_id", "delivery_days", "delay_days", "delivery_status"]],
             "delivery_order_detail.csv")

    # Review score distribution and relationship with delivery timeliness.
    review_scores = reviews.groupby("review_score", as_index=False).agg(
        reviews=("review_id", "count")
    )
    save_csv(review_scores, "review_score_distribution.csv")
    review_order = reviews.groupby("order_id", as_index=False).agg(
        average_review_score=("review_score", "mean")
    )
    delivery_reviews = valid_delivery[["order_id", "delivery_status"]].merge(
        review_order, on="order_id", how="inner"
    )
    review_by_delivery = (
        delivery_reviews.groupby("delivery_status", as_index=False)
        .agg(orders_with_reviews=("order_id", "nunique"),
             average_review_score=("average_review_score", "mean"))
    )
    save_csv(review_by_delivery, "reviews_by_delivery_status.csv")

    # State-level contribution.
    state = (
        order_summary.groupby("customer_state", as_index=False)
        .agg(orders=("order_id", "nunique"),
             customers=("customer_unique_id", "nunique"),
             item_revenue=("item_revenue", "sum"))
        .sort_values("item_revenue", ascending=False)
    )
    save_csv(state, "state_performance.csv")

    # Key metrics for README; values are generated from the real dataset.
    metrics = {
        "orders_in_dataset": int(orders["order_id"].nunique()),
        "unique_customers": int(customer_frequency["customer_unique_id"].nunique()),
        "item_revenue_brl": float(items["price"].sum()),
        "freight_value_brl": float(items["freight_value"].sum()),
        "average_order_value_brl": float(
            order_summary.loc[order_summary["item_revenue"].gt(0), "item_revenue"].sum() /
            order_summary.loc[order_summary["item_revenue"].gt(0), "order_id"].nunique()
        ),
        "repeat_customers": int(customer_frequency["order_count"].gt(1).sum()),
        "repeat_customer_rate": float(customer_frequency["order_count"].gt(1).mean()),
        "average_delivery_days": float(delivered["delivery_days"].mean()),
        "late_delivery_rate": float(valid_delivery["delay_days"].gt(0).mean()),
        "average_review_score": float(reviews["review_score"].mean()),
    }
    (REPORTS / "summary_metrics.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )

    # Charts.
    if not monthly.empty:
        fig, ax = plt.subplots(figsize=(12, 5))
        ax.plot(monthly["purchase_month"], monthly["orders"], marker="o", linewidth=2)
        style_axes(ax, "Monthly Order Volume", "Purchase month", "Unique orders")
        ax.tick_params(axis="x", rotation=55)
        save_figure(fig, "monthly_order_volume.png")

        fig, ax = plt.subplots(figsize=(12, 5))
        ax.plot(monthly["purchase_month"], monthly["item_revenue"], marker="o", linewidth=2)
        style_axes(ax, "Monthly Product Revenue", "Purchase month", "Revenue (R$)")
        ax.tick_params(axis="x", rotation=55)
        save_figure(fig, "monthly_revenue.png")

    top_rev = category.head(10).sort_values("item_revenue")
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.barh(top_rev["category"], top_rev["item_revenue"])
    style_axes(ax, "Top 10 Categories by Product Revenue", "Revenue (R$)", "Category")
    save_figure(fig, "top_categories_revenue.png")

    top_units = category.nlargest(10, "units_sold").sort_values("units_sold")
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.barh(top_units["category"], top_units["units_sold"])
    style_axes(ax, "Top 10 Categories by Units Sold", "Units sold", "Category")
    save_figure(fig, "top_categories_units.png")

    fig, ax = plt.subplots(figsize=(8, 6))
    if not customer_segments.empty:
        ax.pie(customer_segments["customers"], labels=customer_segments["customer_type"],
               autopct="%1.1f%%", startangle=90, wedgeprops={"width": 0.42})
    ax.set_title("One-time vs Repeat Customers", fontsize=14, fontweight="bold")
    save_figure(fig, "customer_segments.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    if not valid_delivery.empty:
        counts = valid_delivery["delivery_status"].value_counts()
        ax.bar(counts.index, counts.values)
    style_axes(ax, "Delivery Performance", "Delivery status", "Orders")
    save_figure(fig, "delivery_performance.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(review_scores["review_score"].astype(str), review_scores["reviews"])
    style_axes(ax, "Customer Review Score Distribution", "Review score", "Number of reviews")
    save_figure(fig, "review_score_distribution.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    if not delivery_reviews.empty:
        sns.boxplot(data=delivery_reviews, x="delivery_status",
                    y="average_review_score", ax=ax)
    style_axes(ax, "Review Scores by Delivery Timeliness",
               "Delivery status", "Average review score")
    save_figure(fig, "reviews_by_delivery_status.png")

    top_states = state.head(10).sort_values("item_revenue")
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(top_states["customer_state"], top_states["item_revenue"])
    style_axes(ax, "Top 10 States by Product Revenue", "Revenue (R$)", "Customer state")
    save_figure(fig, "state_revenue.png")

    print("Analysis complete.")
    print(f"Reports: {REPORTS}")
    print(f"Charts: {FIGURES}")
    print(json.dumps(metrics, indent=2))

if __name__ == "__main__":
    main()
