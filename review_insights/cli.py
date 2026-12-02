"""Run the pipeline step by step.

    python -m review_insights download --category Appliances --limit 60000
    python -m review_insights build --min-reviews 50
    python -m review_insights extract --version v2 --per-product 40
    python -m review_insights label --n 40
    python -m review_insights eval --versions v1 v2
    python -m review_insights report
    python -m review_insights export
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

import pandas as pd

from . import db
from .clean import clean_reviews, keep_popular, load_products, load_reviews
from .download import download_meta, download_reviews, parent_asins
from .evaluate import compare, label_interactively
from .export import export_all
from .extract import run_extraction
from .providers import make_llm

DATA = Path("data")
RAW_REVIEWS, RAW_META, DB_PATH, LABELS = DATA / "reviews.jsonl", DATA / "meta.jsonl", DATA / "reviews.db", DATA / "labels.csv"


def main(argv=None, llm=None) -> int:
    p = argparse.ArgumentParser(prog="review_insights")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download", help="stream a sample of real reviews and their product metadata")
    d.add_argument("--category", default="Appliances")
    d.add_argument("--limit", type=int, default=60000)
    b = sub.add_parser("build", help="clean the raw data and load SQLite")
    b.add_argument("--min-reviews", type=int, default=50)
    b.add_argument("--max-products", type=int, default=20, help="keep only the most reviewed products")
    b.add_argument("--reviews", type=Path, default=RAW_REVIEWS)
    b.add_argument("--meta", type=Path, default=RAW_META)
    e = sub.add_parser("extract", help="extract themes with the LLM")
    e.add_argument("--version", default="v2")
    e.add_argument("--per-product", type=int, default=40)
    e.add_argument("--provider", default=os.environ.get("LLM_PROVIDER"), help="anthropic, gemini or ollama")
    e.add_argument("--model", default=os.environ.get("LLM_MODEL"))
    l = sub.add_parser("label", help="hand label a random sample for prompt evaluation")
    l.add_argument("--n", type=int, default=40)
    v = sub.add_parser("eval", help="score prompt versions against your labels")
    v.add_argument("--versions", nargs="+", default=["v1", "v2"])
    sub.add_parser("report", help="print the SQL scorecard and top themes")
    x = sub.add_parser("export", help="write Tableau CSVs to tableau/")
    x.add_argument("--version", default="v2")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 160)

    if args.cmd == "download":
        n = download_reviews(args.category, args.limit, RAW_REVIEWS)
        m = download_meta(args.category, parent_asins(RAW_REVIEWS), RAW_META)
        print(f"Saved {n} reviews and metadata for {m} products to {DATA}/")
        return 0

    conn = db.connect(DB_PATH)
    if args.cmd == "build":
        reviews, report = clean_reviews(load_reviews(args.reviews))
        reviews = keep_popular(reviews, args.min_reviews, args.max_products)
        stats = db.load_tables(conn, reviews, load_products(args.meta))
        print("Cleaning:", json.dumps(report))
        print("Loaded:", json.dumps(stats))
    elif args.cmd == "extract":
        if llm is None:
            try:
                llm = make_llm(args.provider, args.model)
            except (RuntimeError, KeyError, ValueError) as exc:
                sys.exit(f"Model setup failed: {exc}")
        stats = run_extraction(conn, llm, args.version, args.per_product)
        stats["model"] = getattr(llm, "model", "test")
        print("Extraction:", json.dumps(stats))
    elif args.cmd == "label":
        print(f"Labeled {label_interactively(conn, LABELS, args.n)} new reviews into {LABELS}")
    elif args.cmd == "eval":
        result = compare(conn, LABELS, args.versions)
        for version, s in result["versions"].items():
            o = s["overall"]
            print(f"{version}: precision {o['precision']}  recall {o['recall']}  F1 {o['f1']}")
        print(json.dumps(result, indent=1))
    elif args.cmd == "report":
        print(db.run(conn, "product_scorecard").head(15).to_string(index=False))
        print()
        print(db.run(conn, "theme_counts", prompt_version="v2").head(25).to_string(index=False))
    elif args.cmd == "export":
        print("Wrote:", json.dumps(export_all(conn, Path("tableau"), args.version)))
    return 0
