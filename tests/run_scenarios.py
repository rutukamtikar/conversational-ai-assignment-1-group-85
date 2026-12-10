"""Execute the six use-case scenarios for real and save labelled transcripts to evidence/transcripts/."""
import sys, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from agri_navigator.agent import Agent
from agri_navigator.retriever import Retriever
from cases import CASES

out_dir = ROOT / "evidence" / "transcripts"; out_dir.mkdir(parents=True, exist_ok=True)
retriever = Retriever()
for case in [c for c in CASES if c["kind"] == "functional"]:
    agent = Agent(retriever, log=True, llm=False)
    lines = [f"# Scenario {case['scenario']} (test {case['id']}) - {case['capability']}",
             f"# Run at {datetime.datetime.now():%Y-%m-%d %H:%M:%S}  (real, unedited output of src/agri_navigator)", ""]
    for t in case["turns"]:
        r = agent.respond(t)
        lines += [f"You: {t}", f"Bot [{r.kind}]: {r.text}", "  Trace:"] + [f"   - {x}" for x in r.trace]
        if r.hits:
            lines.append("  Top retrieval hits (dense / sparse / fused):")
            lines += [f"   - {h['source']}  {h['dense']} / {h['sparse']} / {h['fused']}" for h in r.hits]
        lines.append("")
    (out_dir / f"scenario_{case['scenario']}.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines)); print("-" * 70)
