from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal, Optional
from engine.paraphraser import Paraphraser, ENGINE_VERSION

app = FastAPI(
    title="ParaphraseLab NLP API",
    version=ENGINE_VERSION,
    description="Deterministic, non-generative NLP paraphrasing engine."
)

paraphraser = Paraphraser()

class ParaphraseRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    style: Literal["academic", "clear", "formal", "concise", "detailed"] = "academic"
    strength: Literal["light", "standard", "strong"] = "standard"
    preserve_citations: bool = True
    preserve_quotes: bool = True

class WordFinderRequest(BaseModel):
    word: str = Field(min_length=1, max_length=50)
    style: Literal["academic", "clear", "formal", "concise", "detailed"] = "academic"
    pos: Optional[Literal["ADJ", "ADV", "NOUN", "VERB"]] = None
    context: str = Field(default="", max_length=1000)

@app.get("/")
def root():
    return {
        "name": "ParaphraseLab NLP API",
        "status": "online",
        "engine": f"deterministic-nlp-v{ENGINE_VERSION}",
    }

@app.get("/health")
def health():
    return {
        "status": "ok",
        "engine_ready": paraphraser.ready,
        "engine_version": ENGINE_VERSION,
        "components": {
            "spacy": True,
            "wordnet": paraphraser.processor.wordnet_ready,
            "inflection": True,
            "frequency_filter": True,
            "curated_templates": True,
            "paragraph_processing": True,
            "word_finder": True,
        },
    }

@app.post("/paraphrase")
def paraphrase(request: ParaphraseRequest):
    try:
        return paraphraser.paraphrase(
            text=request.text,
            style=request.style,
            strength=request.strength,
            preserve_citations=request.preserve_citations,
            preserve_quotes=request.preserve_quotes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Paraphrasing failed.")

@app.post("/word-finder")
def word_finder(request: WordFinderRequest):
    try:
        return paraphraser.word_finder(
            word=request.word,
            style=request.style,
            pos=request.pos,
            context=request.context,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Word Finder failed.")
