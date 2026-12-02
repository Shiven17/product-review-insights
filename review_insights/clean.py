"""Turn raw review and metadata JSON lines into tidy pandas tables."""
from __future__ import annotations

import html
import re
from pathlib import Path

import pandas as pd

TAG = re.compile(r"<[^>]+>")
SPACE = re.compile(r"\s+")


def clean_text(value) -> str:
    if not isinstance(value, str):
        return ""
    value = html.unescape(TAG.sub(" ", value))  # reviews contain <br /> tags and &#34; entities
    return SPACE.sub(" ", value).strip()


def load_reviews(path: Path) -> pd.DataFrame:
    df = pd.read_json(path, lines=True, convert_dates=False, dtype=False)
    df = df.rename(columns={"helpful_vote": "helpful_votes"})
    df["title"] = df["title"].map(clean_text)
    df["text"] = df["text"].map(clean_text)
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["reviewed_at"] = pd.to_datetime(df["timestamp"], unit="ms", errors="coerce")
    df["verified_purchase"] = df["verified_purchase"].fillna(False).astype(bool)
    df["helpful_votes"] = pd.to_numeric(df["helpful_votes"], errors="coerce").fillna(0).astype(int)
    return df


def clean_reviews(df: pd.DataFrame, min_words: int = 3) -> tuple[pd.DataFrame, dict]:
    """Drop unusable rows and report how many each rule removed."""
    report = {"raw": len(df)}
    df = df[df["rating"].between(1, 5)]
    report["bad_rating"] = report["raw"] - len(df)

    before = len(df)
    df = df[df["reviewed_at"].notna()]
    report["bad_timestamp"] = before - len(df)

    before = len(df)
    words = df["text"].str.split().str.len().fillna(0)
    df = df[words >= min_words]
    report["too_short"] = before - len(df)

    before = len(df)
    df = df.drop_duplicates(subset=["user_id", "parent_asin", "text"])
    report["duplicates"] = before - len(df)

    df = df.copy()
    df["rating"] = df["rating"].astype(int)
    df["month"] = df["reviewed_at"].dt.to_period("M").dt.to_timestamp()
    df["word_count"] = df["text"].str.split().str.len()
    df["review_id"] = (df["parent_asin"] + "_" + df["user_id"].str[:12] + "_" +
                       df["timestamp"].astype(str))
    report["kept"] = len(df)
    cols = ["review_id", "parent_asin", "asin", "user_id", "rating", "title", "text", "reviewed_at",
            "month", "verified_purchase", "helpful_votes", "word_count"]
    return df[cols].reset_index(drop=True), report


def load_products(path: Path) -> pd.DataFrame:
    meta = pd.read_json(path, lines=True, convert_dates=False, dtype=False)
    out = pd.DataFrame({
        "parent_asin": meta["parent_asin"],
        "product_title": meta["title"].map(clean_text),
        "brand": meta.get("store", pd.Series([None] * len(meta))).fillna("Unknown"),
        "price": pd.to_numeric(meta.get("price"), errors="coerce"),
        "average_rating": pd.to_numeric(meta.get("average_rating"), errors="coerce"),
        "rating_count": pd.to_numeric(meta.get("rating_number"), errors="coerce"),
    })
    return out.drop_duplicates("parent_asin")


def keep_popular(reviews: pd.DataFrame, min_reviews: int, max_products: int | None = None) -> pd.DataFrame:
    """Focus on products with enough reviews for their trends to mean something, most reviewed first."""
    counts = reviews["parent_asin"].value_counts()
    keep = counts[counts >= min_reviews]
    if max_products:
        keep = keep.head(max_products)
    return reviews[reviews["parent_asin"].isin(keep.index)].reset_index(drop=True)
