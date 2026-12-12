"""Structure-aware retrieval: an LLM picks sections from a filing's table of contents.

Inspired by STAIR (Kumar et al., arXiv:2609.03874), which addresses documents through their
structure. Not a reimplementation: STAIR is a fine-tuned model holding that structure in its
parameters. Here code extracts a section tree and a general LLM chooses from it.
"""

import re
from dataclasses import dataclass
from typing import Literal

from pydantic import Field, create_model

SYSTEM = """You find where figures are reported in an annual report, using only its table of
contents. Choose up to five sections most likely to contain the numbers needed to answer the
question, best first. Prefer the most specific section: a financial statement over the item that
contains it."""

# 10-K Items: number -> (title, ways its title starts once spaces are removed).
_ITEMS = {
    "1": ("Business", ("business",)),
    "1a": ("Risk Factors", ("riskfactors",)),
    "1b": ("Unresolved Staff Comments", ("unresolved",)),
    "2": ("Properties", ("propert",)),
    "3": ("Legal Proceedings", ("legal",)),
    "4": ("Mine Safety Disclosures", ("minesafety",)),
    "5": ("Market for Registrant's Common Equity", ("market",)),
    "6": ("Selected Financial Data", ("selected", "reserved", "[reserved")),
    "7": ("Management's Discussion and Analysis", ("management",)),
    "7a": ("Market Risk Disclosures", ("quantitative",)),
    "8": ("Financial Statements and Supplementary Data", ("financialstatements", "consolidated")),
    "9": ("Changes in and Disagreements with Accountants", ("changes",)),
    "9a": ("Controls and Procedures", ("controls",)),
    "9b": ("Other Information", ("otherinformation",)),
    "10": ("Directors, Executive Officers and Governance", ("directors",)),
    "11": ("Executive Compensation", ("executivecompensation",)),
    "12": ("Security Ownership", ("securityownership",)),
    "13": ("Certain Relationships and Related Transactions", ("certain",)),
    "14": ("Principal Accountant Fees and Services", ("principal",)),
    "15": ("Exhibits and Financial Statement Schedules", ("exhibit",)),
    "16": ("Form 10-K Summary", ("form10-k",)),
}

# Matched with all whitespace removed: filings break headings across lines and inside words.
_KINDS = (
    r"(?:comprehensive(?:income|loss|earnings|operations)|operations|income|earnings|cashflows?"
    r"|(?:stockholders|shareholders)['’]?(?:equity|deficit|investment)|changesin[a-z'’()]*equity"
    r"|(?:total)?equity|financialposition)"
)
_NOTES = r"notesto(?:the)?(?:condensed)?consolidatedfinancialstatements"
_STATEMENT = (
    rf"consolidated(?:balancesheets?|statements?of{_KINDS})|statements?ofconsolidated{_KINDS}"
)
# A heading starts with a capital and is not being referred to ("the Consolidated ...").
_HEADING = re.compile(
    r"(?<![Tt]he)(?<![Oo]ur)(?<![Ss]ee)(?<![Aa]ccompanying)"
    rf"(?:(?=[CSN])(?i:{_STATEMENT}|{_NOTES})|INCOMESTATEMENTS|BALANCESHEETS|CASHFLOWSSTATEMENTS)"
    r"(?!(?i:of))"
)
_MENTION = re.compile(_STATEMENT, re.IGNORECASE)
_HEAD_CHARS = 250  # a statement heading leads its page
_FRONT_PAGES = 10  # where a contents page can sit


def _statement_title(text: str) -> str:
    kind = text.lower()
    if "notesto" in kind:
        return "Notes to Consolidated Financial Statements"
    if "balancesheet" in kind or "financialposition" in kind:
        return "Consolidated Balance Sheets"
    for marker, name in (
        ("cashflow", "Cash Flows"),
        ("comprehensive", "Comprehensive Income"),
        ("equity", "Shareholders' Equity"),
        ("deficit", "Shareholders' Equity"),
        ("investment", "Shareholders' Equity"),
        ("operations", "Operations"),
        ("earnings", "Earnings"),
        ("income", "Income"),
    ):
        if marker in kind:
            return f"Consolidated Statements of {name}"
    return "Consolidated Financial Statements"


def _item_title(joined: str) -> str | None:
    """The Item a despaced line opens, if its number is followed by that Item's standard title."""
    for number, (title, openings) in _ITEMS.items():
        if not joined.lower().startswith(f"item{number}"):
            continue
        rest = joined[4 + len(number) :].lstrip(".:-—–|")
        if rest[:1] in ("[", rest[:1].upper()) and rest.lower().startswith(openings):
            return f"Item {number.upper()}. {title}"
    return None


@dataclass
class Section:
    id: str
    title: str
    start: int
    end: int
    level: int  # 1 for an Item, 2 for a statement or notes inside it


def _headings(pages: list[str]) -> list[tuple[int, int, int, str]]:
    """(page, offset, level, title) of each heading's first appearance, in document order.

    Offsets count non-space characters from the top of the page.
    """
    seen, found = set(), []
    for number, page in enumerate(pages):
        lines = ["".join(line.replace("\ufffd", " ").split()) for line in page.split("\n")]
        lines = [line for line in lines if line]
        whole = "".join(lines)
        contents = number < _FRONT_PAGES and len(re.findall(r"(?i)item\d", whole)) >= 5
        if contents:
            continue
        here = []
        offset = 0
        for position, line in enumerate(lines):
            if line[:4].lower() == "item" and (title := _item_title("".join(lines[position:][:10]))):
                here.append((offset, 1, title))
            offset += len(line)
        # A page naming three statements is an index of them or the auditor's report.
        listing = len({_statement_title(m) for m in _MENTION.findall(whole)}) >= 3
        heading = _HEADING.search(whole[:_HEAD_CHARS])
        if heading and not listing:
            here.append((heading.start(), 2, _statement_title(heading[0])))
        for offset, level, title in sorted(here):
            if title not in seen:
                seen.add(title)
                found.append((number, offset, level, title))
    return found


def parse_toc(pages: list[str]) -> list[Section]:
    """The section tree in document order; a level-2 section follows the Item that holds it."""
    headings = _headings(pages)
    if not headings:
        return [Section("S1", "Whole document", 0, len(pages) - 1, 1)]
    sections = []
    for index, (start, _, level, title) in enumerate(headings):
        following = next((h for h in headings[index + 1 :] if h[2] <= level), None)
        if following is None:
            end = len(pages) - 1
        else:
            page, offset = following[0], following[1]
            # A heading low on its page shares that page with the section before it.
            end = max(start, page if offset >= _HEAD_CHARS else page - 1)
        sections.append(Section(f"S{index + 1}", title, start, end, level))
    return sections


def expand(sections: list[Section], ids: list[str]) -> list[int]:
    """Pages of the chosen sections, best section first, each page once."""
    by_id = {section.id: section for section in sections}
    pages = [p for i in ids for p in range(by_id[i].start, by_id[i].end + 1)]
    return list(dict.fromkeys(pages))


async def retrieve(llm, model: str, question: str, sections: list[Section]):
    """(ranked pages, telemetry). The output schema admits only IDs from this document."""
    ids = tuple(section.id for section in sections)
    selection = create_model(
        "SectionSelection",
        sections=(list[Literal[ids]], Field(min_length=1, max_length=5)),
    )
    contents = "\n".join(
        f"{'  ' * (s.level - 1)}{s.id} | {s.title} | pages {s.start}-{s.end}" for s in sections
    )
    prompt = f"Question: {question}\n\nTable of contents:\n{contents}"
    output, telemetry = await llm.call("retriever", model, SYSTEM, prompt, selection)
    return expand(sections, output.sections), telemetry
