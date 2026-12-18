"""Dense retrieval with BAAI/bge-large-en-v1.5."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from mcptr.data import ROOT

MODEL_NAME = "BAAI/bge-large-en-v1.5"
# bge's documented instruction for short queries over passages (model card, "Using Sentence-Transformers").
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
CACHE_DIR = ROOT / "runs" / "embeddings"


def _pick_device() -> str:
    import torch

    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class DenseEncoder:
    def __init__(self, model_name: str = MODEL_NAME, device: str | None = None):
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.device = device or _pick_device()
        self.model = SentenceTransformer(model_name, device=self.device)

    def _encode(self, texts: list[str]) -> np.ndarray:
        vecs = self.model.encode(
            list(texts),
            batch_size=16,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vecs, dtype=np.float32)

    def encode_docs(self, texts: list[str]) -> np.ndarray:
        return self._encode(texts)

    def encode_queries(self, texts: list[str]) -> np.ndarray:
        return self._encode([QUERY_PREFIX + t for t in texts])


def _slug(model_name: str) -> str:
    return model_name.replace("/", "__")


def embed_cached(encoder: DenseEncoder, kind: str, ids: list[str], texts: list[str]) -> np.ndarray:
    """Encode texts, caching the matrix on disk keyed by the joined texts."""
    if kind not in ("doc", "query"):
        raise ValueError(f"kind must be 'doc' or 'query', got {kind!r}")
    if len(ids) != len(texts):
        raise ValueError("ids and texts must have the same length")
    digest = hashlib.sha1("\x1e".join(texts).encode("utf-8")).hexdigest()
    path = CACHE_DIR / _slug(encoder.model_name) / f"{kind}-{digest}.npy"
    if path.exists():
        mat = np.load(path)
        if mat.shape[0] == len(texts):
            return mat
    mat = encoder.encode_docs(texts) if kind == "doc" else encoder.encode_queries(texts)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, mat)
    return mat


def dense_search(
    q_vec: np.ndarray, doc_matrix: np.ndarray, doc_ids: list[str], k: int | None = None
) -> list[tuple[str, float]]:
    scores = doc_matrix @ np.asarray(q_vec, dtype=np.float32).reshape(-1)
    pairs = [(doc_ids[i], float(scores[i])) for i in range(len(doc_ids))]
    pairs.sort(key=lambda p: (-p[1], p[0]))
    return pairs if k is None else pairs[:k]
