from datetime import datetime

from triage import brief
from triage.classifier import RuleClassifier
from triage.memory import Memory
from triage.models import Category
from triage.sources import load_sample


def test_every_email_is_sorted_once():
    emails = load_sample("data/sample_inbox.json")
    results = RuleClassifier().classify(emails)
    assert sorted(r.id for r in results) == sorted(e.id for e in emails)


def test_obvious_cases():
    by_id = {r.id: r.category for r in RuleClassifier().classify(load_sample("data/sample_inbox.json"))}
    assert by_id["m01"] == Category.NEEDS_ATTENTION  # salary / offer
    assert by_id["m03"] == Category.NEEDS_ATTENTION  # storage full
    assert by_id["m06"] == Category.MARKETING        # Black Friday
    assert by_id["m10"] == Category.GOOD_TO_NOTE     # receipt


def test_open_items_carry_over(tmp_path):
    emails = load_sample("data/sample_inbox.json")
    results = RuleClassifier().classify(emails)
    mem = Memory(tmp_path / "state.json")
    assert mem.track(results) == []  # first run: nothing carried over
    mem.save()

    mem2 = Memory(tmp_path / "state.json")
    carried = mem2.track([])  # next run, no new mail
    assert {c.id for c in carried} >= {"m01", "m03"}
    assert mem2.resolve("m01")
    assert "m01" not in {c.id for c in mem2.track([])}


def test_brief_has_three_sections():
    emails = load_sample("data/sample_inbox.json")
    text = brief.render(RuleClassifier().classify(emails), [], emails, datetime(2026, 11, 26, 9, 0))
    for heading in ("Needs attention", "Good to note", "Marketing"):
        assert heading in text
