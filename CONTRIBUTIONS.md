# Group 85 — Individual Contributions & Accountability Matrix

**Course:** Conversational AI (`S1-26_AIMLCZG521`) — Assignment 1 (Phase I)  
**Project:** P35 — Agricultural Knowledge Navigator  
**Repository:** https://github.com/rutukamtikar/conversational-ai-assignment-1-group-85 (`tag: assignment-1`)  
**Formula Calculation:** `5994 + 5889 + 5939 + 5912 = 23,734`; `23,734 mod 50 = 34`; `P = 34 + 1 = 35` (**P35**)

---

## 1. Four-Member Contribution Matrix

| Member | Registration No. | Technical Contribution | Owned Source Files / Functions / Tests | Repository Evidence (Commit IDs) | Video Timestamp |
|---|---|---|---|---|---|
| **Rutu Kamtikar** *(Coordinator)* | `2025AA05994` | Orchestrator, goal/action loop, short-term session state, CLI, Streamlit UI (L1–L3), architecture diagrams | `src/agri_navigator/agent.py` (`Agent`, `respond`, `_respond`, `_format`, `_log`), `src/agri_navigator/state.py` (`ConversationState`), `src/agri_navigator/cli.py`, `app.py`, `docs/make_diagrams.py`, `tests/test_agent.py`; scenarios/tests `T2`, `T3`, `N5` | `17a5a72`, `619c4f2`, `de58bd7`, `3a97a38`, `ac8ea39`, PR merge `7bf2386` | `00:04–02:08`, `22:06–27:33` |
| **Kamakshi Valli Jayanthi** | `2025AA05889` | Synthetic knowledge base, section chunking with metadata, local LSA/TF-IDF embeddings (L6), corpus quality & benchmark questions | `data/corpus/*.txt` (15 documents, 118 chunks), `src/agri_navigator/ingest.py` (`load_corpus`, `Chunk`, `_topic_for`, `_split_long`), `src/agri_navigator/embedder.py` (`LocalEmbedder`, `stem`, `analyzer`), `tests/test_corpus.py`, `tests/eval_questions.py`; test `R1` | `5b88164`, `73ba935`, `5424e13`, `9ec1beb`, PR merge `f0574da` | `02:09–07:58` |
| **Bhavya Sharma** | `2025AA05939` | Chroma vector store, hybrid dense+sparse retrieval, re-ranking, grounded extractive answer & citations, optional LLM validation, evaluation runner (L6, L7–L8) | `src/agri_navigator/config.py`, `src/agri_navigator/retriever.py` (`Retriever`, `search`, `Hit`), `src/agri_navigator/generator.py` (`build_answer`), `src/agri_navigator/llm.py` (`LLMClient`, `check_llm_output`, `generate`), `tests/test_llm.py`, `tests/check_llm.py`, `tests/run_llm_live.py`, `tests/run_eval.py`, `report/build_report.py`, `CONTRIBUTIONS.md`; tests `T1`, `T4`, `R2` | `7e355bf`, `585f923`, `26171e8`, `18ef1ca` *(+ local evidence & report build commit)* | `07:59–16:32` |
| **Nagabandi Chandana** | `2025AA05912` | Input/output validation, prescriptive policy guardrails, rule-based NLU & synonym expansion, end-to-end test/evidence runners & UI tests | `src/agri_navigator/guardrails.py` (`validate_input`, `is_prescriptive`, `validate_answer`), `src/agri_navigator/nlu.py` (`detect_crops`, `detect_topic`, `expand_query`, `detect_out_of_scope`), `tests/cases.py`, `tests/run_suite.py`, `tests/run_scenarios.py`, `tests/run_limitations.py`, `tests/test_ui.py`, `evidence/`; tests `T5`, `T6`, `N1`–`N4`, `N6`, `N7` | `db29136` | `16:33–22:05` |

---

## 2. Cross-Module Review & Technical Challenges Resolved

| Member | Cross-Module Review (Pair) | One Technical Challenge Resolved |
|---|---|---|
| **Rutu Kamtikar** | Reviews `src/agri_navigator/retriever.py` | Remembered crop leaked into general questions (e.g. `"What is IPM?"`); fixed using a raw-text routing probe (`retrieve-probe`) and general-vs-crop comparison before applying remembered state. |
| **Kamakshi Valli Jayanthi** | Reviews `src/agri_navigator/guardrails.py` | Weak retrieval on a small corpus (`"when to sow wheat"` initially ranked Harvest above Sowing); fixed with irregular/suffix stemming, domain stop-words, and contextual chunk headers (`crop + section`). |
| **Bhavya Sharma** | Reviews `src/agri_navigator/agent.py` | Answers mixed sentences from different crops into a single reply; fixed in `generator.py` by restricting candidate chunks to the top crop plus general notes (`allowed`) and enforcing a relative score floor (`0.6 * best`). |
| **Nagabandi Chandana** | Reviews `src/agri_navigator/ingest.py` & `embedder.py` | Out-of-scope and unanswerable crop-named questions (`"What is the price of cotton today?"`) returned unrelated crop facts; added explicit out-of-scope detection, vocabulary evidence checks, and negative tests `N2`, `N7`. |

---

## 3. Individual Contribution Declaration

We declare that the identified contributions are accurate, code and evaluation evidence are authentic, AI assistance is disclosed, and every member can explain and reproduce their own work.

| Member | Registration No. | Owned Source Files / Tasks | Commit IDs / Evidence | Signature / Date |
|---|---|---|---|---|
| Rutu Kamtikar | `2025AA05994` | Orchestrator, state, CLI, Streamlit UI, diagrams (`agent.py`, `state.py`, `cli.py`, `app.py`, `docs/make_diagrams.py`, `tests/test_agent.py`) | `17a5a72`, `619c4f2`, `de58bd7`, `3a97a38`, `ac8ea39`, `7bf2386` | `Rutu Kamtikar / 2026-12-11` |
| Kamakshi Valli Jayanthi | `2025AA05889` | Corpus, ingestion/chunking, local embeddings, corpus & eval datasets (`data/corpus/`, `ingest.py`, `embedder.py`, `test_corpus.py`, `eval_questions.py`) | `5b88164`, `73ba935`, `5424e13`, `9ec1beb`, `f0574da` | `Kamakshi Valli Jayanthi / 2026-12-11` |
| Bhavya Sharma | `2025AA05939` | Vector store, hybrid retrieval, grounded answers, LLM safeguards, eval & report (`config.py`, `retriever.py`, `generator.py`, `llm.py`, `test_llm.py`, `run_eval.py`, `report/build_report.py`) | `7e355bf`, `585f923`, `26171e8`, `18ef1ca` | `Bhavya Sharma / 2026-12-11` |
| Nagabandi Chandana | `2025AA05912` | Guardrails, NLU rules, scenario/suite/UI tests & evidence (`guardrails.py`, `nlu.py`, `cases.py`, `run_suite.py`, `run_scenarios.py`, `run_limitations.py`, `test_ui.py`) | `db29136` | `Nagabandi Chandana / 2026-12-11` |
