"""Headless smoke test of the Streamlit UI (model swapped for the fake embedder)."""

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

import skillsense  # noqa: E402
from tests.conftest import ROOT, FakeModel  # noqa: E402


def test_sample_data_flow(monkeypatch):
    monkeypatch.setattr(skillsense, "load_model", lambda *a, **k: FakeModel())
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception

    at.sidebar.checkbox[0].check().run()  # "Use sample resume and JD"
    at.button[0].click().run()  # "Analyze resume"
    assert not at.exception
    assert any("match:" in s.value for s in at.subheader)
    assert len(at.metric) == 4


def test_warns_without_input(monkeypatch):
    monkeypatch.setattr(skillsense, "load_model", lambda *a, **k: FakeModel())
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.button[0].click().run()
    assert at.warning
