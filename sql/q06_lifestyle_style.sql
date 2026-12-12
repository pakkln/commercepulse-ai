
SELECT
    CASE
        WHEN c.style = 'review' THEN 'review'
        ELSE 'other_styles'
    END AS style_group,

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
JOIN products pr ON c.product_id = pr.product_id
JOIN performance p ON c.content_id = p.content_id

WHERE pr.category = 'Lifestyle'

GROUP BY style_group
ORDER BY ctr DESC;
