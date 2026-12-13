import pytest

from check_judge import agreement
from jobs import llm_eval
from scheduler.storage import Storage


def test_alert_when_score_drops(tmp_path, monkeypatch):
    storage = Storage(tmp_path / "t.db")
    results = iter([(1.0, 0.1, 0.0), (0.85, 0.1, 0.0)])
    monkeypatch.setattr(llm_eval, "run_suite", lambda cases: next(results))
    run = llm_eval.eval_task("cases.json", storage)
    assert not run().startswith("ALERT")
    assert run().startswith("ALERT")


def test_exact_match_and_judge(monkeypatch):
    monkeypatch.setattr(llm_eval, "ask",
                        lambda model, prompt: ("PASS" if "grading" in prompt else "Tokyo.", 0.0))
    cases = [{"question": "q", "expected": "tokyo"}, {"question": "q", "rubric": "r"}]
    assert llm_eval.run_suite(cases)[0] == 1.0


def test_unclear_judge_reply_is_an_error(monkeypatch):
    monkeypatch.setattr(llm_eval, "ask", lambda model, prompt: ("Maybe", 0.0))
    with pytest.raises(ValueError):
        llm_eval.judge("q", "r", "a")


def test_failed_filter_keeps_old_failures(tmp_path):
    storage = Storage(tmp_path / "t.db")
    storage.log_run("2026-01-01", "a", "failed", 0, "x")
    for i in range(500):
        storage.log_run(f"2026-02-01T{i:05}", "a", "success", 0, "")
    assert len(storage.history("failed")) == 1


def test_agreement():
    assert agreement([True, False], [True, False]) == (1.0, 1.0)
