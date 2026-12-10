"""pytest wrapper:  pytest -q   (from the repository root)"""
import sys, pathlib
import pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from agri_navigator.agent import Agent
from agri_navigator.retriever import Retriever
from cases import CASES, retrieval_checks

@pytest.fixture(scope="module")
def retriever():
    return Retriever()

@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case(case, retriever):
    agent = Agent(retriever, log=False, llm=False)
    replies = [agent.respond(t) for t in case["turns"]]
    assert case["check"](replies), f"{case['id']} failed; last reply: {replies[-1].text}"

def test_retrieval(retriever):
    for tid, _, _, ok, actual in retrieval_checks(retriever):
        assert ok, f"{tid}: {actual}"
