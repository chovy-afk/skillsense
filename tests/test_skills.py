from skillsense import extract_skills


def test_skill_list_integrity(skills_df):
    # Slide 13: 74 skills, 11 areas, 55 with aliases.
    assert len(skills_df) == 74
    assert skills_df["category"].nunique() == 11
    assert (skills_df["aliases"] != "").sum() == 55
    assert not skills_df["skill"].duplicated().any()
    assert list(skills_df.columns) == ["skill", "category", "aliases"]


def test_alias_maps_to_canonical_skill(skills_df):
    assert "machine learning" in extract_skills("Built ML classifiers", skills_df)
    assert "aws" in extract_skills("Deployed on Amazon Web Services", skills_df)


def test_special_characters_stay_intact(skills_df):
    assert "c++" in extract_skills("I write C++ daily", skills_df)
    assert "javascript" in extract_skills("Frontend in JS", skills_df)


def test_whole_term_only(skills_df):
    # "sql" must not be found inside another word, "r" style false hits are avoided.
    assert "sql" not in extract_skills("nosqlite is not a thing", skills_df)
    assert "sql" in extract_skills("Wrote SQL queries", skills_df)


def test_returns_category(skills_df):
    found = extract_skills("Python and Tableau", skills_df)
    assert found["python"] == "Programming"
    assert found["tableau"] == "Data & Analytics"


def test_sample_jd_skill_count(skills_df, jd_text):
    # Slide 21: 19 skills required by the sample JD.
    assert len(extract_skills(jd_text, skills_df)) == 19
