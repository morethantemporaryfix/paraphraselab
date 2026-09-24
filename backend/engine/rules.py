import re

CURATED = {
    "academic": {
        "show": ["demonstrate", "indicate"],
        "help": ["facilitate", "support"],
        "use": ["employ"],
        "important": ["significant", "substantial"],
        "change": ["modify", "alter"],
        "improve": ["enhance"],
        "find": ["identify", "establish"],
        "explain": ["clarify", "outline"],
        "look": ["examine"],
        "start": ["begin", "initiate"],
        "get": ["obtain", "acquire"],
        "make": ["create", "develop"],
        "give": ["provide", "present"],
        "need": ["require"],
        "helpful": ["beneficial", "useful"],
        "big": ["substantial"],
        "many": ["numerous"],
        "because": ["since"],
        "idea": ["concept"],
        "problem": ["issue"],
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
        "need": ["require"],
        "but": ["however"],
        "so": ["therefore"],
    },
    "clear": {
        "utilise": ["use"],
        "approximately": ["about"],
        "obtain": ["get"],
        "commence": ["start"],
        "demonstrate": ["show"],
        "facilitate": ["help"],
    },
    "concise": {
        "approximately": ["about"],
        "increasingly": ["more"],
        "numerous": ["many"],
        "demonstrate": ["show"],
    },
    "detailed": {},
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
    (r"\ba significant amount of\b", "a substantial amount of"),
    (r"\bthe findings indicate that\b", "the results suggest that"),
    (r"\bthe findings show that\b", "the results demonstrate that"),
    (r"\bthis study aims to\b", "this study seeks to"),
    (r"\bthis paper aims to\b", "this paper seeks to"),
    (r"\bplays a significant role in\b", "has an important role in"),
    (r"\bhas a significant impact on\b", "substantially affects"),
]

def phrase_replacements(style, strength):
    if strength == "light":
        return PHRASES[:4]
    return PHRASES

def candidate_replacements(word, lemma, pos, style="academic", strength="standard"):
    if len(word) < 3 or not word.isalpha():
        return []

    lower = word.lower()
    lemma_lower = (lemma or lower).lower()
    mapping = CURATED.get(style, {})

    choices = mapping.get(lower) or mapping.get(lemma_lower)
    if not choices and style == "detailed":
        choices = CURATED["academic"].get(lower) or CURATED["academic"].get(lemma_lower)

    if not choices:
        return []

    # Light mode is intentionally conservative.
    if strength == "light":
        choices = choices[:1]

    return [(choice, True) for choice in choices]
