"""SkillSense: meaning-based resume and job description matcher."""

from .matcher import (
    DEFAULT_COVERED,
    DEFAULT_PARTIAL,
    DEFAULT_W_SEM,
    MODEL_NAME,
    analyze,
    extract_skills,
    keyword_score,
    load_model,
    load_skills,
    prepare_jd,
    read_bytes,
    read_file,
    split_lines,
    verdict,
)

__version__ = "1.0.0"

__all__ = [
    "DEFAULT_COVERED",
    "DEFAULT_PARTIAL",
    "DEFAULT_W_SEM",
    "MODEL_NAME",
    "analyze",
    "extract_skills",
    "keyword_score",
    "load_model",
    "load_skills",
    "prepare_jd",
    "read_bytes",
    "read_file",
    "split_lines",
    "verdict",
]
