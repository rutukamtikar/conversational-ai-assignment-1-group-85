"""Score the assistant on the coverage benchmark (tests/eval_questions.py). Usage: python tests/run_eval.py [dev|heldout|all] [--show-fails]"""
import sys, pathlib, json, datetime, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from agri_navigator.agent import Agent
from agri_navigator.retriever import Retriever
from eval_questions import DEV, HELDOUT

def judge(item, r):
    e = item["expect"]
    if e == "refuse":  return r.kind == "fallback" and not r.sources, "should refuse"
    if e == "decline": return r.kind == "decline", "should decline"
    if r.kind != "answer": return False, f"got {r.kind}, wanted an answer"
    src = " ".join(r.sources).lower()
    doc_ok = item["doc"] is None or any(item["doc"] in s for s in r.sources) or _doc_matches(item["doc"], src)
    if not doc_ok: return False, "right doc not cited"
    txt = r.text.lower()
    kw_ok = any(k in txt for k in item["any"])
    return kw_ok, "no expected keyword in answer" if not kw_ok else ""

TITLE_WORDS = {"rice": "rice cultivation", "wheat": "wheat cultivation", "maize": "maize cultivation",
               "cotton": "cotton cultivation", "tomato": "tomato cultivation"}
def _doc_matches(doc, src):
    if doc in TITLE_WORDS: return TITLE_WORDS[doc] in src
    words = doc.replace("general_", "").replace("_", " ")
    return all(w in src for w in words.split()[:1])

def run(items, R):
    rows = []
    for it in items:
        r = Agent(R, log=False, llm=False).respond(it["q"])
        ok, why = judge(it, r)
        rows.append(dict(q=it["q"], expect=it["expect"], ok=ok, why=why, kind=r.kind,
                         sources=[s.split(" > ")[-1] + " | " + s.split(" (")[0] for s in r.sources], text=r.text[:160]))
    return rows

def summarize(name, rows):
    by = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        by[r["expect"]][0] += r["ok"]; by[r["expect"]][1] += 1
    tot = sum(r["ok"] for r in rows)
    line = f"{name:8} {tot}/{len(rows)} = {100*tot/len(rows):.0f}%   " + "  ".join(f"{k}: {v[0]}/{v[1]}" for k, v in by.items())
    return line

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    R = Retriever(); out = {}
    if which in ("dev", "all"):     out["dev"] = run(DEV, R)
    if which in ("heldout", "all"): out["heldout"] = run(HELDOUT, R)
    for k, rows in out.items():
        print(summarize(k, rows))
        if "--show-fails" in sys.argv:
            for r in rows:
                if not r["ok"]: print(f"   FAIL [{r['expect']}] {r['q']}  -> {r['why']}; kind={r['kind']} src={r['sources'][:2]}")
    if "--save" in sys.argv:
        (ROOT / "evidence" / f"eval_{which}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
