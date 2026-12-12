"""Table-of-contents tree and section selection, on synthetic filing pages."""

import pytest
from pydantic import ValidationError

from agentic_truth_reconciler.models import CallTelemetry
from evals.stair_retriever import expand, parse_toc, retrieve

FILLER = "\n".join(f"filler text number {i}" for i in range(20))
PAGES = [
    # 0: contents page, ignored
    ("TABLE OF CONTENTS\nItem 1. Business 3\nItem 2. Properties 4\nItem 7. Analysis 5\n"
    "Item 8. Financial Statements 6\nItem 9. Changes 9"),
    "PART I\nItem 1.\xa0 Business\n" + FILLER,
    "Item 2. Properties\n" + FILLER,
    # 3: a cross-reference and a late mention are not headings
    "Item 7. Management's Discussion\nsee\nItem 8 of this report\n" + FILLER
    + "\nConsolidated Balance Sheets",
    "Item 8. Financial Statements and Supplementary Data\n" + FILLER,
    # 5: index of statements, ignored
    ("Index\nConsolidated Balance Sheets 6\nConsolidated Statements of Earnings 7\n"
    "Consolidated Statements of Cash Flows 8"),
    "Table of Contents\nConsolidated�Balance\xa0Sheets\n" + FILLER,
    "ACME INC.\nCONSOLIDATED STATEMENTS OF EARNINGS\n" + FILLER,
    "Notes to Consolidated Financial Statements\n" + FILLER,
    "Notes to Consolidated Financial Statements (continued)\n" + FILLER,
    "Item 9. Changes in and Disagreements\n" + FILLER,
]


def test_tree_of_items_and_statements():
    tree = [(s.title, s.level, s.start, s.end) for s in parse_toc(PAGES)]
    assert tree == [
        ("Item 1. Business", 1, 1, 1),
        ("Item 2. Properties", 1, 2, 2),
        ("Item 7. Management's Discussion and Analysis", 1, 3, 3),
        ("Item 8. Financial Statements and Supplementary Data", 1, 4, 9),
        ("Consolidated Balance Sheets", 2, 6, 6),
        ("Consolidated Statements of Earnings", 2, 7, 7),
        ("Notes to Consolidated Financial Statements", 2, 8, 9),
        ("Item 9. Changes in and Disagreements with Accountants", 1, 10, 10),
    ]
    assert [s.id for s in parse_toc(PAGES)] == [f"S{i}" for i in range(1, 9)]


def test_a_document_without_headings_is_one_section():
    [only] = parse_toc(["nothing", "here"])
    assert (only.start, only.end) == (0, 1)


def test_selected_sections_expand_to_pages_in_rank_order():
    sections = parse_toc(PAGES)
    assert expand(sections, ["S6", "S4", "S5"]) == [7, 4, 5, 6, 8, 9]


async def test_model_picks_from_the_table_of_contents():
    seen = []

    class FakeLLM:
        async def call(self, role, model, system, prompt, output_type):
            seen.append((role, prompt, output_type))
            telemetry = CallTelemetry(
                role=role, model=model, latency_s=1, wait_s=0, input_tokens=1, output_tokens=1
            )
            return output_type(sections=["S6", "S5"]), telemetry

    pages, telemetry = await retrieve(FakeLLM(), "m", "What were earnings?", parse_toc(PAGES))
    [(role, prompt, output_type)] = seen
    assert pages == [7, 6] and telemetry.role == role == "retriever"
    assert "What were earnings?" in prompt
    assert "S6 | Consolidated Statements of Earnings | pages 7-7" in prompt
    for bad in (["S99"], [], ["S1"] * 6):
        with pytest.raises(ValidationError):
            output_type(sections=bad)


@pytest.mark.parametrize(
    ("page", "title"),
    [
        ("NETFLIX, INC.\nCONSOLIDATED STATEMENTS OF\nCASH FLOWS(in thousands)",
         "Consolidated Statements of Cash Flows"),
        ("SQUARE, INC.\nCONSOLIDATED STATEME\nNTS OF COMPREHENSIVE INCOME (LOSS)(In thousands)",
         "Consolidated Statements of Comprehensive Income"),
        ("Table of Contents\nNIKE, Inc. Consolidated Statements of Income\nYear Ended May 31,",
         "Consolidated Statements of Income"),
        ("MGM\nRESORTS\nINTERNATI\nONAL\nAND\nSUBSIDIARIES\nCONSOLIDATED\nBALANCE\nSHEETS",
         "Consolidated Balance Sheets"),
        ("PART II\nItem 8\nINCOME STATEMENTS\n(In millions)", "Consolidated Statements of Income"),
        ("ITEM\n8.\nFINANCIAL\nSTATEMENTS", "Item 8. Financial Statements and Supplementary Data"),
        ("ITEM 1  Business", "Item 1. Business"),
        ("Item 1B. Unresolved Staff Comments", "Item 1B. Unresolved Staff Comments"),
    ],
)
def test_heading_layouts_seen_in_real_filings(page, title):
    assert [s.title for s in parse_toc([page])] == [title]


@pytest.mark.parametrize(
    "page",
    [
        "Item 1A . As a result, our market position could suffer",
        "Item 7, \"Management's Discussion and Analysis\" covers this",
        ("Report of Independent Registered Public Accounting Firm\n"
        "We have audited the accompanying Consolidated Balance Sheets of Acme"),
        "as shown in the Consolidated Statements of Cash Flows, cash rose",
        "cash on our consolidated balance sheets rose",
    ],
)
def test_prose_is_not_a_heading(page):
    assert [s.title for s in parse_toc([page])] == ["Whole document"]
