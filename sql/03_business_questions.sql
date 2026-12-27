-- Zippto Night Owl: 12 Business Questions (SQLite / ANSI-compatible CTEs)
-- Tables used:
--   orders_raw (raw orders.csv)
--   orders_delivered (cleaned delivered non-test orders with IST timestamps & 1:1 refunds joined)
--   store_nights (896 night-enabled store-nights since launch)
--   experiment_assignment (42,000 assigned users)

-- Q1: How many delivered orders are there after cleaning across all 16 weeks?
-- Q1_START
SELECT COUNT(*) AS delivered_orders_all_16_weeks
FROM orders_delivered;
-- Q1_END

-- Q2: What is net GMV (GMV minus refunds) by city since launch, ranked from highest to lowest?
-- Q2_START
SELECT
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS total_refunds,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM orders_delivered
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv DESC;
-- Q2_END

-- Q3: What percentage of orders since launch are night orders?
-- Q3_START
SELECT
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_order_share_pct
FROM orders_delivered
WHERE since_launch = 1;
-- Q3_END

-- Q4: What is the average order value (GMV) of night orders and day orders since launch?
-- Q4_START
SELECT
    day_night,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM orders_delivered
WHERE since_launch = 1
GROUP BY day_night
ORDER BY day_night DESC;
-- Q4_END

-- Q5: What is the on-time delivery percentage for night orders and day orders since launch?
-- Q5_START
SELECT
    day_night,
    SUM(CASE WHEN is_on_time = 1 THEN 1 ELSE 0 END) AS on_time_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN is_on_time = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct
FROM orders_delivered
WHERE since_launch = 1
GROUP BY day_night
ORDER BY day_night DESC;
-- Q5_END

-- Q6: What is contribution margin per order for night and day orders since launch?
-- Q6_START
WITH order_agg AS (
    SELECT
        day_night,
        COUNT(*) AS orders,
        SUM(net_revenue) AS net_revenue,
        SUM(rider_cost_per_order) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost,
        SUM(variable_contribution_margin) AS variable_cm
    FROM orders_delivered
    WHERE since_launch = 1
    GROUP BY day_night
),
fixed_night AS (
    SELECT SUM(night_store_cost) AS total_night_store_cost
    FROM store_nights
)
SELECT
    o.day_night,
    o.orders,
    ROUND(o.net_revenue, 2) AS net_revenue,
    ROUND(o.rider_cost, 2) AS rider_cost,
    ROUND(o.packaging_cost, 2) AS packaging_cost,
    ROUND(CASE WHEN o.day_night = 'Night' THEN f.total_night_store_cost ELSE 0.0 END, 2) AS night_store_cost,
    ROUND(o.variable_cm - CASE WHEN o.day_night = 'Night' THEN f.total_night_store_cost ELSE 0.0 END, 2) AS total_cm,
    ROUND((o.variable_cm - CASE WHEN o.day_night = 'Night' THEN f.total_night_store_cost ELSE 0.0 END) / o.orders, 2) AS cm_per_order
FROM order_agg o
CROSS JOIN fixed_night f
ORDER BY o.day_night DESC;
-- Q6_END

-- Q7: Which city has the most negative contribution margin per night order?
-- Q7_START
WITH city_night_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(variable_contribution_margin) AS variable_cm
    FROM orders_delivered
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY city
),
city_night_costs AS (
    SELECT
        city,
        SUM(night_store_cost) AS night_store_cost
    FROM store_nights
    GROUP BY city
)
SELECT
    o.city,
    o.night_orders,
    ROUND(o.variable_cm, 2) AS variable_cm,
    ROUND(c.night_store_cost, 2) AS night_store_cost,
    ROUND(o.variable_cm - c.night_store_cost, 2) AS total_night_cm,
    ROUND((o.variable_cm - c.night_store_cost) / o.night_orders, 2) AS cm_per_night_order
FROM city_night_orders o
JOIN city_night_costs c ON o.city = c.city
ORDER BY cm_per_night_order ASC;
-- Q7_END

-- Q8: What is the night repeat rate? Of customers with >=1 night order since launch, what % placed >=2?
-- Q8_START
WITH cust_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM orders_delivered
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    COUNT(*) AS total_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM cust_night;
-- Q8_END

-- Q9: What is the refund rate (refunded GMV as % of GMV) for night and day orders since launch?
-- Q9_START
SELECT
    day_night,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
FROM orders_delivered
WHERE since_launch = 1
GROUP BY day_night
ORDER BY day_night DESC;
-- Q9_END

-- Q10: How many duplicate order rows were removed?
-- Q10_START
SELECT
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM orders_raw;
-- Q10_END

-- Q11: How many raw rows contain timestamps in UTC?
-- Q11_START
SELECT
    COUNT(*) AS raw_utc_rows
FROM orders_raw
WHERE created_at LIKE '%Z';
-- Q11_END

-- Q12: Night orders per assigned user in free_delivery vs control since launch, and % lift?
-- Q12_START
WITH user_night_orders AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN orders_delivered o
        ON e.customer_id = o.customer_id
        AND o.since_launch = 1
        AND o.is_night = 1
    GROUP BY e.customer_id, e.experiment_group
),
grp AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        1.0 * SUM(night_orders) / COUNT(*) AS night_orders_per_user
    FROM user_night_orders
    GROUP BY experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(night_orders_per_user, 6) AS night_orders_per_user
FROM grp
ORDER BY experiment_group DESC;
-- Q12_END
