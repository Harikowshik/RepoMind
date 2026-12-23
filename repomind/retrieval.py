"""Fit an optional latent semantic index once per snapshot."""
from collections import Counter
from .explore import rank, tokens


class Search:
    def __init__(self, items, semantic=False):
        self.items = items
        self.names = list(items)
        self.mode = "BM25"
        if not semantic or len(items) < 3:
            return
        import numpy as np
        if len(items) > 2000:
            raise ValueError("Use lexical search above 2000 symbols")
        docs = [Counter(tokens(name+" "+item.code)) for name,item in items.items()]
        counts = Counter(t for doc in docs for t in doc)
        self.vocab = {t:i for i,(t,_) in enumerate(counts.most_common(4096))}
        if len(self.vocab)<2:
            return
        self.idf = np.array([1+np.log((1+len(items))/(1+counts[t])) for t in self.vocab])
        matrix = np.stack([self.vector(doc) for doc in docs])
        # Randomized truncated SVD keeps large vocabulary matrices manageable.
        k = min(64, min(matrix.shape)-1)
        projection = np.random.default_rng(42).normal(size=(matrix.shape[1], k+8))
        y = matrix @ projection
        for _ in range(2):
            y = matrix @ (matrix.T @ y)
        basis, _ = np.linalg.qr(y)
        _, _, vt = np.linalg.svd(basis.T @ matrix, full_matrices=False)
        self.axes = vt[:k].T
        vectors = matrix @ self.axes
        self.docs = vectors / np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-10)
        self.mode = "BM25 + LSA"

    def vector(self, counts):
        import numpy as np
        vec = np.zeros(len(self.vocab))
        for term, n in counts.items():
            if term in self.vocab:
                vec[self.vocab[term]] = np.log1p(n)
        vec *= self.idf
        return vec / max(np.linalg.norm(vec),1e-10)

    def __call__(self, question):
        results = self.ranked(question)
        query = question.strip().casefold()
        if not query:
            return results
        exact = [n for n in self.names if query in (n.casefold(),n.split(".")[-1].casefold())]
        return list(dict.fromkeys(exact + results))

    def ranked(self, question):
        lexical = rank(self.items,question)
        if self.mode == "BM25" or not question.strip():
            return lexical
        import numpy as np
        query = self.vector(Counter(tokens(question))) @ self.axes
        similarities = self.docs @ query / max(np.linalg.norm(query),1e-10)
        dense = [self.names[i] for i in np.argsort(-similarities)[:50] if similarities[i] > .2]
        scores = Counter()
        for results in (lexical,dense):
            for i,name in enumerate(results):
                scores[name] += 1/(60+i)
        return [name for name,_ in scores.most_common()]
