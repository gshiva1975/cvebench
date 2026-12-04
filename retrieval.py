"""Embedding index over the NVD corpus and the context builder for each condition.

Inner product over L2-normalised all-MiniLM-L6-v2 vectors = FAISS IndexFlatIP.
FAISS is used when installed; otherwise the identical search is done in NumPy.
"""
import hashlib
import random

import numpy as np

from config import EMBED_MODEL, N_DISTRACTORS, SEED, SEMANTIC_QUERY_WORDS
from common import DATA, doc_text


class HashEmbedder:
    """Offline stand-in for tests only (bag of hashed words)."""
    dim = 384

    def encode(self, texts, **kw):
        out = np.zeros((len(texts), self.dim), dtype="float32")
        for i, t in enumerate(texts):
            for w in t.lower().split():
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1
        return out


def get_embedder(mock=False):
    if mock:
        return HashEmbedder()
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBED_MODEL)


def _norm(x):
    x = np.asarray(x, dtype="float32")
    return x / np.clip(np.linalg.norm(x, axis=1, keepdims=True), 1e-12, None)


class Index:
    def __init__(self, records, embedder, cache_name):
        self.records = records
        self.by_id = {r["cve_id"]: r for r in records}
        self.pos = {r["cve_id"]: i for i, r in enumerate(records)}
        self.embedder = embedder
        cache = DATA / f"emb_{cache_name}_{len(records)}.npy"
        if cache.exists():
            self.vecs = np.load(cache)
        else:
            print(f"Embedding {len(records)} records (cached afterwards)...")
            self.vecs = _norm(embedder.encode([doc_text(r) for r in records],
                                              batch_size=64, show_progress_bar=True))
            np.save(cache, self.vecs)
        try:
            import faiss
            self.faiss = faiss.IndexFlatIP(self.vecs.shape[1])
            self.faiss.add(self.vecs)
        except ImportError:
            self.faiss = None

    def _search(self, qvec, k):
        if self.faiss is not None:
            return list(self.faiss.search(qvec, k)[1][0])
        return list(np.argsort(-(self.vecs @ qvec[0]))[:k])

    def search_text(self, text, k=1):
        q = _norm(self.embedder.encode([text]))
        return [self.records[i] for i in self._search(q, k)]

    def neighbours(self, cve_id, k):
        i = self.pos[cve_id]
        hits = self._search(self.vecs[i:i + 1], k + 1)
        return [self.records[j] for j in hits if j != i][:k]

    def lookup(self, cve_id):
        """The 'tool' used by the corrective retry: exact-ID fetch (stands in for the NVD API)."""
        return self.by_id.get(cve_id)


def build_context(index, cve_id, condition):
    """Records placed in the prompt for a given condition."""
    target = index.by_id.get(cve_id)
    if condition == "clean":
        # The paper's CVE-ID-first hybrid: exact record if indexed, else top-1 cosine.
        if target:
            return [target]
        return index.search_text(f"CVSS v3.1 base score for {cve_id}", 1)
    if condition == "semantic":
        # Analyst has the advisory text, not an exact-ID index: top-1 cosine only.
        words = " ".join(target["description"].split()[:SEMANTIC_QUERY_WORDS]) if target else ""
        return index.search_text(f"{cve_id} {words}", 1)
    if condition in ("distractor", "freetext"):
        # Target plus its nearest look-alike records, in a seeded random order.
        ctx = [target] + index.neighbours(cve_id, N_DISTRACTORS)
        random.Random(f"{SEED}-{cve_id}").shuffle(ctx)
        return ctx
    raise ValueError(condition)
