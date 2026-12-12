
SELECT
    v.type AS voucher_type,
    COUNT(*) AS content_count,
    SUM(p.clicks) AS total_clicks,
    SUM(p.orders) AS total_orders,
    SUM(p.voucher_redemptions) AS total_redemptions,

    ROUND(
        SUM(p.orders) / NULLIF(SUM(p.clicks), 0),
        4
    ) AS cvr,

    SUM(p.revenue) AS total_revenue

FROM content c
JOIN products pr ON c.product_id = pr.product_id
JOIN performance p ON c.content_id = p.content_id
JOIN vouchers v ON c.voucher_id = v.voucher_id

WHERE pr.category = 'FMCG'

GROUP BY v.type
ORDER BY cvr DESC;
