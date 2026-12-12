SELECT 
    style As style,
    COUNT(DISTINCT(p.content_id)) AS content_count,
    SUM(clicks) AS total_clicks,
    SUM(orders) AS total_orders,
    ROUND(SUM(orders) / NULLIF(SUM(clicks), 0), 4) AS cvr
FROM content
    JOIN products ON content.product_id = products.product_id
    JOIN performance p ON content.content_id = p.content_id
WHERE products.category = 'Fashion'
GROUP BY style
ORDER BY cvr DESC;