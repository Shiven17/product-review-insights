-- name: product_scorecard
-- Each product's review volume, average rating, share of 1 and 2 star reviews, and verified share.
SELECT p.parent_asin,
       p.product_title,
       p.brand,
       COUNT(*)                                                    AS reviews,
       ROUND(AVG(r.rating), 2)                                     AS avg_rating,
       ROUND(100.0 * SUM(r.rating <= 2) / COUNT(*), 1)             AS pct_negative,
       ROUND(100.0 * SUM(r.verified_purchase) / COUNT(*), 1)       AS pct_verified
FROM reviews r
JOIN products p USING (parent_asin)
GROUP BY p.parent_asin
ORDER BY reviews DESC;

-- name: monthly_trend
-- Rating and volume by product and month, with a 3 month rolling average to smooth noise.
SELECT parent_asin,
       month,
       COUNT(*)                AS reviews,
       ROUND(AVG(rating), 2)   AS avg_rating,
       ROUND(AVG(AVG(rating)) OVER (
           PARTITION BY parent_asin ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS rolling_3m_rating
FROM reviews
GROUP BY parent_asin, month
ORDER BY parent_asin, month;

-- name: rating_distribution
SELECT parent_asin, rating, COUNT(*) AS reviews
FROM reviews
GROUP BY parent_asin, rating
ORDER BY parent_asin, rating;

-- name: most_helpful_negative
-- The low rated reviews other shoppers found most useful: usually the clearest statement of a real problem.
SELECT parent_asin, rating, helpful_votes, title, SUBSTR(text, 1, 200) AS excerpt
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY parent_asin ORDER BY helpful_votes DESC) AS rn
    FROM reviews
    WHERE rating <= 2
)
WHERE rn <= 3
ORDER BY parent_asin, helpful_votes DESC;

-- name: theme_counts
-- How often each complaint, request or praise theme appears per product, and the average rating when it does.
SELECT r.parent_asin,
       i.kind,
       i.theme,
       COUNT(*)                  AS mentions,
       ROUND(AVG(r.rating), 2)   AS avg_rating_when_mentioned
FROM insights i
JOIN reviews r USING (review_id)
WHERE i.prompt_version = :prompt_version
GROUP BY r.parent_asin, i.kind, i.theme
ORDER BY r.parent_asin, mentions DESC;
