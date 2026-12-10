"""Run the six scenarios with the REAL LLM and save transcripts to evidence/transcripts_llm/.
Run on your machine after check_llm.py passes:   python tests/run_llm_live.py
Free-tier limits apply (about 30 requests/min): a short pause is added between turns."""
import sys, time, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from agri_navigator.agent import Agent
from agri_navigator.retriever import Retriever
from cases import CASES

out_dir = ROOT / "evidence" / "transcripts_llm"; out_dir.mkdir(parents=True, exist_ok=True)
retriever = Retriever()
probe = Agent(retriever, log=False)
if probe.llm is None:
    sys.exit(f"LLM not active: {probe.llm_status}. Fix .env first (see README).")
print("LLM mode:", probe.llm_status, "| model:", probe.llm.model)
for case in [c for c in CASES if c["kind"] == "functional"]:
    agent = Agent(retriever, log=True)
    lines = [f"# Scenario {case['scenario']} - LIVE LLM run ({probe.llm.model}) at {datetime.datetime.now():%Y-%m-%d %H:%M:%S}", ""]
    for t in case["turns"]:
        r = agent.respond(t); time.sleep(2)
        lines += [f"You: {t}", f"Bot [{r.kind}]: {r.text}", "  Trace:"] + [f"   - {x}" for x in r.trace] + [""]
    (out_dir / f"scenario_{case['scenario']}_llm.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines)); print("-" * 70)
