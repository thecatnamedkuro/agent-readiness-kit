# Contributing

Thanks for improving `agent-readiness-kit`.

Before opening a PR, run:

```bash
pytest
agent-readiness-kit audit . --min-score 60
python -m build --sdist --wheel
```

Keep fixtures synthetic and use redacted placeholders for credentials.
