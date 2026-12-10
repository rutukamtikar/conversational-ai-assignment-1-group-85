"""LLM-step tests using a FAKE model (no network, no key). They prove the checks around the LLM work;
they do NOT prove the quality of a real model's answers - see tests/run_llm_live.py for that."""
import sys, pathlib, types
import pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agri_navigator.agent import Agent
from agri_navigator.retriever import Retriever
from agri_navigator import llm as llm_mod


class FakeLLM:
    model = "fake"
    def __init__(self, reply=None, exc=None):
        self.reply, self.exc, self.calls, self.last_user = reply, exc, 0, ""
    def complete(self, system, user):
        self.calls += 1; self.last_user = user
        if self.exc: raise self.exc
        return self.reply


@pytest.fixture(scope="module")
def R():
    return Retriever()

def ask(R, fake, q="When should wheat be sown?"):
    a = Agent(R, log=False, llm=fake)
    return a.respond(q)

GOOD = "Wheat is a rabi crop, sown in the cooler months around October to December. [1]"

def test_good_llm_answer_is_used(R):
    f = FakeLLM(GOOD); r = ask(R, f)
    assert r.kind == "answer" and "rabi crop" in r.text and any("generate: LLM answer accepted" in t for t in r.trace)
    assert f.calls == 1 and "Sources:" in r.text

def test_prompt_contains_only_retrieved_wheat_notes(R):
    f = FakeLLM(GOOD); ask(R, f)
    assert "Wheat" in f.last_user and "Tomato" not in f.last_user and "Cotton" not in f.last_user

def test_missing_citation_falls_back_to_extractive(R):
    r = ask(R, FakeLLM("Wheat is a rabi crop sown in the cooler months."))
    assert r.kind == "answer" and any("LLM answer rejected" in t for t in r.trace) and "[1]" in r.text

def test_citation_to_unknown_source_rejected(R):
    r = ask(R, FakeLLM("Wheat is a rabi crop sown in the cooler months. [9]"))
    assert any("not provided" in t for t in r.trace) and r.kind == "answer"

def test_invented_number_rejected(R):
    r = ask(R, FakeLLM("Wheat is a rabi crop and needs 25 kg of seed per acre. [1]"))
    assert any("numbers not in the notes" in t for t in r.trace)

def test_unsupported_claim_rejected(R):
    r = ask(R, FakeLLM("Bananas flourish in humid coastal tropical plantations everywhere. [1]"))
    assert any("not supported by cited note" in t for t in r.trace) and "Banana" not in r.text

def test_not_found_from_llm_gives_fallback(R):
    r = ask(R, FakeLLM("NOT_FOUND"))
    assert r.kind == "fallback" and not r.sources

def test_api_error_falls_back_to_extractive(R):
    r = ask(R, FakeLLM(exc=TimeoutError("boom")))
    assert r.kind == "answer" and any("API call failed" in t for t in r.trace)

def test_empty_llm_reply_falls_back(R):
    r = ask(R, FakeLLM(""))
    assert r.kind == "answer" and any("empty response" in t for t in r.trace)

def test_dose_request_never_reaches_llm(R):
    f = FakeLLM(GOOD); r = ask(R, f, "How many ml of pesticide per litre should I spray on cotton?")
    assert r.kind == "decline" and f.calls == 0

def test_out_of_scope_never_reaches_llm(R):
    f = FakeLLM(GOOD); r = ask(R, f, "who won the cricket match")
    assert r.kind == "fallback" and f.calls == 0

def test_multi_citation_format_accepted(R):
    f = FakeLLM("Wheat needs far fewer irrigations than rice. [1]"); r = ask(R, f, "How much water does wheat need?")
    assert r.kind == "answer"

def test_no_key_means_extractive_mode(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False); monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setattr(llm_mod, "load_dotenv", lambda *a, **k: None)
    client, status = llm_mod.LLMClient.from_env()
    assert client is None and "extractive" in status

def test_use_llm_zero_disables(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x"); monkeypatch.setenv("USE_LLM", "0")
    monkeypatch.setattr(llm_mod, "load_dotenv", lambda *a, **k: None)
    client, _ = llm_mod.LLMClient.from_env()
    assert client is None

def test_client_reads_message_content_only():
    """The real client must use choices[0].message.content (not the reasoning text)."""
    c = llm_mod.LLMClient("test-key")
    msg = types.SimpleNamespace(content="  final answer [1] ", reasoning="long hidden thinking")
    resp = types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])
    c._client = types.SimpleNamespace(chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=lambda **k: resp)))
    assert c.complete("s", "u") == "final answer [1]"
