"""Stream a sample of real reviews and product metadata from the Amazon Reviews 2023 dataset.

The full category files are gigabytes, so this reads them line by line over HTTP and stops as soon as
it has enough. Source: McAuley Lab, "Bridging Language and Items for Retrieval and Recommendation"
(2024), https://amazon-reviews-2023.github.io
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

import requests

BASE = "https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/resolve/main/raw"


def review_url(category: str) -> str:
    return f"{BASE}/review_categories/{category}.jsonl"


def meta_urls(category: str) -> list[str]:
    # The repository has used both names for metadata files.
    return [f"{BASE}/meta_categories/meta_{category}.jsonl", f"{BASE}/meta_categories/{category}.jsonl"]


def stream_jsonl(url: str, session: requests.Session | None = None) -> Iterator[dict]:
    session = session or requests.Session()
    with session.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines(decode_unicode=True):
            if line:
                yield json.loads(line)


def download_reviews(category: str, limit: int, out: Path, session=None) -> int:
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("w", encoding="utf-8") as fh:
        for row in stream_jsonl(review_url(category), session):
            fh.write(json.dumps(row) + "\n")
            n += 1
            if n >= limit:
                break
    return n


def download_meta(category: str, wanted: set[str], out: Path, session=None, max_scan: int = 2_000_000) -> int:
    """Keep metadata only for products that appear in the review sample; stop once all are found."""
    out.parent.mkdir(parents=True, exist_ok=True)
    last_error = None
    for url in meta_urls(category):
        try:
            found = 0
            with out.open("w", encoding="utf-8") as fh:
                for scanned, row in enumerate(stream_jsonl(url, session), 1):
                    if row.get("parent_asin") in wanted:
                        fh.write(json.dumps(row) + "\n")
                        found += 1
                        if found == len(wanted):
                            break
                    if scanned >= max_scan:
                        break
            return found
        except requests.HTTPError as exc:
            last_error = exc
    raise RuntimeError(f"could not download metadata for {category}: {last_error}")


def parent_asins(reviews_path: Path) -> set[str]:
    with reviews_path.open(encoding="utf-8") as fh:
        return {json.loads(line)["parent_asin"] for line in fh if line.strip()}
