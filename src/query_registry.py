
QUERY_REGISTRY = {
    "q01_funnel": {
        "category": "All",
        "segment_column": None,
        "metrics": {}
    },
    "q02_category": {
        "category": "All",
        "segment_column": "category",
        "metrics": {
            "CTR": "ctr",
            "CVR": "cvr",
            "orders": "total_orders",
            "revenue": "total_revenue"
        }
    },
    "q03_fashion_style": {
        "category": "Fashion",
        "segment_column": "style",
        "metrics": {
            "CVR": "cvr",
            "orders": "total_orders"
        }
    },
    "q04_livestream_slot": {
        "category": "FMCG",
        "segment_column": "time_slot",
        "metrics": {
            "orders": "avg_orders",
            "revenue": "total_revenue"
        }
    },
    "q05_voucher": {
        "category": "FMCG",
        "segment_column": "voucher_type",
        "metrics": {
            "CVR": "cvr",
            "orders": "total_orders",
            "revenue": "total_revenue"
        }
    },
    "q06_lifestyle_style": {
        "category": "Lifestyle",
        "segment_column": "style_group",
        "metrics": {
            "CTR": "ctr",
            "orders": "total_orders",
            "revenue": "total_revenue"
        }
    },
    "q07_video_duration": {
        "category": "All",
        "segment_column": "duration_group",
        "metrics": {
            "CTR": "ctr",
            "orders": "total_orders",
            "revenue": "total_revenue"
        }
    },
    "q08_weekday": {
        "category": "All",
        "segment_column": "weekday",
        "metrics": {
            "CTR": "ctr",
            "CVR": "cvr",
            "orders": "avg_orders",
            "revenue": "total_revenue"
        }
    },
    "q09_thumbnail": {
        "category": "All",
        "segment_column": "thumbnail_tone",
        "metrics": {
            "CTR": "ctr",
            "CVR": "cvr",
            "orders": "avg_orders",
            "revenue": "total_revenue"
        }
    }
}
