"""Rule-based input understanding: crop and topic detection (L1-L2)."""
from __future__ import annotations
import re

CROP_ALIASES = {
    "rice": r"\b(rice|paddy|dhan)\b",
    "wheat": r"\b(wheat|gehu|gehun)\b",
    "tomato": r"\b(tomato|tomatoes|tamatar)\b",
    "cotton": r"\b(cotton|kapas)\b",
    "maize": r"\b(maize|corn|makka)\b",
}
# crops people commonly ask about that are NOT in the sample knowledge base
UNSUPPORTED_CROPS = ("banana", "sugarcane", "potato", "onion", "soybean", "mango", "groundnut",
                     "chilli", "chili", "tea", "coffee", "orange", "grapes", "millet", "jowar",
                     "bajra", "pulses", "tur", "chickpea", "apple", "coconut", "barley", "mustard")

TOPIC_PATTERNS = {
    "season": (r"\b(sow\w*|season|transplant\w*|kharif|rabi|nursery|seedlings?|when to plant|planting|"
               r"duration|matur\w*|variet\w+|hybrids?|seeds?|growth stages?|how long|how many (days|months)|"
               r"spacing|how far apart|temperature|climate|germinat\w*|calendar)\b"),
    "water": r"\b(water\w*|irrigat\w*|drip|moisture|rain\w*|mulch\w*|drought|wetting)\b",
    "soil": (r"\b(soil|nutrients?|fertili[sz]\w*|manure|ph|compost|nitrogen|organic matter|rotation|tillage|"
             r"ploughing|land prepar\w*|erosion|salin\w*|deficien\w*|green manure|legumes?|intercrop\w*)\b"),
    "pests": (r"\b(pests?|diseases?|bugs?|insects?|worms?|blight|rust|aphids?|fung\w+|spots?|"
              r"infest\w*|sick|ipm|armyworm|borers?|whiteflies|bollworms?|weeds?|weeding|lodg\w*)\b"),
    "harvest": r"\b(harvest\w*|stor\w+|pick\w*|ripe\w*|dry|drying)\b",
}
TOPIC_WORDS = {
    "season": "sowing season", "water": "water irrigation", "soil": "soil nutrients",
    "pests": "pests diseases", "harvest": "harvest storage",
}
# colloquial -> vocabulary used in the knowledge base (used on retrieval retry)
SYNONYMS = {r"\bbugs?\b": "pests insects", r"\bsick\b": "disease", r"\bspots?\b": "disease",
            r"\bwatering\b": "irrigation water", r"\bplant(ing)? time\b": "sowing season",
            r"\bfertili[sz]er\b": "nutrients soil", r"\bripe\b": "harvest"}

# intents a static crop-care knowledge base can never answer correctly (prices change daily, forecasts and
# profit need live or personal data, machinery is a different domain) -> refuse instead of returning loosely related notes
OUT_OF_SCOPE = re.compile(
    r"\b(prices?|pricing|market rate|mandi|msp|quintal|profits?|income|earnings?|revenue|stock price|share price|"
    r"tractors?|machinery|will it rain|will the (monsoon|weather)|forecast|tomorrow|next (week|month))\b",
    re.I)

REFERS_BACK = re.compile(r"\b(it|its|they|them|their|this|that|these|those)\b|^(and|what about|how about)\b", re.I)

GREETING = re.compile(r"^(hi|hello|hey|namaste|good (morning|afternoon|evening))\b[\s!.]*$", re.I)
THANKS = re.compile(r"^(thanks|thank you|thx|ok thanks|great thanks)[\s!.]*$", re.I)


def detect_crops(text: str) -> list[str]:
    found = [(m.start(), c) for c, p in CROP_ALIASES.items()
             for m in [re.search(p, text, re.I)] if m]
    return [c for _, c in sorted(found)]


def detect_out_of_scope(text: str) -> bool:
    return bool(OUT_OF_SCOPE.search(text))


def detect_unsupported(text: str) -> list[str]:
    return [c for c in UNSUPPORTED_CROPS if re.search(rf"\b{c}\b", text, re.I)]


def detect_topic(text: str) -> str | None:
    best = None
    for topic, pat in TOPIC_PATTERNS.items():
        m = re.search(pat, text, re.I)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), topic)
    return best[1] if best else None


SEASON_CORE = re.compile(r"\b(sow\w*|season|transplant\w*|kharif|rabi|nursery|seedlings?|when to plant|planting)\b", re.I)


def topic_words(topic: str | None, text: str) -> str:
    """Words added to the query for a topic. 'sowing season' is only added when the user really asked about
    sowing/season, not about spacing, climate, duration or varieties (which share the 'season' topic)."""
    if topic == "season" and not SEASON_CORE.search(text):
        return ""
    return TOPIC_WORDS.get(topic or "", "")


def expand_query(text: str, topic: str | None) -> str:
    out = text
    for pat, repl in SYNONYMS.items():
        out = re.sub(pat, repl, out, flags=re.I)
    if topic:
        out += " " + TOPIC_WORDS[topic]
    return out
