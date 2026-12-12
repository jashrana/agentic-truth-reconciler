# Compare flat, vector and structure-aware retrieval

Status: accepted (2026-12-12)

The pipeline is handed the gold pages, so retrieval is benchmarked on its own: rank every page of each case's 10-K against the raw question, and score MRR@5, NDCG@5 and Recall@5 against FinanceBench's `evidence_page_num` (zero-based).

| Method | How |
|---|---|
| Flat BM25 | Our own BM25 over whole pages |
| HelixDB dense | `bge-small-en-v1.5` embeddings of overlapping word windows; a page takes its best window |
| HelixDB hybrid | HelixDB vector and BM25 rankings, joined by reciprocal rank fusion (k=60) |
| STAIR-inspired | Code extracts a tree of Items and statements; the worker model picks up to five sections, which expand to pages |

## Choices

- **HelixDB runs embedded and in memory** (`helix-db` + `helix-db-embedded`), so there is no server or Docker to run. No fallback index was built: wheels exist for Windows, Linux and macOS.
- **Embeddings are local** (`fastembed`), so no API quota is spent. `fastembed` needs `huggingface-hub<2`, which lowered that project dependency's floor.
- **The structure method is not STAIR.** STAIR (Kumar et al., arXiv:2609.03874) is a fine-tuned Differentiable Search Index that holds document structure in model parameters. Ours prompts a general LLM with a table of contents. The report says so.
- **Heading extraction is rule-based** and was developed against the same 44 filings it is scored on, so its quality on unseen filings is unmeasured.

## Consequences

The comparison is not like for like: only the structure method calls an LLM, and it sees section titles that name the statements FinanceBench questions often ask about.
