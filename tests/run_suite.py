"""Run every test case for real; write evidence/test_results.md and .json (actual outputs, pass/fail)."""
import sys, json, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from agri_navigator.agent import Agent
from agri_navigator.retriever import Retriever
from cases import CASES, retrieval_checks

retriever = Retriever()
rows = []
for c in sorted(CASES, key=lambda x: (x['kind'] != 'functional', x['id'])):
    agent = Agent(retriever, log=True, llm=False)
    replies = [agent.respond(t) for t in c["turns"]]
    ok = bool(c["check"](replies))
    shown_in = " | ".join((t if len(t) < 70 else t[:67] + "...") for t in c["turns"])
    rows.append(dict(id=c["id"], kind=c["kind"], scenario=c["scenario"], capability=c["capability"], input=shown_in,
                     expected=c["expected"], actual=f"[{replies[-1].kind}] " + replies[-1].text.replace("\n", " / "),
                     result="PASS" if ok else "FAIL",
                     trace=[t for r in replies for t in r.trace]))
for tid, title, exp, ok, actual in retrieval_checks(retriever):
    rows.append(dict(id=tid, kind="retrieval", scenario="-", capability=title, input="(direct retriever call)",
                     expected=exp, actual=actual, result="PASS" if ok else "FAIL", trace=[]))

ev = ROOT / "evidence"
(ev / "test_results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
md = [f"# Test results (real execution, {datetime.datetime.now():%Y-%m-%d %H:%M:%S})", "",
      "| ID | Type | Input / context | Expected | Actual (abridged) | Result |", "|---|---|---|---|---|---|"]
for r in rows:
    a = r["actual"][:230] + ("..." if len(r["actual"]) > 230 else "")
    md.append(f"| {r['id']} | {r['kind']} | {r['input']} | {r['expected']} | {a} | **{r['result']}** |".replace("\n", " "))
p = sum(r["result"] == "PASS" for r in rows)
md += ["", f"**{p}/{len(rows)} passed.**"]
(ev / "test_results.md").write_text("\n".join(md), encoding="utf-8")
for r in rows: print(r["id"], r["result"], "-", r["actual"][:110])
print(f"{p}/{len(rows)} passed")
