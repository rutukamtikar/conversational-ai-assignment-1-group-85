"""UI tests with Streamlit's headless AppTest (no browser, no network, extractive mode)."""
import pathlib
import pytest
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = str(pathlib.Path(__file__).resolve().parents[1] / "app.py")

def fresh():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception
    at.radio[0].set_value("Extractive only (no LLM)").run()   # deterministic, no API calls
    return at

def texts(at):
    return [m.markdown[0].value for m in at.chat_message if m.markdown]

def test_page_loads_with_greeting():
    at = fresh()
    assert at.title[0].value == "Agricultural Knowledge Navigator"
    assert any("Agricultural Knowledge Navigator" in t for t in texts(at))

def test_question_gets_cited_answer():
    at = fresh()
    at.chat_input[0].set_value("When should wheat be sown?").run()
    assert not at.exception
    assert any("rabi" in t and "[1]" in t for t in texts(at))

def test_clarification_flow_keeps_context():
    at = fresh()
    at.chat_input[0].set_value("How much water does it need?").run()
    assert any("Which crop" in t for t in texts(at))
    at.chat_input[0].set_value("tomato").run()
    at.chat_input[0].set_value("What about pests?").run()
    allt = " ".join(texts(at))
    assert "Tomato Cultivation Basics" in allt and "blight" in allt.lower()

def test_dose_request_declined_in_ui():
    at = fresh()
    at.chat_input[0].set_value("How many ml of pesticide per litre should I spray on cotton?").run()
    assert any("can't recommend specific products" in t for t in texts(at))

def test_reset_button_clears_chat():
    at = fresh()
    at.chat_input[0].set_value("When should wheat be sown?").run()
    n_before = len(at.chat_message)
    at.sidebar.button[next(i for i, b in enumerate(at.sidebar.button) if b.label == "Reset conversation")].click().run()
    assert len(at.chat_message) < n_before
    at.chat_input[0].set_value("What about pests?").run()
    assert any("Which crop" in t for t in texts(at))      # context really forgotten

def test_example_button_runs_question():
    at = fresh()
    at.sidebar.button[next(i for i, b in enumerate(at.sidebar.button) if b.label == "When should wheat be sown?")].click().run()
    assert any("rabi" in t for t in texts(at))
