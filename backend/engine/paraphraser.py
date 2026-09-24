from .processor import NLPProcessor

ENGINE_VERSION = "0.4.0"

class Paraphraser:
    def __init__(self):
        self.processor = NLPProcessor()
        self.ready = self.processor.ready

    def _request_kwargs(
        self,
        style,
        strength,
        preserve_citations,
        preserve_quotes,
    ):
        return {
            "style": style,
            "strength": strength,
            "preserve_citations": preserve_citations,
            "preserve_quotes": preserve_quotes,
        }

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
            "sentence_count": len(list(self.processor.parse(protected["working_text"]).sents)),
            "engine": f"deterministic-nlp-v{ENGINE_VERSION}",
        }
