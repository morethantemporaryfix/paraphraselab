from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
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
