import pandas as pd
import pytest

from skillsense import analyze, keyword_score, prepare_jd, verdict


@pytest.mark.parametrize(
    "score,label",
    [
        (0.0, "Weak fit"),
        (0.499, "Weak fit"),
        (0.50, "Moderate fit"),
        (0.749, "Moderate fit"),
        (0.75, "Strong fit"),
        (1.0, "Strong fit"),
    ],
)
def test_verdict_boundaries(score, label):
    assert verdict(score) == label


def test_keyword_score_basics():
    assert keyword_score("python sql tableau", "python sql tableau") == 1.0
    assert keyword_score("python sql tableau", "java") == 0.0
    assert keyword_score("", "anything") == 0.0


def test_keyword_score_misses_plurals():
    # The motivating example: dashboard vs dashboards is a miss for keyword matching.
    assert keyword_score("dashboards", "dashboard") == 0.0


def test_prepare_jd_rejects_empty(model, skills_df):
    with pytest.raises(ValueError, match="too short"):
        prepare_jd("Title only", model, skills_df)


def test_analyze_rejects_unreadable_resume(model, skills_df, jd_text):
    jd = prepare_jd(jd_text, model, skills_df)
    with pytest.raises(ValueError, match="resume"):
        analyze("short", jd, model, skills_df)


def test_analyze_structure_and_ranges(model, skills_df, jd_text, resume_text):
    jd = prepare_jd(jd_text, model, skills_df)
    res = analyze(resume_text, jd, model, skills_df)
    assert set(res) == {"final", "semantic", "overlap", "table", "matched", "missing"}
    assert 0.0 <= res["final"] <= 1.0
    assert isinstance(res["table"], pd.DataFrame)
    assert len(res["table"]) == 13
    assert list(res["table"].columns) == ["JD requirement", "Best matching resume line", "Similarity", "Status"]
    assert set(res["matched"]) | set(res["missing"]) == set(jd["skills"])
    assert not set(res["matched"]) & set(res["missing"])


def test_final_score_is_weighted_blend(model, skills_df, jd_text, resume_text):
    jd = prepare_jd(jd_text, model, skills_df)
    for w in (0.3, 0.6, 0.9):
        r = analyze(resume_text, jd, model, skills_df, w_sem=w)
        assert r["final"] == pytest.approx(w * r["semantic"] + (1 - w) * r["overlap"])


def test_identical_text_is_a_perfect_match(model, skills_df, jd_text):
    jd = prepare_jd(jd_text, model, skills_df)
    r = analyze(jd_text, jd, model, skills_df)
    assert r["semantic"] == 1.0
    assert r["overlap"] == 1.0
    assert r["final"] == pytest.approx(1.0)
    assert (r["table"]["Similarity"] >= 0.99).all()


def test_unrelated_resume_scores_low(model, skills_df, jd_text):
    jd = prepare_jd(jd_text, model, skills_df)
    unrelated = "Worked as a chef preparing seasonal menus.\nManaged kitchen inventory and supplier orders weekly."
    r = analyze(unrelated, jd, model, skills_df)
    assert r["final"] < 0.2
    assert verdict(r["final"]) == "Weak fit"


def test_stricter_thresholds_never_increase_semantic(model, skills_df, jd_text, resume_text):
    jd = prepare_jd(jd_text, model, skills_df)
    loose = analyze(resume_text, jd, model, skills_df, covered=0.30, partial=0.15)
    strict = analyze(resume_text, jd, model, skills_df, covered=0.70, partial=0.45)
    assert strict["semantic"] <= loose["semantic"]


def test_ranking_order_strong_over_weak(model, skills_df, jd_text, resume_text):
    jd = prepare_jd(jd_text, model, skills_df)
    weak = "Enjoys hiking and photography on weekends.\nVolunteered at a local animal shelter every month."
    assert analyze(resume_text, jd, model, skills_df)["final"] > analyze(weak, jd, model, skills_df)["final"]
