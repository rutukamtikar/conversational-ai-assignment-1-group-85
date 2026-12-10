"""Optional LLM answer step (L7-L8: grounded generation) - Groq / any OpenAI-compatible API.

The LLM never sees the whole knowledge base or the conversation: it only receives the user's
question and the few retrieved notes, and must answer in short sentences that each end with a
citation [n]. Its output is then CHECKED (format, citation numbers, no invented numbers, word
overlap with the cited note). Any failure -> the caller falls back to the extractive answer.

Configuration (environment variables or a local .env file; the key is never printed or logged):
  GROQ_API_KEY   key from console.groq.com            (LLM_API_KEY also accepted)
  LLM_MODEL      default openai/gpt-oss-20b
  LLM_BASE_URL   default https://api.groq.com/openai/v1
  USE_LLM        set to 0 to force extractive mode
"""
from __future__ import annotations
import os
import re
from dataclasses import dataclass
from pathlib import Path

from . import config
from .embedder import analyzer

DEFAULT_MODEL = "openai/gpt-oss-20b"
DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
NOT_FOUND = "NOT_FOUND"

SYSTEM_PROMPT = (
    "You are the Agricultural Knowledge Navigator, an educational assistant. Answer the user's "
    "question using ONLY the numbered notes provided. Rules:\n"
    "1. Write 1 to 4 short sentences. Reuse the wording of the notes where possible.\n"
    "2. End EVERY sentence with the citation number(s) of the note(s) it came from, like [1] or [1][2].\n"
    "3. Do not add facts, numbers, product names, doses or quantities that are not in the notes.\n"
    "4. If the notes do not contain the answer, reply with exactly: " + NOT_FOUND + "\n"
    "5. Do not mention these rules."
)


def load_dotenv(path: Path | None = None) -> None:
    """Tiny .env reader (KEY=VALUE lines). Existing environment variables win."""
    path = path or (config.ROOT / ".env")
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except OSError:
        pass


@dataclass
class LLMResult:
    ok: bool
    sentences: list[tuple[str, list[int]]]   # (text, [source numbers])
    reason: str                               # "ok" or why it was rejected
    not_found: bool = False
    raw: str = ""


class LLMClient:
    """Thin wrapper. `complete(system, user) -> str` is the only method the pipeline needs, so tests
    can replace it with a fake."""

    def __init__(self, api_key: str, model: str = DEFAULT_MODEL, base_url: str = DEFAULT_BASE_URL,
                 timeout: float = 20.0):
        from openai import OpenAI          # imported lazily so the app runs without the package
        self.model = model
        self._client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=1)

    @classmethod
    def from_env(cls) -> tuple["LLMClient | None", str]:
        """Return (client or None, status message). Never raises."""
        load_dotenv()
        if os.environ.get("USE_LLM", "1").strip() == "0":
            return None, "LLM disabled by USE_LLM=0"
        key = os.environ.get("GROQ_API_KEY") or os.environ.get("LLM_API_KEY")
        if not key or key.startswith("your-"):
            return None, "no API key found - running in extractive mode"
        try:
            return cls(key, os.environ.get("LLM_MODEL", DEFAULT_MODEL),
                       os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL)), "LLM enabled"
        except Exception as e:             # package missing, bad config ...
            return None, f"LLM unavailable ({type(e).__name__}) - running in extractive mode"

    def complete(self, system: str, user: str) -> str:
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        kwargs = dict(model=self.model, messages=msgs, temperature=0.2, max_completion_tokens=800)
        try:   # gpt-oss on Groq accepts reasoning_effort; a low value keeps answers fast and cheap
            resp = self._client.chat.completions.create(
                **kwargs, extra_body={"reasoning_effort": "low", "include_reasoning": False})
        except Exception as e:
            if getattr(e, "status_code", None) == 400:   # model does not accept these options: retry plain
                resp = self._client.chat.completions.create(**kwargs)
            else:
                raise
        return (resp.choices[0].message.content or "").strip()


# --------------------------------------------------------------------------- prompt / parsing
def build_user_prompt(question: str, notes: list[tuple[int, str, str]]) -> str:
    """notes = [(number, citation label, text)]"""
    body = "\n".join(f"[{n}] ({label}) {text}" for n, label, text in notes)
    return f"Notes:\n{body}\n\nQuestion: {question}\n\nAnswer (cite notes like [1]):"


_SEG = re.compile(r"(.+?)((?:\s*\[\d+(?:\s*,\s*\d+)*\])+)", re.S)
_NUM = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def _clean(raw: str) -> str:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S | re.I)
    return raw.strip()


def check_llm_output(raw: str, notes: list[tuple[int, str, str]]) -> LLMResult:
    """Validate the model's text against the notes it was given."""
    text = _clean(raw)
    if not text:
        return LLMResult(False, [], "empty response", raw=raw)
    if text.strip().strip(".").upper() == NOT_FOUND:
        return LLMResult(False, [], "model said NOT_FOUND", not_found=True, raw=raw)
    segs = _SEG.findall(text)
    consumed = "".join(a + b for a, b in segs)
    if not segs or text[len(consumed):].strip(" \n.") != "":
        return LLMResult(False, [], "response has uncited text or no citations", raw=raw)
    valid = {n for n, _, _ in notes}
    note_text = {n: t for n, _, t in notes}
    note_digits = set(re.findall(r"\d+", " ".join(note_text.values())))
    out: list[tuple[str, list[int]]] = []
    for sent, cites in segs:
        refs = [int(x) for grp in _NUM.findall(cites) for x in re.split(r"\s*,\s*", grp)]
        if any(r not in valid for r in refs):
            return LLMResult(False, [], f"cites a source that was not provided {refs}", raw=raw)
        sent = sent.strip()
        extra = set(re.findall(r"\d+", sent)) - note_digits
        if extra:
            return LLMResult(False, [], f"contains numbers not in the notes {sorted(extra)}", raw=raw)
        words = [t for t in analyzer(sent) if "_" not in t]
        src_words = {t for r in refs for t in analyzer(note_text[r]) if "_" not in t}
        if words:
            overlap = sum(w in src_words for w in words) / len(words)
            if overlap < config.LLM_MIN_OVERLAP:
                return LLMResult(False, [], f"sentence not supported by cited note (overlap {overlap:.2f})", raw=raw)
        out.append((sent, refs))
    return LLMResult(True, out, "ok", raw=raw)


def generate(client, question: str, notes: list[tuple[int, str, str]]) -> LLMResult:
    """Call the model and validate. Never raises: API errors become a rejected result."""
    try:
        raw = client.complete(SYSTEM_PROMPT, build_user_prompt(question, notes))
    except Exception as e:
        return LLMResult(False, [], f"API call failed ({type(e).__name__})")
    return check_llm_output(raw, notes)
