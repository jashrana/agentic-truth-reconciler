"""Integrity of the committed benchmark files. Offline: reads only evals/dataset."""

import json
from collections import Counter
from pathlib import Path

from agentic_truth_reconciler.agents.classifier import classify
from agentic_truth_reconciler.models import Claim

DATASET = Path(__file__).parents[1] / "evals" / "dataset"


def load(name):
    return json.loads((DATASET / name).read_text(encoding="utf-8"))


def claim(key, row):
    fields = {"value": None, "unit": None, "source_label": None, "fiscal_period": None}
    if row:
        fields = {
            "value": row["value"],
            "unit": row["unit"],
            "source_label": row["label"],
            "fiscal_period": row["fiscal_period"],
        }
    return Claim(key=key, source_id="s", page_or_section=None, evidence_quote=None, **fields)


def test_rules_reproduce_every_gold_label():
    wrong = [
        (case_id, key)
        for case_id, case in load("gold_labels.json").items()
        for key, item in case["items"].items()
        if classify(claim(key, item["A"]), claim(key, item["B"])) != item["expected_divergence"]
    ]
    assert wrong == []


def test_committed_split_shape():
    clean, dirty = load("clean_split.json"), load("dirty_split.json")
    gold = load("gold_labels.json")
    assert len({c["case_id"] for c in clean + dirty}) == len(gold) == 50
    kinds = Counter(
        item["expected_divergence"] for case in gold.values() for item in case["items"].values()
    )
    del kinds["CONFIRMED_MATCH"]
    assert sorted(kinds.values()) == [8, 8, 9]
