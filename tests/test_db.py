import pandas as pd

from review_insights import db


def test_all_named_queries_parse():
    assert set(db.named_queries()) == {"product_scorecard", "monthly_trend", "rating_distribution",
                                       "most_helpful_negative", "theme_counts"}


def test_scorecard(loaded_db):
    card = db.run(loaded_db, "product_scorecard").set_index("parent_asin")
    blender = card.loc["B0BLEND01"]
    assert blender["reviews"] == 4
    assert blender["avg_rating"] == 3.0  # 5, 1, 2, 4
    assert blender["pct_negative"] == 50.0
    assert blender["product_title"] == "PowerBlend 1200W Countertop Blender"


def test_monthly_trend_rolling_average(loaded_db):
    trend = db.run(loaded_db, "monthly_trend")
    blender = trend[trend["parent_asin"] == "B0BLEND01"].reset_index(drop=True)
    assert list(blender["avg_rating"]) == [5.0, 1.0, 2.0, 4.0]
    assert list(blender["rolling_3m_rating"]) == [5.0, 3.0, 2.67, 2.33]


def test_most_helpful_negative_top3_per_product(loaded_db):
    neg = db.run(loaded_db, "most_helpful_negative")
    assert (neg.groupby("parent_asin").size() <= 3).all()
    assert neg.iloc[0]["helpful_votes"] == 10


def test_reviews_without_metadata_get_placeholder(tmp_path):
    reviews = pd.DataFrame({
        "review_id": ["r1"], "parent_asin": ["NOMETA"], "asin": ["NOMETA"], "user_id": ["u"], "rating": [3],
        "title": ["t"], "text": ["fine enough product"], "reviewed_at": [pd.Timestamp("2024-01-05")],
        "month": [pd.Timestamp("2024-01-01")], "verified_purchase": [True], "helpful_votes": [0], "word_count": [3]})
    products = pd.DataFrame(columns=["parent_asin", "product_title", "brand", "price", "average_rating", "rating_count"])
    conn = db.connect(tmp_path / "x.db")
    stats = db.load_tables(conn, reviews, products)
    assert stats == {"products": 1, "reviews": 1, "products_without_metadata": 1}
