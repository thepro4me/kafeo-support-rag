"""Assemble le service à partir des variables du fichier .env."""
import os
from pathlib import Path

from openai import OpenAI

from kafeo.llm import make_llm
from kafeo.search import Store

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"


def load_env(path=ROOT / ".env"):
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


def settings():
    load_env()
    return {"qdrant": os.environ.get("QDRANT_URL", "http://127.0.0.1:6333"),
            "min_score": float(os.environ.get("KAFEO_MIN_SCORE", "-8"))}


def build():
    cfg = settings()
    client = OpenAI(base_url=os.environ["LITELLM_URL"], api_key=os.environ["KAFEO_LITELLM_KEY"],
                    timeout=60, max_retries=0)  # réessais : voir llm.py
    llm = make_llm(client, os.environ.get("KAFEO_MODEL", "groq-fast"))
    return Store(cfg["qdrant"]), llm, cfg["min_score"]
