SELECT 
    products.category AS category,
    COUNT(DISTINCT(p.content_id)) AS content_counts,
    SUM(p.views) AS total_views,
    SUM(p.clicks) AS total_clicks,
    SUM(p.orders) AS total_orders,
    SUM(p.revenue) AS total_revenue,

    ROUND(SUM(p.clicks) / NULLIF(SUM(p.views),0), 4) AS ctr,
    ROUND(SUM(p.orders) / NULLIF(SUM(p.clicks), 0), 4) AS cvr,
    ROUND(SUM(p.revenue) / NULLIF(SUM(p.orders), 0), 2) AS aov

FROM content
    JOIN products ON content.product_id = products.product_id
    JOIN performance p ON content.content_id = p.content_id
GROUP BY products.category
ORDER BY total_revenue DESC;