"""Vector store + hybrid retrieval + re-ranking (L6 and the retrieval half of L7-L8).

Dense vectors live in a Chroma collection (cosine space) together with chunk metadata
(crop, topic, section). Query path:
  1. embed query (dense LSA + sparse TF-IDF)
  2. Chroma similarity search for a candidate pool (config.CANDIDATE_POOL), optionally filtered by crop metadata
  3. re-rank: fused = w_d * dense_sim + w_s * sparse_sim, + small bonus if topic matches
"""
from __future__ import annotations
from dataclasses import dataclass
import chromadb
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from . import config
from .embedder import LocalEmbedder
from .ingest import Chunk, load_corpus


@dataclass
class Hit:
    chunk: Chunk
    dense: float
    sparse: float
    score: float


class Retriever:
    def __init__(self, corpus_dir=config.CORPUS_DIR):
        self.chunks = load_corpus(corpus_dir)
        self.by_id = {c.chunk_id: c for c in self.chunks}
        texts = [self.embed_text(c) for c in self.chunks]
        self.embedder = LocalEmbedder().fit(texts)
        self._sparse_matrix = self.embedder.sparse(texts)
        self._index = {c.chunk_id: i for i, c in enumerate(self.chunks)}
        client = chromadb.EphemeralClient()
        name = "agri_chunks"
        try:
            client.delete_collection(name)
        except Exception:
            pass
        self.col = client.create_collection(name, metadata={"hnsw:space": "cosine"})
        self.col.add(
            ids=[c.chunk_id for c in self.chunks],
            embeddings=self.embedder.dense(texts).tolist(),
            documents=[c.text for c in self.chunks],
            metadatas=[{"crop": c.crop, "topic": c.topic, "section": c.section,
                        "doc_id": c.doc_id} for c in self.chunks],
        )

    @staticmethod
    def embed_text(c: Chunk) -> str:
        """Chunk text prefixed with its crop and section heading (contextual header)."""
        crop = "" if c.crop == "general" else c.crop
        return f"{crop} {c.section}. {c.text}"

    @property
    def crops(self) -> list[str]:
        return sorted({c.crop for c in self.chunks if c.crop != "general"})

    def search(self, query: str, crop: str | None = None, topic: str | None = None,
               k: int = config.TOP_K) -> list[Hit]:
        qd = self.embedder.dense([query])
        qs = self.embedder.sparse([query])
        where = {"crop": {"$in": [crop, "general"]}} if crop else None
        # candidate pool: the 20-dimensional dense vector alone is a noisy recall stage, so fetch a larger pool
        # and let the fused dense+sparse score decide which k to return
        n_cand = min(len(self.chunks), max(config.CANDIDATE_POOL, 4 * k))
        res = self.col.query(query_embeddings=qd.tolist(), n_results=n_cand, where=where)
        hits: list[Hit] = []
        for cid, dist in zip(res["ids"][0], res["distances"][0]):
            dense = max(0.0, 1.0 - float(dist))
            sparse = float(cosine_similarity(qs, self._sparse_matrix[self._index[cid]])[0, 0])
            ch = self.by_id[cid]
            score = config.DENSE_WEIGHT * dense + config.SPARSE_WEIGHT * sparse
            if topic and ch.topic == topic:
                score += 0.10
            hits.append(Hit(ch, dense, sparse, score))
        return sorted(hits, key=lambda h: h.score, reverse=True)[:k]
