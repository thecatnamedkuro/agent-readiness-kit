test:
	pytest

smoke:
	agent-readiness-kit audit . --min-score 60

build:
	python -m build --sdist --wheel
