"""Indexe docs/ (et seulement docs/) dans la collection Qdrant « kafeo »."""
from kafeo.chunking import load_docs
from kafeo.config import DOCS, settings
from kafeo.search import Store

if __name__ == "__main__":
    chunks = load_docs(DOCS)
    Store(settings()["qdrant"]).index(chunks)
    for c in chunks:
        print(f"  {c['source']} > {c['section'] or '(document entier)'}")
    print(f"{len(chunks)} morceaux indexés dans la collection « kafeo »")
