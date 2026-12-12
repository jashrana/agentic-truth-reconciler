# Gold data is drafted by a non-Gemini model and reviewed by hand

Status: accepted (2026-12-12)

Claude drafts all 50 synthetic ledgers, gold line-item values and gold Formulas from the FinanceBench evidence, in a coding session. The pipeline under test runs on Gemini, so drafting with a different model family keeps the gold data from sharing its mistakes. An automated Self-Check confirms that each gold Formula applied to its gold values reproduces the FinanceBench answer, and the author reviews a summary diff before the data is committed.

## Considered options

- **Hand-written**: most independent, but many hours.
- **Model-drafted, review only Self-Check failures**: wrong labels or units that leave the answer unchanged would slip through.

## Consequences

- A case that fails the Self-Check is reported for review; gold values are never bent to fit the answer.
- Drafting and review are model-assisted, and the benchmark report must say so.
