from review_insights import db
from review_insights.extract import THEMES, grounded, load_prompt, run_extraction
from tests.fakes import KeywordLLM


def test_prompts_render_with_themes():
    v1, v2 = load_prompt("v1"), load_prompt("v2")
    assert "noise" in v1 and "{" in v1  # JSON braces survive formatting
    assert "customer_service: support, warranty" in v2


def test_grounding_check():
    assert grounded("Extremely LOUD motor!", "It has an extremely loud motor and leaks")
    assert not grounded("caught fire", "works fine")
    assert not grounded("", "anything")


def test_extraction_stores_grounded_items_and_is_resumable(loaded_db):
    llm = KeywordLLM()
    stats = run_extraction(loaded_db, llm, "v2", per_product=10, batch_size=3)
    assert stats["reviews"] == 9 and stats["failed_batches"] == 0
    themes = set(loaded_db.execute("SELECT kind, theme FROM insights").fetchall())
    assert ("complaint", "noise") in themes and ("request", "size_weight") in themes
    assert ("praise", "performance") in themes
    # running again processes nothing new: results are cached per prompt version
    again = run_extraction(loaded_db, llm, "v2", per_product=10)
    assert again["reviews"] == 0
    counts = db.run(loaded_db, "theme_counts", prompt_version="v2")
    assert set(counts["theme"]) <= set(THEMES)


def test_invented_quotes_are_dropped(loaded_db):
    stats = run_extraction(loaded_db, KeywordLLM(invent_quote=True), "v2", per_product=10)
    assert stats["ungrounded_dropped"] == 9
    assert loaded_db.execute("SELECT COUNT(*) FROM insights WHERE theme='safety'").fetchone()[0] == 0


def test_failed_batch_is_retried_next_run(loaded_db):
    first = run_extraction(loaded_db, KeywordLLM(fail_first=True), "v2", per_product=10, batch_size=5)
    assert first["failed_batches"] == 1
    second = run_extraction(loaded_db, KeywordLLM(), "v2", per_product=10, batch_size=5)
    assert second["reviews"] == 5  # the batch that failed
