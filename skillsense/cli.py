"""Command-line interface: ``python -m skillsense.cli --jd JD.txt --resume CV.pdf``.

Pass several ``--resume`` files to rank them from best to worst fit.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

from . import matcher


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="skillsense",
        description="Match resumes to a job description by meaning (Sentence-BERT).",
    )
    p.add_argument("--jd", required=True, type=Path, help="job description (.txt or .pdf)")
    p.add_argument("--resume", required=True, nargs="+", type=Path, help="one or more resumes (.txt or .pdf)")
    p.add_argument("--skills", type=Path, default=None, help="custom skills.csv (default: data/skills.csv)")
    p.add_argument("--covered", type=float, default=matcher.DEFAULT_COVERED, help="'Covered' cut-off (default 0.45)")
    p.add_argument("--partial", type=float, default=matcher.DEFAULT_PARTIAL, help="'Partial' cut-off (default 0.30)")
    p.add_argument("--weight", type=float, default=matcher.DEFAULT_W_SEM, help="weight on meaning match (default 0.6)")
    p.add_argument(
        "--csv", type=Path, default=None, help="write the requirement table (single resume) or ranking to CSV"
    )
    return p


def _read(path: Path) -> str:
    return matcher.read_bytes(path.name, path.read_bytes())


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 0 < args.partial < args.covered <= 1:
        print("error: need 0 < --partial < --covered <= 1", file=sys.stderr)
        return 2

    model = matcher.load_model()
    skills_df = matcher.load_skills(args.skills)
    jd_text = _read(args.jd)

    t0 = time.perf_counter()
    jd = matcher.prepare_jd(jd_text, model, skills_df)

    if len(args.resume) == 1:
        resume_text = _read(args.resume[0])
        res = matcher.analyze(resume_text, jd, model, skills_df, args.covered, args.partial, args.weight)
        kw = matcher.keyword_score(jd_text, resume_text)
        ms = (time.perf_counter() - t0) * 1000
        print(f"{res['final'] * 100:.0f}% match: {matcher.verdict(res['final'])}")
        print(f"  meaning match      {res['semantic'] * 100:.0f}%")
        print(f"  skill overlap      {res['overlap'] * 100:.0f}%")
        print(f"  plain keyword      {kw * 100:.0f}%")
        print(f"  time               {ms:.0f} ms")
        print(f"  skills found       {', '.join(res['matched']) or '-'}")
        print(f"  skills missing     {', '.join(res['missing']) or '-'}\n")
        with pd.option_context("display.max_colwidth", 60, "display.width", 200):
            print(res["table"].to_string(index=False))
        if args.csv:
            res["table"].to_csv(args.csv, index=False)
        return 0

    rows = []
    for path in args.resume:
        try:
            r = matcher.analyze(_read(path), jd, model, skills_df, args.covered, args.partial, args.weight)
            rows.append(
                {
                    "Resume": path.name,
                    "Match %": round(r["final"] * 100),
                    "Meaning %": round(r["semantic"] * 100),
                    "Skill %": round(r["overlap"] * 100),
                    "Missing skills": ", ".join(r["missing"]) or "-",
                }
            )
        except ValueError:
            rows.append(
                {"Resume": path.name, "Match %": 0, "Meaning %": 0, "Skill %": 0, "Missing skills": "could not read"}
            )
    board = pd.DataFrame(rows).sort_values("Match %", ascending=False).reset_index(drop=True)
    print(f"Ranked {len(rows)} resumes in {time.perf_counter() - t0:.1f} s\n")
    print(board.to_string(index=False))
    if args.csv:
        board.to_csv(args.csv, index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
