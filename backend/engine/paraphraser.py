from typing import Optional

from .processor import NLPProcessor

ENGINE_VERSION = "0.5.0"

class Paraphraser:
    def __init__(self):
        self.processor = NLPProcessor()
        self.ready = self.processor.ready

    def _transform_document(
        self,
        text,
        style,
        strength,
    ):
        doc = self.processor.parse(text)
        sentences = list(doc.sents)

        # Process each sentence separately so sentence templates and lexical
        # transformations can work on local syntax without cross-sentence drift.
        if len(sentences) <= 1:
            rewritten, changes = self.processor.transform(
                doc, style=style, strength=strength
            )
            return rewritten, changes, len(sentences)

        rendered = []
        changes = []

        for index, sentence in enumerate(sentences, start=1):
            original = sentence.text
            rewritten, sentence_changes = self.processor.transform(
                self.processor.parse(original),
                style=style,
                strength=strength,
            )

            # Preserve whitespace/newline formatting after each sentence.
            trailing_ws = ""
            if sentence.text_with_ws.startswith(original):
                trailing_ws = sentence.text_with_ws[len(original):]

            rendered.append(rewritten + trailing_ws)

            for change in sentence_changes:
                change["sentence_index"] = index

            changes.extend(sentence_changes)

        return "".join(rendered).strip(), changes, len(sentences)

    def paraphrase(
        self,
        text,
        style="academic",
        strength="standard",
        preserve_citations=True,
        preserve_quotes=True,
    ):
        if not text.strip():
            raise ValueError("Text cannot be empty.")

        protected = self.processor.protect(
            text,
            preserve_citations=preserve_citations,
            preserve_quotes=preserve_quotes,
        )

        rewritten, changes, sentence_count = self._transform_document(
            protected["working_text"],
            style=style,
            strength=strength,
        )

        restored = self.processor.restore(rewritten, protected["tokens"])

        return {
            "original": text,
            "paraphrase": restored,
            "style": style,
            "strength": strength,
            "changes": changes,
            "sentence_count": sentence_count,
            "engine": f"deterministic-nlp-v{ENGINE_VERSION}",
        }

    def word_finder(self, word, style="academic", pos: Optional[str] = None, context: str = ""):
        word = word.strip()
        if not word or not word.isalpha():
            raise ValueError("Enter a single English word.")

        context_text = context.strip() or word
        doc = self.processor.parse(context_text)

        # Prefer an occurrence from the supplied context so POS/sense information
        # comes from spaCy rather than from an uncontextualised guess.
        token = None
        for candidate in doc:
            if candidate.text.lower() == word.lower() and candidate.is_alpha:
                token = candidate
                break

        candidates = []
        seen = set()

        # Curated academic/clear/formal vocabulary first.
        from .rules import candidate_replacements

        if token:
            curated = candidate_replacements(
                token.text,
                token.lemma_,
                pos or token.pos_,
                style=style,
                strength="standard",
            )
            for candidate, _ in curated:
                if not self.processor._safe_curated_replacement(token, candidate):
                    continue
                if candidate.lower() not in seen:
                    candidates.append({
                        "word": candidate,
                        "source": "curated",
                        "pos": token.pos_,
                    })
                    seen.add(candidate.lower())

        # Then WordNet candidates from the context-sensitive token.
        if token:
            wn_candidates = self.processor.wordnet_candidates(token)
            for candidate in wn_candidates:
                if candidate.lower() not in seen:
                    candidates.append({
                        "word": candidate,
                        "source": "wordnet",
                        "pos": token.pos_,
                    })
                    seen.add(candidate.lower())
        else:
            # No context occurrence: return common WordNet candidates across
            # supported POS categories, with the POS filter when supplied.
            allowed_pos = [pos] if pos else ["ADJ", "ADV", "NOUN", "VERB"]
            for requested_pos in allowed_pos:
                wn_pos = self.processor._wordnet_pos(requested_pos)
                if not wn_pos:
                    continue
                for synset in wn.synsets(word.lower(), pos=wn_pos)[:4]:
                    for lemma in synset.lemmas():
                        candidate = self.processor._safe_candidate(lemma.name())
                        if not candidate or candidate.lower() == word.lower():
                            continue
                        if candidate.lower() in seen:
                            continue
                        if self.processor._same_spelling_variant(word, candidate):
                            continue
                        candidates.append({
                            "word": candidate,
                            "source": "wordnet",
                            "pos": requested_pos,
                        })
                        seen.add(candidate.lower())

        return {
            "word": word,
            "style": style,
            "context": context,
            "candidates": candidates[:20],
            "engine": f"deterministic-nlp-v{ENGINE_VERSION}",
        }
