"""Multilingual sentence embeddings. The model loads on first use and is cached."""

from functools import lru_cache

import numpy as np

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def load_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


def embed(texts: list[str]) -> np.ndarray:
    """One normalized vector per text, so cosine distance equals Euclidean order."""
    return load_model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
