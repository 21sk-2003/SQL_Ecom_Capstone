import sqlite3
import pandas as pd

class QueryEngine:
    def __init__(self, db_path='ecommerce_analytics.db'):
        self.db_path = db_path
        
        # Base query templates with placeholder for filters (Q01-Q11)
        self.queries = {
            'Q01': {
                'title': 'Q01: Order Summary with Customer Details (Foundation)',
                'description': 'Retrieves detailed order details including the customer name, segment, product name, product category, order quantity, total amount, and status.',
                'sql': """
SELECT 
    o.order_id, 
    o.order_date, 
    c.customer_name, 
    c.segment, 
    p.product_name,
    p.category,
    o.quantity,
    ROUND(o.total_amount, 2) AS total_amount, 
    o.status
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE 1=1 {filters}
ORDER BY o.order_date DESC, o.order_id DESC
LIMIT 100;
"""
            },
            'Q02': {
                'title': 'Q02: Active Promotions and Applied Discounts (Foundation)',
                'description': 'Joins orders, customers, products, and promotions to display applied discounts, showing the net amount, calculated discount amount, and promo code details.',
                'sql': """
SELECT 
    o.order_id, 
    o.order_date, 
    c.customer_name,
    c.segment,
    p.category,
    pr.promo_name, 
    pr.discount_percentage,
    ROUND(o.total_amount, 2) AS net_amount,
    ROUND(o.total_amount / (1 - pr.discount_percentage/100.0) * (pr.discount_percentage/100.0), 2) AS discount_amount
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
JOIN promotions pr ON o.promotion_id = pr.promotion_id
WHERE o.promotion_id IS NOT NULL AND o.promotion_id != 0 {filters}
ORDER BY o.order_date DESC
LIMIT 100;
"""
            },
            'Q03': {
                'title': 'Q03: Product Category Volume and Revenue (Foundation)',
                'description': 'Aggregates orders to summarize performance across categories, showing total order count, total units sold, gross revenue, and average product price.',
                'sql': """
SELECT 
    p.category, 
    COUNT(DISTINCT o.order_id) AS total_orders, 
    SUM(o.quantity) AS total_units_sold,
    ROUND(SUM(o.total_amount), 2) AS gross_revenue, 
    ROUND(AVG(p.price), 2) AS avg_product_price
FROM products p
JOIN orders o ON p.product_id = o.product_id
JOIN customers c ON o.customer_id = c.customer_id
WHERE 1=1 {filters}
GROUP BY p.category
ORDER BY gross_revenue DESC;
"""
            },
            'Q04': {
                'title': 'Q04: Shipments Tracking and Delay Analysis (Multi-Table JOIN)',
                'description': 'Combines shipments, orders, customers, and products to evaluate transit time, shipping cost, carrier, and shipment status.',
                'sql': """
SELECT 
    s.shipment_id, 
    o.order_id, 
    c.customer_name, 
    c.segment,
    p.category,
    s.carrier, 
    o.order_date, 
    s.shipment_date, 
    s.delivery_date,
    CAST(JULIANDAY(s.delivery_date) - JULIANDAY(o.order_date) AS INTEGER) AS delivery_days,
    ROUND(s.shipping_cost, 2) AS shipping_cost,
    s.shipment_status
FROM shipments s
JOIN orders o ON s.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE s.delivery_date IS NOT NULL {filters}
ORDER BY delivery_days DESC
LIMIT 100;
"""
            },
            'Q05': {
                'title': 'Q05: Customer Segment Lifecycle Metrics (Multi-Table JOIN)',
                'description': 'Computes high-level aggregated lifecycle performance metrics for each customer segment, including customer counts, total order counts, and total revenue.',
                'sql': """
SELECT 
    c.segment, 
    COUNT(DISTINCT c.customer_id) AS total_customers, 
    COUNT(o.order_id) AS total_orders, 
    ROUND(SUM(o.total_amount), 2) AS total_revenue, 
    ROUND(AVG(o.total_amount), 2) AS avg_order_value
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
LEFT JOIN products p ON o.product_id = p.product_id
WHERE 1=1 {filters}
GROUP BY c.segment
ORDER BY total_revenue DESC;
"""
            },
            'Q06': {
                'title': 'Q06: Product Review Sentiment & Rating Analysis (Multi-Table JOIN)',
                'description': 'Links products, reviews, orders, and customers to summarize average rating scores, total reviews, and corresponding order revenue.',
                'sql': """
SELECT 
    p.product_id, 
    p.product_name, 
    p.category, 
    COUNT(r.review_id) AS total_reviews, 
    ROUND(AVG(r.rating), 2) AS avg_rating,
    ROUND(SUM(o.total_amount), 2) AS total_sales
FROM products p
LEFT JOIN reviews r ON p.product_id = r.product_id
LEFT JOIN orders o ON r.order_id = o.order_id
LEFT JOIN customers c ON o.customer_id = c.customer_id
WHERE 1=1 {filters}
GROUP BY p.product_id, p.product_name, p.category
ORDER BY avg_rating DESC, total_reviews DESC
LIMIT 100;
"""
            },
            'Q07': {
                'title': 'Q07: Running Totals (Cumulative revenue over time) (Advanced Window)',
                'description': 'Calculates cumulative daily revenue over time. Demonstrates running total calculations using window frame specifications.',
                'sql': """
SELECT 
    o.order_date, 
    ROUND(SUM(o.total_amount), 2) AS daily_revenue, 
    ROUND(SUM(SUM(o.total_amount)) OVER (ORDER BY o.order_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS running_total_revenue
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE 1=1 {filters}
GROUP BY o.order_date
ORDER BY o.order_date;
"""
            },
            'Q08': {
                'title': 'Q08: Month-over-Month (MoM) Growth Changes (Advanced Window)',
                'description': 'Aggregates sales by calendar month and calculates month-over-month (MoM) growth changes using LAG window functions.',
                'sql': """
WITH MonthlyRevenue AS (
    SELECT 
        STRFTIME('%Y-%m', o.order_date) AS order_month, 
        SUM(o.total_amount) AS monthly_revenue
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY order_month
)
SELECT 
    order_month, 
    ROUND(monthly_revenue, 2) AS monthly_revenue, 
    ROUND(LAG(monthly_revenue, 1) OVER (ORDER BY order_month), 2) AS prev_month_revenue,
    ROUND(((monthly_revenue - LAG(monthly_revenue, 1) OVER (ORDER BY order_month)) / LAG(monthly_revenue, 1) OVER (ORDER BY order_month)) * 100.0, 2) AS mom_growth_pct
FROM MonthlyRevenue
ORDER BY order_month;
"""
            },
            'Q09': {
                'title': 'Q09: Dense Ranks within Customer Segments (Advanced Window)',
                'description': 'Uses DENSE_RANK to rank customers by total spend partitioned within their specific Customer Segments.',
                'sql': """
WITH CustomerSpend AS (
    SELECT 
        c.customer_id, 
        c.customer_name, 
        c.segment, 
        SUM(o.total_amount) AS total_spend
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id, c.customer_name, c.segment
)
SELECT 
    customer_id, 
    customer_name, 
    segment, 
    ROUND(total_spend, 2) AS total_spend, 
    DENSE_RANK() OVER (PARTITION BY segment ORDER BY total_spend DESC) AS spend_rank_in_segment
FROM CustomerSpend
ORDER BY segment, spend_rank_in_segment;
"""
            },
            'Q10': {
                'title': 'Q10: 3-Month Rolling Category Averages (Advanced Window)',
                'description': 'Calculates the 3-month rolling average of monthly sales by category using window framing clauses.',
                'sql': """
WITH CategoryMonthlySales AS (
    SELECT 
        p.category, 
        STRFTIME('%Y-%m', o.order_date) AS order_month, 
        SUM(o.total_amount) AS monthly_sales
    FROM orders o
    JOIN products p ON o.product_id = p.product_id
    JOIN customers c ON o.customer_id = c.customer_id
    WHERE 1=1 {filters}
    GROUP BY p.category, order_month
)
SELECT 
    category, 
    order_month, 
    ROUND(monthly_sales, 2) AS monthly_sales, 
    ROUND(AVG(monthly_sales) OVER (
        PARTITION BY category 
        ORDER BY order_month 
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_3month_avg
FROM CategoryMonthlySales
ORDER BY category, order_month;
"""
            },
            'Q11': {
                'title': 'Q11: NTILE Spend Quartiles (Advanced Window)',
                'description': 'Classifies the customer population into 4 equal-sized spend quartiles (NTILE(4)) based on total order purchases.',
                'sql': """
WITH CustomerSpend AS (
    SELECT 
        c.customer_id, 
        c.customer_name, 
        c.segment,
        SUM(o.total_amount) AS total_spend
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id, c.customer_name, c.segment
)
SELECT 
    customer_id, 
    customer_name, 
    segment,
    ROUND(total_spend, 2) AS total_spend, 
    NTILE(4) OVER (ORDER BY total_spend DESC) AS spend_quartile
FROM CustomerSpend
ORDER BY total_spend DESC;
"""
            }
        }

        # Base query templates with placeholder for filters (extended for Q12-Q25)
        self.queries.update({
            'Q12': {
                'title': 'Q12: Customer Recency Metrics (R Score)',
                'description': 'Calculates the number of days since the customer\'s last order and divides customers into 5 recency tiles using NTILE(5).',
                'sql': """
WITH Recency AS (
    SELECT 
        c.customer_id, 
        c.customer_name, 
        c.segment, 
        CAST(JULIANDAY('2025-12-31') - JULIANDAY(MAX(o.order_date)) AS INTEGER) AS recency_days
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id, c.customer_name, c.segment
)
SELECT 
    customer_id, 
    customer_name, 
    segment, 
    recency_days, 
    NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score
FROM Recency;
"""
            },
            'Q13': {
                'title': 'Q13: Customer Frequency Metrics (F Score)',
                'description': 'Computes the total order count for each customer and divides them into 5 frequency tiles using NTILE(5).',
                'sql': """
WITH Frequency AS (
    SELECT 
        c.customer_id, 
        c.customer_name, 
        c.segment, 
        COUNT(o.order_id) AS order_count
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id, c.customer_name, c.segment
)
SELECT 
    customer_id, 
    customer_name, 
    segment, 
    order_count, 
    NTILE(5) OVER (ORDER BY order_count ASC) AS f_score
FROM Frequency;
"""
            },
            'Q14': {
                'title': 'Q14: Customer Monetary Metrics (M Score)',
                'description': 'Calculates the total spend for each customer and divides them into 5 monetary tiles using NTILE(5).',
                'sql': """
WITH Monetary AS (
    SELECT 
        c.customer_id, 
        c.customer_name, 
        c.segment, 
        SUM(o.total_amount) AS total_spend
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id, c.customer_name, c.segment
)
SELECT 
    customer_id, 
    customer_name, 
    segment, 
    ROUND(total_spend, 2) AS total_spend, 
    NTILE(5) OVER (ORDER BY total_spend ASC) AS m_score
FROM Monetary;
"""
            },
            'Q15': {
                'title': 'Q15: Combined RFM Segment Matrix',
                'description': 'Chases and chains the R, F, and M scores together to create a 3-digit RFM Score and groups customers into behavioral segments.',
                'sql': """
WITH Recency AS (
    SELECT 
        c.customer_id, 
        c.customer_name, 
        c.segment, 
        CAST(JULIANDAY('2025-12-31') - JULIANDAY(MAX(o.order_date)) AS INTEGER) AS recency_days
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id, c.customer_name, c.segment
),
Frequency AS (
    SELECT 
        c.customer_id, 
        COUNT(o.order_id) AS order_count
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id
),
Monetary AS (
    SELECT 
        c.customer_id, 
        SUM(o.total_amount) AS total_spend
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id
),
RFM_Tiles AS (
    SELECT 
        r.customer_id, 
        r.customer_name, 
        r.segment,
        r.recency_days, 
        f.order_count, 
        m.total_spend,
        NTILE(5) OVER (ORDER BY r.recency_days DESC) AS r_score,
        NTILE(5) OVER (ORDER BY f.order_count ASC) AS f_score,
        NTILE(5) OVER (ORDER BY m.total_spend ASC) AS m_score
    FROM Recency r
    JOIN Frequency f ON r.customer_id = f.customer_id
    JOIN Monetary m ON r.customer_id = m.customer_id
)
SELECT 
    customer_id, 
    customer_name, 
    segment,
    recency_days, 
    order_count, 
    ROUND(total_spend, 2) AS total_spend, 
    r_score, 
    f_score, 
    m_score,
    (r_score * 100 + f_score * 10 + m_score) AS rfm_score,
    CASE 
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'New Customers'
        WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3 THEN 'At-Risk'
        WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2 THEN 'Hibernating'
        WHEN r_score = 3 AND f_score <= 2 THEN 'About to Sleep'
        ELSE 'Need Attention'
    END AS rfm_behavioral_segment
FROM RFM_Tiles
ORDER BY rfm_score DESC;
"""
            },
            'Q16': {
                'title': 'Q16: Customer Signup Cohort Definition',
                'description': 'Defines cohorts based on the customer\'s join month and records initial cohort sizes.',
                'sql': """
SELECT 
    STRFTIME('%Y-%m', c.join_date) AS cohort_month, 
    COUNT(DISTINCT c.customer_id) AS cohort_size
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE 1=1 {filters}
GROUP BY cohort_month
ORDER BY cohort_month;
"""
            },
            'Q17': {
                'title': 'Q17: Cohort Monthly Activity Count',
                'description': 'Tracks the absolute count of active customers ordering in each subsequent month (Month 0 through Month 12) relative to their signup cohort month.',
                'sql': """
WITH CohortUsers AS (
    SELECT 
        DISTINCT c.customer_id, 
        STRFTIME('%Y-%m', c.join_date) AS cohort_month
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
),
UserOrders AS (
    SELECT 
        o.customer_id, 
        STRFTIME('%Y-%m', o.order_date) AS order_month,
        (CAST(STRFTIME('%Y', o.order_date) AS INTEGER) - CAST(STRFTIME('%Y', cu.cohort_month || '-01') AS INTEGER)) * 12 +
        (CAST(STRFTIME('%m', o.order_date) AS INTEGER) - CAST(STRFTIME('%m', cu.cohort_month || '-01') AS INTEGER)) AS period_month
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    JOIN CohortUsers cu ON o.customer_id = cu.customer_id
    WHERE 1=1 {filters}
)
SELECT 
    cu.cohort_month, 
    uo.period_month, 
    COUNT(DISTINCT uo.customer_id) AS active_customers
FROM CohortUsers cu
JOIN UserOrders uo ON cu.customer_id = uo.customer_id
WHERE uo.period_month >= 0 AND uo.period_month <= 12
GROUP BY cu.cohort_month, uo.period_month
ORDER BY cu.cohort_month, uo.period_month;
"""
            },
            'Q18': {
                'title': 'Q18: Cohort Retention Percentage Grid',
                'description': 'Calculates the retention percentage for Month 1 through Month 12 for each signup cohort.',
                'sql': """
WITH CohortSizes AS (
    SELECT 
        STRFTIME('%Y-%m', c.join_date) AS cohort_month, 
        COUNT(DISTINCT c.customer_id) AS cohort_size
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY cohort_month
),
CohortActivity AS (
    SELECT 
        c.customer_id, 
        STRFTIME('%Y-%m', c.join_date) AS cohort_month,
        (CAST(STRFTIME('%Y', o.order_date) AS INTEGER) - CAST(STRFTIME('%Y', c.join_date) AS INTEGER)) * 12 +
        (CAST(STRFTIME('%m', o.order_date) AS INTEGER) - CAST(STRFTIME('%m', c.join_date) AS INTEGER)) AS period_month
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
),
CohortPeriodActivity AS (
    SELECT 
        cohort_month, 
        period_month, 
        COUNT(DISTINCT customer_id) AS active_customers
    FROM CohortActivity
    WHERE period_month >= 0 AND period_month <= 12
    GROUP BY cohort_month, period_month
)
SELECT 
    c.cohort_month, 
    c.cohort_size, 
    a.period_month, 
    a.active_customers,
    ROUND((a.active_customers * 100.0) / c.cohort_size, 2) AS retention_percentage
FROM CohortSizes c
JOIN CohortPeriodActivity a ON c.cohort_month = a.cohort_month
ORDER BY c.cohort_month, a.period_month;
"""
            },
            'Q19': {
                'title': 'Q19: Cohort Retention Heatmap Query',
                'description': 'Identical to Q18 but ordered specifically for a graphical heatmap visualization.',
                'sql': """
WITH CohortSizes AS (
    SELECT 
        STRFTIME('%Y-%m', c.join_date) AS cohort_month, 
        COUNT(DISTINCT c.customer_id) AS cohort_size
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY cohort_month
),
CohortActivity AS (
    SELECT 
        c.customer_id, 
        STRFTIME('%Y-%m', c.join_date) AS cohort_month,
        (CAST(STRFTIME('%Y', o.order_date) AS INTEGER) - CAST(STRFTIME('%Y', c.join_date) AS INTEGER)) * 12 +
        (CAST(STRFTIME('%m', o.order_date) AS INTEGER) - CAST(STRFTIME('%m', c.join_date) AS INTEGER)) AS period_month
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
),
CohortPeriodActivity AS (
    SELECT 
        cohort_month, 
        period_month, 
        COUNT(DISTINCT customer_id) AS active_customers
    FROM CohortActivity
    WHERE period_month >= 0 AND period_month <= 12
    GROUP BY cohort_month, period_month
)
SELECT 
    c.cohort_month, 
    c.cohort_size, 
    a.period_month, 
    a.active_customers,
    ROUND((a.active_customers * 100.0) / c.cohort_size, 2) AS retention_percentage
FROM CohortSizes c
JOIN CohortPeriodActivity a ON c.cohort_month = a.cohort_month
ORDER BY c.cohort_month, a.period_month;
"""
            },
            'Q20': {
                'title': 'Q20: Product Pair Purchases',
                'description': 'Finds pairs of products purchased by the same customer in separate orders.',
                'sql': """
SELECT 
    o.customer_id, 
    o.product_id AS prod1_id, 
    o2.product_id AS prod2_id
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN products p ON o.product_id = p.product_id
JOIN orders o2 ON o.customer_id = o2.customer_id AND o.product_id < o2.product_id
WHERE 1=1 {filters}
LIMIT 100;
"""
            },
            'Q21': {
                'title': 'Q21: Top Cross-Sell Combinations',
                'description': 'Ranks and counts the co-occurrence of product pairs to identify the strongest cross-sell affinities.',
                'sql': """
SELECT 
    p.product_name AS product1, 
    p2.product_name AS product2, 
    p.category AS category1,
    COUNT(*) AS co_purchase_count
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN products p ON o.product_id = p.product_id
JOIN orders o2 ON o.customer_id = o2.customer_id AND o.product_id < o2.product_id
JOIN products p2 ON o2.product_id = p2.product_id
WHERE 1=1 {filters}
GROUP BY product1, product2, category1
ORDER BY co_purchase_count DESC
LIMIT 50;
"""
            },
            'Q22': {
                'title': 'Q22: Product Category Cross-Sell Affinity',
                'description': 'Aggregates product co-occurrences at the category level to show cross-category purchase paths.',
                'sql': """
SELECT 
    p.category AS category1, 
    p2.category AS category2, 
    COUNT(*) AS co_purchase_count
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN products p ON o.product_id = p.product_id
JOIN orders o2 ON o.customer_id = o2.customer_id AND o.product_id < o2.product_id
JOIN products p2 ON o2.product_id = p2.product_id
WHERE 1=1 {filters}
GROUP BY category1, category2
ORDER BY co_purchase_count DESC;
"""
            },
            'Q23': {
                'title': 'Q23: Historical Customer Value Metrics',
                'description': 'Calculates average order value (AOV) and purchase frequency per year for each customer.',
                'sql': """
SELECT 
    c.customer_id, 
    c.customer_name, 
    c.segment, 
    COUNT(o.order_id) AS total_orders, 
    ROUND(SUM(o.total_amount), 2) AS total_spend, 
    ROUND(AVG(o.total_amount), 2) AS avg_order_value,
    CAST(JULIANDAY(MAX(o.order_date)) - JULIANDAY(MIN(o.order_date)) AS INTEGER) AS lifespan_days
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE 1=1 {filters}
GROUP BY c.customer_id, c.customer_name, c.segment;
"""
            },
            'Q24': {
                'title': 'Q24: Churn Probability Proxy',
                'description': 'Computes a proxy churn probability based on customer recency and segment.',
                'sql': """
WITH Recency AS (
    SELECT 
        c.customer_id, 
        c.customer_name, 
        c.segment, 
        CAST(JULIANDAY('2025-12-31') - JULIANDAY(MAX(o.order_date)) AS INTEGER) AS recency_days
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id, c.customer_name, c.segment
)
SELECT 
    customer_id, 
    customer_name, 
    segment, 
    recency_days,
    CASE 
        WHEN recency_days > 365 THEN 0.95
        WHEN recency_days > 180 THEN 0.75
        WHEN recency_days > 90 THEN 0.45
        WHEN recency_days > 30 THEN 0.15
        ELSE 0.05
    END AS churn_probability
FROM Recency;
"""
            },
            'Q25': {
                'title': 'Q25: 12-Month Forward Proxy CLV',
                'description': 'Forecasts the expected customer spend in the next 12 months using decay factors, AOV, and purchase frequency.',
                'sql': """
WITH CustMetrics AS (
    SELECT 
        c.customer_id, 
        c.customer_name, 
        c.segment, 
        COUNT(o.order_id) AS total_orders, 
        SUM(o.total_amount) AS total_spend, 
        CAST(JULIANDAY('2025-12-31') - JULIANDAY(MAX(o.order_date)) AS INTEGER) AS recency_days
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN products p ON o.product_id = p.product_id
    WHERE 1=1 {filters}
    GROUP BY c.customer_id, c.customer_name, c.segment
),
ChurnEst AS (
    SELECT 
        customer_id,
        customer_name,
        segment,
        total_orders,
        total_spend,
        (total_spend * 1.0 / total_orders) AS aov,
        (total_orders / 2.0) AS annual_frequency,
        CASE 
            WHEN recency_days > 365 THEN 0.95
            WHEN recency_days > 180 THEN 0.75
            WHEN recency_days > 90 THEN 0.45
            WHEN recency_days > 30 THEN 0.15
            ELSE 0.05
        END AS churn_prob
    FROM CustMetrics
)
SELECT 
    customer_id, 
    customer_name, 
    segment, 
    ROUND(aov, 2) AS avg_order_value,
    ROUND(annual_frequency, 2) AS annual_purchase_frequency,
    churn_prob AS churn_probability,
    ROUND(aov * annual_frequency * (1.0 - churn_prob) * 0.909, 2) AS predicted_12m_clv
FROM ChurnEst
ORDER BY predicted_12m_clv DESC;
"""
            }
        })

    def _build_filter_clause(self, segments=None, categories=None):
        clauses = []
        
        # Customer segment filter
        if segments:
            if isinstance(segments, str):
                segments = [segments]
            # Convert list of segments to SQL IN safe string
            seg_list = ", ".join([f"'{s}'" for s in segments])
            clauses.append(f"c.segment IN ({seg_list})")
            
        # Product category filter
        if categories:
            if isinstance(categories, str):
                categories = [categories]
            # Convert list of categories to SQL IN safe string
            cat_list = ", ".join([f"'{c}'" for c in categories])
            clauses.append(f"p.category IN ({cat_list})")
            
        if clauses:
            return " AND " + " AND ".join(clauses)
        return ""

    def get_query_sql(self, query_id, segments=None, categories=None):
        if query_id not in self.queries:
            raise ValueError(f"Invalid query ID: {query_id}")
            
        base_sql = self.queries[query_id]['sql']
        filters = self._build_filter_clause(segments, categories)
        return base_sql.replace('{filters}', filters)

    def execute_query(self, query_id, segments=None, categories=None):
        sql = self.get_query_sql(query_id, segments, categories)
        
        conn = sqlite3.connect(self.db_path)
        try:
            df = pd.read_sql_query(sql, conn)
        finally:
            conn.close()
            
        return df

    def get_table_schema(self, table_name):
        conn = sqlite3.connect(self.db_path)
        try:
            df = pd.read_sql_query(f"PRAGMA table_info({table_name});", conn)
        finally:
            conn.close()
        return df
        
    def get_all_tables(self):
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [r[0] for r in cursor.fetchall()]
        finally:
            conn.close()
        return tables
        
    def get_kpis(self):
        # We query the calibrated metrics directly from the DB
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # 1. YoY Growth
            cursor.execute("""
            SELECT 
                SUM(CASE WHEN STRFTIME('%Y', order_date) = '2024' THEN total_amount ELSE 0 END) AS sales_2024,
                SUM(CASE WHEN STRFTIME('%Y', order_date) = '2025' THEN total_amount ELSE 0 END) AS sales_2025
            FROM orders;
            """)
            s24, s25 = cursor.fetchone()
            yoy_growth = ((s25 - s24) / s24) * 100.0 if s24 else 0
            
            # 2. Champion Revenue Share
            cursor.execute("""
            SELECT 
                SUM(CASE WHEN c.segment = 'Champion' THEN o.total_amount ELSE 0 END) AS champ_sales,
                SUM(o.total_amount) AS total_sales
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id;
            """)
            champ_sales, total_sales = cursor.fetchone()
            champ_share = (champ_sales / total_sales) * 100.0 if total_sales else 0
            
            # 3. Avg Repurchase Cycle
            cursor.execute("""
            WITH OrderedOrders AS (
                SELECT 
                    customer_id,
                    order_date,
                    LAG(order_date, 1) OVER (PARTITION BY customer_id ORDER BY order_date) AS prev_date
                FROM orders
            )
            SELECT 
                AVG(JULIANDAY(order_date) - JULIANDAY(prev_date)) AS avg_repurchase_days
            FROM OrderedOrders
            WHERE prev_date IS NOT NULL;
            """)
            avg_gap = cursor.fetchone()[0]
            
            # 4. At-Risk Annual Revenue
            cursor.execute("""
            SELECT 
                SUM(o.total_amount) AS atrisk_sales_2025
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            WHERE c.segment = 'At-Risk' AND STRFTIME('%Y', o.order_date) = '2025';
            """)
            atrisk_sales_2025 = cursor.fetchone()[0]
            
        finally:
            conn.close()
            
        return {
            'yoy_growth': yoy_growth,
            'champion_share': champ_share,
            'avg_repurchase_days': avg_gap,
            'atrisk_revenue': atrisk_sales_2025
        }
