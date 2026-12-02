import pytest

from skillsense import cli, matcher, read_bytes
from tests.conftest import ROOT, FakeModel


def test_read_bytes_txt_and_invalid_utf8():
    assert read_bytes("a.txt", b"hello world") == "hello world"
    assert read_bytes("a.txt", b"caf\xff\xfe ok").startswith("caf")


def test_cli_single_resume(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(matcher, "load_model", lambda *a, **k: FakeModel())
    out = tmp_path / "report.csv"
    code = cli.main(
        [
            "--jd",
            str(ROOT / "data/samples/sample_jd.txt"),
            "--resume",
            str(ROOT / "data/samples/sample_resume.txt"),
            "--csv",
            str(out),
        ]
    )
    text = capsys.readouterr().out
    assert code == 0
    assert "match:" in text and "skills missing" in text
    assert out.exists() and out.read_text().startswith("JD requirement")


def test_cli_ranking_sorts_best_first(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(matcher, "load_model", lambda *a, **k: FakeModel())
    weak = tmp_path / "weak.txt"
    weak.write_text("Enjoys hiking and photography on weekends.\nVolunteered at an animal shelter monthly.")
    code = cli.main(
        [
            "--jd",
            str(ROOT / "data/samples/sample_jd.txt"),
            "--resume",
            str(weak),
            str(ROOT / "data/samples/sample_resume.txt"),
        ]
    )
    lines = capsys.readouterr().out.splitlines()
    assert code == 0
    body = [ln for ln in lines if ".txt" in ln]
    assert "sample_resume.txt" in body[0]


def test_cli_rejects_bad_thresholds(capsys):
    code = cli.main(["--jd", "x", "--resume", "y", "--covered", "0.2", "--partial", "0.4"])
    assert code == 2


def test_cli_requires_arguments():
    with pytest.raises(SystemExit):
        cli.main([])
