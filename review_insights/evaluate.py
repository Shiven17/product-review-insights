"""Score prompt versions against hand labels, so prompt changes are judged by numbers, not by eye.

labels.csv has one row per (review_id, kind, theme) a human found. A labeled review with nothing in it
gets a single row with kind "none".
"""
from __future__ import annotations

import csv
import random
import sqlite3
from collections import defaultdict
from pathlib import Path

from .extract import KIND_KEYS, THEMES

KINDS = set(KIND_KEYS.values())


def read_labels(path: Path) -> tuple[set[str], set[tuple]]:
    reviews, labels = set(), set()
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            reviews.add(row["review_id"])
            if row["kind"] in KINDS:
                labels.add((row["review_id"], row["kind"], row["theme"]))
    return reviews, labels


def predictions(conn: sqlite3.Connection, version: str, reviews: set[str]) -> set[tuple]:
    rows = conn.execute("SELECT review_id, kind, theme FROM insights WHERE prompt_version = ?", (version,))
    return {r for r in rows if r[0] in reviews}


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3), "tp": tp, "fp": fp, "fn": fn}


def score(pred: set[tuple], gold: set[tuple]) -> dict:
    overall = prf(len(pred & gold), len(pred - gold), len(gold - pred))
    by_theme = defaultdict(lambda: [0, 0, 0])
    for item in pred & gold:
        by_theme[item[2]][0] += 1
    for item in pred - gold:
        by_theme[item[2]][1] += 1
    for item in gold - pred:
        by_theme[item[2]][2] += 1
    return {"overall": overall, "by_theme": {t: prf(*v) for t, v in sorted(by_theme.items())}}


def compare(conn: sqlite3.Connection, labels_path: Path, versions: list[str]) -> dict:
    reviews, gold = read_labels(labels_path)
    missing = {v: len(reviews - {r for (r,) in conn.execute(
        "SELECT review_id FROM extraction_runs WHERE prompt_version = ?", (v,))}) for v in versions}
    return {"labeled_reviews": len(reviews), "gold_items": len(gold), "unprocessed": missing,
            "versions": {v: score(predictions(conn, v, reviews), gold) for v in versions}}


def label_interactively(conn: sqlite3.Connection, out: Path, n: int = 40, seed: int = 7, ask=input) -> int:
    """Walk through a random sample in the terminal and record themes by number."""
    ids = [r for (r,) in conn.execute("SELECT review_id FROM reviews ORDER BY review_id")]
    random.Random(seed).shuffle(ids)
    done = set()
    if out.exists():
        done, _ = read_labels(out)
    names = list(THEMES)
    menu = "  ".join(f"{i}={t}" for i, t in enumerate(names))
    new = 0
    with out.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if out.stat().st_size == 0:
            writer.writerow(["review_id", "kind", "theme"])
        for rid in [i for i in ids if i not in done][: max(0, n - len(done))]:
            rating, title, text = conn.execute("SELECT rating, title, text FROM reviews WHERE review_id = ?", (rid,)).fetchone()
            print(f"\n[{rating} stars] {title}\n{text}\n{menu}")
            rows = []
            for kind in ("complaint", "request", "praise"):
                picks = ask(f"{kind} theme numbers (comma separated, blank for none): ").strip()
                for p in filter(None, (x.strip() for x in picks.split(","))):
                    rows.append([rid, kind, names[int(p)]])
            writer.writerows(rows or [[rid, "none", ""]])
            new += 1
    return new
