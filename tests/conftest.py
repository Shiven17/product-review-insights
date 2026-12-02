from pathlib import Path

import pytest

from review_insights import db
from review_insights.clean import clean_reviews, load_products, load_reviews

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture
def loaded_db(tmp_path):
    reviews, _ = clean_reviews(load_reviews(FIX / "reviews.jsonl"))
    products = load_products(FIX / "meta.jsonl")
    conn = db.connect(tmp_path / "test.db")
    db.load_tables(conn, reviews, products)
    yield conn
    conn.close()
