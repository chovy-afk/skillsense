"""SkillSense core matching logic.

Instead of counting shared words, SkillSense compares the *meaning* of every
job requirement with every resume line (Sentence-BERT embeddings + cosine
similarity) and blends that with a skill-overlap score.

Pipeline
--------
1. ``split_lines``      -> break text into requirement / evidence lines
2. ``prepare_jd``       -> embed the job description once
3. ``analyze``          -> embed the resume, build the similarity matrix,
                           classify each requirement, score the resume
4. ``extract_skills``   -> dictionary-based skill detection (with aliases)
5. ``verdict``          -> human-readable label for the final score
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

MODEL_NAME = "all-MiniLM-L6-v2"

#: Default decision thresholds and blend weight (all adjustable in the UI).
DEFAULT_COVERED = 0.45
DEFAULT_PARTIAL = 0.30
DEFAULT_W_SEM = 0.6

#: Location of the editable skill list shipped with the project.
DEFAULT_SKILLS_PATH = Path(__file__).resolve().parent.parent / "data" / "skills.csv"

STOPWORDS = set(
    """a an the and or of to in for on with at by from as is are be this that it we
    you our your their will can should must have has had using use used strong good
    knowledge understanding experience familiarity preferred plus etc such other work
    working ability skills skill role team like into help""".split()
)

COVERED_LABEL = "✅ Covered"
PARTIAL_LABEL = "🟡 Partial"
MISSING_LABEL = "❌ Missing"


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
def load_model(name: str = MODEL_NAME):
    """Load the Sentence-BERT model (~90 MB, downloaded on first use)."""
    # Imported lazily so that importing this module (e.g. in tests) stays fast.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(name)


def load_skills(path: str | Path | None = None) -> pd.DataFrame:
    """Load ``skills.csv`` (columns: skill, category, aliases separated by ``|``)."""
    return pd.read_csv(path or DEFAULT_SKILLS_PATH).fillna("")


def read_bytes(name: str, data: bytes) -> str:
    """Decode an uploaded document. PDFs go through pdfplumber, anything else is UTF-8."""
    if name.lower().endswith(".pdf"):
        import pdfplumber

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            return "\n".join((page.extract_text() or "") for page in pdf.pages)
    return data.decode("utf-8", errors="ignore")


def read_file(uploaded: Any) -> str:
    """Read text from a Streamlit ``UploadedFile`` (PDF or TXT)."""
    return read_bytes(uploaded.name, uploaded.getvalue())


# --------------------------------------------------------------------------- #
# Text processing
# --------------------------------------------------------------------------- #
def split_lines(text: str, min_words: int = 4) -> list[str]:
    """Break text into sentence-like chunks (one bullet / sentence = one chunk).

    * bullet glyphs become line breaks
    * split on newlines and on sentence ends (``. ! ?``)
    * strip leading dashes, numbers and brackets
    * drop fragments shorter than ``min_words`` (headings, names, ...)
    """
    text = re.sub(r"[•●▪◦►■]", "\n", text)
    parts = re.split(r"\n+|(?<=[.!?])\s+", text)
    lines = []
    for part in parts:
        part = re.sub(r"^[\s\-–*\d.)]+", "", part).strip()
        if len(part.split()) >= min_words:
            lines.append(part)
    return lines


# --------------------------------------------------------------------------- #
# Skill extraction
# --------------------------------------------------------------------------- #
def _pattern(term: str) -> str:
    # Whole-term match; the lookarounds keep 'c++', 'c#' or 'node.js' intact.
    return r"(?<![a-z0-9+#])" + re.escape(term.lower()) + r"(?![a-z0-9+#])"


def extract_skills(text: str, skills_df: pd.DataFrame) -> dict[str, str]:
    """Return ``{skill: category}`` for every skill (or alias) found in ``text``."""
    lowered = text.lower()
    found: dict[str, str] = {}
    for _, row in skills_df.iterrows():
        terms = [row["skill"]] + [a for a in str(row["aliases"]).split("|") if a]
        if any(re.search(_pattern(term), lowered) for term in terms):
            found[row["skill"]] = row["category"]
    return found


# --------------------------------------------------------------------------- #
# Traditional baseline (kept for comparison)
# --------------------------------------------------------------------------- #
def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9+#.]+", text.lower())
    return {w.strip(".") for w in words if len(w.strip(".")) > 2 and w not in STOPWORDS}


def keyword_score(jd_text: str, resume_text: str) -> float:
    """Traditional method: share of JD words that appear *exactly* in the resume."""
    jd, res = _tokens(jd_text), _tokens(resume_text)
    return len(jd & res) / len(jd) if jd else 0.0


# --------------------------------------------------------------------------- #
# SkillSense scoring
# --------------------------------------------------------------------------- #
def prepare_jd(jd_text: str, model, skills_df: pd.DataFrame) -> dict[str, Any]:
    """Embed the job description once; reuse it for every resume (fast ranking)."""
    lines = split_lines(jd_text)
    if not lines:
        raise ValueError("The job description is too short. Paste full sentences or bullet points.")
    return {
        "lines": lines,
        "emb": model.encode(lines, normalize_embeddings=True),
        "skills": extract_skills(jd_text, skills_df),
    }


def analyze(
    resume_text: str,
    jd: dict[str, Any],
    model,
    skills_df: pd.DataFrame,
    covered: float = DEFAULT_COVERED,
    partial: float = DEFAULT_PARTIAL,
    w_sem: float = DEFAULT_W_SEM,
) -> dict[str, Any]:
    """Score one resume against a prepared job description.

    Returns a dict with ``final``, ``semantic`` and ``overlap`` scores (0-1),
    the per-requirement ``table`` and the ``matched`` / ``missing`` skill maps.
    """
    res_lines = split_lines(resume_text)
    if not res_lines:
        raise ValueError("Could not read enough text from this resume.")
    res_emb = model.encode(res_lines, normalize_embeddings=True)

    # Embeddings are L2-normalised, so cosine similarity is a plain dot product.
    sim = jd["emb"] @ res_emb.T
    best = sim.max(axis=1)
    best_idx = sim.argmax(axis=1)

    status = np.where(best >= covered, COVERED_LABEL, np.where(best >= partial, PARTIAL_LABEL, MISSING_LABEL))
    credit = np.where(best >= covered, 1.0, np.where(best >= partial, 0.5, 0.0))
    table = pd.DataFrame(
        {
            "JD requirement": jd["lines"],
            "Best matching resume line": [res_lines[i] for i in best_idx],
            "Similarity": np.round(best, 2),
            "Status": status,
        }
    )
    semantic = float(credit.mean())

    # Skill overlap: JD skills that also appear in the resume.
    res_skills = extract_skills(resume_text, skills_df)
    matched = {s: c for s, c in jd["skills"].items() if s in res_skills}
    missing = {s: c for s, c in jd["skills"].items() if s not in res_skills}
    overlap = len(matched) / len(jd["skills"]) if jd["skills"] else semantic

    final = w_sem * semantic + (1 - w_sem) * overlap
    return {
        "final": final,
        "semantic": semantic,
        "overlap": overlap,
        "table": table,
        "matched": matched,
        "missing": missing,
    }


def verdict(score: float) -> str:
    """Map a final score (0-1) to a label."""
    if score >= 0.75:
        return "Strong fit"
    if score >= 0.50:
        return "Moderate fit"
    return "Weak fit"
