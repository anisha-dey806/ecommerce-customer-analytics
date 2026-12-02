-- E-Commerce Customer Analytics | SQLite
-- Import the Olist CSV files as tables using the exact table names below.
-- Currency values are Brazilian Real (R$). Revenue below means item price,
-- excluding freight, unless explicitly stated otherwise.

-- 1. Monthly order volume
SELECT strftime('%Y-%m', order_purchase_timestamp) AS purchase_month,
       COUNT(DISTINCT order_id) AS order_count
FROM olist_orders_dataset
WHERE order_purchase_timestamp IS NOT NULL
GROUP BY purchase_month
ORDER BY purchase_month;

-- 2. Monthly product revenue
SELECT strftime('%Y-%m', o.order_purchase_timestamp) AS purchase_month,
       ROUND(SUM(i.price), 2) AS item_revenue
FROM olist_orders_dataset o
JOIN olist_order_items_dataset i ON i.order_id = o.order_id
WHERE o.order_purchase_timestamp IS NOT NULL
GROUP BY purchase_month
ORDER BY purchase_month;

-- 3. Revenue and units sold by English product category
SELECT COALESCE(t.product_category_name_english, p.product_category_name, 'Unknown') AS category,
       ROUND(SUM(i.price), 2) AS item_revenue,
       COUNT(*) AS units_sold,
       ROUND(AVG(i.price), 2) AS average_item_price
FROM olist_order_items_dataset i
JOIN olist_products_dataset p ON p.product_id = i.product_id
LEFT JOIN product_category_name_translation t
       ON t.product_category_name = p.product_category_name
GROUP BY category
ORDER BY item_revenue DESC;

-- 4. Average order value (item revenue; freight excluded)
WITH order_values AS (
    SELECT order_id, SUM(price) AS item_revenue
    FROM olist_order_items_dataset
    GROUP BY order_id
)
SELECT ROUND(AVG(item_revenue), 2) AS average_order_value
FROM order_values;

-- 5. One-time and repeat customers
WITH customer_order_counts AS (
    SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS order_count
    FROM olist_orders_dataset o
    JOIN olist_customers_dataset c ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)
SELECT CASE WHEN order_count > 1 THEN 'Repeat' ELSE 'One-time' END AS customer_type,
       COUNT(*) AS customers
FROM customer_order_counts
GROUP BY customer_type;

-- 6. Delivery duration and late-delivery rate (delivered orders only)
SELECT COUNT(*) AS delivered_orders,
       ROUND(AVG(julianday(order_delivered_customer_date) -
                 julianday(order_purchase_timestamp)), 2) AS average_delivery_days,
       ROUND(AVG(CASE
           WHEN order_delivered_customer_date IS NULL
             OR order_estimated_delivery_date IS NULL THEN NULL
           WHEN order_delivered_customer_date > order_estimated_delivery_date THEN 1.0
           ELSE 0.0 END), 4) AS late_delivery_rate
FROM olist_orders_dataset
WHERE order_status = 'delivered';

-- 7. Average review score by delivery timeliness
WITH delivery AS (
    SELECT order_id,
           CASE
             WHEN order_delivered_customer_date IS NULL
               OR order_estimated_delivery_date IS NULL THEN 'Unknown'
             WHEN order_delivered_customer_date > order_estimated_delivery_date THEN 'Late'
             ELSE 'On time or early'
           END AS delivery_status
    FROM olist_orders_dataset
),
review_per_order AS (
    SELECT order_id, AVG(review_score) AS average_review_score
    FROM olist_order_reviews_dataset
    GROUP BY order_id
)
SELECT d.delivery_status, COUNT(*) AS orders_with_review,
       ROUND(AVG(r.average_review_score), 2) AS average_review_score
FROM delivery d
JOIN review_per_order r ON r.order_id = d.order_id
GROUP BY d.delivery_status
ORDER BY d.delivery_status;

-- 8. Customer-state contribution
SELECT c.customer_state,
       COUNT(DISTINCT o.order_id) AS order_count,
       COUNT(DISTINCT c.customer_unique_id) AS unique_customers
FROM olist_orders_dataset o
JOIN olist_customers_dataset c ON c.customer_id = o.customer_id
GROUP BY c.customer_state
ORDER BY order_count DESC;
