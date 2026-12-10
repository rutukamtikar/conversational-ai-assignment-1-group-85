"""Local embedding model (L6: embeddings).

No internet model download is needed. Text is normalised (light suffix stemming,
domain stop-words), vectorised with TF-IDF and reduced with truncated SVD (Latent
Semantic Analysis) to dense, L2-normalised vectors. The sparse TF-IDF vectors are kept
for the hybrid (dense + sparse) score.
"""
from __future__ import annotations
import re
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.preprocessing import normalize

# words that carry no topical signal in this domain
DOMAIN_STOP = {"grow", "growing", "grown", "grows", "crop", "crops", "plant", "plants",
               "farm", "farmer", "farmers", "need", "needs", "good", "best", "use", "used",
               "help", "helps", "tell", "know", "please", "basics", "synthetic", "sample",
               "cultivation", "common", "commonly", "usually", "generally"}
STOP = set(ENGLISH_STOP_WORDS) | DOMAIN_STOP
IRREGULAR = {"sown": "sow", "sowed": "sow", "sowing": "sow", "planted": "plant",
             "irrigations": "irrigat", "irrigate": "irrigat", "irrigation": "irrigat",
             "diseases": "disease", "pests": "pest"}


def stem(tok: str) -> str:
    if tok in IRREGULAR:
        return IRREGULAR[tok]
    for suf in ("ation", "ing", "ed", "es", "ly", "s"):
        if tok.endswith(suf) and len(tok) - len(suf) >= 3:
            base = tok[: -len(suf)]
            if suf in ("ing", "ed") and len(base) > 3 and base[-1] == base[-2] and base[-1] in "bdgmnprt":
                base = base[:-1]          # dropping -> drop, planned -> plan
            return base
    return tok


def analyzer(text: str) -> list[str]:
    toks = [stem(t) for t in re.findall(r"[a-z]+", text.lower())]
    toks = [t for t in toks if t not in STOP and len(t) > 1]
    bigrams = [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
    return toks + bigrams


class LocalEmbedder:
    def __init__(self, dims: int = 20):
        self.dims = dims
        self.tfidf = TfidfVectorizer(analyzer=analyzer, sublinear_tf=True)
        self.svd: TruncatedSVD | None = None

    def fit(self, texts: list[str]) -> "LocalEmbedder":
        X = self.tfidf.fit_transform(texts)
        k = max(2, min(self.dims, X.shape[0] - 1, X.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=k, random_state=42).fit(X)
        return self

    def sparse(self, texts: list[str]):
        return self.tfidf.transform(texts)

    def dense(self, texts: list[str]) -> np.ndarray:
        assert self.svd is not None, "embedder not fitted"
        return normalize(self.svd.transform(self.sparse(texts)))
