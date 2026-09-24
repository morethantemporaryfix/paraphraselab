import re

WORD_RULES = {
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
    },
    "formal": {
        "show": ["demonstrate"],
        "help": ["assist"],
        "use": ["employ"],
        "get": ["obtain"],
        "start": ["commence"],
        "but": ["however"],
        "so": ["therefore"],
    },
    "clear": {
        "utilise": ["use"],
        "approximately": ["about"],
        "obtain": ["get"],
        "commence": ["start"],
    },
    "concise": {
        "approximately": ["about"],
        "increasingly": ["more"],
    },
    "detailed": {},
}

PHRASES = [
    (r"\bin order to\b", "to"),
    (r"\bdue to the fact that\b", "because"),
    (r"\ba large number of\b", "many"),
    (r"\bwith regard to\b", "regarding"),
    (r"\bat this point in time\b", "currently"),
    (r"\bthe findings indicate that\b", "the results suggest that"),
    (r"\bthe findings show that\b", "the results demonstrate that"),
    (r"\bthis study aims to\b", "this study seeks to"),
    (r"\bthis paper aims to\b", "this paper seeks to"),
]

def phrase_replacements(style, strength):
    if strength == "light":
        return PHRASES[:4]
    if style == "clear":
        return PHRASES
    return PHRASES

def candidate_replacements(word, pos, style="academic", strength="standard"):
    if len(word) < 4 or not word.isalpha():
        return None

    lower = word.lower()
    mapping = WORD_RULES.get(style, {})
    choices = mapping.get(lower)

    if not choices and style == "detailed":
        choices = WORD_RULES["academic"].get(lower)

    if not choices:
        return None

    # Conservative first candidate.
    replacement = choices[0]
    if word[0].isupper():
        replacement = replacement.capitalize()
    return replacement
