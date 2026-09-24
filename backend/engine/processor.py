import re
import spacy
from pathlib import Path

class NLPProcessor:
    def __init__(self):
        self.nlp = None
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            # Render will install the model during build from requirements.txt
            # plus the explicit model download in the Dockerfile.
            self.nlp = spacy.blank("en")
        self.ready = self.nlp is not None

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
                r'\([^()]{1,80},\s*\d{4}[a-z]?\)',
                r'\([^()]{1,80};\s*\d{4}[a-z]?\)',
                r'\[\d+(?:[-–]\d+)?(?:,\s*\d+)*\]',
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

    def transform(self, doc, style="academic", strength="standard"):
        from .rules import candidate_replacements, phrase_replacements

        text = doc.text
        changes = []

        # Phrase-level rules first.
        for pattern, replacement in phrase_replacements(style, strength):
            new_text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
            if new_text != text:
                changes.append({"type": "phrase", "from": text, "to": new_text})
                text = new_text

        # Reparse after phrase transformations.
        doc2 = self.nlp(text)
        output = []
        for token in doc2:
            replacement = candidate_replacements(
                token.text, token.pos_, style=style, strength=strength
            )
            if replacement and replacement.lower() != token.text.lower():
                output.append(replacement)
                changes.append({
                    "type": "word",
                    "from": token.text,
                    "to": replacement,
                    "pos": token.pos_
                })
            else:
                output.append(token.text)

            if not token.is_punct and token.whitespace_:
                output.append(token.whitespace_)

        return "".join(output).strip(), changes
