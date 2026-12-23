"""Optional local neural search. No repository contents go to a model API."""
from collections import Counter
from threading import Lock
from pathlib import Path
from qdrant_client import QdrantClient, models
from fastembed import TextEmbedding

_lock = Lock()
_model = None


def embed(texts):
    global _model
    with _lock:
        if _model is None:
            _model = TextEmbedding("BAAI/bge-small-en-v1.5",threads=2,
                                   cache_dir=str(Path(".cache/models").resolve()))
        return list(_model.embed(texts, batch_size=16))


class Neural:
    mode = "BM25 + BGE · Qdrant"

    def __init__(self, lexical):
        self.lexical = lexical
        self.db = QdrantClient(":memory:")
        self.db.create_collection("symbols",vectors_config=models.VectorParams(size=384,distance=models.Distance.COSINE))
        for start in range(0,len(lexical.names),64):
            batch = lexical.names[start:start+64]
            vectors = embed([n+"\n"+lexical.items[n].code[:1500] for n in batch])
            self.db.upsert("symbols",points=[models.PointStruct(id=start+i,vector=v.tolist())
                                             for i,v in enumerate(vectors)])

    def __call__(self, q):
        names = self.lexical(q)
        if not q.strip():
            return names
        matches = self.db.query_points("symbols",query=embed([q])[0].tolist(),limit=25).points
        scores = Counter()
        for ranking in (names,[self.lexical.names[p.id] for p in matches]):
            for i,name in enumerate(ranking):
                scores[name]+=1/(60+i)
        return sorted(scores,key=lambda n:(q.casefold() not in (n.casefold(),n.split(".")[-1].casefold()),-scores[n]))
