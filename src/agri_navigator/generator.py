"""Grounded answer generation (L7-L8: grounding and citation-aware responses).

Extractive: the answer is assembled ONLY from sentences found in retrieved chunks, so it
cannot state anything that is not in the knowledge base. Each sentence is tagged [n] with
the retrieved source it came from.
"""
from __future__ import annotations
import re
from sklearn.metrics.pairwise import cosine_similarity

from . import config
from .retriever import Hit, Retriever


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def build_answer(retriever: Retriever, query: str, hits: list[Hit]):
    """Return (sentences[(text, source_no)], sources[Hit]) from the best hits."""
    best = hits[0].score
    top_crop = hits[0].chunk.crop
    # keep sources consistent: a general answer uses only general notes; a crop answer
    # may use that crop's notes plus general notes (never another crop's notes)
    allowed = {"general"} if top_crop == "general" else {top_crop, "general"}
    chosen = [h for h in hits if h.chunk.crop in allowed
              and h.score >= max(config.MIN_SCORE, 0.6 * best)][:2]
    qvec = retriever.embedder.sparse([query])
    cands = []  # (score, chunk_idx, sent_idx, text)
    for ci, h in enumerate(chosen):
        for si, s in enumerate(_sentences(h.chunk.text)):
            sim = float(cosine_similarity(qvec, retriever.embedder.sparse([s]))[0, 0])
            cands.append((sim + (0.05 if si == 0 else 0.0) + 0.1 * h.score, ci, si, s))
    cands.sort(reverse=True)
    top = sorted(cands[: config.MAX_ANSWER_SENTENCES], key=lambda t: (t[1], t[2]))
    sentences = [(s, ci + 1) for _, ci, _, s in top]
    return sentences, chosen
