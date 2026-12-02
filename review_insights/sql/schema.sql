CREATE TABLE IF NOT EXISTS products (
    parent_asin     TEXT PRIMARY KEY,
    product_title   TEXT,
    brand           TEXT,
    price           REAL,
    average_rating  REAL,
    rating_count    INTEGER
);

CREATE TABLE IF NOT EXISTS reviews (
    review_id         TEXT PRIMARY KEY,
    parent_asin       TEXT NOT NULL REFERENCES products(parent_asin),
    asin              TEXT,
    user_id           TEXT,
    rating            INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    title             TEXT,
    text              TEXT NOT NULL,
    reviewed_at       TEXT NOT NULL,
    month             TEXT NOT NULL,
    verified_purchase INTEGER NOT NULL,
    helpful_votes     INTEGER NOT NULL,
    word_count        INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reviews_product_month ON reviews(parent_asin, month);

-- One row per theme the LLM found in a review, per prompt version, so prompt versions can be compared.
CREATE TABLE IF NOT EXISTS insights (
    review_id       TEXT NOT NULL REFERENCES reviews(review_id),
    prompt_version  TEXT NOT NULL,
    kind            TEXT NOT NULL CHECK (kind IN ('complaint', 'request', 'praise')),
    theme           TEXT NOT NULL,
    evidence        TEXT,
    PRIMARY KEY (review_id, prompt_version, kind, theme)
);

-- Records which reviews have been sent to the LLM, including ones where it found nothing.
CREATE TABLE IF NOT EXISTS extraction_runs (
    review_id       TEXT NOT NULL,
    prompt_version  TEXT NOT NULL,
    PRIMARY KEY (review_id, prompt_version)
);
