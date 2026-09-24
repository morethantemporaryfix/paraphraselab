from .processor import NLPProcessor

ENGINE_VERSION = "0.4.0"

class Paraphraser:
    def __init__(self):
        self.processor = NLPProcessor()
        self.ready = self.processor.ready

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

        doc = self.processor.parse(protected["working_text"])
        rewritten, changes = self.processor.transform(
            doc,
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
            "engine": f"deterministic-nlp-v{ENGINE_VERSION}",
        }
