"""Corpus quality checks: structure, size limits, no dose/product advice, new content is retrievable."""
import re
import sys
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agri_navigator import config
from agri_navigator.ingest import MAX_CHUNK_WORDS, load_corpus
from agri_navigator.retriever import Retriever

CROPS = ["rice", "wheat", "tomato", "cotton", "maize"]
CROP_SECTIONS = {"Season and Sowing", "Growth Stages and Duration", "Varieties and Seed", "Water and Irrigation",
                 "Soil and Nutrients", "Weed Management", "Pests and Diseases", "Harvest and Storage"}
# a number followed by a dose/quantity unit would be prescriptive advice, which the corpus must not contain
DOSE = re.compile(r"\b\d+(\.\d+)?\s*(ml|mL|l|litres?|liters?|g|gm|grams?|kg|kilograms?|kg/ha|per acre|per hectare|%)\b")


@pytest.fixture(scope="module")
def chunks():
    return load_corpus(config.CORPUS_DIR)


@pytest.fixture(scope="module")
def retriever():
    return Retriever()


def test_every_file_has_title_and_crop():
    for f in config.CORPUS_DIR.glob("*.txt"):
        head = f.read_text(encoding="utf-8").splitlines()[:2]
        assert head[0].startswith("TITLE:") and head[1].startswith("CROP:"), f.name
        assert "Synthetic Sample" in head[0], f"{f.name}: title must say the text is synthetic"


@pytest.mark.parametrize("crop", CROPS)
def test_each_crop_has_all_standard_sections(chunks, crop):
    sections = {c.section for c in chunks if c.crop == crop}
    assert CROP_SECTIONS <= sections, f"{crop} is missing {CROP_SECTIONS - sections}"


def test_at_least_eight_documents(chunks):
    assert len({c.doc_id for c in chunks}) >= 8


def test_chunk_size_limits(chunks):
    assert all(15 <= len(c.text.split()) <= MAX_CHUNK_WORDS for c in chunks)


def test_chunk_ids_unique(chunks):
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_no_dose_or_quantity_advice(chunks):
    bad = [(c.citation, m.group(0)) for c in chunks for m in [DOSE.search(c.text)] if m]
    assert not bad, bad


@pytest.mark.parametrize("query,crop,section", [
    ("how long does rice take to mature", "rice", "Growth Stages and Duration"),
    ("how many months does cotton take from sowing", "cotton", "Growth Stages and Duration"),
    ("which seed should I use for hybrid maize", "maize", "Varieties and Seed"),
    ("how to control weeds in tomato", "tomato", "Weed Management"),
    ("what is a determinate tomato", "tomato", ("Varieties and Seed", "Spacing and Staking")),
])
def test_new_sections_are_retrievable(retriever, query, crop, section):
    top3 = retriever.search(query, crop=crop, k=5)[:3]
    sections = (section,) if isinstance(section, str) else section
    assert any(h.chunk.crop == crop and h.chunk.section in sections for h in top3), \
        [h.chunk.citation for h in top3]


def test_general_notes_are_retrievable(retriever):
    q = "what happens with too much rain and waterlogging"
    assert retriever.search(q)[0].chunk.doc_id == "general_weather_and_climate"
