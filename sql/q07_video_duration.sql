
SELECT
    CASE
        WHEN c.duration_sec <= 30 THEN '30s_or_less'
        ELSE 'over_30s'
    END AS duration_group,

    COUNT(*) AS content_count,
    SUM(p.views) AS total_views,
    SUM(p.clicks) AS total_clicks,

    ROUND(
        SUM(p.clicks) / NULLIF(SUM(p.views), 0),
        4
    ) AS ctr,

    SUM(p.orders) AS total_orders,
    SUM(p.revenue) AS total_revenue

FROM content c
JOIN performance p ON c.content_id = p.content_id

WHERE c.format = 'short_video'

GROUP BY duration_group
ORDER BY ctr DESC;
