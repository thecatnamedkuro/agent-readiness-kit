# Agent instructions

- Keep the CLI local-only: no network calls and no LLM calls.
- Run `pytest`, `agent-readiness-kit audit . --min-score 60`, and `python -m build --sdist --wheel` before release changes.
- Do not add real tokens, private paths, or personal data to tests or docs.
