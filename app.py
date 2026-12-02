"""SkillSense - Resume vs Job Description matcher (Streamlit app).

Run with:  streamlit run app.py
"""

import time
from pathlib import Path

import pandas as pd
import streamlit as st

from skillsense import (
    DEFAULT_COVERED,
    DEFAULT_PARTIAL,
    DEFAULT_W_SEM,
    analyze,
    keyword_score,
    load_model,
    load_skills,
    prepare_jd,
    read_file,
    verdict,
)

ROOT = Path(__file__).resolve().parent
SAMPLE_JD = ROOT / "data" / "samples" / "sample_jd.txt"
SAMPLE_RESUME = ROOT / "data" / "samples" / "sample_resume.txt"

st.set_page_config(page_title="SkillSense", page_icon="🎯", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap');
.stApp { font-family: 'IBM Plex Sans', sans-serif; }
.chip { display:inline-block; padding:3px 10px; margin:3px 4px 3px 0; border-radius:4px; font-size:0.9rem; }
.chip.hit  { background:#FFE45C; color:#1F2A44; }
.chip.miss { background:#fff; color:#B42318; border:1.5px solid #E5484D; }
.sub { color:#5B6478; margin-top:-0.8rem; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Loading language model (first run only)...")
def get_model():
    return load_model()


@st.cache_data
def get_skills():
    return load_skills()


def chips(skills, kind):
    if not skills:
        return "<i>None</i>"
    return " ".join(f"<span class='chip {kind}'>{s}</span>" for s in skills)


def show_result(res):
    st.subheader(f"{res['final'] * 100:.0f}% match: {verdict(res['final'])}")
    st.progress(min(float(res["final"]), 1.0))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Meaning match", f"{res['semantic'] * 100:.0f}%")
    c2.metric("Skill overlap", f"{res['overlap'] * 100:.0f}%")
    c3.metric(
        "Plain keyword match",
        f"{res['keyword'] * 100:.0f}%",
        help="Traditional method: share of job-description words found exactly in the resume.",
    )
    c4.metric("Time taken", f"{res['ms']:.0f} ms")

    st.markdown("#### Skills")
    a, b = st.columns(2)
    a.markdown("**Found in resume**")
    a.markdown(chips(res["matched"], "hit"), unsafe_allow_html=True)
    b.markdown("**Missing from resume**")
    b.markdown(chips(res["missing"], "miss"), unsafe_allow_html=True)

    rows = [(c, "Found") for c in res["matched"].values()] + [(c, "Missing") for c in res["missing"].values()]
    if rows:
        cat = (
            pd.DataFrame(rows, columns=["Category", "Status"])
            .groupby(["Category", "Status"])
            .size()
            .unstack(fill_value=0)
        )
        cat = cat.reindex(columns=["Found", "Missing"], fill_value=0)
        st.markdown("#### Coverage by skill area")
        st.bar_chart(cat, color=["#F5B700", "#E5484D"])

    st.markdown("#### Requirement by requirement")
    st.dataframe(res["table"], hide_index=True)

    if res["missing"]:
        st.info(
            "**How to improve this resume:** add evidence for "
            + ", ".join(res["missing"])
            + ". Only add skills you genuinely have, for example as a project line or coursework."
        )

    st.download_button(
        "Download report (CSV)",
        res["table"].to_csv(index=False).encode("utf-8"),
        file_name="skillsense_report.csv",
        mime="text/csv",
    )


# ---------- sidebar ----------
with st.sidebar:
    st.header("Settings")
    use_sample = st.checkbox("Use sample resume and JD", value=False)
    w_sem = st.slider("Weight on meaning match", 0.3, 0.9, DEFAULT_W_SEM, 0.05, help="The rest goes to skill overlap.")
    covered = st.slider("'Covered' similarity cut-off", 0.35, 0.70, DEFAULT_COVERED, 0.01)
    partial = st.slider("'Partial' similarity cut-off", 0.15, 0.45, DEFAULT_PARTIAL, 0.01)
    partial = min(partial, covered - 0.01)

# ---------- header ----------
st.title("SkillSense")
st.markdown(
    "<p class='sub'>Matches a resume to a job by meaning, not just by words, and shows what is missing.</p>",
    unsafe_allow_html=True,
)

jd_default = SAMPLE_JD.read_text(encoding="utf-8") if use_sample else ""
jd_text = st.text_area("Job description", value=jd_default, height=220, placeholder="Paste the job description here")

tab1, tab2 = st.tabs(["Match one resume", "Rank many resumes"])

# ---------- tab 1: single resume ----------
with tab1:
    resume_file = None
    if not use_sample:
        resume_file = st.file_uploader("Resume (PDF or TXT)", type=["pdf", "txt"], key="single")

    if st.button("Analyze resume", type="primary"):
        resume_text = ""
        if use_sample:
            resume_text = SAMPLE_RESUME.read_text(encoding="utf-8")
        elif resume_file:
            resume_text = read_file(resume_file)

        if not resume_text.strip():
            st.warning("Upload a resume, or tick 'Use sample resume and JD' in the sidebar.")
        elif not jd_text.strip():
            st.warning("Paste a job description first.")
        else:
            try:
                model, skills_df = get_model(), get_skills()
                t0 = time.perf_counter()
                jd = prepare_jd(jd_text, model, skills_df)
                res = analyze(resume_text, jd, model, skills_df, covered, partial, w_sem)
                res["ms"] = (time.perf_counter() - t0) * 1000
                res["keyword"] = keyword_score(jd_text, resume_text)
                st.session_state["result"] = res
            except ValueError as e:
                st.error(str(e))

    if st.session_state.get("result"):
        show_result(st.session_state["result"])

# ---------- tab 2: ranking ----------
with tab2:
    files = st.file_uploader(
        "Upload several resumes (PDF or TXT)", type=["pdf", "txt"], accept_multiple_files=True, key="multi"
    )
    if st.button("Rank resumes", type="primary"):
        if not files:
            st.warning("Upload at least one resume.")
        elif not jd_text.strip():
            st.warning("Paste a job description first.")
        else:
            try:
                model, skills_df = get_model(), get_skills()
                t0 = time.perf_counter()
                jd = prepare_jd(jd_text, model, skills_df)  # job description embedded only once
                rows = []
                for f in files:
                    try:
                        r = analyze(read_file(f), jd, model, skills_df, covered, partial, w_sem)
                        rows.append(
                            {
                                "Resume": f.name,
                                "Match %": round(r["final"] * 100),
                                "Meaning %": round(r["semantic"] * 100),
                                "Skill %": round(r["overlap"] * 100),
                                "Missing skills": ", ".join(r["missing"]) or "-",
                            }
                        )
                    except ValueError:
                        rows.append(
                            {
                                "Resume": f.name,
                                "Match %": 0,
                                "Meaning %": 0,
                                "Skill %": 0,
                                "Missing skills": "could not read",
                            }
                        )
                board = pd.DataFrame(rows).sort_values("Match %", ascending=False).reset_index(drop=True)
                st.success(f"Ranked {len(files)} resume(s) in {time.perf_counter() - t0:.1f} s")
                st.dataframe(board, hide_index=True)
                st.bar_chart(board.set_index("Resume")["Match %"])
            except ValueError as e:
                st.error(str(e))
