# agent-readiness-kit

Score a repository for how ready it is to hand to an AI coding agent.

`agent-readiness-kit` is a local-first CLI that checks for the boring-but-critical files agents need before they can make safe changes: setup instructions, tests, CI, environment examples, repo-specific agent guidance, and dependency manifests.

## Why

Coding agents fail less when a repo has a clear contract: how to install it, how to test it, where secrets belong, and what conventions to follow. This tool gives maintainers a fast readiness score and a concrete checklist.

Commercial angle: the open-source CLI can become a hosted/team dashboard that tracks agent-readiness across many repositories and opens improvement PRs.

## Install

From a clone:

```bash
python -m pip install -e '.[test]'
```

## Usage

Audit the current repository:

```bash
agent-readiness-kit audit .
```

Fail CI if the score is below 70:

```bash
agent-readiness-kit audit . --min-score 70
```

Emit JSON for dashboards or bots:

```bash
agent-readiness-kit audit . --format json
```

## What it checks

- README and quickstart/setup signals
- test directory or common test config
- GitHub Actions or another CI workflow
- dependency manifests and lockfiles
- repo-specific agent instructions (`AGENTS.md`, `CLAUDE.md`, `.cursor/rules`, etc.)
- safe environment guidance (`.env.example`, `example.env`, or documented secrets policy)
- license and contribution metadata
- useful scripts/tasks (`Makefile`, `justfile`, `package.json` scripts)

The checks are heuristic and intentionally local-only: no network calls, no LLM calls, and no repository contents leave your machine.

## Example output

```text
Agent readiness score: 76/100 (B)

PASS README exists (+12)
PASS Tests are discoverable (+14)
WARN No repo-specific agent instructions found (+0)
...
```

## Development

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]' build
pytest
agent-readiness-kit audit . --min-score 60
python -m build --sdist --wheel
```

## License

MIT
