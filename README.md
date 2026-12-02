# Product Review Insights

What do appliance buyers complain about, and what do they wish their products did? This project takes real Amazon reviews, cleans them, analyzes them in SQL, uses an LLM to pull out complaint, feature request and praise themes (checking every one against the review text), and charts the results in a Tableau dashboard.

**Live dashboard:** [Appliance Review Insights on Tableau Public](https://public.tableau.com/app/profile/shiven.pasari/viz/ApplianceReviewInsights/ApplianceReviewInsights). Click a product in the scorecard to filter every other chart.

```
Amazon Reviews 2023 (Appliances)
   │  stream a sample, no multi GB download          download.py
   ▼
pandas cleaning: HTML, duplicates, short or invalid   clean.py
   ▼
SQLite + SQL: scorecard, trends, rating mix           db.py, sql/
   ▼
LLM theme extraction, quotes verified word for word   extract.py, prompts/
   ▼
hand labels → precision / recall per prompt version   evaluate.py
   ▼
Tableau CSVs → dashboard                              export.py, TABLEAU.md
```

## Run it

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q

python -m review_insights download --category Appliances --limit 60000   # about a minute
python -m review_insights build --min-reviews 50 --max-products 20
python -m review_insights report                                          # SQL scorecard

export GEMINI_API_KEY=...       # free tier from Google AI Studio, or ANTHROPIC_API_KEY, or LLM_PROVIDER=ollama
python -m review_insights extract --version v2 --per-product 40
python -m review_insights export                                          # CSVs for Tableau
```

Then follow [TABLEAU.md](TABLEAU.md) to build and publish the dashboard.

Extraction runs on Gemini's free tier, Claude, or a local Ollama model. The number of model calls is about products × per product ÷ 8, so 20 products × 24 reviews is about 60 calls per prompt version, small enough for the free tier. Start small (`--per-product 10`) to check the output, then raise it. Results are cached per prompt version, so rerunning never repeats work on the same review.

## Iterating on the prompt

`prompts/extract_v1.md` is a bare instruction. `prompts/extract_v2.md` adds theme definitions, rules separating complaints from requests, and a requirement to quote evidence word for word. To measure which works better:

```bash
python -m review_insights label --n 40                 # label 40 random reviews yourself in the terminal
python -m review_insights extract --version v1 --per-product 1000
python -m review_insights extract --version v2 --per-product 1000
python -m review_insights eval --versions v1 v2        # precision, recall and F1 per version and per theme
```

To try a new idea, copy v2 to `extract_v3.md`, change it, extract with `--version v3`, and compare.

## Checks that keep the output honest

- **Grounding:** every theme the model returns must quote the review. If the quote is not in the text, the item is dropped and counted (`ungrounded_dropped`).
- **Fixed taxonomy:** themes outside the list become `other` instead of inventing new categories.
- **Resumable:** failed batches are retried on the next run; finished reviews are skipped.
- **Tests:** 23 tests cover cleaning rules, every SQL query, extraction, grounding, labeling, scoring and the full pipeline (on small synthetic fixtures in `tests/fixtures`, not real data).

## Data

Amazon Reviews 2023, McAuley Lab, UC San Diego (Hou et al., 2024), https://amazon-reviews-2023.github.io. Downloaded data stays in `data/` and is not committed.
