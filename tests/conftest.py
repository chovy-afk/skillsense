"""Shared fixtures. A tiny deterministic embedder replaces Sentence-BERT so the
test-suite runs offline and in milliseconds (no 90 MB model download)."""

import re
import zlib
from pathlib import Path

import numpy as np
import pytest

from skillsense import load_skills

ROOT = Path(__file__).resolve().parent.parent
DIM = 256


class FakeModel:
    """Hashed bag-of-words embedder with the same ``encode`` API as SentenceTransformer."""

    def encode(self, sentences, normalize_embeddings=True):
        out = np.zeros((len(sentences), DIM), dtype=np.float32)
        for i, s in enumerate(sentences):
            for w in re.findall(r"[a-z0-9+#]+", s.lower()):
                out[i, zlib.crc32(w.encode()) % DIM] += 1.0
        if normalize_embeddings:
            norms = np.linalg.norm(out, axis=1, keepdims=True)
            out = out / np.where(norms == 0, 1.0, norms)
        return out


@pytest.fixture(scope="session")
def model():
    return FakeModel()


@pytest.fixture(scope="session")
def skills_df():
    return load_skills(ROOT / "data" / "skills.csv")


@pytest.fixture(scope="session")
def jd_text():
    return (ROOT / "data" / "samples" / "sample_jd.txt").read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def resume_text():
    return (ROOT / "data" / "samples" / "sample_resume.txt").read_text(encoding="utf-8")
