import duckdb

db = duckdb.connect(
    "data/commercepulse.duckdb",
    read_only=True
)

print(db.execute("SHOW TABLES").fetchdf())

print(db.execute("SELECT * FROM products LIMIT 5").fetchdf())

print(db.execute("SELECT * FROM performance LIMIT 5").fetchdf())

db.close()