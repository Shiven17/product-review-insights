"""Extract complaint, request and praise themes from reviews with an LLM, then check every item against the text."""
from __future__ import annotations

import json
import logging
import re
import sqlite3
from pathlib import Path
from typing import Protocol

log = logging.getLogger(__name__)
PROMPTS = Path(__file__).parent / "prompts"
DEFAULT_MODEL = "claude-sonnet-5-5"

THEMES = {
    "noise": "how loud the product is",
    "durability": "breaking, wearing out, parts failing, build quality",
    "cleaning": "how easy it is to clean, wash or empty",
    "performance": "how well it does its core job (suction, blending, heating, cooling)",
    "battery": "battery life and charging",
    "size_weight": "too big, too small, too heavy, capacity",
    "ease_of_use": "controls, setup, instructions, ergonomics",
    "price_value": "price and value for money",
    "customer_service": "support, warranty, returns, replacements",
    "safety": "burns, leaks, electrical or fire concerns",
    "design": "looks, materials, accessories, cord length",
    "other": "anything that fits none of the above",
}
KIND_KEYS = {"complaints": "complaint", "requests": "request", "praise": "praise"}


class LLM(Protocol):
    def complete(self, system: str, user: str) -> str: ...


class AnthropicLLM:
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL):
        import anthropic

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def complete(self, system: str, user: str) -> str:
        msg = self.client.messages.create(model=self.model, max_tokens=4000, system=system,
                                          messages=[{"role": "user", "content": user}])
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


def extract_json(text: str) -> dict:
    for candidate in re.findall(r"```(?:json)?\s*(.*?)```", text, re.S) + [text]:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(candidate[start:end + 1])
            except json.JSONDecodeError:
                continue
    raise ValueError("no JSON object in reply")


def load_prompt(version: str) -> str:
    template = (PROMPTS / f"extract_{version}.md").read_text()
    return template.format(themes=", ".join(THEMES),
                           theme_definitions="\n".join(f"- {k}: {v}" for k, v in THEMES.items()))


def normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def grounded(evidence: str, text: str) -> bool:
    """Evidence must actually appear in the review; this catches made-up quotes."""
    ev = normalize(evidence)
    return bool(ev) and ev in normalize(text)


def pending_reviews(conn: sqlite3.Connection, version: str, per_product: int, min_rating=1, max_rating=5) -> list[tuple]:
    """Up to N not yet processed reviews per product, most helpful first so the sample is informative."""
    sql = """
        SELECT review_id, rating, title, text FROM (
            SELECT r.*, ROW_NUMBER() OVER (PARTITION BY parent_asin ORDER BY helpful_votes DESC, review_id) AS rn
            FROM reviews r
            WHERE rating BETWEEN ? AND ?
              AND review_id NOT IN (SELECT review_id FROM extraction_runs WHERE prompt_version = ?)
        ) WHERE rn <= ?"""
    return conn.execute(sql, (min_rating, max_rating, version, per_product)).fetchall()


def build_user_message(batch: list[tuple]) -> str:
    items = [{"id": rid, "rating": rating, "title": title, "text": text[:1500]} for rid, rating, title, text in batch]
    return "Reviews:\n" + json.dumps(items, indent=1)


def parse_items(reply: dict, batch: list[tuple], stats: dict) -> list[tuple]:
    texts = {rid: f"{title} {text}" for rid, _, title, text in batch}
    rows = []
    for review in reply.get("reviews", []):
        rid = review.get("id")
        if rid not in texts:
            stats["unknown_ids"] += 1
            continue
        for key, kind in KIND_KEYS.items():
            seen = set()
            for item in review.get(key, []) or []:
                theme = str(item.get("theme", "other")).strip().lower()
                theme = theme if theme in THEMES else "other"
                evidence = str(item.get("evidence", "")).strip()
                if not grounded(evidence, texts[rid]):
                    stats["ungrounded_dropped"] += 1
                    continue
                if theme in seen:
                    continue
                seen.add(theme)
                rows.append((rid, kind, theme, evidence))
    return rows


def run_extraction(conn: sqlite3.Connection, llm: LLM, version: str = "v2", per_product: int = 40,
                   batch_size: int = 8) -> dict:
    system = load_prompt(version)
    todo = pending_reviews(conn, version, per_product)
    stats = {"reviews": len(todo), "batches": 0, "failed_batches": 0, "items": 0,
             "ungrounded_dropped": 0, "unknown_ids": 0}
    for i in range(0, len(todo), batch_size):
        batch = todo[i:i + batch_size]
        stats["batches"] += 1
        try:
            reply = extract_json(llm.complete(system, build_user_message(batch)))
        except Exception:  # noqa: BLE001  one bad batch should not stop the run; it is retried next time
            log.exception("batch %s failed", stats["batches"])
            stats["failed_batches"] += 1
            continue
        rows = parse_items(reply, batch, stats)
        with conn:
            conn.executemany("INSERT OR IGNORE INTO insights VALUES (?, ?, ?, ?, ?)",
                             [(rid, version, kind, theme, ev) for rid, kind, theme, ev in rows])
            conn.executemany("INSERT OR IGNORE INTO extraction_runs VALUES (?, ?)",
                             [(rid, version) for rid, *_ in batch])
        stats["items"] += len(rows)
    return stats
