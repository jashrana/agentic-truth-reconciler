"""Dense and hybrid page retrieval over HelixDB, run embedded and in memory (no server).

Filings are stored as PageChunk nodes (doc, page_num, text, embedding). Embeddings come from a
local model and are cached on disk, so no API quota is spent.
"""

import hashlib
import os
import uuid
from pathlib import Path

import numpy as np
from helixdb import Client, InMemory, PropertyInput, dsl, g, read_batch, write_batch

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
_LABEL = "PageChunk"
_HITS = 50  # chunks fetched per search, enough to leave five distinct pages
_WRITE_BATCH = 100


def chunks(text: str, size: int = 180, stride: int = 150) -> list[str]:
    """Overlapping word windows short enough that the embedding model reads all of each."""
    words = text.replace("�", " ").split()
    if not words:
        return []
    starts = range(0, max(len(words) - (size - stride), 1), stride)
    return [" ".join(words[start : start + size]) for start in starts]


def rrf(*rankings: list[int], k: int = 60) -> list[int]:
    """Reciprocal rank fusion. Ties keep page order."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for place, page in enumerate(ranking, 1):
            scores[page] = scores.get(page, 0) + 1 / (k + place)
    return sorted(scores, key=lambda page: (-scores[page], page))


def fastembed_embedders(cache_dir: Path):
    """(embed passages, embed query) using a local ONNX model, downloaded on first use."""
    from fastembed import TextEmbedding

    model = TextEmbedding(EMBED_MODEL, cache_dir=str(cache_dir / "models"))
    return (
        lambda texts: np.array(list(model.embed(texts)), dtype=np.float32),
        lambda text: next(iter(model.query_embed(text))).tolist(),
    )


class HelixRAGRetriever:
    def __init__(self, embed_passages, embed_query, cache_dir: Path):
        self.embed_passages = embed_passages
        self.embed_query = embed_query
        self.cache_dir = cache_dir
        self.client = Client.embedded(InMemory(f"retrieval-{uuid.uuid4().hex}"))
        self._indexed = False

    def close(self) -> None:
        self.client.close()

    def add_filing(self, doc: str, pages: list[str]) -> None:
        rows = [(number, part) for number, page in enumerate(pages) for part in chunks(page)]
        if not rows:
            return
        vectors = self._vectors(doc, [part for _, part in rows])
        if not self._indexed:
            self._create_indexes(len(vectors[0]))
        for first in range(0, len(rows), _WRITE_BATCH):
            batch = write_batch()
            window = zip(rows[first : first + _WRITE_BATCH], vectors[first : first + _WRITE_BATCH])
            for index, ((number, part), vector) in enumerate(window):
                embedding = dsl.PropertyValue.f32_array(vector.tolist())
                properties = {
                    "doc": doc,
                    "page_num": number,
                    "text": part,
                    "embedding": PropertyInput.value(embedding),
                }
                batch = batch.var_as(f"n{index}", g().add_n(_LABEL, properties))
            self._run(batch.returning(["n0"]))

    def dense(self, doc: str, question: str) -> list[int]:
        vector = [float(value) for value in self.embed_query(question)]  # HelixDB rejects numpy
        return self._pages(g().vector_search_nodes(_LABEL, "embedding", vector, _HITS, doc))

    def bm25(self, doc: str, question: str) -> list[int]:
        return self._pages(g().text_search_nodes(_LABEL, "text", question, _HITS, doc))

    def hybrid(self, doc: str, question: str) -> list[int]:
        return rrf(self.dense(doc, question), self.bm25(doc, question))

    def _run(self, batch):
        return self.client.query(batch.to_query_request())

    def _create_indexes(self, dimension: int) -> None:
        cosine = dsl.VectorDistanceMetric.COSINE
        vectors = dsl.IndexSpec.node_vector(_LABEL, "embedding", dimension, cosine, "doc")
        words = dsl.IndexSpec.node_text(_LABEL, "text", "doc")
        batch = write_batch().var_as("v", g().create_index_if_not_exists(vectors))
        batch = batch.var_as("t", g().create_index_if_not_exists(words))
        self._run(batch.returning(["v", "t"]))
        self._indexed = True

    def _pages(self, search) -> list[int]:
        """Page numbers of the hits, best first, each listed once."""
        batch = read_batch().var_as("hits", search.value_map(["page_num"])).returning(["hits"])
        return list(dict.fromkeys(hit["page_num"] for hit in self._run(batch)["hits"]))

    def _vectors(self, doc: str, texts: list[str]):
        digest = hashlib.sha256("\x00".join([EMBED_MODEL, *texts]).encode("utf-8")).hexdigest()
        path = self.cache_dir / f"{doc}.npz"
        if path.exists():
            with np.load(path) as saved:
                if saved["digest"] == digest:
                    return saved["vectors"]
        vectors = self.embed_passages(texts)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        with temporary.open("wb") as handle:
            np.savez(handle, vectors=vectors, digest=digest)
        os.replace(temporary, path)
        return vectors
