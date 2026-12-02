"""SQLite storage and named SQL queries."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

SQL_DIR = Path(__file__).parent / "sql"


def connect(path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((SQL_DIR / "schema.sql").read_text())
    return conn


def load_tables(conn: sqlite3.Connection, reviews: pd.DataFrame, products: pd.DataFrame) -> dict:
    """Replace products and reviews. Reviews for products with no metadata get a placeholder product."""
    missing = set(reviews["parent_asin"]) - set(products["parent_asin"])
    if missing:
        filler = pd.DataFrame({"parent_asin": sorted(missing), "product_title": "Unknown product",
                               "brand": "Unknown", "price": None, "average_rating": None, "rating_count": None})
        products = pd.concat([products, filler], ignore_index=True)
    products = products[products["parent_asin"].isin(reviews["parent_asin"])]

    out = reviews.copy()
    out["reviewed_at"] = out["reviewed_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
    out["month"] = out["month"].dt.strftime("%Y-%m-%d")
    out["verified_purchase"] = out["verified_purchase"].astype(int)

    with conn:
        conn.execute("DELETE FROM insights")
        conn.execute("DELETE FROM extraction_runs")
        conn.execute("DELETE FROM reviews")
        conn.execute("DELETE FROM products")
        products.to_sql("products", conn, if_exists="append", index=False)
        out.to_sql("reviews", conn, if_exists="append", index=False)
    return {"products": len(products), "reviews": len(out), "products_without_metadata": len(missing)}


def named_queries() -> dict[str, str]:
    text = (SQL_DIR / "analysis.sql").read_text()
    parts = re.split(r"^-- name: (\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def run(conn: sqlite3.Connection, name: str, **params) -> pd.DataFrame:
    return pd.read_sql_query(named_queries()[name], conn, params=params or None)
