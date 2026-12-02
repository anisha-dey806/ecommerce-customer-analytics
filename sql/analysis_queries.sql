-- Olist E-commerce Analytics | SQLite
-- Import source CSVs as tables using original filenames without .csv.

-- 1. Monthly revenue and order trend
SELECT strftime('%Y-%m',o.order_purchase_timestamp) year_month,
 COUNT(DISTINCT o.order_id) orders, ROUND(SUM(i.price),2) item_revenue_brl
FROM olist_orders_dataset o JOIN olist_order_items_dataset i USING(order_id)
GROUP BY 1 ORDER BY 1;

-- 2. Category revenue and units, ranked with a window function
WITH category_sales AS (
 SELECT COALESCE(t.product_category_name_english,p.product_category_name,'Unknown') category,
 SUM(i.price) revenue_brl, COUNT(*) units_sold
 FROM olist_order_items_dataset i JOIN olist_products_dataset p USING(product_id)
 LEFT JOIN product_category_name_translation t USING(product_category_name)
 GROUP BY 1
)
SELECT category, ROUND(revenue_brl,2) revenue_brl, units_sold,
 DENSE_RANK() OVER(ORDER BY revenue_brl DESC) revenue_rank
FROM category_sales ORDER BY revenue_rank;

-- 3. Repeat purchase rate by customer_unique_id
WITH customer_orders AS (
 SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) order_count
 FROM olist_orders_dataset o JOIN olist_customers_dataset c USING(customer_id)
 GROUP BY c.customer_unique_id
)
SELECT COUNT(*) customers, SUM(CASE WHEN order_count>1 THEN 1 ELSE 0 END) repeat_customers,
 ROUND(1.0*SUM(CASE WHEN order_count>1 THEN 1 ELSE 0 END)/COUNT(*),4) repeat_rate
FROM customer_orders;

-- 4. Delivery time and late-delivery rate
SELECT ROUND(AVG(julianday(order_delivered_customer_date)-julianday(order_purchase_timestamp)),2) avg_delivery_days,
 AVG(CASE WHEN order_delivered_customer_date>order_estimated_delivery_date THEN 1.0
 WHEN order_delivered_customer_date IS NOT NULL AND order_estimated_delivery_date IS NOT NULL THEN 0.0 END) late_rate
FROM olist_orders_dataset WHERE order_status='delivered';

-- 5. Average review by delivery status; reviews aggregated to order level first
WITH delivery AS (
 SELECT order_id, CASE WHEN order_delivered_customer_date>order_estimated_delivery_date THEN 'Late'
 WHEN order_delivered_customer_date IS NOT NULL AND order_estimated_delivery_date IS NOT NULL THEN 'On time or early'
 ELSE 'Unknown' END delivery_status FROM olist_orders_dataset
), review_order AS (
 SELECT order_id, AVG(review_score) avg_review FROM olist_order_reviews_dataset GROUP BY order_id
)
SELECT d.delivery_status, COUNT(*) reviewed_orders, ROUND(AVG(r.avg_review),2) avg_review_score
FROM delivery d JOIN review_order r USING(order_id) GROUP BY d.delivery_status;

-- 6. Monthly cohort retention using first observed purchase month
WITH customer_month AS (
 SELECT DISTINCT c.customer_unique_id, strftime('%Y-%m',o.order_purchase_timestamp) order_month
 FROM olist_orders_dataset o JOIN olist_customers_dataset c USING(customer_id)
 WHERE o.order_purchase_timestamp IS NOT NULL
), cohort AS (
 SELECT customer_unique_id, MIN(order_month) cohort_month FROM customer_month GROUP BY customer_unique_id
), activity AS (
 SELECT m.customer_unique_id,c.cohort_month,m.order_month,
 (CAST(substr(m.order_month,1,4) AS INT)-CAST(substr(c.cohort_month,1,4) AS INT))*12+
 CAST(substr(m.order_month,6,2) AS INT)-CAST(substr(c.cohort_month,6,2) AS INT)+1 cohort_index
 FROM customer_month m JOIN cohort c USING(customer_unique_id)
), cohort_size AS (
 SELECT cohort_month,COUNT(*) cohort_customers FROM cohort GROUP BY cohort_month
)
SELECT a.cohort_month,a.cohort_index,COUNT(DISTINCT a.customer_unique_id) active_customers,
 ROUND(1.0*COUNT(DISTINCT a.customer_unique_id)/s.cohort_customers,4) retention_rate
FROM activity a JOIN cohort_size s USING(cohort_month)
GROUP BY 1,2,s.cohort_customers ORDER BY 1,2;

-- 7. Customer-state contribution
SELECT c.customer_state,COUNT(DISTINCT o.order_id) orders,
 COUNT(DISTINCT c.customer_unique_id) customers,ROUND(SUM(i.price),2) item_revenue_brl
FROM olist_orders_dataset o JOIN olist_customers_dataset c USING(customer_id)
LEFT JOIN olist_order_items_dataset i USING(order_id)
GROUP BY c.customer_state ORDER BY item_revenue_brl DESC;
