import csv

from review_insights.evaluate import compare, label_interactively, prf, read_labels, score
from review_insights.extract import run_extraction
from tests.fakes import KeywordLLM


def test_prf_math():
    assert prf(3, 1, 2) == {"precision": 0.75, "recall": 0.6, "f1": 0.667, "tp": 3, "fp": 1, "fn": 2}
    assert prf(0, 0, 0)["f1"] == 0.0


def test_score_by_theme():
    gold = {("r1", "complaint", "noise"), ("r2", "complaint", "battery")}
    pred = {("r1", "complaint", "noise"), ("r1", "complaint", "design")}
    s = score(pred, gold)
    assert s["overall"]["tp"] == 1 and s["overall"]["fp"] == 1 and s["overall"]["fn"] == 1
    assert s["by_theme"]["noise"]["f1"] == 1.0
    assert s["by_theme"]["battery"]["recall"] == 0.0


def test_labeling_then_comparing_versions(loaded_db, tmp_path):
    labels = tmp_path / "labels.csv"
    # A scripted labeler: marks "noise" complaints on the loud review, nothing elsewhere.
    def ask(prompt, state={"i": 0}):
        state["i"] += 1
        return ""
    added = label_interactively(loaded_db, labels, n=3, ask=ask)
    assert added == 3
    reviews, gold = read_labels(labels)
    assert len(reviews) == 3 and gold == set()
    # resume: asking for 3 again adds nothing
    assert label_interactively(loaded_db, labels, n=3, ask=ask) == 0

    loud = loaded_db.execute("SELECT review_id FROM reviews WHERE text LIKE '%loud%'").fetchone()[0]
    with labels.open("a", newline="") as fh:
        csv.writer(fh).writerow([loud, "complaint", "noise"])
    run_extraction(loaded_db, KeywordLLM(), "v2", per_product=10)
    result = compare(loaded_db, labels, ["v1", "v2"])
    expected = len(reviews | {loud})
    assert result["labeled_reviews"] == expected
    assert result["unprocessed"]["v1"] == expected and result["unprocessed"]["v2"] == 0
    assert result["versions"]["v2"]["overall"]["tp"] == 1
