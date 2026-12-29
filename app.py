"""Service HTTP : POST /draft {"mail": "..."} -> brouillon contrôlé."""
from fastapi import FastAPI
from pydantic import BaseModel, Field

from kafeo.config import build
from kafeo.pipeline import draft_reply

store, llm, min_score = build()
app = FastAPI()

MAIL_MAX = 5000  # borne anti-abus : au-delà, 422 (pas d'appel LLM inutile)


class Mail(BaseModel):
    mail: str = Field(min_length=1, max_length=MAIL_MAX)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/draft")
def draft(m: Mail):
    result = draft_reply(m.mail, store.search, store.document, llm, min_score)
    result.pop("details", None)  # ne pas exposer les détails internes (erreurs, sortie brute)
    return result
