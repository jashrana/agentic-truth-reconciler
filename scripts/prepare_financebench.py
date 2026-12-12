"""Build the benchmark from hand-authored gold data and FinanceBench evidence (ADR 0001, 0006).

evals/dataset/authored.json -> clean_split.json, dirty_split.json, gold_labels.json
and docs/gold-review.md. Workers only ever see the sources in the split files.
"""

import ast
import json
import os
import random
import re
from decimal import Decimal
from pathlib import Path

from agentic_truth_reconciler.agents.classifier import normalize_label
from agentic_truth_reconciler.formula import FormulaError, answer_matches, solve
from agentic_truth_reconciler.models import Concept, DivergenceType, Unit, to_base

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
PERTURBATIONS = (
    DivergenceType.SOURCE_CONFLICT,
    DivergenceType.SILENT_OMISSION,
    DivergenceType.SCHEMA_DRIFT,
)
SYNONYMS = {
    Concept.REVENUE: "Total operating revenues",
    Concept.COGS: "Cost of goods sold and services",
    Concept.OPERATING_INCOME: "Income from operations",
    Concept.NET_INCOME: "Net profit",
    Concept.DEPRECIATION_AMORTIZATION: "D&A expense",
    Concept.CAPEX: "Capital expenditure on fixed assets",
    Concept.CASH_FROM_OPERATIONS: "Operating cash flow",
    Concept.DIVIDENDS_PAID: "Cash dividends to shareholders",
    Concept.TOTAL_ASSETS: "Assets, total",
    Concept.TOTAL_CURRENT_ASSETS: "Current assets subtotal",
    Concept.TOTAL_CURRENT_LIABILITIES: "Current liabilities subtotal",
    Concept.NET_PPE: "Net fixed assets",
    Concept.INVENTORY: "Stock on hand",
    Concept.ACCOUNTS_RECEIVABLE: "Trade debtors",
    Concept.ACCOUNTS_PAYABLE: "Trade creditors",
    Concept.CUSTOM_METRIC: "Other reported amount",
}


def key_of(row: dict) -> str:
    return f"{row['concept']}_{row['fiscal_period']}"


def used_keys(formula: str) -> list[str]:
    tree = ast.parse(formula, mode="eval")
    return sorted({node.id for node in ast.walk(tree) if isinstance(node, ast.Name)})


def compute(case: dict) -> Decimal:
    values = {
        key_of(r): to_base(Decimal(r["value"]), Unit(r["unit"])) for r in case["rows"] if r["concept"]
    }
    return solve(case["formula"], values, Unit(case["answer_unit"]))


def check_case(record: dict, case: dict) -> list[str]:
    """Self-Check, plus: every row's label and printed number must be in the evidence."""
    problems = []
    keys = [key_of(r) for r in case["rows"] if r["concept"]]
    if len(keys) != len(set(keys)):
        problems.append("duplicate line-item key")
    try:
        result = compute(case)
        if not answer_matches(result, record["answer"]):
            problems.append(f"self-check: computed {result:.4f}, answer {record['answer']}")
    except FormulaError as exc:
        problems.append(f"self-check: {exc}")
    evidence = " ".join(e["evidence_text"] for e in record["evidence"])
    labels, numbers = normalize_label(evidence), evidence.replace(",", "")
    for r in case["rows"]:
        if normalize_label(r["label"]) not in labels:
            problems.append(f"label not in evidence: {r['label']}")
        printed = re.escape(r["value"].lstrip("-"))
        if not re.search(rf"(?<![\d.]){printed}(?!\d|\.\d)", numbers):
            problems.append(f"number not in evidence: {r['value']} ({r['label']})")
    return problems


def _shift(value: Decimal, rng: random.Random) -> Decimal:
    factor = 1 + rng.choice((-1, 1)) * Decimal(str(round(rng.uniform(0.035, 0.065), 4)))
    places = value.as_tuple().exponent
    # Small printed numbers need extra decimals, or rounding erases the shift.
    for extra in range(4):
        shifted = (value * factor).quantize(Decimal(1).scaleb(places - extra))
        if Decimal("0.03") <= abs(shifted / value - 1) <= Decimal("0.07"):
            return shifted
    raise ValueError(f"cannot shift {value}")


def perturb(
    rows: list[dict], used: list[str], kind: str, rng: random.Random
) -> tuple[list[dict], str]:
    """Silently mutate one row the formula uses. Returns the new rows and the key."""
    candidates = [r for r in rows if r["concept"] and key_of(r) in used and Decimal(r["value"])]
    target = rng.choice(candidates)
    key = key_of(target)
    if kind == DivergenceType.SILENT_OMISSION:
        return [r for r in rows if r is not target], key
    changed = dict(target)
    if kind == DivergenceType.SOURCE_CONFLICT:
        changed["value"] = str(_shift(Decimal(target["value"]), rng))
    elif target["unit"] == Unit.USD_MILLIONS and rng.random() < 0.5:
        changed["unit"] = str(Unit.USD_THOUSANDS)
    else:
        changed["label"] = SYNONYMS[Concept(target["concept"])]
    return [changed if r is target else r for r in rows], key


def _render_ledger(rows: list[dict], doc_name: str) -> str:
    lines = ["label | value | unit | fiscal_period | source_doc_id"]
    lines += [
        f"{r['label']} | {r['value']} | {r['unit']} | {r['fiscal_period']} | {doc_name}"
        for r in rows
    ]
    return "\n".join(lines)


def _gold_row(rows: list[dict], key: str) -> dict | None:
    for r in rows:
        if r["concept"] and key_of(r) == key:
            return {name: r[name] for name in ("value", "unit", "label", "fiscal_period")}
    return None


def _case_record(record: dict, ledger_rows: list[dict]) -> dict:
    filing = "\n\n".join(
        f"[Page {e['evidence_page_num']}]\n{e['evidence_text']}" for e in record["evidence"]
    )
    doc = record["doc_name"]
    return {
        "case_id": record["financebench_id"],
        "company": record["company"],
        "doc_name": doc,
        "question": record["question"],
        "sources": [
            {"source_id": f"{doc}_FILING", "source_type": "filing_excerpt", "content": filing},
            {
                "source_id": f"{doc}_LEDGER",
                "source_type": "synthetic_ledger",
                "content": _render_ledger(ledger_rows, doc),
            },
        ],
    }


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def _review_section(record: dict, case: dict, gold: dict, problems: list[str]) -> str:
    try:
        computed = f"{compute(case):.4f}"
    except FormulaError:
        computed = "n/a"
    changed = [
        f"{key}: {item['expected_divergence']}, ledger now {item['B']}"
        for key, item in gold["items"].items()
        if item["expected_divergence"] != DivergenceType.CONFIRMED_MATCH
    ]
    lines = [
        f"## {case['case_id']} · {record['doc_name']}",
        "",
        record["question"],
        "",
        f"- Answer `{record['answer']}`, computed `{computed}` {case['answer_unit']}: "
        + ("**FAIL** " + "; ".join(problems) if problems else "pass"),
        f"- Formula: `{case['formula']}`",
        f"- Split: {gold['split']}" + (f" ({'; '.join(changed)})" if changed else ""),
        "",
        "| key | label | value | unit | page |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| {key_of(r) if r['concept'] else '(extra)'} | {r['label']} | {r['value']} "
        f"| {r['unit']} | {r['page']} |"
        for r in case["rows"]
    ]
    return "\n".join(lines)


def build(
    records: list[dict], authored: list[dict], out_dir: Path, review_path: Path, seed: int = SEED
) -> list[str]:
    """Write the splits, gold labels and review document. Returns one line per failing case."""
    rng = random.Random(seed)
    by_id = {r["financebench_id"]: r for r in records}
    cases = sorted(authored, key=lambda c: c["case_id"])
    order = [c["case_id"] for c in cases]
    rng.shuffle(order)
    dirty_kinds = {
        case_id: PERTURBATIONS[i % len(PERTURBATIONS)]
        for i, case_id in enumerate(order[len(order) // 2 :])
    }

    splits: dict[str, list[dict]] = {"clean": [], "dirty": []}
    gold, problems, sections = {}, {}, {}
    for case in cases:
        case_id = case["case_id"]
        record, rows = by_id[case_id], case["rows"]
        used = used_keys(case["formula"])
        ledger, perturbed, split = rows, None, "clean"
        if case_id in dirty_kinds:
            ledger, perturbed = perturb(rows, used, dirty_kinds[case_id], rng)
            split = "dirty"
        splits[split].append(_case_record(record, ledger))
        gold[case_id] = {
            "split": split,
            "answer": record["answer"],
            "answer_unit": case["answer_unit"],
            "formula": case["formula"],
            "items": {
                key: {
                    "A": _gold_row(rows, key),
                    "B": _gold_row(ledger, key),
                    "expected_divergence": dirty_kinds[case_id]
                    if key == perturbed
                    else DivergenceType.CONFIRMED_MATCH,
                }
                for key in used
            },
        }
        found = check_case(record, case)
        if found:
            problems[case_id] = found
        sections[case_id] = _review_section(record, case, gold[case_id], found)

    for name, entries in splits.items():
        _write(out_dir / f"{name}_split.json", json.dumps(entries, indent=2))
    _write(out_dir / "gold_labels.json", json.dumps(gold, indent=2))
    failing = [f"{case_id}: {'; '.join(found)}" for case_id, found in problems.items()]
    header = [
        "# Gold data review",
        "",
        "Drafted by Claude from FinanceBench evidence (ADR 0006); not yet human-reviewed.",
        "The ledger is synthetic. Rows marked (extra) are unused distractors.",
        "",
        f"**{len(cases)} cases, {len(cases) - len(failing)} pass the checks, {len(failing)} fail.**",
        "",
        *[f"- {line}" for line in failing],
    ]
    _write(review_path, "\n".join(header) + "\n\n" + "\n\n".join(sections.values()) + "\n")
    return failing


def main() -> None:
    from datasets import load_dataset

    rows = load_dataset("PatronusAI/financebench", split="train")
    records = [dict(r) for r in rows if r["question_type"] == "metrics-generated"]
    dataset_dir = ROOT / "evals" / "dataset"
    authored = json.loads((dataset_dir / "authored.json").read_text(encoding="utf-8"))
    missing = {r["financebench_id"] for r in records} ^ {c["case_id"] for c in authored}
    if missing:
        raise SystemExit(f"authored.json and FinanceBench disagree on cases: {sorted(missing)}")
    failing = build(records, authored, dataset_dir, ROOT / "docs" / "gold-review.md")
    print(f"{len(authored)} cases built, {len(failing)} failing")
    for line in failing:
        print(" ", line)


if __name__ == "__main__":
    main()
