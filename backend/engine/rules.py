import re

# Hand-vetted transformations are the primary source of paraphrases.
# WordNet is only a candidate generator for conservative adjective/adverb cases.
CURATED = {
    "academic": {
        "show": ["demonstrate", "indicate"],
        "help": ["facilitate", "support"],
        "use": ["employ", "utilise"],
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
        "helpful": ["beneficial"],
        "many": ["numerous"],
        "idea": ["concept"],
        "problem": ["issue"],
        "result": ["outcome"],
        "argue": ["contend", "maintain"],
        "suggest": ["propose"],
        "increase": ["rise"],
        "decrease": ["decline", "reduce"],
        "examine": ["investigate"],
        "understand": ["comprehend"],
        "discuss": ["consider", "examine"],
        "consider": ["examine"],
        "develop": ["formulate"],
        "build": ["develop"],
        "support": ["reinforce"],
        "effective": ["successful", "effective"],
        "clear": ["apparent"],
        "common": ["prevalent"],
        "large": ["substantial"],
        "small": ["limited"],
    },
    "formal": {
        "show": ["demonstrate"],
        "help": ["assist"],
        "use": ["employ"],
        "get": ["obtain"],
        "start": ["commence"],
        "make": ["create"],
        "give": ["provide"],
        "but": ["however"],
        "so": ["therefore"],
        "argue": ["contend"],
        "look": ["examine"],
        "explain": ["clarify"],
        "change": ["modify"],
        "improve": ["enhance"],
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
    },
    "concise": {
        "approximately": ["about"],
        "increasingly": ["more"],
        "numerous": ["many"],
        "demonstrate": ["show"],
        "utilise": ["use"],
        "in order to": ["to"],
    },
    "detailed": {},
}

# Phrase transformations happen before word-level changes and are protected
# so that the words introduced by a phrase rule are not immediately changed again.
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

# Do not let lexical resources silently change spelling conventions.
SPELLING_VARIANTS = {
    frozenset(("organisational", "organizational")),
    frozenset(("organisation", "organization")),
    frozenset(("organisationally", "organizationally")),
    frozenset(("behaviour", "behavior")),
    frozenset(("analyse", "analyze")),
    frozenset(("analyses", "analyzes")),
    frozenset(("analysed", "analyzed")),
    frozenset(("realise", "realize")),
    frozenset(("realised", "realized")),
    frozenset(("recognise", "recognize")),
    frozenset(("recognised", "recognized")),
    frozenset(("utilise", "utilize")),
    frozenset(("centre", "center")),
    frozenset(("labour", "labor")),
    frozenset(("colour", "color")),
    frozenset(("programme", "program")),
}

def is_spelling_variant(a, b):
    return frozenset((a.lower(), b.lower())) in SPELLING_VARIANTS

def phrase_replacements(style, strength):
    if strength == "light":
        return PHRASES[:8]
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

    if strength == "light":
        return []

    return [(choice, True) for choice in choices if not is_spelling_variant(word, choice)]
