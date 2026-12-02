"""Write tidy CSVs shaped for Tableau: one fact per row, readable column names, no nested data."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from . import db


def short_name(title: str, limit: int = 40) -> str:
    title = (title or "Unknown product").strip()
    return title if len(title) <= limit else title[: limit - 1].rstrip() + "…"


def unique_names(names: dict[str, str]) -> dict[str, str]:
    """Two products can shorten to the same label; Tableau would merge them, so add the ID to repeats."""
    counts: dict[str, int] = {}
    for label in names.values():
        counts[label] = counts.get(label, 0) + 1
    return {asin: f"{label} ({asin})" if counts[label] > 1 else label for asin, label in names.items()}


def export_all(conn: sqlite3.Connection, out_dir: Path, prompt_version: str = "v2") -> dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    products = pd.read_sql_query("SELECT * FROM products", conn)
    names = unique_names({r.parent_asin: short_name(r.product_title) for r in products.itertuples()})

    def named(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df.insert(1, "Product", df["parent_asin"].map(names))
        return df

    files = {}
    scorecard = db.run(conn, "product_scorecard").rename(columns={
        "reviews": "Reviews", "avg_rating": "Avg Rating", "pct_negative": "% Negative (1 to 2 stars)",
        "pct_verified": "% Verified", "brand": "Brand", "product_title": "Full Title"})
    files["product_scorecard.csv"] = named(scorecard)

    trend = db.run(conn, "monthly_trend").rename(columns={
        "month": "Month", "reviews": "Reviews", "avg_rating": "Avg Rating", "rolling_3m_rating": "Rolling 3 Month Rating"})
    files["monthly_trend.csv"] = named(trend)

    themes = pd.read_sql_query(
        """SELECT r.parent_asin, r.review_id, r.rating AS "Rating", r.month AS "Month",
                  i.kind AS "Type", i.theme AS "Theme", i.evidence AS "Quote"
           FROM insights i JOIN reviews r USING (review_id)
           WHERE i.prompt_version = ?""", conn, params=(prompt_version,))
    themes["Type"] = themes["Type"].map({"complaint": "Complaint", "request": "Feature request", "praise": "Praise"})
    themes["Theme"] = themes["Theme"].str.replace("_", " ").str.title()
    files["themes.csv"] = named(themes)

    reviews = pd.read_sql_query(
        """SELECT parent_asin, review_id, rating AS "Rating", month AS "Month", verified_purchase AS "Verified",
                  helpful_votes AS "Helpful Votes", word_count AS "Words", title AS "Review Title" FROM reviews""", conn)
    files["reviews.csv"] = named(reviews)

    for name, df in files.items():
        df.to_csv(out_dir / name, index=False)
    return {name: len(df) for name, df in files.items()}
