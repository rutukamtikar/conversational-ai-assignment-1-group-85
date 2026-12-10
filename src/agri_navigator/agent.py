"""Orchestrator: goal/action loop for the Agricultural Knowledge Navigator (L1-L3, L6, L7-L8).

Per turn:  validate -> understand (crop/topic) -> policy check -> decide
           (clarify | answer | decline) -> retrieve (with retry) -> generate grounded
           answer -> validate output -> update state -> log.
"""
from __future__ import annotations
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import config, guardrails, nlu
from .embedder import analyzer
from . import llm as llm_mod
from .generator import build_answer
from .retriever import Hit, Retriever
from .state import ConversationState

DISCLAIMER = ("Note: this is general educational information from a small sample knowledge "
              "base, not advice. Please confirm with your local agriculture extension "
              "officer or Krishi Vigyan Kendra before acting.")
HELP = ("I am the Agricultural Knowledge Navigator. Ask me about rice, wheat, tomato, cotton "
        "or maize: sowing season, water, soil and nutrients, pests and diseases, harvest and "
        "storage. I can also answer general questions on soil pH, soil testing, water saving "
        "and integrated pest management. I give general, cited information only: no product "
        "names, doses or quantities.\nCommands: /help  /crops  /reset  /quit")


@dataclass
class Reply:
    text: str
    kind: str                       # answer | clarify | decline | fallback | invalid | info
    trace: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    hits: list[dict] = field(default_factory=list)   # top retrieval hits with scores (evidence)


class Agent:
    def __init__(self, retriever: Retriever | None = None, log: bool = True, llm="auto"):
        """llm: "auto" (use the LLM if an API key is configured), False (extractive only), or a client
        object with complete(system, user) -> str (used by tests)."""
        self.retriever = retriever or Retriever()
        if llm == "auto":
            self.llm, self.llm_status = llm_mod.LLMClient.from_env()
        elif llm:
            self.llm, self.llm_status = llm, "custom LLM client"
        else:
            self.llm, self.llm_status = None, "LLM off (extractive mode)"
        self.state = ConversationState()
        self.log = log
        self.log_path = config.LOG_DIR / "turns.jsonl"

    # ------------------------------------------------------------------ public
    def respond(self, user_text: str) -> Reply:
        trace: list[str] = []
        st = self.state
        st.turn += 1
        reply = self._respond(user_text, trace)
        reply.trace = trace
        st.history.append({"turn": st.turn, "user": user_text, "bot": reply.text,
                           "kind": reply.kind, "sources": reply.sources})
        self._log(user_text, reply)
        return reply

    # ----------------------------------------------------------------- internal
    def _respond(self, raw: str, trace: list[str]) -> Reply:
        st = self.state
        ok, text, err = guardrails.validate_input(raw)
        if not ok:
            trace.append(f"validate_input: REJECTED ({err[:40]}...)")
            return Reply(err, "invalid")
        trace.append("validate_input: ok")

        low = text.lower()
        if low in ("/help", "help"):
            return Reply(HELP, "info")
        if low == "/crops":
            return Reply("Crops in my knowledge base: " + ", ".join(self.retriever.crops) + ".", "info")
        if low == "/reset":
            st.reset()
            trace.append("state: reset")
            return Reply("Conversation reset. What would you like to know?", "info")
        if nlu.GREETING.match(text):
            return Reply("Hello! Ask me about a crop, e.g. 'When is wheat sown?'. Type /help for options.", "info")
        if nlu.THANKS.match(text):
            return Reply("You're welcome! Ask another question any time.", "info")

        # ---- policy: informational only (no products / doses)
        if guardrails.is_prescriptive(text):
            trace.append("policy: prescriptive request (product/dose) -> decline + grounded safety info")
            hits = self.retriever.search("safe handling farm chemicals pesticides label extension officer", None, "pests")
            sentences, sources = build_answer(self.retriever, "safe handling farm chemicals label extension officer", hits)
            body = self._format(sentences, sources)
            msg = ("I can't recommend specific products, doses or quantities - that depends on "
                   "your crop, pest and local rules.\nWhat the knowledge base says:\n" + body)
            return Reply(msg, "decline", sources=[h.chunk.citation for h in sources])

        # ---- understand
        crops = nlu.detect_crops(text)
        topic = nlu.detect_topic(text)
        unsupported = nlu.detect_unsupported(text)
        trace.append(f"nlu: crops={crops} topic={topic} unsupported={unsupported}")

        query_text = text
        if st.pending_query and crops:
            query_text = st.pending_query
            trace.append(f"state: clarification answered, resuming '{st.pending_query}'")
            topic = nlu.detect_topic(query_text) or topic
            st.pending_query = None
        elif st.pending_query and not crops:
            st.pending_query = None
            trace.append("state: pending clarification dropped (no crop in reply)")

        if nlu.detect_out_of_scope(text):
            trace.append("decide: out-of-scope intent (price / profit / forecast / machinery / buying) -> fallback")
            return Reply("I don't have information about market prices, profit, weather forecasts or farm "
                         "machinery in my sample knowledge base, so I won't guess. I can help with rice, wheat, "
                         "tomato, cotton and maize (sowing, water, soil, pests/diseases, harvest) and general "
                         "soil, water and pest-management basics.", "fallback")

        if unsupported and not crops:
            return Reply(f"I don't have information on {unsupported[0]} in my sample knowledge base. "
                         f"I cover: {', '.join(self.retriever.crops)}.", "fallback")

        note = ""
        if crops:
            if len(crops) > 1:
                note = f"(You mentioned several crops; answering for {crops[0]}. Ask about the others separately.)\n"
            if crops[0] != st.crop:
                trace.append(f"state: crop {st.crop} -> {crops[0]}")
            st.crop = crops[0]
        if topic:
            st.topic = topic
        elif st.crop and crops and len(text.split()) <= 6:   # short follow-up, e.g. "And for maize?"
            topic = st.topic
            trace.append(f"state: reusing previous topic '{topic}'")
        crop = st.crop
        if crop and not crops:
            trace.append(f"state: using remembered crop '{crop}'")

        # ---- routing probe: use only the user's own words (no remembered context),
        #      retrying once with a vocabulary-expanded query (agentic retrieval)
        use_general = False
        probe_query = query_text
        if not crops:
            probe = self.retriever.search(query_text, None, topic)
            pbest = probe[0].score if probe else 0.0
            trace.append(f"retrieve-probe[0] raw text: best_score={pbest:.2f}")
            if pbest < config.MIN_SCORE:
                q2 = nlu.expand_query(query_text, topic)
                if q2 != query_text:
                    probe2 = self.retriever.search(q2, None, topic)
                    p2 = probe2[0].score if probe2 else 0.0
                    trace.append(f"retrieve-probe[1] expanded '{q2}': best_score={p2:.2f}")
                    if p2 >= config.MIN_SCORE:
                        probe, pbest, probe_query = probe2, p2, q2
            if pbest < config.MIN_SCORE:
                trace.append("decide: out of scope (nothing in knowledge base matches the user's words)")
                return Reply("That looks outside what my sample knowledge base covers, so I won't "
                             "guess. I can help with rice, wheat, tomato, cotton and maize "
                             "(sowing, water, soil, pests/diseases, harvest) and general soil, "
                             "water and pest-management basics.", "fallback")
            if not topic and pbest < 0.60 and probe[0].chunk.crop != "general":
                trace.append("decide: no crop and no topic in message, weak match -> ask what to know")
                return Reply("I'm not sure what you'd like to know. Please name a crop and a topic "
                             "(sowing, water, soil, pests/diseases, harvest), e.g. 'How is cotton "
                             "harvested?'", "clarify")
            if probe[0].chunk.crop == "general":
                best_crop = max((h.score for h in probe if h.chunk.crop != "general"), default=0.0)
                # a question that refers back to something ("how much water does it need?") depends on
                # a crop, so it keeps the strict margin; a self-contained question uses the relaxed one
                vague = probe_query != query_text          # only matched after vocabulary expansion
                margin = 0.05 if (nlu.REFERS_BACK.search(text) or vague) else config.GENERAL_MARGIN
                if probe[0].score - best_crop >= margin:
                    use_general = True
                    trace.append(f"decide: general question (general {probe[0].score:.2f} beats "
                                 f"crop-specific {best_crop:.2f})"
                                 + (f" -> ignore remembered crop '{crop}'" if crop else ""))
        elif topic is None and len(text.split()) <= 2 and not st.topic:
            trace.append("decide: crop named but no topic -> ask what to know")
            return Reply(f"What would you like to know about {crops[0]}: sowing season, water, "
                         "soil and nutrients, pests and diseases, or harvest and storage?", "clarify")
        # ---- evidence check: a crop was named but no topic - make sure the KB knows any of the user's content words
        if topic is None and crop and not use_general:
            stripped = query_text
            for pat in nlu.CROP_ALIASES.values():
                stripped = re.sub(pat, " ", stripped, flags=re.I)
            terms = [t for t in analyzer(stripped) if "_" not in t]
            vocab = self.retriever.embedder.tfidf.vocabulary_
            if terms and not any(t in vocab for t in terms):
                trace.append(f"decide: none of the content words {terms} occur in the knowledge base")
                return Reply(f"I don't have information about that for {crop} in my sample knowledge "
                             "base, so I won't guess. I can cover sowing season, water, soil and "
                             "nutrients, pests and diseases, or harvest and storage.", "fallback")
        crop_eff = None if use_general else crop
        query = (probe_query if use_general else
                 " ".join(x for x in [crop or "", nlu.topic_words(topic, query_text) if crop else "", query_text] if x))

        # ---- decide: clarify?
        if crop_eff is None and not use_general:
            probe = self.retriever.search(probe_query, None, topic)
            # judge ambiguity on the best crop-specific hit (a general note may rank first without having won
            # the general-vs-crop decision above, e.g. for 'it' questions)
            top = next((h for h in probe if h.chunk.crop != "general"), None)
            if top and top.score >= config.MIN_SCORE:
                crops_top = {h.chunk.crop for h in probe
                             if h.score >= max(config.MIN_SCORE, 0.8 * top.score) and h.chunk.crop != "general"}
                gen = next((h for h in probe if h.chunk.crop == "general"), None)
                if (len(crops_top) >= 2 and gen is not None and gen.score >= 0.85 * top.score
                        and not nlu.REFERS_BACK.search(text) and probe_query == query_text):
                    # crops tie, but a general note matches almost as well: it answers for every crop
                    crop_eff, use_general = "general", True
                    trace.append(f"decide: crops tie but general note '{gen.chunk.section}' scores "
                                 f"{gen.score:.2f} (>= 85% of {top.score:.2f}) -> answer from general notes")
                elif len(crops_top) >= 2 or top.sparse < config.MIN_SPECIFIC_SPARSE:
                    st.pending_query = text
                    trace.append(f"decide: ambiguous (crops {sorted(crops_top)}, top lexical match {top.sparse:.2f}) -> ask clarification")
                    return Reply("Which crop are you asking about? I have notes on: "
                                 + ", ".join(self.retriever.crops) + ".", "clarify")

        # ---- retrieve with retry (agentic retrieval)
        hits: list[Hit] = []
        attempts = [("initial", query, crop_eff),
                    ("expanded query", nlu.expand_query(query, topic), crop_eff),
                    ("expanded + crop filter dropped", nlu.expand_query(query, topic), None)]
        for i, (label, q, c) in enumerate(attempts[: config.MAX_RETRIES + 1]):
            hits = self.retriever.search(q, c, topic)
            best = hits[0].score if hits else 0.0
            trace.append(f"retrieve[{i}] {label}: crop_filter={c} best_score={best:.2f}")
            if best >= config.MIN_SCORE:
                break
        else:
            hits = []
        if not hits or hits[0].score < config.MIN_SCORE:
            return Reply("I could not find that in my sample knowledge base, so I won't guess. "
                         "Try asking about sowing, water, soil, pests/diseases or harvest for "
                         f"one of: {', '.join(self.retriever.crops)}.", "fallback")

        # ---- generate + validate
        sentences, sources = build_answer(self.retriever, query, hits)   # extractive answer + chosen sources
        if self.llm is not None:
            notes = [(i + 1, h.chunk.citation, h.chunk.text) for i, h in enumerate(sources)]
            res = llm_mod.generate(self.llm, query_text, notes)
            if res.ok:
                trace.append("generate: LLM answer accepted (citations, numbers and overlap checks passed)")
                sentences = [(t, refs[0]) for t, refs in res.sentences]
                llm_refs = [refs for _, refs in res.sentences]
            elif res.not_found:
                trace.append("generate: LLM said the notes do not contain the answer -> fallback")
                return Reply("I could not find that in my sample knowledge base, so I won't guess.", "fallback")
            else:
                trace.append(f"generate: LLM answer rejected ({res.reason}) -> extractive answer")
                llm_refs = None
        else:
            trace.append("generate: extractive (LLM off)")
            llm_refs = None
        valid, why = guardrails.validate_answer(sentences, len(sources))
        trace.append(f"validate_output: {why}")
        if not valid:
            return Reply("I found related material but could not build a reliable cited answer.", "fallback")
        heading = f"{(crop_eff or 'general').capitalize()}" + (f" - {topic}" if topic else "")
        body = self._format(sentences, sources, llm_refs)
        tail = ("\n" + DISCLAIMER) if (topic in ("pests", "soil")) else ""
        top3 = [{"source": h.chunk.citation, "dense": round(h.dense, 2), "sparse": round(h.sparse, 2),
                 "fused": round(h.score, 2)} for h in hits[:3]]
        return Reply(f"{note}[{heading}]\n{body}{tail}", "answer",
                     sources=[h.chunk.citation for h in sources], hits=top3)

    @staticmethod
    def _format(sentences, sources: list[Hit], llm_refs=None) -> str:
        if llm_refs:   # LLM sentences may cite several notes
            lines = [" ".join(f"{s} " + "".join(f"[{r}]" for r in refs)
                              for (s, _), refs in zip(sentences, llm_refs))]
        else:
            lines = [" ".join(f"{s} [{n}]" for s, n in sentences)]
        lines.append("Sources: " + "; ".join(f"[{i+1}] {h.chunk.citation}" for i, h in enumerate(sources)))
        return "\n".join(lines)

    def _log(self, user_text: str, reply: Reply) -> None:
        if not self.log:
            return
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                                    "turn": self.state.turn, "user": user_text,
                                    "kind": reply.kind, "trace": reply.trace,
                                    "sources": reply.sources}) + "\n")
        except OSError:
            pass  # logging must never break the conversation
