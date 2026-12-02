# Contributing

Thanks for your interest in SkillSense!

## Setup

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
```

## Workflow

1. Fork and create a branch: `git checkout -b feature/my-change`
2. Make your change, adding tests in `tests/`
3. Run `ruff check . && ruff format . && pytest`
4. Open a pull request using the template

## Adding skills

Edit `data/skills.csv` (`skill,category,aliases`, aliases separated by `|`). Keep skill names lower-case and unique. If you change the number of skills or categories, update the integrity test in `tests/test_skills.py` and the README.

## Guidelines

- Keep scoring behaviour changes documented in `README.md` and `docs/ARCHITECTURE.md`.
- Tests must run offline: use the `FakeModel` fixture, never download the real model in tests.
