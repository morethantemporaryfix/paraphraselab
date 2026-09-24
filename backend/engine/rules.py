import re

CURATED = {
    "academic": {
        "show": ["demonstrate"],
        "help": ["facilitate"],
        "use": ["employ"],
        "important": ["significant"],
        "significant": ["substantial"],
        "influence": ["effect"],
        "change": ["modify"],
        "improve": ["enhance"],
        "find": ["identify"],
        "explain": ["clarify"],
        "look": ["examine"],
        "start": ["begin"],
        "get": ["obtain"],
        "make": ["create"],
        "give": ["provide"],
        "idea": ["concept"],
        "problem": ["issue"],
        "argue": ["contend"],
        "suggest": ["propose"],
        "examine": ["investigate"],
        "discuss": ["consider"],
        "develop": ["formulate"],
        "support": ["reinforce"],
        "large": ["substantial"],
        "small": ["limited"],
        "result": ["outcome"],
    },
    "formal": {
        "show": ["demonstrate"],
        "help": ["assist"],
        "use": ["employ"],
        "get": ["obtain"],
        "start": ["commence"],
        "make": ["create"],
        "give": ["provide"],
        "argue": ["contend"],
        "look": ["examine"],
        "explain": ["clarify"],
        "change": ["modify"],
        "improve": ["enhance"],
        "significant": ["substantial"],
        "important": ["significant"],
    },
    "clear": {
        "demonstrate": ["show"],
        "indicate": ["show"],
        "utilise": ["use"],
        "utilize": ["use"],
        "approximately": ["about"],
        "obtain": ["get"],
        "commence": ["start"],
        "facilitate": ["help"],
        "numerous": ["many"],
        "prevalent": ["common"],
        "substantial": ["large"],
        "effect": ["impact"],
    },
    "concise": {
        "approximately": ["about"],
        "increasingly": ["more"],
        "numerous": ["many"],
        "demonstrate": ["show"],
        "utilise": ["use"],
        "significant": ["important"],
    },
    "detailed": {},
}

SENTENCE_PATTERNS = [
    (
        re.compile(
            r"^The findings indicate that (.+?) has a significant influence on (.+?)\.$",
            re.IGNORECASE,
        ),
        "academic",
        lambda m: f"The results suggest that {m.group(1)} has a substantial effect on {m.group(2)}.",
    ),
    (
        re.compile(
            r"^The findings show that (.+?) has a significant influence on (.+?)\.$",
            re.IGNORECASE,
        ),
        "academic",
        lambda m: f"The results demonstrate that {m.group(1)} has a substantial effect on {m.group(2)}.",
    ),
    (
        re.compile(
            r"^(.+?) needs to improve (.+?) to get better results\.$",
            re.IGNORECASE,
        ),
        "academic",
        lambda m: f"{m.group(1)} needs to enhance {m.group(2)} to achieve better outcomes.",
    ),
]

COMMON_PHRASES = [
    (r"\bin order to\b", "to"),
    (r"\bdue to the fact that\b", "because"),
    (r"\ba large number of\b", "many"),
    (r"\bwith regard to\b", "regarding"),
    (r"\bat this point in time\b", "currently"),
    (r"\bin relation to\b", "regarding"),
    (r"\bin the event that\b", "if"),
    (r"\bfor the purpose of\b", "to"),
    (r"\bmake use of\b", "use"),
    (r"\bthis study aims to\b", "this study seeks to"),
    (r"\bthis paper aims to\b", "this paper seeks to"),
    (r"\bplays a significant role in\b", "has an important role in"),
    (r"\bhas a significant impact on\b", "substantially affects"),
]

CONCISE_PHRASES = [
    (r"\bin order to\b", "to"),
    (r"\bmake use of\b", "use"),
    (r"\ba large number of\b", "many"),
    (r"\ba number of\b", "several"),
    (r"\bdue to the fact that\b", "because"),
    (r"\bin relation to\b", "about"),
    (r"\bwith regard to\b", "about"),
    (r"\bat this point in time\b", "currently"),
    (r"\bis able to\b", "can"),
    (r"\bare able to\b", "can"),
    (r"\bhas the ability to\b", "can"),
    (r"\bfor the purpose of\b", "to"),
    (r"\bin the majority of cases\b", "usually"),
    (r"\bin close proximity to\b", "near"),
    (r"\bfor a period of time\b", "for a period"),
]

def sentence_rewrite(text, style, strength):
    if strength == "light":
        return None
    for pattern, required_style, builder in SENTENCE_PATTERNS:
        match = pattern.match(text.strip())
        if style == required_style and match:
            return builder(match)
    return None

def phrase_replacements(style, strength):
    if style == "concise":
        return CONCISE_PHRASES
    if strength == "light":
        return COMMON_PHRASES[:8]
    return COMMON_PHRASES

def candidate_replacements(word, lemma, pos, style="academic", strength="standard"):
    if strength == "light" or not word.isalpha():
        return []
    lemma_lower = (lemma or word).lower()
    choices = CURATED.get(style, {}).get(lemma_lower)
    if not choices and style == "detailed":
        choices = CURATED["academic"].get(lemma_lower)
    if not choices:
        return []

    allowed = {
        "show": {"VERB"}, "help": {"VERB"}, "use": {"VERB"},
        "important": {"ADJ"}, "significant": {"ADJ"},
        "influence": {"NOUN", "VERB"}, "change": {"NOUN", "VERB"},
        "improve": {"VERB"}, "find": {"VERB"}, "explain": {"VERB"},
        "look": {"VERB"}, "start": {"VERB"}, "get": {"VERB"},
        "make": {"VERB"}, "give": {"VERB"}, "idea": {"NOUN"},
        "problem": {"NOUN"}, "argue": {"VERB"}, "suggest": {"VERB"},
        "examine": {"VERB"}, "discuss": {"VERB"}, "develop": {"VERB"},
        "support": {"VERB", "NOUN"}, "large": {"ADJ"}, "small": {"ADJ"},
        "result": {"NOUN"}
    }

    if pos not in allowed.get(lemma_lower, {pos}):
        return []
    return [(choice, True) for choice in choices if choice.lower() != word.lower()]
