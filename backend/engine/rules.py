import re

CURATED = {
    "academic": {
        # Only high-confidence, meaning-preserving substitutions.
        "show": ["demonstrate"],
        "help": ["facilitate"],
        "use": ["employ"],
        "important": ["significant"],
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
        "effective": ["effective"],
        "clear": ["apparent"],
        "common": ["prevalent"],
        "large": ["substantial"],
        "small": ["limited"]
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
        "improve": ["enhance"]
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
        "substantial": ["large"]
    },
    "concise": {
        "approximately": ["about"],
        "increasingly": ["more"],
        "numerous": ["many"],
        "demonstrate": ["show"],
        "utilise": ["use"]
    },
    "detailed": {}
}

PHRASES = [
    (r"\bin order to\b", "to"),
    (r"\bdue to the fact that\b", "because"),
    (r"\ba large number of\b", "many"),
    (r"\bwith regard to\b", "regarding"),
    (r"\bat this point in time\b", "currently"),
    (r"\bin relation to\b", "regarding"),
    (r"\bin the event that\b", "if"),
    (r"\bfor the purpose of\b", "to"),
    (r"\bmake use of\b", "use"),
    (r"\bthe findings indicate that\b", "the results suggest that"),
    (r"\bthe findings show that\b", "the results demonstrate that"),
    (r"\bthis study aims to\b", "this study seeks to"),
    (r"\bthis paper aims to\b", "this paper seeks to"),
    (r"\bplays a significant role in\b", "has an important role in"),
    (r"\bhas a significant impact on\b", "substantially affects"),
]

def phrase_replacements(style, strength):
    return PHRASES[:8] if strength == "light" else PHRASES

def candidate_replacements(word, lemma, pos, style="academic", strength="standard"):
    lower = word.lower()
    lemma_lower = (lemma or lower).lower()
    mapping = CURATED.get(style, {})
    choices = mapping.get(lower) or mapping.get(lemma_lower)

    if not choices and style == "detailed":
        choices = CURATED["academic"].get(lower) or CURATED["academic"].get(lemma_lower)

    if not choices:
        return []

    # Never rewrite deliberately unchanged entries.
    return [
        (choice, True)
        for choice in choices
        if choice.lower() != lower
    ]
