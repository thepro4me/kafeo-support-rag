"""Indexation et recherche dans la collection Qdrant « kafeo »."""
import os

from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder
from qdrant_client import QdrantClient, models

COLLECTION = "kafeo"  # en dur : on ne doit jamais toucher la collection « docs »
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
RERANK_MODEL = "BAAI/bge-reranker-v2-m3-int8"


class Store:
    def __init__(self, url):
        if url == ":memory:":  # essai local sans serveur Qdrant
            self.db = QdrantClient(":memory:")
        else:
            self.db = QdrantClient(url=url, api_key=os.environ.get("QDRANT_API_KEY") or None)
        self.embedder = TextEmbedding(model_name=EMBED_MODEL)
        self._reranker = None

    def index(self, chunks):
        vectors = list(self.embedder.embed([c["content"] for c in chunks]))
        if self.db.collection_exists(COLLECTION):
            self.db.delete_collection(COLLECTION)
        self.db.create_collection(COLLECTION, vectors_config=models.VectorParams(
            size=len(vectors[0]), distance=models.Distance.COSINE))
        self.db.upsert(COLLECTION, points=[
            models.PointStruct(id=i, vector=v.tolist(), payload=c)
            for i, (c, v) in enumerate(zip(chunks, vectors))])

    def document(self, source):
        """Toutes les sections d'un document, dans l'ordre."""
        points, _ = self.db.scroll(COLLECTION, limit=1000, with_payload=True, scroll_filter=models.Filter(
            must=[models.FieldCondition(key="source", match=models.MatchValue(value=source))]))
        return [p.payload for p in sorted(points, key=lambda p: p.id)]

    def search(self, question, limit=10):
        if self._reranker is None:
            self._reranker = TextCrossEncoder(model_name=RERANK_MODEL)
        vector = list(self.embedder.embed([question]))[0].tolist()
        hits = [p.payload for p in self.db.query_points(
            COLLECTION, query=vector, limit=limit, with_payload=True).points]
        scores = self._reranker.rerank(question, [h["content"] for h in hits]) if hits else []
        return [{**h, "score": float(s)} for h, s in zip(hits, scores)]
