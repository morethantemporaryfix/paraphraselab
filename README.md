# ParaphraseLab

Free student paraphrasing and writing tools powered by a deterministic NLP engine.

## Current architecture

- Frontend: existing Cloudflare Worker
- Backend: FastAPI + spaCy
- Deployment: Render free web service
- No generative AI API

## Backend API

- GET /
- GET /health
- POST /paraphrase

## Roadmap

1. Deploy backend.
2. Add WordNet lexical candidates.
3. Add contextual candidate scoring.
4. Add citation and quotation protection.
5. Add sentence restructuring.
6. Connect the Cloudflare frontend.
7. Add compare/highlight/undo/word-finder tools.
