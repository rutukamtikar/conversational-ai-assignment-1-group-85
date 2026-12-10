"""Record REAL behaviour on inputs the system is known/suspected to handle poorly (evidence/known_limitations.txt)."""
import sys, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agri_navigator.agent import Agent
from agri_navigator.retriever import Retriever

PROBES = [
 ("L1", "Compare water needs of wheat and rice", "only one crop is handled per turn"),
 ("L2", "whaet sowing time", "typos in crop names are not recognised; the question is now treated as a general sowing question and answered from the general crop-calendar note instead of asking which crop"),
 ("L3", "gehu kab boya jata hai", "Hindi/Hinglish: the crop alias 'gehu' is recognised but the rest is not, so the bot says 'not found' (over-refusal); English only"),
 ("L4", "What causes black sunken patches at the bottom of tomato fruit?", "vocabulary mismatch: the notes say 'blossom end rot' and 'dark, sunken, leathery patch at the blossom end', but the dense LSA embedding and TF-IDF do not link these paraphrases, so an unrelated tomato note (fruit borer) is returned. A pretrained neural embedding model would likely help"),
 ("L5", "What is salty soil and why is it a problem?", "the notes use 'soil salinity' / 'soluble salt'; the lay word 'salty' is not matched, so the router sees weak evidence and asks for a crop instead of answering from the general soil note"),
 ("L6", "How can I check whether my seeds are good?", "the germination-test note exists, but the question uses different words, so a different seed note (storage / quality) is returned and the answer does not explain the test"),
 ("L7", "What should I do if I cannot identify the pest on my crop?", "the 'extension offices' note describes taking a sample or photograph, but with no crop named the router asks which crop instead of answering from the general note"),
 ("L8", "How long does tomato take to give fruit after transplanting?", "the Growth Stages note has the answer, but the Season and Sowing note ranks first and the extractive answer picks other sentences"),
 ("L9", "Which variety of wheat gives the highest yield?", "no variety ranking exists in the notes (deliberately); the answer says no single variety is best, but extractive answers may also include loosely related sentences"),
]
R = Retriever(); out = [f"# Known-limitation probes, real run {datetime.datetime.now():%Y-%m-%d %H:%M:%S}", ""]
for pid, q, why in PROBES:
    r = Agent(R, log=False, llm=False).respond(q)
    out += [f"[{pid}] Observed weakness: {why}", f"You: {q}", f"Bot [{r.kind}]: {r.text}", ""]
(ROOT / "evidence" / "known_limitations.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
