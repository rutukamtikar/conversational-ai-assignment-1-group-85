"""Central configuration. All thresholds are tuned on the synthetic sample corpus."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = ROOT / "data" / "corpus"
LOG_DIR = ROOT / "evidence" / "logs"

MAX_INPUT_CHARS = 300      # input validation limit
TOP_K = 5                  # candidates fetched from the vector store
MIN_SCORE = 0.30           # below this fused score a chunk is treated as "not found"
MAX_ANSWER_SENTENCES = 3   # extractive answer length
MAX_RETRIES = 2            # extra retrieval attempts after the first
DENSE_WEIGHT = 0.5         # hybrid fusion weights (dense LSA vs sparse TF-IDF)
SPARSE_WEIGHT = 0.5
LLM_MIN_OVERLAP = 0.5       # min share of an LLM sentence's content words found in its cited note
GENERAL_MARGIN = 0.0        # margin by which a general note must beat crop notes for a self-contained crop-less question (strict 0.05 applies if the question refers back, e.g. 'it')
MIN_SPECIFIC_SPARSE = 0.20  # a crop-less question must match one crop's notes at least this lexically, else ask which crop
CANDIDATE_POOL = 20         # chunks fetched from Chroma before fused re-ranking (top-k is taken afterwards)
