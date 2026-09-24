import re
from functools import lru_cache

import spacy
from lemminflect import getInflection
from nltk.corpus import wordnet as wn
from wordfreq import zipf_frequency

PROTECTED_TOKEN_RE = re.compile(r"__PL_(?:PROTECTED|PHRASE)_\d+__")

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
    def _safe_candidate(candidate):
        candidate = candidate.replace("_", " ").strip().lower()
        if not candidate or not candidate.isalpha():
            return None
        if len(candidate) < 3 or len(candidate) > 18:
            return None
        if candidate in {
            "thing", "stuff", "person", "someone", "something",
            "object", "entity", "place", "area", "group",
            "party", "finish", "lines", "groceries", "operation",
            "operations", "schemes", "reasons", "unsure",
        }:
            return None
        # Do not import US spelling when the source uses the UK spelling.
        forbidden_pairs = {
            ("organisational", "organizational"),
            ("organisation", "organization"),
            ("behaviour", "behavior"),
            ("analyse", "analyze"),
            ("realise", "realize"),
            ("recognise", "recognize"),
            ("utilise", "utilize"),
            ("centre", "center"),
            ("labour", "labor"),
            ("colour", "color"),
            ("programme", "program"),
        }
        return candidate

    @staticmethod
    def _same_spelling_variant(a, b):
        return any(
            {a.lower(), b.lower()} == set(pair)
            for pair in [
                ("organisational", "organizational"),
                ("organisation", "organization"),
                ("behaviour", "behavior"),
                ("analyse", "analyze"),
                ("analyses", "analyzes"),
                ("analysed", "analyzed"),
                ("realise", "realize"),
                ("realised", "realized"),
                ("recognise", "recognize"),
                ("recognised", "recognized"),
                ("utilise", "utilize"),
                ("centre", "center"),
                ("labour", "labor"),
                ("colour", "color"),
                ("programme", "program"),
            ]
        )

    @staticmethod
    def _wordnet_pos(pos):
        return {
            "ADJ": wn.ADJ,
            "ADV": wn.ADV,
            "NOUN": wn.NOUN,
            "VERB": wn.VERB,
        }.get(pos)

    @staticmethod
    def _context_words(token, window=6):
        doc = token.doc
        sent = token.sent
        terms = set()
        for other in sent:
            if other.i == token.i:
                continue
            if other.is_alpha and not other.is_stop and other.lemma_:
                terms.add(other.lemma_.lower())
        # Prefer sentence context, falling back to a local window only for very long sentences.
        if len(terms) > 40:
            terms = set()
            start = max(sent.start, token.i - window)
            end = min(sent.end, token.i + window + 1)
            for other in doc[start:end]:
                if other.i != token.i and other.is_alpha and not other.is_stop:
                    terms.add(other.lemma_.lower())
        return terms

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
            gloss_words = set(re.findall(r"[a-z]+", synset.definition().lower()))
            for example in synset.examples():
                gloss_words.update(re.findall(r"[a-z]+", example.lower()))

            overlap = len(gloss_words & context)
            # WordNet's hypernyms/hyponyms contribute a small contextual signal.
            related_words = set()
            for related in synset.hypernyms()[:2] + synset.hyponyms()[:2]:
                related_words.update(re.findall(r"[a-z]+", related.definition().lower()))
            overlap += 0.25 * len(related_words & context)

            # Prefer senses whose main lemma is explicitly present.
            lemma_bonus = 0.2 if lemma in {x.name().lower() for x in synset.lemmas()} else 0
            score = overlap + lemma_bonus

            if score > best_score:
                best_score = score
                best = synset

        # Zero-overlap sense selection is too risky for paraphrasing.
        return best if best_score >= 1.0 else None

    def wordnet_candidates(self, token):
        if token.pos_ not in {"ADJ", "ADV"}:
            return []

        context = tuple(sorted(self._context_words(token)))
        synset = self.disambiguated_synset(token.lemma_.lower(), token.pos_, context)
        if not synset:
            return []

        candidates = []
        for lemma in synset.lemmas():
            candidate = lemma.name().replace("_", " ").lower()
            if not candidate.isalpha():
                continue
            if candidate == token.lemma_.lower():
                continue
            if self._same_spelling_variant(token.text, candidate):
                continue
            candidates.append(candidate)

        return candidates

    def _score_candidate(self, candidate, token, style, curated=False):
        score = 0.0
        if curated:
            score += 5.0

        freq = zipf_frequency(candidate, "en")
        if freq < 3.4:
            return -100.0

        score += min(freq, 7.0) * 0.30

        # Prefer replacements that are not dramatically longer/shorter.
        length_ratio = len(candidate) / max(1, len(token.text))
        if 0.5 <= length_ratio <= 2.0:
            score += 0.4

        if style == "academic":
            if 4.0 <= freq <= 7.0:
                score += 0.5
        elif style == "clear":
            score += 0.7 if freq >= 5.0 else -0.4
        elif style == "formal":
            score += 0.4 if 4.0 <= freq <= 6.5 else 0
        elif style == "concise":
            score += 0.25 if len(candidate) <= len(token.text) else -0.2

        return score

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
        from .rules import candidate_replacements

        changes = []

        phrase_working, phrase_tokens = self._apply_phrase_rules(
            doc.text, style, strength
        )

        doc2 = self.nlp(phrase_working)
        output = []

        for token in doc2:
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

            # Light mode is intentionally phrase-only.
            curated = candidate_replacements(
                token.text, token.lemma_, token.pos_, style=style, strength=strength
            )

            ranked = []
            for candidate, is_curated in curated:
                safe = self._safe_candidate(candidate)
                if safe and not self._same_spelling_variant(token.text, safe):
                    ranked.append((
                        self._score_candidate(safe, token, style, is_curated),
                        safe,
                        is_curated,
                    ))

            # WordNet is deliberately restricted to adjective/adverb substitutions
            # with an identified sense. This prevents classic noun/verb errors like
            # company -> party or market -> groceries.
            if not ranked and strength != "light":
                for candidate in self.wordnet_candidates(token):
                    ranked.append((
                        self._score_candidate(candidate, token, style, False),
                        candidate,
                        False,
                    ))

            if ranked:
                ranked.sort(key=lambda x: (-x[0], x[1]))
                best_score, best, _ = ranked[0]
                if best_score >= 5.0:
                    inflected = getInflection(best, tag=token.tag_)
                    replacement = inflected[0] if inflected else best
                    replacement = self._preserve_case(token.text, replacement)

                    if (
                        replacement.lower() != token.text.lower()
                        and zipf_frequency(replacement.lower(), "en") >= 3.4
                        and not self._same_spelling_variant(token.text, replacement)
                    ):
                        output.append(replacement)
                        output.append(token.whitespace_)
                        changes.append({
                            "type": "word",
                            "from": token.text,
                            "to": replacement,
                            "lemma": token.lemma_,
                            "pos": token.pos_,
                            "source": "curated" if any(x[1] for x in ranked if x[1] == best) else "wordnet",
                        })
                        continue

            output.append(token.text)
            output.append(token.whitespace_)

        rewritten = "".join(output).strip()
        rewritten, phrase_changes = self._restore_phrases(rewritten, phrase_tokens)
        return rewritten, phrase_changes + changes
