<div align="center">

# 🎯 SkillSense

### Meaning-based Resume ↔ Job Description Matcher

Match resumes to job descriptions by **meaning, not just keywords** using Sentence-BERT embeddings, cosine similarity and skill extraction.

[![CI](https://github.com/chovy-afk/skillsense/actions/workflows/ci.yml/badge.svg)](https://github.com/chovy-afk/skillsense/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B)
![Model](https://img.shields.io/badge/model-all--MiniLM--L6--v2-yellow)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

---

## Table of contents

- [Why SkillSense?](#why-skillsense)
- [Features](#features)
- [Demo and results](#demo-and-results)
- [Quick start](#quick-start)
- [Usage](#usage)
- [How it works](#how-it-works)
- [Scoring](#scoring)
- [Project structure](#project-structure)
- [Testing](#testing)
- [Why Sentence-BERT (MiniLM)?](#why-sentence-bert-minilm)
- [Limitations and future work](#limitations-and-future-work)
- [References](#references)
- [Authors](#authors)

## Why SkillSense?

Most screening tools count exact words. A candidate who wrote *"built a Power BI dashboard"* can be missed for a job that asks to *"create dashboards to track metrics"*, because few exact words overlap.

| Keyword matching | Meaning matching (SkillSense) |
|---|---|
| JD: "create dashboards to track metrics" | JD: "create dashboards to track metrics" |
| Resume: "built a Power BI dashboard" | Resume: "built a Power BI dashboard" |
| Few shared words → **low score** | Vectors are close → **same idea** |

SkillSense also fixes two other pain points of a single opaque score: recruiters get **evidence per requirement**, and candidates get a **list of missing skills** they can act on.

## Features

- **Overall match score** with a verdict (Strong / Moderate / Weak fit)
- **Meaning match**: Sentence-BERT + cosine similarity between every JD line and every resume line
- **Skill overlap**: 74 skills across 11 areas, with aliases (`ML` = `machine learning`), editable in `data/skills.csv`
- **Plain keyword baseline** shown side by side to prove what keyword-only tools miss
- **Requirement check**: each JD requirement mapped to its best resume line, tagged ✅ Covered / 🟡 Partial / ❌ Missing
- **Skill gap + coverage chart** by skill area, with improvement tips (only for skills the candidate genuinely has)
- **Rank many resumes** and sort best to worst fit; the JD is embedded only once
- **CSV export** of the requirement-level report
- **Adjustable strictness** via sidebar sliders; **CLI** for scripting; runs **offline** on a laptop CPU (~90 MB model)

## Demo and results

Sample run (`data/samples/`, default settings: weight 0.60, Covered 0.45, Partial 0.30):

<p align="center"><img src="docs/images/overall-result.jpg" alt="Overall match result" width="900"></p>

| Metric | Value |
|---|---|
| Overall match | **78%, Strong fit** |
| Meaning match | 81% |
| Skill overlap | 74% (14 of 19 required skills found) |
| Plain keyword match | 28% |
| Analysis time | 767 ms |

The meaning score (81%) is nearly 3× the plain keyword score (28%) for the same resume: that gap is the paraphrase problem SkillSense solves.

**Skills found and missing** (yellow = found, red = missing). Missing: `tableau`, `model deployment`, `nlp`, `docker`, `aws`; weakest areas are Cloud & DevOps and NLP, strongest is Data & Analytics.

<p align="center"><img src="docs/images/skills-and-coverage.jpg" alt="Skills found and missing with coverage by skill area" width="780"></p>

**Ranking many resumes**: three test resumes were ranked in 3.5 s, in the expected strong → medium → weak order (69% / 34% / 5%).

<p align="center"><img src="docs/images/ranking.jpg" alt="Ranking of three resumes" width="780"></p>

Examples of paraphrases a human sees as related but keyword matching misses:

| Job description | Resume | Shared exact words |
|---|---|---|
| Create interactive dashboards using Power BI or Tableau to share insights. | Designed an interactive sales dashboard in Power BI that tracked monthly revenue trends. | `interactive`, `power` |
| Build and evaluate machine learning models for classification and forecasting. | Built a customer churn prediction system using ML classifiers and evaluated it with precision, recall and F1 score. | none |
| Deploy models as REST APIs using Docker. | Created a Flask API to serve a trained model and tested it locally. | none |

> The full project presentation is in [`docs/presentation/`](docs/presentation/) (PPTX and PDF).

## Quick start

```bash
git clone https://github.com/chovy-afk/skillsense.git
cd skillsense

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

streamlit run app.py
```

The first run downloads the language model (~90 MB). After that it works offline.

**Docker**

```bash
docker build -t skillsense .
docker run -p 8501:8501 skillsense
```

Then open <http://localhost:8501>.

## Usage

### Web app

1. Tick **Use sample resume and JD** and press **Analyze resume**, or paste a JD and upload a PDF/TXT resume.
2. Read the score, the keyword comparison, the skill chips and the requirement table.
3. Open **Rank many resumes**, upload several files and press **Rank resumes**.
4. Tune strictness with the sidebar sliders, and download the CSV report.

### Command line

```bash
# one resume: score, skills and the requirement table
python -m skillsense.cli --jd data/samples/sample_jd.txt --resume data/samples/sample_resume.txt

# several resumes: ranked best to worst
python -m skillsense.cli --jd jd.txt --resume cv1.pdf cv2.pdf cv3.txt --csv ranking.csv
```

Options: `--covered`, `--partial`, `--weight`, `--skills`, `--csv`.

### As a library

```python
from skillsense import load_model, load_skills, prepare_jd, analyze, verdict

model, skills = load_model(), load_skills()
jd = prepare_jd(open("jd.txt").read(), model, skills)  # embed the JD once
res = analyze(open("resume.txt").read(), jd, model, skills)

print(f"{res['final']:.0%} ({verdict(res['final'])})")
print(res["table"])  # requirement-by-requirement evidence
print(res["missing"])  # skills to add
```

### Adding skills

Edit [`data/skills.csv`](data/skills.csv): one row per skill, `aliases` separated by `|`.

```csv
skill,category,aliases
machine learning,ML & AI,ml|predictive modeling|classification
```

## How it works

```mermaid
flowchart LR
    A[Job description] --> C[Clean and split into lines]
    B[Resume PDF / TXT] --> C
    C --> D[Sentence-BERT<br/>384-d vectors]
    D --> E[Cosine similarity matrix]
    C --> F[Skill extraction<br/>skills.csv + aliases]
    E --> G[Covered / Partial / Missing<br/>per requirement]
    F --> H[Skill overlap]
    G --> I[Final score + verdict]
    H --> I
    I --> J[Report: chips, chart, table, tips, CSV]
```

1. **Break text into pieces.** Replace bullet glyphs with line breaks, split on newlines and sentence ends, strip leading dashes/numbers, and drop fragments under 4 words (headings). Each JD line is a *requirement*; each resume line is *evidence*.
2. **Sentences to numbers.** `all-MiniLM-L6-v2` (6 layers, ~22 M parameters) turns every line into a 384-number vector, normalised to length 1.
3. **Measure closeness.** Vectors are unit length, so cosine similarity is a dot product: `sim = jd_emb @ resume_emb.T`. For each JD line, the highest value in its row is the best evidence.
4. **Find skills.** Whole-term regex over lower-cased text; lookarounds keep `c++` and `node.js` intact. A skill is found if its name or any alias appears.

More detail: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Scoring

**Per requirement** (cut-offs adjustable in the sidebar):

| Best similarity | Status | Credit |
|---|---|---|
| ≥ 0.45 | ✅ Covered | 1.0 |
| 0.30 – 0.45 | 🟡 Partial | 0.5 |
| < 0.30 | ❌ Missing | 0.0 |

```
Meaning match = average credit over all JD requirements
Skill overlap = JD skills found in resume ÷ JD skills
Final score   = 0.6 × Meaning match + 0.4 × Skill overlap
```

| Final score | Verdict |
|---|---|
| ≥ 75% | Strong fit |
| 50% – 75% | Moderate fit |
| < 50% | Weak fit |

**Worked example** (hypothetical counts): 13 requirements → 8 Covered, 3 Partial, 2 Missing gives meaning = (8 + 1.5) ÷ 13 = 73%; skills 14 of 19 = 74%; final = 0.6 × 73 + 0.4 × 74 ≈ 73% → *Moderate fit*.

**Keyword baseline**: lower-case words, drop stop-words and words of ≤ 2 letters, then `JD words found exactly in resume ÷ all JD words`. No stemming, no synonyms.

## Project structure

```
skillsense/
├── app.py                      # Streamlit UI
├── skillsense/
│   ├── __init__.py             # public API
│   ├── matcher.py              # splitting, embeddings, skills, scoring
│   └── cli.py                  # command-line interface
├── data/
│   ├── skills.csv              # 74 skills, 11 areas, aliases (editable)
│   └── samples/                # sample resume and job description
├── tests/                      # pytest suite (offline, no model download)
├── docs/
│   ├── ARCHITECTURE.md
│   ├── LITERATURE.md           # 10-paper literature survey
│   ├── images/                 # screenshots used in this README
│   └── presentation/           # project slides (PPTX + PDF)
├── .github/                    # CI workflow, issue and PR templates
├── .streamlit/config.toml      # UI theme
├── Dockerfile
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## Testing

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

The suite replaces Sentence-BERT with a tiny deterministic embedder, so it runs offline in about a second and in CI. It covers text splitting, skill extraction (aliases, `c++`, whole-term matching), scoring maths, verdict boundaries, the CLI and a headless Streamlit smoke test. It also checks that the shipped data matches the figures in the project report (13 JD lines, 12 resume lines, 19 required skills, 74 skills / 11 areas / 55 with aliases).

## Why Sentence-BERT (MiniLM)?

Pre-trained (no labelled data needed), small enough for a laptop, works offline, and gives line-level evidence.

| Alternative | Why it is weaker here |
|---|---|
| Keyword / TF-IDF / BM25 | Exact words only; BM25 stays a strong baseline, so a keyword score is shown beside ours |
| BERT cross-encoder on every pair | Both sentences go through the network together: ~65 h vs ~5 s for 10,000 sentences with SBERT (Reimers & Gurevych, 2019). SkillSense encodes `m + n` lines, not `m × n` pairs |
| Averaged GloVe / raw BERT vectors | Weaker sentence similarity than SBERT |
| Fine-tuned resume-job model | Needs labelled pairs (e.g. 270,000 for conSultantBERT); none available here |
| Larger or paid embedding models | Cost, internet dependence and resume privacy |

## Limitations and future work

**Limitations**
- The skill list is hand-written (74 skills); unlisted skills are invisible and matching is literal.
- Cut-offs (0.45 / 0.30) and weights (0.6 / 0.4) are set by hand, not learned from hiring data.
- Every JD line, even a title or a "plus" item, counts as a requirement of equal weight.
- The model reads ~256 word pieces per line and handles negation and years of experience poorly.
- No formal evaluation against recruiter judgement yet.

**Future work**
- Fine-tune on resume-job pairs (as in conSultantBERT and ConFit).
- Weight must-have requirements above nice-to-have ones.
- Use a skill taxonomy such as ESCO or a learned skill extractor.
- Parse resume sections (skills, projects, experience) separately.
- Evaluate with recruiter-labelled data and run a bias and fairness audit.

> ⚠️ SkillSense is a decision-support and learning tool. It should not be the sole basis for hiring decisions.

## References

Full list with relevance notes in [`docs/LITERATURE.md`](docs/LITERATURE.md). Key papers:

1. Reimers & Gurevych. *Sentence-BERT.* EMNLP-IJCNLP 2019. <https://aclanthology.org/D19-1410/>
2. Wang et al. *MiniLM.* NeurIPS 2020. <https://arxiv.org/abs/2002.10957>
3. Lavi et al. *conSultantBERT.* arXiv 2021. <https://arxiv.org/abs/2109.06501>
4. Yu et al. *ConFit.* ACM RecSys 2024. <https://doi.org/10.1145/3640457.3688108>

## Authors

NLP Mini Project by

| Name | Roll no. |
|---|---|
| Siddhaant Pandit | E151 |
| Soham Bhosale | E155 |
| Soham Hanchate | E156 |

## License

Released under the [MIT License](LICENSE).
