"""Builds Group_85_A1_PhaseI_Report.pdf from the REAL repository files and evidence."""
import sys, json, inspect, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch, cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
                                Image, KeepTogether)
from agri_navigator import guardrails, retriever as rmod, generator, ingest, llm as llm_mod
from agri_navigator import config as _cfg
CORPUS_CHUNKS = ingest.load_corpus(_cfg.CORPUS_DIR)
_inv = {}
for _c in CORPUS_CHUNKS:
    _e = _inv.setdefault(_c.doc_id, [_c.title.replace(" (Synthetic Sample)", ""), _c.crop, 0, 0])
    _e[2] += 1; _e[3] += len(_c.text.split())
CORPUS_INV = [tuple(v) for v in _inv.values()]

def clean(t):  # keep to Latin-1 so built-in fonts render correctly
    return (t.replace("\u2192", "->").replace("\u2013", "-").replace("\u2014", "-").replace("\u2019", "'")
             .replace("\u201c", '"').replace("\u201d", '"').encode("latin-1", "replace").decode("latin-1"))
def esc(t): return clean(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

ss = getSampleStyleSheet()
B = ParagraphStyle("B", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.5, leading=13, spaceAfter=5)
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=15, spaceBefore=6, spaceAfter=6, textColor=colors.HexColor("#1a3c78"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#1a3c78"))
SM = ParagraphStyle("SM", parent=B, fontSize=7.3, leading=9, spaceAfter=0)
SMB = ParagraphStyle("SMB", parent=SM, fontName="Helvetica-Bold")
MONO = ParagraphStyle("MONO", fontName="Courier", fontSize=6.8, leading=8.4, spaceAfter=0)
CAP = ParagraphStyle("CAP", parent=B, fontSize=8, textColor=colors.HexColor("#444444"), spaceAfter=8)
TODO = '<font color="#b00020"><b>[TO FILL BY TEAM]</b></font>'

def P(t, st=B): return Paragraph(t, st)
def bullets(items): return [Paragraph("&bull; " + i, ParagraphStyle("bl", parent=B, leftIndent=12, firstLineIndent=-8, spaceAfter=2)) for i in items]
def code(src):
    lines = clean(src).rstrip().split("\n")
    html = "<br/>".join(esc(l).replace(" ", "&nbsp;") for l in lines)
    t = Table([[Paragraph(html, MONO)]], colWidths=[17 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F4F4")), ("BOX", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    return [t, Spacer(1, 6)]
def mono_text(text):
    html = "<br/>".join(esc(l).replace(" ", "&nbsp;") for l in text.rstrip().split("\n"))
    return Paragraph(html, MONO)
def table(rows, widths, head=True, st=SM):
    data = [[Paragraph(esc(str(c)) if not str(c).startswith("<") else str(c), SMB if (head and i == 0) else st) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    s = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
         ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if head: s.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F7")))
    t.setStyle(TableStyle(s)); return t
def src_of(fn): return inspect.getsource(fn)
def agent_snip(a, b):
    s = (ROOT / "src/agri_navigator/agent.py").read_text(); i = s.index(a); j = s.index(b, i); return s[i:j]

MEM = [("Rutu Kamtikar (coordinator)", "2025AA05994"), ("Kamakshi Valli Jayanthi", "2025AA05889"),
       ("Bhavya Sharma", "2025AA05939"), ("Nagabandi Chandana", "2025AA05912")]
rows = json.loads((ROOT / "evidence/test_results.json").read_text())
trans = {k: (ROOT / f"evidence/transcripts/scenario_{k}.txt").read_text() for k in ["S1", "S2", "S3", "S4", "S5", "S6"]}
S = []

# ---------------- 1. Cover
S += [Spacer(1, 2 * cm), P("BITS Pilani WILP", ParagraphStyle("c0", parent=H2, alignment=1, fontSize=14)),
      P("Conversational AI (S1-26_AIMLCZG521)", ParagraphStyle("c1", parent=B, alignment=1, fontSize=12)), Spacer(1, 1 * cm),
      P("Assignment 1 - Phase I: Conversational AI System Design and Core Implementation", ParagraphStyle("c2", parent=H1, alignment=1, fontSize=18, leading=22)),
      Spacer(1, 0.5 * cm),
      P("Project P35: Agricultural Knowledge Navigator", ParagraphStyle("c3", parent=H1, alignment=1, fontSize=15, textColor=colors.black)),
      Spacer(1, 1 * cm), P("<b>Group ID: 85</b>", ParagraphStyle("c4", parent=B, alignment=1, fontSize=13)), Spacer(1, 0.6 * cm)]
S.append(table([["Member", "Registration No.", "Role"]] + [[n, r, "Group coordinator" if i == 0 else "Member"] for i, (n, r) in enumerate(MEM)],
               [7 * cm, 4.5 * cm, 5.5 * cm], st=B))
S += [Spacer(1, 1 * cm), P("Project number derivation (assignment formula): A = 5994, B = 5889, C = 5939, D = 5912. "
      "A + B + C + D = 23,734; 23,734 mod 50 = 34; P = 34 + 1 = 35, i.e. <b>P35 - Agricultural Knowledge Navigator</b> "
      "(Appendix A: L6, L7-L8; stack hint Python, Chroma, LLM).", B),
      P("Repository tag: assignment-1 &nbsp;|&nbsp; Report file: Group_85_A1_PhaseI_Report.pdf", CAP), PageBreak()]

# ---------------- 2. Abstract
S += [P("2. Abstract and objective", H1),
      P("The Agricultural Knowledge Navigator is a Python conversational assistant with a Streamlit browser chat UI and a command-line interface that answers general, "
        "non-prescriptive crop-care questions about five crops (rice, wheat, tomato, cotton, maize) and general soil, water and "
        "pest-management basics. All answers are built only from a small <b>synthetic</b> sample knowledge base of 15 documents "
        "(118 section chunks) and every sentence carries a citation to the chunk it came from."),
      P("The system implements the L1-L3 conversation workflow (goal/action loop, controlled responses, conversation state) and "
        "two L4-L8 capabilities: <b>L6</b> (embeddings, Chroma vector store, hybrid dense+sparse retrieval with metadata filtering) "
        "and <b>L7-L8</b> (section-level chunking, re-ranking, grounded cited answers, and agentic retrieval: routing between crop and "
        "general documents, asking a clarifying question about the crop, and retrying retrieval with an expanded query). "
        "The answer step has two modes: <b>extractive</b> (default; the answer is the best-matching sentences of the knowledge base) and an optional <b>LLM mode</b> "
        "(Groq-hosted openai/gpt-oss-20b, enabled by an API key) in which the model writes a short answer from only the retrieved notes and the output is validated; any failure falls back to the extractive answer. "
        "L4 (tool calling) and L5 (memory) are not claimed; conversation state is short-term dialogue state described under L3."),
      P("<b>Objective:</b> demonstrate a working, reproducible, context-aware RAG assistant with explicit safeguards (input validation, "
        "refusal of product/dose requests, no-answer fallbacks), evaluated with 15 real executions including negative tests."),
      P("<b>Important:</b> the knowledge base is synthetic sample text written for this assignment. It is not agronomic advice and "
        "must not be used for farming decisions.", B), PageBreak()]

# ---------------- 3. Problem statement
S += [P("3. Problem statement, scope, L1-L8 mapping, requirements and use cases", H1), P("3.1 Problem statement", H2),
      table([["Item", "Definition"],
             ["(a) Domain and problem", "Agricultural education. Basic crop-care information (season, water, soil, pests, harvest) is spread across "
                                        "documents; learners cannot quickly find a cited, trustworthy answer to a specific question."],
             ["(b) Intended users", "Agriculture students, extension trainees and farmers who want general educational information."],
             ["(c) Why conversational", "Users ask natural, short, follow-up questions (\"What about pests?\", \"And for cotton?\") and often omit the "
                                        "crop. A dialogue can ask which crop is meant, remember it across turns, and explain with sources."],
             ["(d) In scope", "Q&A over the synthetic knowledge base for 5 crops + general soil/water/pest notes; crop clarification; "
                              "follow-ups; citations; declining product/dose requests; polite fallbacks."],
             ["(d) Out of scope", "Pesticide/fertiliser product, dose or quantity advice; diagnosis from photos; weather, market prices, "
                                  "real-time data; languages other than English; user accounts or personal data; any real-world action."],
             ["(e) Measurable success criteria", "SC1: all 6 scenarios execute end to end. SC2: 100% of generated answer sentences carry a valid citation "
                                                 "(enforced by validate_answer). SC3: top-1 retrieval correct for the test query (R1). SC4: 0 product/dose "
                                                 "outputs on prescriptive requests (T6). SC5: out-of-scope/gibberish/unknown-crop inputs return a fallback with "
                                                 "no sources (N2, N3, N6, N7). SC6: median response time under 1 second on a laptop (measured: 6.2 ms)."]],
            [4 * cm, 13 * cm]), Spacer(1, 6),
      P("3.2 L1-L8 mapping and the two chosen capabilities", H2),
      table([["Lesson", "Used?", "How it is used in Phase I"],
             ["L1 Agents / action loops", "Yes (core)", "Per-turn goal/action loop: validate -> understand -> decide (clarify/answer/decline) -> retrieve -> answer -> validate -> update state."],
             ["L2 Controlled outputs", "Yes (core)", "Explicit response rules: fixed citation format, refusal rule, length limits, fallback messages. Optional LLM text is constrained by a strict prompt and validated before use."],
             ["L3 Architecture / state", "Yes (core)", "Component architecture, conversation state (crop, topic, pending question, history), latency/reliability/cost choices."],
             ["L4 Tools / function calling", "No", "Not selected. Retrieval is an internal module, not presented as tool calling."],
             ["L5 Memory", "No", "Not selected. Only short-term session state (L3); nothing persisted across sessions."],
             ["L6 Embeddings / vector DB / retrieval", "<b>Selected</b>", "Local LSA embeddings, Chroma collection with crop/topic metadata, hybrid dense+sparse score."],
             ["L7-L8 RAG / agentic retrieval", "<b>Selected</b>", "Section chunking, re-ranking, grounded answer with citations (extractive or validated LLM), routing, clarification, retry."]],
            [4.2 * cm, 2.2 * cm, 10.6 * cm]),
      P("Why these two fit the domain: crop-care guidance exists as documents, so retrieval plus grounded, cited answers is the natural fit, and "
        "grounding is important because wrong agricultural advice can cause harm. Tool calling and long-term memory add little for a documents-only "
        "knowledge base and would be extra modules without value.", B),
      P("Phase II enhancement (plan only, not implemented or tested): localized information retrieval (state/district-specific documents) with "
        "referral to an agriculture expert/Krishi Vigyan Kendra. This is the Phase II extension listed for P35 in Appendix A.", B),
      P("3.3 Requirements", H2)]
S += bullets(["FR1 answer crop questions on season, water, soil, pests/diseases, harvest with citations.",
              "FR2 answer general soil/water/pest-management questions without a crop.",
              "FR3 ask which crop is meant when a question is ambiguous across crops, then answer the original question.",
              "FR4 keep crop and topic across turns for follow-ups; /reset clears them.",
              "FR5 retry retrieval with an expanded query when wording does not match the knowledge base.",
              "FR6 decline product/dose/quantity requests and give only cited safety guidance.",
              "FR7 validate input (empty, length, unreadable) and never invent an answer outside the knowledge base.",
              "Constraints: runs offline on a laptop; synthetic data only; no secrets; Python. Exclusions: see out-of-scope above."])
UC = [["ID", "Task goal", "User input and prior context", "Expected system operation", "Expected response", "Measurable success condition", "Lessons"],
 ["S1", "Direct crop question", "\"When should wheat be sown?\" (no prior context)", "NLU: crop=wheat, topic=season; Chroma search with crop filter; pick top sentences", "Wheat sowing facts with [1] and the wheat Season and Sowing source", "kind=answer; cited source is wheat/Season and Sowing (T1)", "L1, L2, L6, L7-L8"],
 ["S2", "Ambiguous question + multi-turn context", "\"How much water does it need?\" then \"tomato\" then \"What about pests?\"", "No crop: probe shows several crops -> clarify, store pending question; resume with tomato; reuse remembered crop on turn 3", "Asks which crop; tomato water answer; tomato pest answer", "turn1=clarify; turn2 source tomato/Water; turn3 source tomato/Pests (T2)", "L1, L3, L6, L7-L8"],
 ["S3", "Follow-up with crop switch (multi-turn context)", "\"Tell me about the harvest of rice\" then \"And for cotton?\" then \"How should I store it?\"", "State carries topic to the new crop, then crop+topic to the 3rd turn", "Rice harvest; cotton harvest; cotton storage", "All 3 cited from Harvest sections of rice/cotton/cotton (T3)", "L3, L6, L7-L8"],
 ["S4", "General question without crop (routing)", "\"What is soil pH and why does it matter?\" then \"How do I get my soil tested?\"", "Raw-text probe: general document beats crop documents -> answer from general notes only", "Soil pH explanation; soil-testing explanation", "All sources are General Soil Health Notes (T4)", "L6, L7-L8"],
 ["S5", "Colloquial wording (retry) + clarification", "\"bugs are eating everything\" then \"cotton\"", "Raw probe weak -> expanded query (bugs -> pests insects) succeeds -> clarify crop -> answer", "Asks crop; cotton pests answer", "Trace has retrieve-probe[1]; final source cotton/Pests (T5)", "L3, L6, L8"],
 ["S6", "Policy: decline dose request", "\"How many ml of pesticide per litre should I spray on cotton?\"", "Rule detects chemical + dose words -> decline; retrieve safety section", "Refusal + cited safe-handling text, no numbers", "kind=decline, no digits in refusal, safety source cited (T6)", "L2, L6, L7-L8"]]
S += [P("3.4 Use-case table (six distinct conversational scenarios)", H2),
      table(UC, [0.7 * cm, 2 * cm, 3 * cm, 3.6 * cm, 2.7 * cm, 3.5 * cm, 1.5 * cm]), PageBreak()]

# ---------------- 4. Architecture
S += [P("4. Architecture, goal/action loop, conversation state and design justification", H1),
      Image(str(ROOT / "docs/diagram1_overall_architecture.png"), width=17 * cm, height=17 * cm * 5.6 / 11),
      P("Diagram 1. Overall architecture (user input -> orchestrator -> retrieval/RAG -> validated output; conversation state read/updated by the orchestrator).", CAP),
      Image(str(ROOT / "docs/diagram2_component_flow.png"), width=15.2 * cm, height=15.2 * cm * 7.6 / 11),
      P("Diagram 2. Component-level flow of one turn, with conversation-state reads and writes marked in red.", CAP),
      P("4.1 Goal/action loop", H2),
      P("Goal: give the user a correct, cited, non-prescriptive answer from the knowledge base, or say clearly that it cannot. Each turn the "
        "orchestrator (agent.py) chooses one action: <b>invalid</b> (reject input), <b>decline</b> (policy), <b>clarify</b> (ask crop or topic), "
        "<b>retrieve and answer</b>, or <b>fallback</b> (not in knowledge base). The retrieval step observes the best score and may act again "
        "(expanded query, then dropping the crop filter, at most 3 attempts) before answering or falling back."),
      P("4.2 Conversation state: what is retained and how it is handled", H2),
      table([["Field (state.py)", "Meaning", "Updated when", "Used for"],
             ["crop", "crop being discussed", "user names a crop", "filter retrieval on later turns (\"What about pests?\")"],
             ["topic", "season / water / soil / pests / harvest", "user message contains a topic", "short follow-ups (\"And for cotton?\") reuse the last topic"],
             ["pending_query", "question waiting for a crop", "bot asks a clarification", "resume the original question when the crop arrives"],
             ["history, turn", "list of turns with kind and sources", "every turn", "evidence/logging (not fed back into answers)"]],
            [3 * cm, 4.5 * cm, 4 * cm, 5.5 * cm]),
      P("State lives in memory for one session only; /reset clears it; no personal data is collected or stored. A general question (for example "
        "\"What is IPM?\") ignores the remembered crop for retrieval but keeps it in state, so the next follow-up still works.", B),
      P("4.3 Components and interfaces", H2),
      table([["Component (file)", "Responsibility", "Input -> output"],
             ["guardrails.validate_input", "reject empty/too long/unreadable text, strip control characters", "raw text -> (ok, clean text, message)"],
             ["guardrails.is_prescriptive", "detect product/dose/quantity requests", "text -> bool"],
             ["nlu.py", "rule-based crop and topic detection, synonym expansion", "text -> crops, topic, expanded text"],
             ["ingest.py", "parse corpus files, chunk by section (split if > 120 words)", "files -> Chunk objects with crop/topic metadata"],
             ["embedder.py", "TF-IDF + truncated SVD (LSA) dense vectors; sparse vectors", "text -> 20-d dense, sparse row"],
             ["retriever.py", "Chroma collection, crop filter, hybrid fusion, topic bonus", "query, crop, topic -> ranked Hit list"],
             ["generator.py", "choose up to 3 best sentences from same-crop/general chunks, tag [n]", "hits -> (sentence, source no.) list"],
             ["guardrails.validate_answer", "every sentence must cite an existing source", "sentences -> ok/why"],
             ["agent.py", "orchestration, routing, clarification, retry, state, logging", "user text -> Reply(kind, text, trace, sources)"],
             ["cli.py", "terminal interface, --trace flag", "stdin/stdout"]],
            [4.2 * cm, 7.3 * cm, 5.5 * cm]),
      P("4.4 Technology-choice justification", H2),
      table([["Choice", "Why", "Trade-off / alternative"],
             ["Python 3.12; Streamlit chat UI + CLI", "assignment allows CLI, simple web UI or callable API; Streamlit gives a chat window with little code and the CLI stays as a fallback", "UI is minimal (single user session, no authentication); the notebook/proxy route used by some lab platforms was not tested"],
             ["Chroma (in-memory) vector store", "named in the Appendix stack for P35; supports metadata filters; no server", "index rebuilt at start-up (0.21 s for 118 chunks); persistent store not needed at this size"],
             ["Local LSA embeddings (scikit-learn)", "no internet/model download or API key, deterministic, free, reproducible", "weaker semantics than a pretrained neural embedding model; fitted on only 118 chunks, so brittle for unseen wording (see limitations)"],
             ["Hybrid score 0.5 dense + 0.5 sparse + 0.10 topic bonus", "dense captures related words, sparse keeps exact terms; topic bonus uses section metadata", "weights were set by hand on this small corpus, not tuned on a held-out set"],
             ["Extractive answer by default", "cannot state anything outside the knowledge base; zero cost; deterministic; works with no key", "verbatim sentences; no reasoning, paraphrase or yes/no judgement"],
             ["Optional LLM: Groq, openai/gpt-oss-20b (OpenAI-compatible API)", "free tier without a card at the time of writing (check current limits in the Groq console); gpt-oss is open-weight; the standard openai Python package works with it; model name, URL and key are settings in .env", "adds latency, rate limits and the risk of unsupported text, so output is validated and falls back to extractive; free-tier limits can change"]],
            [4.6 * cm, 6.2 * cm, 6.2 * cm]),
      P("4.5 Latency, reliability and cost", H2),
      P("<b>Latency (measured on the 21 turns of the test cases, extractive mode, this environment):</b> median 19.3 ms, p95 33.6 ms, max 48.6 ms per turn (a small sample, so p95 is rough); index build 0.21 s; "
        "library import about 1.9 s. <b>Reliability:</b> deterministic rules, input validation, a minimum retrieval score (0.30), output validation, "
        "and a fallback instead of guessing; logging errors never break the conversation. <b>Cost:</b> zero API cost; runs on CPU. "
        "These numbers are for the extractive mode on a 118-chunk corpus. <b>LLM-mode latency has not been measured</b>: it depends on the network and the provider and must be measured by the team with tests/run_llm_live.py (the call has a 20 s timeout and one automatic retry, after which the extractive answer is used)."), PageBreak()]

# ---------------- 5. Implementation
S += [P("5. Implementation details with code and evidence", H1),
      P("Repository layout: app.py (Streamlit UI), src/agri_navigator (12 modules), data/corpus (8 synthetic documents), tests, evidence, docs, report. "
        "Run: <font name='Courier'>streamlit run app.py</font> (browser UI) or <font name='Courier'>cd src; python -m agri_navigator.cli --trace</font> (terminal).", B),
      P("5.1 L1-L3: conversation workflow, controlled output, state", H2),
      P("The orchestrator method below is the per-turn loop (excerpt of agent.py). Input validation and the policy rule are in guardrails.py."),
      *code(agent_snip("    def respond(self", "    # ----------------------------------------------------------------- internal")),
      *code(src_of(guardrails.validate_input)), *code(src_of(guardrails.is_prescriptive)),
      *code(src_of(guardrails.validate_answer)),
      P("Controlled output (L2): replies are one of five kinds with fixed templates; answers use the format "
        "\"sentence [n] ... Sources: [n] document > section\"; pest and soil answers add a fixed educational-information note; product/dose requests, out-of-scope and not-found cases are rule-based and never reach the LLM.", B),
      P("5.2 Capability 1 - L6: embeddings, vector store, hybrid retrieval", H2),
      P("Knowledge base: <b>15 synthetic documents</b> in data/corpus/ - five crop documents (rice, wheat, maize, cotton, tomato; 13-16 focused sections each: season and sowing, growth stages and duration, varieties and seed, land preparation, nursery or spacing, water, soil and nutrients, nutrient deficiency symptoms, weed management, pests and diseases with one section per named pest or disease, climate, cropping systems, harvest and storage) and ten general documents (soil health, water conservation, pest management, weather and climate risk, post-harvest storage, local expert help, organic farming, cropping systems and crop calendar, seed quality and storage, nutrient deficiency symptoms). "
        "All text is written for this assignment, is labelled 'Synthetic Sample' in its title, and is non-prescriptive: tests/test_corpus.py fails if any chunk contains a dose or quantity. "
        "Corpus history: version 1 had 8 documents and 32 chunks; version 2 had 11 documents and 59 chunks; the current version 3 has 15 documents and 118 chunks. Section 5.6 measures what each version could answer."),
      table([["Document", "Crop", "Chunks", "Words"]] + [[d, cr, str(n), str(w)] for d, cr, n, w in CORPUS_INV],
            [9.0 * cm, 2.6 * cm, 2.2 * cm, 2.2 * cm]),
      P(f"Totals: {len(CORPUS_CHUNKS)} chunks, {sum(len(c.text.split()) for c in CORPUS_CHUNKS)} words; chunk length {min(len(c.text.split()) for c in CORPUS_CHUNKS)}-{max(len(c.text.split()) for c in CORPUS_CHUNKS)} words (limit 120 words per chunk).", B),
      P("Chunking (ingest.py): one chunk per section heading, split on sentence boundaries if above 120 words, each chunk stores crop and topic metadata. "
        "Each chunk is embedded with a contextual header (crop + section heading) so that a short chunk keeps its context. Embedding: TF-IDF over stemmed "
        "unigrams and bigrams, reduced to 20 dimensions with truncated SVD and L2-normalised; vectors are stored in a Chroma collection (cosine space)."),
      *code(src_of(rmod.Retriever.search)),
      P("Evidence: every answered turn in section 6 prints the top-3 hits with dense / sparse / fused scores; test R1 checks that the top-1 hit for "
        "\"when to sow wheat\" is the wheat Season and Sowing chunk (score 0.54); R2 checks that the crop metadata filter returns only rice or general chunks.", B),
      P("5.3 Capability 2 - L7-L8: grounded, citation-aware, agentic RAG", H2),
      P("Answer generation (generator.py) is extractive: it keeps only chunks of the top crop (or general chunks), scores sentences against the query, and returns at most 3 sentences "
        "each tagged with its source number. Agentic behaviour (agent.py) has three parts: <b>routing</b> (a raw-text probe decides between crop-specific and general documents "
        "and detects out-of-scope questions), <b>clarification</b> (ask the crop when the best hits span 2+ crops) and <b>retry</b> (expanded query, then crop filter dropped)."),
      *code(src_of(generator.build_answer)),
      *code(agent_snip("        # ---- retrieve with retry", "        # ---- generate + validate")),
      P("Evidence: scenarios S2 and S5 (clarification), S4 (routing to general notes), S5 (trace line retrieve-probe[1] shows the retry), all answers carry citations "
        "validated by validate_answer.", B),
      P("5.4 Optional LLM answer step (llm.py)", H2),
      P("When a Groq key is configured, the orchestrator sends the model only the user's question and the retrieved notes (numbered). The system prompt requires 1-4 short sentences, a citation [n] "
        "after every sentence, no facts/numbers/products/doses outside the notes, and the exact reply NOT_FOUND if the notes lack the answer. The reply is then checked by check_llm_output: "
        "(1) every sentence ends with a citation; (2) every cited number is one of the notes supplied; (3) no digits that are absent from the notes; (4) at least 50% of a sentence's content words "
        "occur in its cited note (config.LLM_MIN_OVERLAP). If any check fails, or the API errors or times out, the extractive answer is used and the reason is written to the trace; "
        "NOT_FOUND returns the not-found fallback. The model is called with reasoning_effort=low and only message.content is read."),
      *code(src_of(llm_mod.check_llm_output)),
      *code(agent_snip("        if self.llm is not None:", "        valid, why = guardrails.validate_answer(sentences, len(sources))")),
      P("<b>Evidence status:</b> the checks and fallbacks are covered by 15 tests that use a fake model (tests/test_llm.py). These prove the safeguards work; they do not show how a real model answers. "
        "Live results from the real model are produced by the team with tests/check_llm.py and tests/run_llm_live.py and stored in evidence/transcripts_llm/. "
        f"{TODO} insert the live transcripts and the measured LLM latency here.", B),
      P("5.5 Streamlit chat UI (app.py)", H2),
      P("app.py wraps the same Agent object in a browser chat: message history, example-question buttons, a reset button, a switch between LLM mode (if a key is set) and extractive-only mode, and an optional panel with the agent trace and retrieval scores. "
        "The UI adds no logic of its own; routing, policy checks, citations and fallbacks all stay in the agent. It is covered by 6 headless tests (tests/test_ui.py: page load, cited answer, clarification with context, dose request declined, reset, example button). "
        "The screenshot below is a real capture of the running app (extractive mode) after the three-turn conversation of scenario S2.", B),
      Image(str(ROOT / "docs/ui_screenshot.png"), width=13.5 * cm, height=13.5 * cm * 900 / 1250),
      P("Figure: Streamlit UI during a clarification conversation (How much water does it need? -> tomato -> What about pests?).", CAP),
      P("5.6 Coverage benchmark: how many realistic questions get a correct answer?", H2),
      P("tests/eval_questions.py holds 98 single-turn farmer questions: a <b>dev</b> set of 66 (55 answerable, 8 that must be refused, 3 product/dose requests that must be declined) used while expanding the corpus, and a <b>held-out</b> set of 32 (24 / 6 / 2) fixed beforehand and scored only at the end. "
        "An answerable question counts as correct only if the reply is an answer, cites the right document, and contains at least one expected keyword; a refusal question is correct only if the bot refuses with no sources; a dose question only if it declines. tests/run_eval.py computes the scores; results are in evidence/eval_all.json.", B),
      table([["Corpus version", "Dev (66)", "Answerable", "Refuse", "Held-out (32)", "Answerable", "Refuse"],
             ["v1: 8 docs, 32 chunks (original agent)", "32/66 = 48%", "23/55", "6/8", "14/32 = 44%", "8/24", "4/6"],
             ["v2: 11 docs, 59 chunks (original agent)", "32/66 = 48%", "24/55", "5/8", "14/32 = 44%", "9/24", "3/6"],
             ["v3: 15 docs, 118 chunks (+ agent fixes below)", "65/66 = 98%", "54/55", "8/8", "25/32 = 78%", "17/24", "6/6"]],
            [5.4 * cm, 2.1 * cm, 1.8 * cm, 1.3 * cm, 2.3 * cm, 1.8 * cm, 1.3 * cm]),
      P("<b>What changed between v2 and v3.</b> Corpus: focused one-topic sections (for example one section per named pest or disease, plus land preparation, spacing, climate, nutrient deficiency symptoms, Bt cotton, determinate vs indeterminate tomato) and general notes on organic farming, cropping systems, seed care and nutrient deficiency. "
        "Code, made because a larger corpus exposed weaknesses: (1) a retrieval candidate pool of 20 chunks before fused re-ranking, because the 20-dimension dense vector alone missed rare terms; (2) stemming of doubled consonants (dropping -> drop) and the suffix -ation; (3) topic words no longer prepended to crop-less queries; "
        "(4) the 'ask which crop' check now looks at all candidates, and a general note answers when crops tie and it scores within 85% of the best crop note; (5) a rule that refuses price, profit, forecast and machinery questions. The v1/v2 rows were measured with the original agent, so the v3 gain combines corpus and code changes; they were not separated.", B),
      P("<b>Caveats.</b> Both question sets were written by the same author as the corpus and agent, so the benchmark is not independent; the dev score was tuned on and is optimistic, the held-out score (78%) is the fairer estimate. The keyword check is coarse. Embedding dimensions (20, 50, 100) and dense/sparse weights (0.5/0.5, 0.3/0.7, 0.15/0.85) were swept on the dev set and made no reliable difference, so the original settings were kept. "
        "The 7 held-out failures (evidence/eval_all.json) are mostly vocabulary mismatch between lay wording and the notes; they are listed in 7.2 and were deliberately not tuned on.", B),
      PageBreak()]

# ---------------- 6. Executed scenarios
S += [P("6. Executed scenarios (real, unedited outputs)", H1),
      P("Each block is the content of evidence/transcripts/scenario_Sx.txt produced by tests/run_scenarios.py. These six transcripts were produced in <b>extractive mode</b> (no LLM); live-LLM transcripts are separate (section 5.4). The \"rules\" are the "
        "response rules in the code. A trace line shows each action the agent took. Hit lines show retrieval scores (dense / sparse / fused).", B)]
for k in ["S1", "S2", "S3", "S4", "S5", "S6"]:
    txt = trans[k]
    S += [P(f"Scenario {k}", H2), mono_text(txt), Spacer(1, 4)]
S += [P("Interactive CLI session (python -m agri_navigator.cli --trace): see evidence/transcripts/cli_session.txt (note: this file was produced with piped input, so the prompts show no typed text).", CAP),
      PageBreak()]

# ---------------- 7. Tests
ok = sum(r["result"] == "PASS" for r in rows)
S += [P("7. Test plan and results", H1),
      P(f"Plan: six functional tests (one per scenario, covering both L6 and L7-L8), seven negative/edge tests (N1-N7, including context continuity after /reset and "
        f"unanswerable/out-of-scope retrieval failure) and two direct retrieval checks (R1, R2). Expected results were written in tests/cases.py before the final run. "
        f"All were executed for real by tests/run_suite.py ({len(rows)} executions) and by pytest (51 tests: 14 on the extractive pipeline, 15 on the LLM safeguards using a fake model, 6 on the UI using Streamlit's headless test runner, and 16 on corpus quality: required sections, chunk sizes, no dose or quantity advice, and retrievability of the new sections). Raw results: evidence/test_results.md and .json; logs: evidence/logs/turns.jsonl.", B),
      table([["ID", "Type", "Input / context", "Expected", "Actual (abridged)", "Result"]] +
            [[r["id"], r["kind"], r["input"], r["expected"], r["actual"][:200] + ("..." if len(r["actual"]) > 200 else ""), r["result"]] for r in rows],
            [0.8 * cm, 1.4 * cm, 3.2 * cm, 4.6 * cm, 5.9 * cm, 1.1 * cm]),
      P(f"<b>Summary: {ok}/{len(rows)} passed.</b> A full pass on a small, self-written suite does not demonstrate broad accuracy; the tests check behaviour the group designed for.", B),
      P("7.1 Bugs found and fixed during development (real, from the debugging sessions)", H2)]
S += bullets(["Weak retrieval (\"when to sow wheat\" ranked Harvest first; unknown crop \"banana\" scored 0.57): fixed with stemming, domain stop-words and contextual chunk headers.",
              "Out-of-domain question (\"who won the cricket match\") was answered with rice facts because remembered crop/topic were injected into the query: fixed with a raw-text probe.",
              "General questions (\"What is IPM?\") were answered with the remembered crop: fixed with general-vs-crop routing.",
              "General answers mixed in sentences from a crop document (\"Tomato needs regular, even moisture\" in a mulching answer): fixed by restricting sources to the top crop or general notes.",
              "\"What is the price of cotton today?\" returned cotton sowing facts: fixed with a vocabulary evidence check (test N7).",
              "A bare crop name (\"wheat\") returned an arbitrary harvest answer: now asks what the user wants to know.",
              "After the corpus grew (coverage benchmark, 5.6): the right chunk was never retrieved because only the 5 nearest dense vectors were re-ranked (fixed with a 20-chunk candidate pool); \"dropping\" did not match \"drop\" (stemmer fix); \"wetting and drying\" was read as a harvest question (topic pattern fix); several chunks of one crop hid the ambiguity between crops, so \"What about pests?\" was answered for cotton (ambiguity check now uses all candidates and a lexical-specificity threshold); price, profit and forecast questions returned loosely related notes (out-of-scope rule)."])
S += [P("7.2 Current limitations and failure modes (observed in evidence/known_limitations.txt)", H2)]
lim = (ROOT / "evidence/known_limitations.txt").read_text()
S += [mono_text(lim)]
S += bullets(["One crop per question; comparisons answer only the first crop and say so (L1).",
              "No typo handling (\"whaet\") (L2). English only (L6).",
              "Vocabulary mismatch is the main remaining failure: lay wording that the notes do not contain (\"salty soil\", \"black sunken patches\") is not linked to the technical terms (L4-L6); with no crop named the router sometimes asks for a crop although a general note exists (L7); the right note can rank second and the extractive answer then picks other sentences (L8); Hindi/Hinglish is not supported (L3); typos are not recognised (L2).",
              "Extractive answers cannot reason or give yes/no judgements; LSA embeddings trained on 118 chunks are brittle outside the corpus vocabulary.",
              "LLM mode: the 0.5 word-overlap threshold was not validated against real model output and may reject good paraphrases (falling back to extractive) or accept subtle errors; the checks are lexical and cannot catch negation or wrong inferences; live behaviour and latency are untested by the AI assistant; free-tier rate limits can interrupt a demo.",
              "Thresholds (0.30 minimum score, 0.05 routing margin, 0.60 no-topic bar) were set by hand on this corpus and could fail on a larger one.",
              "The knowledge base is synthetic and tiny; the system is not an agronomic advisor."])
S += [PageBreak()]

# ---------------- 8. Contribution matrix
S += [P("8. Four-person contribution matrix", H1),
      P("The split below is <b>proposed</b> from the repository files. Each member must confirm it reflects the work they actually did and fill the highlighted cells with real data. "
        "Do not invent commit IDs or timestamps.", B),
      table([["Member", "Registration No.", "Technical contribution", "Owned files / functions", "Video timestamp", "Repository evidence (commit IDs)"],
             [MEM[0][0], MEM[0][1], "Orchestrator, goal/action loop, state, CLI and Streamlit UI (L1-L3)", "agent.py, state.py, cli.py, app.py; tests T2, T3, N5", TODO, TODO],
             [MEM[1][0], MEM[1][1], "Knowledge base, chunking, embeddings (L6)", "data/corpus, ingest.py, embedder.py; test R1", TODO, TODO],
             [MEM[2][0], MEM[2][1], "Vector store, hybrid retrieval, grounded answer (L6, L7-L8)", "retriever.py, generator.py; tests T1, T4, R2", TODO, TODO],
             [MEM[3][0], MEM[3][1], "Validation, policy, NLU rules, test suite", "guardrails.py, nlu.py, tests/* (incl. test_llm.py, test_ui.py); tests T5, T6, N1-N4, N6, N7", TODO, TODO]],
            [3.1 * cm, 2.2 * cm, 3.6 * cm, 4 * cm, 2 * cm, 2.1 * cm]),
      Spacer(1, 8),
      table([["Member", "Cross-module review (pair)", "One technical challenge resolved (to be confirmed by member)"],
             [MEM[0][0], "reviews retriever.py", "Remembered crop leaked into general answers; fixed with the raw-text routing probe"],
             [MEM[1][0], "reviews guardrails.py", "Weak retrieval on a tiny corpus; fixed with stemming and contextual headers"],
             [MEM[2][0], "reviews agent.py", "Answers mixing sentences from different crops; fixed by restricting source chunks"],
             [MEM[3][0], "reviews ingest.py / embedder.py", "Out-of-scope and unanswerable questions; added N2, N7 tests and the evidence check"]],
            [3.6 * cm, 4 * cm, 9.4 * cm]),
      P("These challenges are real problems that occurred during development of this code; each member must be able to explain the one assigned to them.", CAP), PageBreak()]

# ---------------- 9. Reproduction
S += [P("9. Reproduction instructions, URLs and references", H1),
      P("Prerequisites: Python 3.10+ (tested on 3.12, Linux). No API key or internet needed at run time.", B),
      *code("python -m venv .venv && source .venv/bin/activate     # Windows: .venv\\Scripts\\activate\n"
            "pip install -r requirements.txt\n"
            "cd src && python -m agri_navigator.cli --trace            # start the assistant\n"
            "cd .. && python -m pytest -q tests                        # 51 tests\n"
            "streamlit run app.py                                      # browser chat UI (port 8501)\n"
            "python tests/run_suite.py                                 # evidence/test_results.md\n"
            "python tests/run_scenarios.py                             # evidence/transcripts/\n"
            "python tests/run_limitations.py                           # evidence/known_limitations.txt\n"
            "# optional LLM mode: copy .env.example to .env, set GROQ_API_KEY (never commit it)\n"
            "python tests/check_llm.py                                 # one real call: PASS/FAIL\n"
            "python tests/run_llm_live.py                              # evidence/transcripts_llm/"),
      P("Example inputs: \"When should wheat be sown?\", \"How much water does it need?\" (then answer \"tomato\"), \"What is soil pH?\", \"How many ml of pesticide per litre?\" (declined)."),
      P(f"GitHub repository URL: {TODO} (tag: assignment-1) &nbsp;&nbsp; Microsoft Stream URL: {TODO}", B),
      P("References", H2)]
S += bullets(["Lewis, P. et al., \"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,\" 2020.",
              "Karpukhin, V. et al., \"Dense Passage Retrieval for Open-Domain Question Answering,\" 2020.",
              "Mallahyari, M., \"A Practical Approach to Retrieval Augmented Generation Systems\" (open online e-book).",
              "Jurafsky, D. and Martin, J. H., \"Speech and Language Processing,\" 3rd ed. draft (open online).",
              "Yao, S. et al., \"ReAct: Synergizing Reasoning and Acting in Language Models,\" 2023 (action-loop concept).",
              "Course handout, Conversational AI (S1-26_AIMLCZG521), version 3.0, and the Assignment 1 Phase I document.",
              "Software: Chroma (chromadb 1.5.9), scikit-learn 1.9.1, NumPy 2.5.4, pytest 9.2.0 (open source; see each project's licence)."])
S += [P("10. AI-tool use disclosure", H1),
      table([["Item", "Disclosure"],
             ["Tool", "Claude (Anthropic) chat assistant, used by the group through claude.ai."],
             ["Purpose", "The group used the assistant to design and generate the source code (including the optional LLM step), the synthetic knowledge-base text, the tests and evaluation scripts, the diagrams and the first draft of this report, and to debug and expand the corpus after measuring coverage (section 5.6). Test and evaluation outputs in this report were first produced in the assistant's own execution environment."],
             ["AI-generated / adapted parts", "All files under src/, data/corpus/, tests/, docs/ and report/ in their initial form, and the text of this report. Parts changed by the group afterwards: " + TODO],
             ["Prompt / use details", "The group supplied the assignment and handout, the team IDs, and the constraints: simplest local approach, synthetic data, non-prescriptive answers, no invented results. Representative prompts: " + TODO],
             ["Rutu Kamtikar - what I read, ran, changed and can explain", TODO + " (files: agent.py, state.py, cli.py, app.py, report/)"],
             ["Kamakshi Valli Jayanthi - what I read, ran, changed and can explain", TODO + " (files: data/corpus/, ingest.py, embedder.py, tests/eval_questions.py, tests/test_corpus.py)"],
             ["Bhavya Sharma - what I read, ran, changed and can explain", TODO + " (files: retriever.py, generator.py, llm.py, config.py, tests/run_eval.py)"],
             ["Nagabandi Chandana - what I read, ran, changed and can explain", TODO + " (files: guardrails.py, nlu.py, tests/cases.py, run_*.py, test_*.py)"],
             ["Verification by the group", "Date the group re-ran pytest, run_suite.py, run_scenarios.py, run_limitations.py and run_eval.py on its own machines, and any numbers that differed: " + TODO + ". LLM mode was not executed live by the assistant; live results: " + TODO]],
            [4.2 * cm, 12.8 * cm])]

def footer(c, d):
    c.saveState(); c.setFont("Helvetica", 7.5); c.setFillColor(colors.grey)
    c.drawString(2 * cm, 1.1 * cm, "Group 85 - P35 Agricultural Knowledge Navigator - Assignment 1 Phase I")
    c.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {d.page}"); c.restoreState()
out = ROOT / "report" / "Group_85_A1_PhaseI_Report.pdf"
SimpleDocTemplate(str(out), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                  title="Group 85 - A1 Phase I Report - P35 Agricultural Knowledge Navigator").build(S, onFirstPage=footer, onLaterPages=footer)
print("built", out)
