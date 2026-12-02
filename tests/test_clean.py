from pathlib import Path

from review_insights.clean import clean_reviews, clean_text, keep_popular, load_products, load_reviews

FIX = Path(__file__).parent / "fixtures"


def test_clean_text_strips_tags_entities_and_spaces():
    assert clean_text("Solid<br />power &amp;  value ") == "Solid power & value"
    assert clean_text(None) == ""


def test_clean_reviews_reports_each_rule():
    df, report = clean_reviews(load_reviews(FIX / "reviews.jsonl"))
    assert report == {"raw": 11, "bad_rating": 0, "bad_timestamp": 0, "too_short": 1, "duplicates": 1, "kept": 9}
    assert df["review_id"].is_unique
    assert set(df["rating"].unique()) <= {1, 2, 3, 4, 5}
    assert str(df["month"].min().date()) == "2023-01-01"
    assert "<br" not in " ".join(df["text"])


def test_keep_popular_and_products():
    df, _ = clean_reviews(load_reviews(FIX / "reviews.jsonl"))
    popular = keep_popular(df, min_reviews=4)
    assert set(popular["parent_asin"]) == {"B0BLEND01", "B0VACUM02"}
    assert keep_popular(df, min_reviews=1, max_products=1)["parent_asin"].nunique() == 1
    products = load_products(FIX / "meta.jsonl")
    assert products.set_index("parent_asin").loc["B0VACUM02", "brand"] == "BrandB"
    assert products["price"].isna().sum() == 1
