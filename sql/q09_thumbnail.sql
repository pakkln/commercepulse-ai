
SELECT
    c.thumbnail_tone,
    COUNT(*) AS content_count,
    SUM(p.views) AS total_views,
    SUM(p.clicks) AS total_clicks,
    SUM(p.orders) AS total_orders,

    ROUND(
        SUM(p.clicks) / NULLIF(SUM(p.views), 0),
        4
    ) AS ctr,

    ROUND(
        SUM(p.orders) / NULLIF(SUM(p.clicks), 0),
        4
    ) AS cvr,

    ROUND(AVG(p.orders), 2) AS avg_orders,
    SUM(p.revenue) AS total_revenue

FROM content c
JOIN performance p ON c.content_id = p.content_id

GROUP BY c.thumbnail_tone
ORDER BY cvr DESC;
