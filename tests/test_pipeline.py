"""End to end on the fixture files: build, extract, report and export through the CLI."""
import shutil
from pathlib import Path

import pandas as pd

from review_insights import cli
from tests.fakes import KeywordLLM

FIX = Path(__file__).parent / "fixtures"


def test_full_pipeline(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    shutil.copy(FIX / "reviews.jsonl", tmp_path / "data" / "reviews.jsonl")
    shutil.copy(FIX / "meta.jsonl", tmp_path / "data" / "meta.jsonl")

    assert cli.main(["build", "--min-reviews", "1"]) == 0
    assert '"kept": 9' in capsys.readouterr().out
    assert cli.main(["extract", "--per-product", "10"], llm=KeywordLLM()) == 0
    assert cli.main(["report"]) == 0
    assert "PowerBlend" in capsys.readouterr().out
    assert cli.main(["export"]) == 0

    out = tmp_path / "tableau"
    themes = pd.read_csv(out / "themes.csv")
    assert set(themes["Type"]) == {"Complaint", "Feature request", "Praise"}
    assert "Customer Service" in set(themes["Theme"])
    card = pd.read_csv(out / "product_scorecard.csv")
    assert list(card.columns[:2]) == ["parent_asin", "Product"]
    trend = pd.read_csv(out / "monthly_trend.csv")
    assert "Rolling 3 Month Rating" in trend.columns
    assert len(pd.read_csv(out / "reviews.csv")) == 9


def test_duplicate_short_names_are_made_unique():
    from review_insights.export import unique_names
    out = unique_names({"A1": "Samsung Filter", "B2": "Samsung Filter", "C3": "Blender"})
    assert out == {"A1": "Samsung Filter (A1)", "B2": "Samsung Filter (B2)", "C3": "Blender"}
