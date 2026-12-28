import duckdb

with duckdb.connect(":memory:") as connection:
    result = connection.execute(
        "SELECT 14 + 1416 AS total"
    ).fetchone()

    print(result)