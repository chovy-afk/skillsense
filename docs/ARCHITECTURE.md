# Architecture

SkillSense is a thin Streamlit UI over a small, dependency-light matching library.

## Layers

| Layer | Responsibility | Where |
|---|---|---|
| Presentation | Sidebar sliders, two tabs, metrics, chart, tables, CSV download | `app.py` |
| Input | PDF via `pdfplumber`, TXT, or bundled sample data | `matcher.read_bytes` / `read_file` |
| Text processing | Clean text, split into one requirement / evidence line each | `matcher.split_lines` |
| Semantic engine | Sentence-BERT (`all-MiniLM-L6-v2`) vectors + cosine similarity | `matcher.prepare_jd`, `matcher.analyze` |
| Skill engine | `data/skills.csv` (74 skills, 11 areas, aliases) | `matcher.extract_skills` |
| Scoring | Blend meaning match with skill overlap, give a verdict | `matcher.analyze`, `matcher.verdict` |
| CLI | Same engine from the terminal | `skillsense/cli.py` |

## Data flow

```mermaid
sequenceDiagram
    participant U as User
    participant UI as app.py / cli.py
    participant M as matcher.py
    participant S as SBERT
    U->>UI: JD text + resume(s)
    UI->>M: prepare_jd(jd_text)
    M->>S: encode(JD lines)  (once)
    S-->>M: JD matrix (m x 384)
    loop each resume
        UI->>M: analyze(resume_text, jd)
        M->>S: encode(resume lines)
        S-->>M: resume matrix (n x 384)
        M->>M: sim = jd @ resume.T  → best match per JD line
        M->>M: classify, extract skills, blend scores
        M-->>UI: result dict
    end
    UI-->>U: score, chips, chart, table, tips, CSV
```

## Design decisions

- **Embed the JD once.** `prepare_jd` caches the JD matrix so ranking N resumes costs one JD encoding plus N resume encodings.
- **`m + n`, not `m × n`.** Lines are encoded independently (bi-encoder) and compared as vectors; a cross-encoder would push every pair through the transformer.
- **Normalised embeddings.** `normalize_embeddings=True` makes cosine similarity a plain dot product.
- **Skill overlap as a safety net.** Dense models can miss exact technical terms, so a literal skill list is blended in (default weight 0.4).
- **Keyword baseline kept on purpose.** Shown next to the meaning score to demonstrate the gap.
- **Explainable by construction.** Every requirement is paired with its best resume line and a similarity value; nothing is hidden in a single number.
- **Honest improvement tips.** Suggestions are only about skills missing from the resume and carry a reminder to add only what the candidate truly has.
- **Graceful failures.** Unreadable resumes raise `ValueError`; the UI shows a message, and in ranking mode lists the file with 0 instead of crashing.

## Return value of `analyze`

| Key | Type | Meaning |
|---|---|---|
| `final` | float 0-1 | `w_sem × semantic + (1 − w_sem) × overlap` |
| `semantic` | float 0-1 | mean credit (1 / 0.5 / 0) over JD requirements |
| `overlap` | float 0-1 | matched JD skills ÷ JD skills (falls back to `semantic` if the JD lists no known skills) |
| `table` | DataFrame | JD requirement, best resume line, similarity, status |
| `matched` / `missing` | dict | `{skill: category}` |
