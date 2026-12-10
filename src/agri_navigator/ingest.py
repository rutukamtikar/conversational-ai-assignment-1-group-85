"""Corpus ingestion and chunking (L7: chunking).

Corpus file format:
    TITLE: <title>
    CROP: <crop name or 'general'>
    ## <section heading>
    <section text>

One chunk = one section. A section longer than MAX_CHUNK_WORDS is split on sentence
boundaries so that no chunk is oversized.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

MAX_CHUNK_WORDS = 120

TOPIC_BY_HEADING = {
    "season": "season", "sowing": "season", "growth": "season", "duration": "season",
    "variet": "season", "seed": "season", "nursery": "season", "spacing": "season", "climate": "season",
    "calendar": "season", "germination": "season", "determinate": "season",
    "water": "water", "irrigation": "water", "mulching": "water", "rainwater": "water", "drought": "water",
    "soil": "soil", "nutrient": "soil", "organic": "soil", "land": "soil", "compost": "soil",
    "manure": "soil", "deficien": "soil", "rotation": "soil", "cropping": "soil", "legume": "soil",
    "pest": "pests", "disease": "pests", "integrated": "pests", "chemical": "pests", "weed": "pests",
    "scouting": "pests", "problem": "pests", "disorder": "pests", "bollworm": "pests", "pollinator": "pests",
    "shedding": "pests", "intercropping": "soil", "blight": "pests", "blast": "pests", "rust": "pests",
    "armyworm": "pests", "borer": "pests", "lodging": "pests", "curl": "pests", "aphid": "pests", "sucking": "pests",
    "harvest": "harvest", "storage": "harvest", "drying": "harvest",
}


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    crop: str
    section: str
    topic: str
    text: str

    @property
    def citation(self) -> str:
        return f"{self.title} > {self.section}"


def _topic_for(heading: str) -> str:
    h = heading.lower()
    for key, topic in TOPIC_BY_HEADING.items():
        if key in h:
            return topic
    return "other"


def _split_long(text: str) -> list[str]:
    if len(text.split()) <= MAX_CHUNK_WORDS:
        return [text]
    sentences = re.split(r"(?<=[.!?])\s+", text)
    parts, cur = [], []
    for s in sentences:
        if cur and len(" ".join(cur + [s]).split()) > MAX_CHUNK_WORDS:
            parts.append(" ".join(cur))
            cur = []
        cur.append(s)
    if cur:
        parts.append(" ".join(cur))
    return parts


def load_corpus(corpus_dir: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    files = sorted(Path(corpus_dir).glob("*.txt"))
    if not files:
        raise FileNotFoundError(f"No .txt corpus files found in {corpus_dir}")
    for f in files:
        title, crop, section, buf = f.stem, "general", None, []
        sections: list[tuple[str, str]] = []

        def flush():
            if section is not None and buf:
                sections.append((section, " ".join(buf).strip()))

        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            if line.upper().startswith("TITLE:"):
                title = line.split(":", 1)[1].strip()
            elif line.upper().startswith("CROP:"):
                crop = line.split(":", 1)[1].strip().lower()
            elif line.startswith("##"):
                flush()
                section, buf = line.lstrip("# ").strip(), []
            else:
                buf.append(line)
        flush()
        for sec, text in sections:
            for i, part in enumerate(_split_long(text)):
                chunks.append(Chunk(
                    chunk_id=f"{f.stem}-{len(chunks):03d}", doc_id=f.stem, title=title,
                    crop=crop, section=sec if i == 0 else f"{sec} (part {i+1})",
                    topic=_topic_for(sec), text=part))
    return chunks
