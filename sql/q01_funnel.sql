SELECT
    SUM(views) AS total_views,
    SUM(clicks) AS total_clicks,
    SUM(add_to_cart) AS total_add_to_cart,
    SUM(orders) AS total_orders,
    SUM(revenue) AS total_revenue,

    ROUND(SUM(clicks) / NULLIF(SUM(views), 0), 4) AS ctr,
    ROUND(SUM(add_to_cart) / NULLIF(SUM(clicks), 0), 4) AS cart_rate,
    ROUND(SUM(orders) / NULLIF(SUM(clicks), 0), 4) AS cvr,
    ROUND(SUM(revenue) / NULLIF(SUM(orders), 0), 2) AS aov

FROM performance;