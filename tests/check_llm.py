"""First thing to run on YOUR machine after putting the key in .env:   python tests/check_llm.py
Makes one tiny real API call and prints PASS/FAIL. The key is never printed."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agri_navigator import llm

client, status = llm.LLMClient.from_env()
print("status:", status)
if client is None:
    print("FAIL: no client. Check that .env exists in the repository root and contains GROQ_API_KEY=...")
    sys.exit(1)
print("model:", client.model)
notes = [(1, "Wheat Cultivation Basics > Season and Sowing",
          "Wheat is a rabi crop, sown in the cooler months, generally around October to December in much of India.")]
res = llm.generate(client, "When is wheat sown?", notes)
print("accepted:", res.ok, "| reason:", res.reason)
print("raw model output:", repr(res.raw[:400]))
sys.exit(0 if res.ok else 2)
