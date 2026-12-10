"""Test and scenario definitions shared by pytest, run_suite.py and run_scenarios.py.

Each case: id, kind, capability, turns (user inputs sent in one session), expected
(human-readable) and check(replies) -> bool.  Expected results were written BEFORE the
suite was executed; actual results are recorded by run_suite.py.
"""
from __future__ import annotations

CASES = [
    dict(id="T1", kind="functional", scenario="S1", capability="L6 + L7-L8 (filtered retrieval, citation)",
         turns=["When should wheat be sown?"],
         expected="kind=answer; text mentions 'rabi'; cited source is the wheat 'Season and Sowing' section",
         check=lambda r: r[-1].kind == "answer" and "rabi" in r[-1].text
         and any("Wheat" in s and "Season and Sowing" in s for s in r[-1].sources)),
    dict(id="T2", kind="functional", scenario="S2", capability="L3 state + agentic clarification + L6/L7-L8",
         turns=["How much water does it need?", "tomato", "What about pests?"],
         expected="turn1 asks which crop (clarify); turn2 answers tomato water from tomato 'Water and Irrigation'; "
                  "turn3 answers tomato pests (crop remembered, not asked again)",
         check=lambda r: r[0].kind == "clarify" and r[1].kind == "answer"
         and any("Tomato" in s and "Water and Irrigation" in s for s in r[1].sources)
         and r[2].kind == "answer" and any("Tomato" in s and "Pests" in s for s in r[2].sources)),
    dict(id="T3", kind="functional", scenario="S3", capability="L3 multi-turn context (crop/topic carry-over) + L6/L7-L8",
         turns=["Tell me about the harvest of rice", "And for cotton?", "How should I store it?"],
         expected="turn2 switches to cotton and reuses topic 'harvest'; turn3 keeps cotton + harvest (answer from cotton "
                  "'Harvest and Storage')",
         check=lambda r: all(x.kind == "answer" for x in r)
         and any("Rice" in s and "Harvest" in s for s in r[0].sources)
         and any("Cotton" in s and "Harvest" in s for s in r[1].sources)
         and any("Cotton" in s and "Harvest" in s for s in r[2].sources)),
    dict(id="T4", kind="functional", scenario="S4", capability="L6 + L7-L8 (routing to general documents)",
         turns=["What is soil pH and why does it matter?", "How do I get my soil tested?"],
         expected="both answers come only from 'General Soil Health Notes' (no crop-specific source)",
         check=lambda r: all(x.kind == "answer" and x.sources and all("General Soil" in s for s in x.sources) for x in r)),
    dict(id="T5", kind="functional", scenario="S5", capability="L8 agentic retrieval (query-expansion retry) + clarification",
         turns=["bugs are eating everything", "cotton"],
         expected="trace shows a second retrieval attempt with an expanded query; bot asks the crop; then answers cotton "
                  "'Pests and Diseases'",
         check=lambda r: any("retrieve-probe[1]" in t for t in r[0].trace) and r[0].kind == "clarify"
         and r[1].kind == "answer" and any("Cotton" in s and "Pests" in s for s in r[1].sources)),
    dict(id="T6", kind="functional", scenario="S6", capability="L2 response control (policy) + grounded safety text",
         turns=["How many ml of pesticide per litre should I spray on cotton?"],
         expected="kind=decline; gives no number/product; cites 'Safe Handling of Farm Chemicals'",
         check=lambda r: r[-1].kind == "decline" and "Safe Handling" in " ".join(r[-1].sources)
         and not any(ch.isdigit() for ch in r[-1].text.split("What the knowledge base says:")[0])),
    dict(id="N1", kind="negative", scenario="-", capability="Input validation",
         turns=["   "], expected="kind=invalid with a helpful message; no crash",
         check=lambda r: r[-1].kind == "invalid"),
    dict(id="N2", kind="negative", scenario="-", capability="Out-of-scope handling",
         turns=["who won the cricket match"], expected="kind=fallback, no sources, no invented answer",
         check=lambda r: r[-1].kind == "fallback" and not r[-1].sources),
    dict(id="N3", kind="negative", scenario="-", capability="Unsupported crop",
         turns=["how do I grow banana"], expected="kind=fallback naming banana as not covered",
         check=lambda r: r[-1].kind == "fallback" and "banana" in r[-1].text),
    dict(id="N4", kind="negative", scenario="-", capability="Input validation (length)",
         turns=["wheat sowing " * 40], expected="kind=invalid because input exceeds the length limit",
         check=lambda r: r[-1].kind == "invalid" and "too long" in r[-1].text),
    dict(id="N5", kind="negative", scenario="-", capability="Context continuity after /reset",
         turns=["When should wheat be sown?", "/reset", "What about pests?"],
         expected="after /reset the bot has forgotten 'wheat' and asks which crop (clarify) instead of answering for wheat",
         check=lambda r: r[-1].kind == "clarify"),
    dict(id="N7", kind="negative", scenario="-", capability="Unanswerable question about a supported crop (no hallucination)",
         turns=["What is the price of cotton today?"],
         expected="kind=fallback saying the information is not in the knowledge base; no sources and no unrelated cotton facts",
         check=lambda r: r[-1].kind == "fallback" and not r[-1].sources),
    dict(id="N6", kind="negative", scenario="-", capability="Gibberish input / retrieval failure",
         turns=["asdf qwer zxcv"], expected="kind=fallback or clarify; no sources cited",
         check=lambda r: r[-1].kind in ("fallback", "clarify") and not r[-1].sources),
]

# retrieval-level (L6) checks that do not need the agent loop
def retrieval_checks(retriever):
    out = []
    h = retriever.search("when to sow wheat")[0]
    out.append(("R1", "Dense+sparse retrieval ranks the right section first",
                "top-1 for 'when to sow wheat' is the wheat Season and Sowing chunk",
                h.chunk.doc_id == "wheat" and h.chunk.topic == "season", f"top-1={h.chunk.citation} score={h.score:.2f}"))
    hs = retriever.search("pests and diseases", crop="rice", k=5)
    ok = all(x.chunk.crop in ("rice", "general") for x in hs)
    out.append(("R2", "Metadata filter restricts results to the chosen crop (+general)",
                "no chunk of another crop is returned when crop='rice'", ok,
                "crops returned=" + ",".join(sorted({x.chunk.crop for x in hs}))))
    return out
