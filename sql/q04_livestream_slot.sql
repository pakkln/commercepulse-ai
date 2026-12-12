
SELECT
    CASE
        WHEN c.post_hour BETWEEN 20 AND 22
            THEN 'evening'
        ELSE 'other_hours'
    END AS time_slot,

    COUNT(*) AS content_count,
    SUM(p.views) AS total_views,
    SUM(p.clicks) AS total_clicks,
    SUM(p.orders) AS total_orders,
    ROUND(AVG(p.orders), 2) AS avg_orders,
    SUM(p.revenue) AS total_revenue

FROM content c
JOIN products pr ON c.product_id = pr.product_id
JOIN performance p ON c.content_id = p.content_id

WHERE pr.category = 'FMCG'
    AND c.format = 'livestream'

GROUP BY time_slot
ORDER BY avg_orders DESC;
