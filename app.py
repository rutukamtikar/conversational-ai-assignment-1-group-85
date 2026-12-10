"""Streamlit chat UI for the Agricultural Knowledge Navigator.

Run (from the repository root):   streamlit run app.py
Optional LLM mode uses the key in .env (see README). Without a key it runs in extractive mode.
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from agri_navigator.agent import Agent, HELP          # noqa: E402
from agri_navigator.retriever import Retriever        # noqa: E402

st.set_page_config(page_title="Agricultural Knowledge Navigator", page_icon=":ear_of_rice:", layout="centered")

EXAMPLES = ["When should wheat be sown?", "How much water does it need?", "What is soil pH and why does it matter?",
            "bugs are eating everything", "How many ml of pesticide per litre should I spray on cotton?"]


@st.cache_resource(show_spinner="Building the knowledge-base index...")
def get_retriever() -> Retriever:
    return Retriever()


def make_agent(mode: str, old: Agent | None = None) -> Agent:
    agent = Agent(get_retriever(), log=True, llm="auto" if mode.startswith("Auto") else False)
    if old is not None:                     # keep the conversation state when only the mode changes
        agent.state = old.state
    return agent


def fmt(text: str) -> str:
    """Make bot text safe and readable in Markdown."""
    return text.replace("$", "\\$").replace("\n", "  \n")


if "messages" not in st.session_state:
    st.session_state.messages = []          # [{"role", "content", "kind", "trace", "hits"}]
    st.session_state.mode = "Auto (use LLM if a key is set)"
    st.session_state.agent = make_agent(st.session_state.mode)
    st.session_state.queued = None

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Settings")
    mode = st.radio("Answer mode", ["Auto (use LLM if a key is set)", "Extractive only (no LLM)"],
                    index=0 if st.session_state.mode.startswith("Auto") else 1)
    if mode != st.session_state.mode:
        st.session_state.mode = mode
        st.session_state.agent = make_agent(mode, st.session_state.agent)
    agent: Agent = st.session_state.agent
    model = getattr(agent.llm, "model", None)
    st.caption(f"Mode: **{'LLM' if agent.llm else 'extractive'}**" + (f" ({model})" if model else "")
               + f"  \n{agent.llm_status}")
    show_trace = st.checkbox("Show agent trace and sources", value=False)
    if st.button("Reset conversation"):
        st.session_state.messages = []
        st.session_state.agent = make_agent(mode)
        st.rerun()
    st.divider()
    st.subheader("Try an example")
    for ex in EXAMPLES:
        if st.button(ex, key="ex-" + ex):
            st.session_state.queued = ex
    st.divider()
    st.caption("Crops covered: " + ", ".join(agent.retriever.crops) + ".  \n"
               "The knowledge base is **synthetic sample text** for a university assignment. "
               "It is general information, not agricultural advice.")

# ---------------------------------------------------------------- chat
st.title("Agricultural Knowledge Navigator")
st.caption("Ask about sowing, water, soil, pests/diseases or harvest for rice, wheat, tomato, cotton and maize, "
           "or general soil, water and pest-management basics. Answers are cited from the sample notes.")

if not st.session_state.messages:
    with st.chat_message("assistant"):
        st.markdown(fmt(HELP.split("\nCommands:")[0]))


def render(m: dict) -> None:
    with st.chat_message(m["role"]):
        st.markdown(fmt(m["content"]) if m["role"] == "assistant" else m["content"].replace("$", "\\$"))
        if m["role"] == "assistant" and show_trace and m.get("trace"):
            with st.expander(f"Agent trace ({m['kind']})"):
                st.code("\n".join(m["trace"]), language="text")
                if m.get("hits"):
                    st.table([{"source": h["source"], "dense": h["dense"], "sparse": h["sparse"], "fused": h["fused"]}
                              for h in m["hits"]])


for m in st.session_state.messages:
    render(m)

prompt = st.chat_input("Type your question (e.g. When should wheat be sown?)")
if st.session_state.queued:
    prompt, st.session_state.queued = st.session_state.queued, None
if prompt:
    user = {"role": "user", "content": prompt}
    st.session_state.messages.append(user)
    render(user)
    with st.spinner("Thinking..."):
        reply = st.session_state.agent.respond(prompt)
    bot = {"role": "assistant", "content": reply.text, "kind": reply.kind, "trace": reply.trace, "hits": reply.hits}
    st.session_state.messages.append(bot)
    render(bot)
