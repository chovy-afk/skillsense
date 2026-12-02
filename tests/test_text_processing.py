from skillsense import split_lines


def test_drops_short_fragments_and_headings():
    text = "Requirements\n- Strong knowledge of Python, pandas and scikit-learn.\nAbout the role"
    assert split_lines(text) == ["Strong knowledge of Python, pandas and scikit-learn."]


def test_strips_leading_bullets_numbers_and_dashes():
    text = "- Good understanding of statistics and hypothesis testing.\n1) Present findings to stakeholders clearly."
    assert split_lines(text) == [
        "Good understanding of statistics and hypothesis testing.",
        "Present findings to stakeholders clearly.",
    ]


def test_splits_on_sentence_ends_and_bullet_glyphs():
    text = "Built a churn model using ML. Deployed it with Flask API. • Wrote unit tests for every module"
    assert len(split_lines(text)) == 3


def test_empty_and_whitespace():
    assert split_lines("") == []
    assert split_lines("   \n\n  ") == []


def test_min_words_is_configurable():
    assert split_lines("Python and SQL", min_words=3) == ["Python and SQL"]
    assert split_lines("Python and SQL", min_words=4) == []


def test_sample_counts_match_the_slides(jd_text, resume_text):
    # Slide 10: "13 JD lines, 12 resume lines".
    assert len(split_lines(jd_text)) == 13
    assert len(split_lines(resume_text)) == 12
