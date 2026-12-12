
import json
import duckdb

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def collect_catalog():

    with duckdb.connect(
        str(ROOT / "data" / "commercepulse.duckdb"),
        read_only=True
    ) as db:

        products = db.execute("""
            SELECT
                product_id,
                name,
                category,
                price,
                stock
            FROM products
            WHERE category IN ('FMCG', 'Fashion')
                AND stock > 0
            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY category
                ORDER BY stock DESC, product_id
            ) <= 10
        """).fetchdf()

        vouchers = db.execute("""
            SELECT
                voucher_id,
                type,
                value,
                category_scope
            FROM vouchers
            WHERE category_scope IN ('FMCG', 'Fashion')
            ORDER BY voucher_id
        """).fetchdf()

    return {
        "products": json.loads(
            products.to_json(orient="records")
        ),
        "vouchers": json.loads(
            vouchers.to_json(orient="records")
        )
    }


if __name__ == "__main__":

    catalog = collect_catalog()

    print(json.dumps(
        catalog,
        indent=2,
        ensure_ascii=False
    ))
