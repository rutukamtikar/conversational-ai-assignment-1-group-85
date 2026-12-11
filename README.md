# Agricultural Knowledge Navigator (P35) - Conversational AI Assignment 1, Phase I

Group 85 | Course: Conversational AI (S1-26_AIMLCZG521) | Members: Rutu Kamtikar (coordinator, 2025AA05994),
Kamakshi Valli Jayanthi (2025AA05889), Bhavya Sharma (2025AA05939), Nagabandi Chandana (2025AA05912)

## Purpose
A Python conversational assistant (with a Streamlit browser chat UI and a command-line interface) that answers **general, non-prescriptive** crop-care questions
(rice, wheat, tomato, cotton, maize + general soil/water/pest notes) from a small **synthetic sample**
knowledge base (15 documents, 118 chunks), with a citation on every sentence. It asks which crop you mean when a question is
ambiguous, remembers the crop/topic across turns, retries retrieval when wording is unusual, and declines
requests for products, doses or quantities.

Project P35 was derived with the assignment formula: IDs 5994 + 5889 + 5939 + 5912 = 23734; 23734 mod 50 = 34; P = 35.
Selected L4-L8 capabilities: **L6** (embeddings, vector DB, hybrid retrieval) and **L7-L8** (chunking, re-ranking,
grounded cited answers, agentic retrieval: routing, clarification, retry). L4 and L5 are NOT claimed.

## Chat UI (Streamlit) and CLI
```bash
streamlit run app.py          # from the repository root; opens http://localhost:8501
```
The UI has a chat box, example-question buttons, a reset button, an answer-mode switch (LLM if a key is set / extractive only)
and an optional panel showing the agent trace and retrieval scores. The terminal version is still available (see Run).

### Running the UI inside a hosted notebook (e.g. RunPod-style platforms) - optional
Only needed if your lab platform blocks opening ports directly. The app listens on port 8501 (see `.streamlit/config.toml`).
In a notebook cell start the app in the background and embed it; replace the URL with YOUR session's proxy URL for port 8501:
```python
import subprocess, sys
subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", "8501", "--server.address", "0.0.0.0", "--server.headless", "true"])
from IPython.display import IFrame, display
display(IFrame("https://<your-pod-id>-8501.proxy.runpod.net/", width="100%", height=800))
```
This notebook route was NOT tested (it depends on the platform). If the page stays blank, adding
`--server.enableCORS false --server.enableXsrfProtection false` to the command is a common remedy behind proxies.

## Two modes
* **Extractive mode (default, no key):** answers are the best-matching sentences from the knowledge base.
* **LLM mode (optional):** with a Groq API key the assistant asks an LLM (default `openai/gpt-oss-20b`) to write a short
  answer from ONLY the retrieved notes. The reply is then checked (every sentence cited, citation numbers exist, no numbers
  that are not in the notes, word overlap with the cited note). If a check fails or the API errors, it falls back to the
  extractive answer. Dose/product requests, out-of-scope and not-found cases never reach the LLM.

### Enable LLM mode
1. Get a key at console.groq.com. 2. Copy `.env.example` to `.env` and replace `your-groq-key-here`. NEVER commit `.env`.
3. `python tests/check_llm.py` (one tiny real call; prints PASS/FAIL). 4. Start the CLI; the first line shows `[mode] LLM enabled`.
Use `--no-llm` or `USE_LLM=0` to force extractive mode.

## Architecture (see report/ and docs/ for diagrams)
user text -> input validation -> rule-based NLU (crop/topic) -> policy check -> decide (clarify | answer | decline)
-> Chroma vector search (dense LSA + sparse TF-IDF, crop metadata filter) -> re-rank -> grounded answer (LLM or extractive)
with `[n]` citations -> output validation -> state update + JSONL log.

## Prerequisites
Python 3.10+ (developed and tested on Python 3.12, Linux; `requirements.txt` uses minimum versions so older Pythons such as 3.11 can install; `requirements-tested.txt` holds the exact versions tested, which need Python 3.12). No API key, no GPU, no internet needed at run time.

See **RUN_LOCAL.md** for the full step-by-step Windows guide (setup, LLM key, tests, evidence, report rebuild).

## Setup
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run
```bash
cd src
python -m agri_navigator.cli            # add --trace to see the agent's actions
```
Commands: `/help`, `/crops`, `/reset`, `/quit`. Example input: `When should wheat be sown?` then `What about pests?`

## Tests and evidence (from the repository root)
```bash
python -m pytest -q tests               # 51 pytest tests (LLM tests use a fake model, UI tests use Streamlit's headless AppTest, 16 corpus-quality tests; no key needed)
python tests/run_eval.py all --save     # coverage benchmark: 98 questions (66 dev + 32 held-out) -> evidence/eval_all.json
python tests/run_suite.py               # writes evidence/test_results.md/.json (15 real executions)
python tests/run_scenarios.py           # writes evidence/transcripts/scenario_S1..S6.txt
python tests/run_limitations.py         # writes evidence/known_limitations.txt
python tests/check_llm.py               # needs .env key: one real LLM call
python tests/run_llm_live.py            # needs .env key: scenarios with the real LLM -> evidence/transcripts_llm/
```

## Repository layout
`app.py` Streamlit UI | `src/agri_navigator/` code | `data/corpus/` synthetic knowledge base | `tests/` tests + runners | `evidence/` real outputs |
`docs/` diagrams | `report/` PDF report | `CONTRIBUTIONS.md` | `STREAM_LINK.txt` | `.env.example`

## Limitations (observed, see evidence/known_limitations.txt)
One crop per question; no typo handling; English only; lay wording that the notes do not contain is not matched (vocabulary mismatch is the main remaining failure, see report 5.6/7.2); the router sometimes asks for a crop although a general note would answer; embeddings are a corpus-trained LSA model (not a pretrained
neural model); extractive answers cannot reason; LLM answers are only checked lexically (cannot catch e.g. negation errors); some unanswerable crop-named questions
still return loosely related notes; the knowledge base is synthetic sample text, NOT agronomic advice.

## Knowledge base
`data/corpus/` holds 15 synthetic documents: five crops (rice, wheat, maize, cotton, tomato) with 13-16 focused sections each (season and sowing, growth stages and duration, varieties and seed, land preparation, nursery/spacing, water, soil and nutrients, nutrient deficiency symptoms, weed management, one section per named pest or disease, climate, cropping systems, harvest and storage) and ten general notes (soil health, water conservation, pest management, weather and climate risk, post-harvest storage, local expert help, organic farming, cropping systems and crop calendar, seed care, nutrient deficiency). Format: `TITLE:`, `CROP:`, then `## Section` blocks; one section = one chunk (max 120 words). `tests/test_corpus.py` checks structure and fails if a chunk contains a dose or quantity.

Coverage benchmark (`tests/eval_questions.py`, scored by `tests/run_eval.py`): corpus v1 (32 chunks) 48% dev / 44% held-out; current v3 (118 chunks plus agent fixes) 98% dev / 78% held-out. The benchmark is self-written, so treat it as indicative. See report section 5.6.

## Data and safety
All documents in `data/corpus/` are synthetic educational sample text written for this assignment. No personal data,
passwords or API keys are used. The assistant gives no product, dose or quantity advice.

## Team ownership
See `CONTRIBUTIONS.md`.
