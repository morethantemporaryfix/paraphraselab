import re
from functools import lru_cache

import spacy
from lemminflect import getInflection
from nltk.corpus import wordnet as wn
from wordfreq import zipf_frequency

PROTECTED_TOKEN_RE = re.compile(r"__PL_PROTECTED_\d+__")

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

        # Protect longest/specific spans first.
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

    @staticmethod
    def _wordnet_pos(pos):
        return {
            "NOUN": wn.NOUN,
            "PROPN": wn.NOUN,
            "VERB": wn.VERB,
            "AUX": wn.VERB,
            "ADJ": wn.ADJ,
            "ADV": wn.ADV,
        }.get(pos)

    @staticmethod
    def _preserve_case(source, replacement):
        if source.isupper():
            return replacement.upper()
        if source[:1].isupper():
            return replacement[:1].upper() + replacement[1:]
        return replacement

    @staticmethod
    def _safe_candidate(candidate):
        candidate = candidate.replace("_", " ").strip().lower()
        if not candidate or not candidate.isalpha():
            return None
        if len(candidate) < 3 or len(candidate) > 18:
            return None
        if candidate in {
            "thing", "stuff", "person", "someone", "something",
            "object", "entity", "place", "area", "group"
        }:
            return None
        # Avoid common US/UK spelling drift in a UK-oriented student tool.
        if candidate in {"organize", "organization", "behavior", "analyze", "center", "labor"}:
            return None
        return candidate

    @lru_cache(maxsize=4096)
    def wordnet_candidates(self, lemma, pos):
        wn_pos = self._wordnet_pos(pos)
        if not wn_pos or not self.wordnet_ready:
            return []

        candidates = set()
        for synset in wn.synsets(lemma, pos=wn_pos):
            for candidate in synset.lemmas():
                safe = self._safe_candidate(candidate.name())
                if safe and safe != lemma.lower():
                    candidates.add(safe)
        return sorted(candidates)

    def _context_terms(self, token, window=4):
        terms = set()
        doc = token.doc
        start = max(0, token.i - window)
        end = min(len(doc), token.i + window + 1)
        for other in doc[start:end]:
            if other.i == token.i:
                continue
            if other.is_alpha and not other.is_stop and len(other.text) > 3:
                terms.add(other.lemma_.lower())
        return terms

    def _score_candidate(self, candidate, token, style, curated=False):
        score = 0.0

        if curated:
            score += 3.0

        freq = zipf_frequency(candidate, "en")
        score += max(0.0, min(freq - 3.0, 4.0)) * 0.45

        context = self._context_terms(token)
        if context:
            for synset in wn.synsets(candidate):
                gloss = set(re.findall(r"[a-z]+", synset.definition().lower()))
                overlap = len(gloss & context)
                score += min(overlap, 3) * 0.35

        if style == "academic":
            score += 0.25 if freq < 5.5 else 0
        elif style == "clear":
            score += 0.5 if freq >= 5.0 else -0.5
        elif style == "formal":
            score += 0.3 if 4.0 <= freq <= 6.0 else 0
        elif style == "concise":
            score += 0.2 if len(candidate) <= len(token.text) else -0.15

        return score

    def transform(self, doc, style="academic", strength="standard"):
        from .rules import candidate_replacements, phrase_replacements

        text = doc.text
        changes = []

        for pattern, replacement in phrase_replacements(style, strength):
            def phrase_sub(match):
                original = match.group(0)
                repl = replacement
                if original[:1].isupper():
                    repl = repl[:1].upper() + repl[1:]
                return repl

            new_text = re.sub(pattern, phrase_sub, text, flags=re.IGNORECASE)
            if new_text != text:
                changes.append({
                    "type": "phrase",
                    "from": text,
                    "to": new_text
                })
                text = new_text

        doc2 = self.nlp(text)
        output = []

        for token in doc2:
            # Never modify protected placeholders, named entities, or punctuation.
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

            candidates = candidate_replacements(
                token.text, token.lemma_, token.pos_, style=style, strength=strength
            )

            ranked = []
            for candidate, curated in candidates:
                candidate = self._safe_candidate(candidate)
                if not candidate:
                    continue
                ranked.append((
                    self._score_candidate(candidate, token, style, curated),
                    candidate,
                    curated
                ))

            # WordNet fallback when no curated candidate exists.
            if not ranked:
                for candidate in self.wordnet_candidates(token.lemma_, token.pos_):
                    ranked.append((
                        self._score_candidate(candidate, token, style, False),
                        candidate,
                        False
                    ))

            if ranked and strength != "light":
                ranked.sort(key=lambda x: (-x[0], x[1]))
                _, best, _ = ranked[0]
                inflected = getInflection(best, tag=token.tag_)
                replacement = inflected[0] if inflected else best
                replacement = self._preserve_case(token.text, replacement)

                # Avoid changes that are too obscure or identical.
                if (
                    replacement.lower() != token.text.lower()
                    and zipf_frequency(replacement.lower(), "en") >= 3.2
                ):
                    output.append(replacement)
                    output.append(token.whitespace_)
                    changes.append({
                        "type": "word",
                        "from": token.text,
                        "to": replacement,
                        "lemma": token.lemma_,
                        "pos": token.pos_,
                    })
                    continue

            output.append(token.text)
            output.append(token.whitespace_)

        return "".join(output).strip(), changes
