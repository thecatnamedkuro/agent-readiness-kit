import json
from pathlib import Path

from agent_readiness_kit.cli import audit_repo, main


def make_good_repo(tmp_path: Path) -> Path:
    (tmp_path / "README.md").write_text("# Demo\n\n## Quickstart\npython -m pip install -e .\nSecrets go in .env.example.\n")
    (tmp_path / "pyproject.toml").write_text("[project]\nname='demo'\n")
    (tmp_path / "uv.lock").write_text("")
    (tmp_path / "AGENTS.md").write_text("Run pytest before committing.\n")
    (tmp_path / ".env.example").write_text("SERVICE_TOKEN=********\n")
    (tmp_path / "LICENSE").write_text("MIT\n")
    (tmp_path / "Makefile").write_text("test:\n\tpytest\n")
    (tmp_path / "CONTRIBUTING.md").write_text("Open an issue first.\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text("name: ci\n")
    return tmp_path


def test_good_repo_scores_high(tmp_path):
    repo = make_good_repo(tmp_path)
    result = audit_repo(repo)
    assert result.percent >= 90
    assert result.grade == "A"


def test_sparse_repo_scores_low(tmp_path):
    (tmp_path / "README.md").write_text("# Demo\n")
    result = audit_repo(tmp_path)
    assert result.percent < 40
    assert any(c.id == "agent-instructions" and c.status == "FAIL" for c in result.checks)


def test_min_score_exit_code(tmp_path, capsys):
    (tmp_path / "README.md").write_text("# Demo\n")
    assert main(["audit", str(tmp_path), "--min-score", "90"]) == 1
    assert "Agent readiness score" in capsys.readouterr().out


def test_json_output(tmp_path, capsys):
    make_good_repo(tmp_path)
    assert main(["audit", str(tmp_path), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["percent"] >= 90
    assert payload["checks"]
