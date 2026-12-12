"""
Day 1 Dataset & Benchmark Builder for Agentic Truth Reconciler.
Downloads PatronusAI/financebench and constructs:
1. evals/dataset/clean_split.json  -> Real ground-truth multi-source cases
2. evals/dataset/dirty_split.json  -> Controlled adversarial conflict/omission/drift cases
"""

import copy
import json
import random
from pathlib import Path

from datasets import load_dataset

RANDOM_SEED = 42
TARGET_CASES = 40  # 20 clean + 20 adversarial for fast, repeatable benchmarking


def build_benchmark() -> None:
    random.seed(RANDOM_SEED)
    out_dir = Path("evals") / "dataset"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Downloading PatronusAI/financebench from Hugging Face...")
    ds = load_dataset("PatronusAI/financebench", split="train")
    print(f"Loaded {len(ds)} total records from FinanceBench.")

    # Filter records that have rich evidence text and clear numeric/factual answers
    valid_records = [
        row for row in ds
        if row.get("evidence") and row.get("answer") and row.get("question")
    ]
    random.shuffle(valid_records)
    selected = valid_records[:TARGET_CASES]

    clean_cases = []
    dirty_cases = []

    for idx, row in enumerate(selected):
        case_id = f"FB_{idx + 1:03d}"
        company = row.get("company", "UNKNOWN_CORP")
        doc_name = row.get("doc_name", f"{company}_10K")
        question = row["question"]
        ground_truth_answer = str(row["answer"]).strip()

        # FinanceBench stores evidence as a list of dicts or string depending on version
        raw_evidence = row["evidence"]
        if isinstance(raw_evidence, list):
            evidence_chunks = [
                {
                    "page": item.get("evidence_page_num", "N/A"),
                    "text": item.get("evidence_text", str(item)),
                }
                for item in raw_evidence
            ]
        else:
            evidence_chunks = [{"page": "N/A", "text": str(raw_evidence)}]

        primary_text = "\n\n".join(
            f"[Page {c['page']}] {c['text']}" for c in evidence_chunks
        )

        # Source A: Unstructured SEC Filing Excerpt (from FinanceBench)
        source_a = {
            "source_id": f"{doc_name}_SEC_FILING",
            "source_type": "sec_10k_pdf_extract",
            "content": primary_text,
        }

        # Source B: Structured Corporate Fact Sheet / Secondary Filing View
        source_b = {
            "source_id": f"{company}_XBRL_SUMMARY",
            "source_type": "structured_xbrl_summary",
            "metadata": {
                "company": company,
                "document_ref": doc_name,
                "question_context": question,
                "reported_value": ground_truth_answer,
                "unit_scale": "AS_REPORTED",
            },
        }

        base_record = {
            "case_id": case_id,
            "company": company,
            "doc_name": doc_name,
            "question": question,
            "ground_truth_answer": ground_truth_answer,
            "expected_divergence": "CONFIRMED_MATCH",
            "sources": [source_a, source_b],
        }

        if idx < TARGET_CASES // 2:
            clean_cases.append(base_record)
        else:
            # Create controlled adversarial perturbations for evaluation metrics
            adv_record = copy.deepcopy(base_record)
            perturbation_type = ["SOURCE_CONFLICT", "SILENT_OMISSION", "SCHEMA_DRIFT"][
                idx % 3
            ]
            adv_record["expected_divergence"] = perturbation_type

            if perturbation_type == "SOURCE_CONFLICT":
                # Inject a realistic contradictory figure in the secondary source
                adv_record["sources"][1]["metadata"]["reported_value"] = (
                    f"{ground_truth_answer} [DISCREPANCY: +4.8% restated variance]"
                )
                adv_record["perturbation_note"] = (
                    "Injected numerical discrepancy in secondary XBRL summary."
                )

            elif perturbation_type == "SILENT_OMISSION":
                # Omit the metric completely from the secondary source
                adv_record["sources"][1]["metadata"]["reported_value"] = None
                adv_record["sources"][1]["metadata"]["status"] = "FIELD_OMITTED_IN_FILING"
                adv_record["perturbation_note"] = (
                    "Removed target metric from secondary source to test silent omission detection."
                )

            elif perturbation_type == "SCHEMA_DRIFT":
                # Rename field & alter unit scale without converting value
                val = adv_record["sources"][1]["metadata"].pop("reported_value")
                adv_record["sources"][1]["metadata"]["legacy_line_item_v1"] = val
                adv_record["sources"][1]["metadata"]["unit_scale"] = (
                    "UNVERIFIED_THOUSANDS_VS_MILLIONS"
                )
                adv_record["perturbation_note"] = (
                    "Renamed metric key and altered unit scale metadata to test schema drift."
                )

            dirty_cases.append(adv_record)

    clean_path = out_dir / "clean_split.json"
    dirty_path = out_dir / "dirty_split.json"

    clean_path.write_text(json.dumps(clean_cases, indent=2), encoding="utf-8")
    dirty_path.write_text(json.dumps(dirty_cases, indent=2), encoding="utf-8")

    print(f"Saved {len(clean_cases)} clean cases -> {clean_path}")
    print(f"Saved {len(dirty_cases)} adversarial cases -> {dirty_path}")


if __name__ == "__main__":
    build_benchmark()