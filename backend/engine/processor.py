import re
from functools import lru_cache

import spacy
from nltk.corpus import wordnet as wn

PROTECTED_TOKEN_RE = re.compile(r"__PL_PROTECTED_\d+__")
PHRASE_TOKEN_RE = re.compile(r"__PL_PHRASE_\d+__")

UK_US_PAIRS = {
    frozenset(("organisational", "organizational")),
    frozenset(("organisation", "organization")),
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

class NLPProcessor:
    def __init__(self):
        self.nlp = spacy.load("en_core_web_sm")
        self.wordnet_ready = self._check_wordnet()
        self.ready = self.nlp is not None and self.wordnet_ready

    def _check_wordnet(self):
        try:
            return bool(wn.synsets("example"))
        except LookupError:
            return False

    def parse(self, text):
        return self.nlp(text)

    @staticmethod
    def _preserve_case(source, replacement):
        if source.isupper():
            return replacement.upper()
        if source[:1].isupper():
            return replacement[:1].upper() + replacement[1:]
        return replacement

    @staticmethod
    def _same_spelling_variant(a, b):
        return frozenset((a.lower(), b.lower())) in UK_US_PAIRS

    @staticmethod
    def _safe_curated_replacement(token, candidate):
        """Reject broad lexical swaps when the local syntax makes them unsafe.

        Deterministic paraphrasing should prefer leaving a word unchanged over
        producing a fluent-looking but semantically wrong substitution.
        """
        lemma = token.lemma_.lower()
        child_lemmas = {child.lemma_.lower() for child in token.children if child.is_alpha}

        if lemma == "make" and child_lemmas & {
            "decision", "choice", "mistake", "effort", "progress",
            "sense", "money", "attempt", "use", "recommendation",
        }:
            return False

        if lemma == "get" and child_lemmas & {
            "better", "worse", "ready", "used", "married", "started",
            "lost", "involved", "access", "permission",
        }:
            return False

        if lemma == "give" and child_lemmas & {
            "rise", "way", "birth", "access", "priority", "permission",
            "credit", "advice", "evidence",
        }:
            return False

        if lemma == "suggest":
            subject_lemmas = {
                child.lemma_.lower()
                for child in token.children
                if child.dep_ in {"nsubj", "nsubjpass", "csubj"} and child.is_alpha
            }
            if subject_lemmas & {
                "result", "finding", "evidence", "data", "analysis", "study",
                "research", "literature", "result",
            }:
                return False

        if lemma == "influence" and token.pos_ != "NOUN":
            return False

        if lemma == "support" and token.pos_ != "VERB":
            return False

        if lemma == "change" and token.pos_ != "VERB":
            return False

        return True

    @staticmethod
    def _safe_candidate(candidate):
        candidate = candidate.replace("_", " ").strip().lower()
        if not candidate or not candidate.isalpha():
            return None
        if len(candidate) < 3 or len(candidate) > 18:
            return None
        if candidate in {
            "thing", "stuff", "person", "someone", "something",
            "object", "entity", "place", "area", "group", "party",
            "finish", "lines", "groceries", "operation", "scheme",
            "reasons", "unsure", "job", "jobbery", "commercialism",
        }:
            return None
        return candidate

    @staticmethod
    def _wordnet_pos(pos):
        return {
            "ADJ": wn.ADJ,
            "ADV": wn.ADV,
            "NOUN": wn.NOUN,
            "VERB": wn.VERB,
        }.get(pos)

    @staticmethod
    def _context_words(token):
        return {
            other.lemma_.lower()
            for other in token.sent
            if other.i != token.i
            and other.is_alpha
            and not other.is_stop
            and other.lemma_
        }

    @lru_cache(maxsize=4096)
    def disambiguated_synset(self, lemma, pos, context_key):
        wn_pos = self._wordnet_pos(pos)
        if not wn_pos:
            return None
        synsets = wn.synsets(lemma, pos=wn_pos)
        if not synsets:
            return None

        context = set(context_key)
        best = None
        best_score = 0.0
        for synset in synsets:
            sense_words = set(re.findall(
                r"[a-z]+",
                (synset.definition() + " " + " ".join(synset.examples())).lower()
            ))
            score = len(sense_words & context)
            if score > best_score:
                best_score = score
                best = synset

        return best if best_score >= 1 else None

    def wordnet_candidates(self, token):
        if token.pos_ not in {"ADJ", "ADV"}:
            return []

        synset = self.disambiguated_synset(
            token.lemma_.lower(),
            token.pos_,
            tuple(sorted(self._context_words(token)))
        )
        if not synset:
            return []

        result = []
        for lemma in synset.lemmas():
            candidate = self._safe_candidate(lemma.name())
            if candidate and candidate != token.lemma_.lower():
                if not self._same_spelling_variant(token.text, candidate):
                    result.append(candidate)
        return result

    def protect(self, text, preserve_citations=True, preserve_quotes=True):
        tokens = {}
        working = text
        counter = 0
        patterns = []

        if preserve_quotes:
            patterns.append(r'"[^"]*"|“[^”]*”')

        if preserve_citations:
            patterns.extend([
                r'\([^()]{1,100},\s*\d{4}[a-z]?\)',
                r'\([^()]{1,100};\s*\d{4}[a-z]?\)',
                r'\[\d+(?:[-–]\d+)?(?:,\s*\d+)*\]',
                r'\bhttps?://\S+',
            ])

        for pattern in patterns:
            def replace(match):
                nonlocal counter
                counter += 1
                key = f"__PL_PROTECTED_{counter}__"
                tokens[key] = match.group(0)
                return key
            working = re.sub(pattern, replace, working)

        return {"working_text": working, "tokens": tokens}

    def restore(self, text, tokens):
        restored = text
        for key, value in tokens.items():
            restored = restored.replace(key, value)
        return restored

    def _apply_phrase_rules(self, text, style, strength):
        from .rules import phrase_replacements

        phrase_tokens = {}
        counter = 0
        working = text

        for pattern, replacement in phrase_replacements(style, strength):
            def replace(match):
                nonlocal counter
                counter += 1
                key = f"__PL_PHRASE_{counter}__"
                repl = replacement
                if match.group(0)[:1].isupper():
                    repl = repl[:1].upper() + repl[1:]
                phrase_tokens[key] = (match.group(0), repl)
                return key
            working = re.sub(pattern, replace, working, flags=re.IGNORECASE)

        return working, phrase_tokens

    def _restore_phrases(self, text, phrase_tokens):
        restored = text
        changes = []
        for key, (original, replacement) in phrase_tokens.items():
            if key in restored:
                restored = restored.replace(key, replacement)
                changes.append({
                    "type": "phrase",
                    "from": original,
                    "to": replacement,
                })
        return restored, changes

    def transform(self, doc, style="academic", strength="standard"):
        from .rules import candidate_replacements, sentence_rewrite

        if len(list(doc.sents)) == 1:
            sentence = next(doc.sents).text.strip()
            template = sentence_rewrite(sentence, style, strength)
            if template and template.strip() != sentence:
                return template, [{
                    "type": "sentence",
                    "from": sentence,
                    "to": template,
                    "source": "curated_template"
                }]

        phrase_working, phrase_tokens = self._apply_phrase_rules(
            doc.text, style, strength
        )

        doc2 = self.nlp(phrase_working)
        output = []
        changes = []

        for token in doc2:
            if PHRASE_TOKEN_RE.fullmatch(token.text):
                output.append(token.text)
                output.append(token.whitespace_)
                continue

            if (
                PROTECTED_TOKEN_RE.fullmatch(token.text)
                or token.is_punct
                or token.like_num
                or token.ent_type_
                or not token.is_alpha
                or token.is_stop
            ):
                output.append(token.text)
                output.append(token.whitespace_)
                continue

            curated = candidate_replacements(
                token.text, token.lemma_, token.pos_,
                style=style, strength=strength
            )

            replacement = None

            if curated:
                candidate = self._safe_candidate(curated[0][0])
                if candidate and self._safe_curated_replacement(token, candidate) and not self._same_spelling_variant(token.text, candidate):
                    inflected = []
                    try:
                        from lemminflect import getInflection
                        inflected = getInflection(candidate, tag=token.tag_)
                    except Exception:
                        inflected = []
                    replacement = inflected[0] if inflected else candidate
                    replacement = self._preserve_case(token.text, replacement)

            if replacement is None and strength == "strong":
                candidates = self.wordnet_candidates(token)
                if len(candidates) == 1:
                    candidate = candidates[0]
                    inflected = []
                    try:
                        from lemminflect import getInflection
                        inflected = getInflection(candidate, tag=token.tag_)
                    except Exception:
                        inflected = []
                    replacement = inflected[0] if inflected else candidate
                    replacement = self._preserve_case(token.text, replacement)

            if replacement and replacement.lower() != token.text.lower():
                output.append(replacement)
                output.append(token.whitespace_)
                changes.append({
                    "type": "word",
                    "from": token.text,
                    "to": replacement,
                    "lemma": token.lemma_,
                    "pos": token.pos_,
                    "source": "curated"
                })
            else:
                output.append(token.text)
                output.append(token.whitespace_)

        rewritten = "".join(output).strip()
        rewritten, phrase_changes = self._restore_phrases(rewritten, phrase_tokens)
        return rewritten, phrase_changes + changes
