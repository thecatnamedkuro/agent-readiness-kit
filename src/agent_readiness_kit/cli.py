from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class CheckResult:
    id: str
    title: str
    status: str
    points: int
    max_points: int
    detail: str


@dataclass(frozen=True)
class AuditResult:
    path: str
    score: int
    max_score: int
    grade: str
    checks: list[CheckResult]

    @property
    def percent(self) -> int:
        return round((self.score / self.max_score) * 100) if self.max_score else 0


def exists_any(root: Path, names: Iterable[str]) -> list[Path]:
    return [root / name for name in names if (root / name).exists()]


def text_contains(path: Path, patterns: Iterable[str]) -> bool:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
    except OSError:
        return False
    return any(re.search(pattern, text) for pattern in patterns)


def package_json_has_scripts(path: Path) -> bool:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    scripts = data.get("scripts")
    return isinstance(scripts, dict) and any(k in scripts for k in ("test", "lint", "build", "typecheck"))


def add(checks: list[CheckResult], id_: str, title: str, ok: bool, points: int, detail: str, partial: int = 0) -> None:
    awarded = points if ok else partial
    status = "PASS" if ok else ("WARN" if partial else "FAIL")
    checks.append(CheckResult(id_, title, status, awarded, points, detail))


def audit_repo(path: str | os.PathLike[str]) -> AuditResult:
    root = Path(path).resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"not a directory: {path}")

    checks: list[CheckResult] = []
    readmes = exists_any(root, ["README.md", "README.rst", "readme.md", "Readme.md"])
    add(checks, "readme", "README exists", bool(readmes), 12, ", ".join(p.name for p in readmes) or "No README found")

    setup_patterns = [r"quick\s*start", r"install", r"setup", r"getting started", r"python -m pip", r"npm install", r"pnpm install", r"cargo build"]
    setup_ok = any(text_contains(p, setup_patterns) for p in readmes)
    add(checks, "setup-docs", "Setup or quickstart is documented", setup_ok, 10, "README includes setup signals" if setup_ok else "Add install/setup commands agents can run")

    test_files = []
    for candidate in ["tests", "test", "spec"]:
        p = root / candidate
        if p.exists():
            test_files.append(p)
    test_files += exists_any(root, ["pytest.ini", "tox.ini", "noxfile.py", "vitest.config.ts", "jest.config.js", "go.mod", "Cargo.toml"])
    add(checks, "tests", "Tests are discoverable", bool(test_files), 14, ", ".join(p.name for p in test_files) or "No common test directory/config found")

    ci = []
    ghwf = root / ".github" / "workflows"
    if ghwf.exists():
        ci.extend(sorted(ghwf.glob("*.yml")) + sorted(ghwf.glob("*.yaml")))
    ci += exists_any(root, [".gitlab-ci.yml", "circle.yml", ".circleci/config.yml"])
    add(checks, "ci", "CI workflow exists", bool(ci), 12, ", ".join(str(p.relative_to(root)) for p in ci[:4]) or "No CI workflow found")

    manifests = exists_any(root, ["pyproject.toml", "package.json", "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "requirements.txt", "Gemfile"])
    add(checks, "manifest", "Dependency/build manifest exists", bool(manifests), 10, ", ".join(p.name for p in manifests) or "No common manifest found")

    locks = exists_any(root, ["uv.lock", "poetry.lock", "Pipfile.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "Cargo.lock", "Gemfile.lock"])
    add(checks, "lockfile", "Dependency lockfile exists", bool(locks), 6, ", ".join(p.name for p in locks) or "No lockfile found", partial=2 if manifests else 0)

    agent_files = exists_any(root, ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules", ".cursor/rules", ".github/copilot-instructions.md"])
    add(checks, "agent-instructions", "Repo-specific agent instructions exist", bool(agent_files), 12, ", ".join(str(p.relative_to(root)) for p in agent_files) or "Add AGENTS.md with conventions and safe commands")

    env_examples = exists_any(root, [".env.example", "example.env", ".env.template", "sample.env"])
    secret_docs = any(text_contains(p, [r"\.env", r"secret", r"api key", r"environment variable"]) for p in readmes)
    add(checks, "env-guidance", "Environment/secrets guidance exists", bool(env_examples) or secret_docs, 8, ", ".join(p.name for p in env_examples) or ("README documents environment/secrets" if secret_docs else "Add .env.example or document required env vars"))

    license_files = exists_any(root, ["LICENSE", "LICENSE.md", "COPYING"])
    add(checks, "license", "License is present", bool(license_files), 6, ", ".join(p.name for p in license_files) or "No license file found")

    contrib = exists_any(root, ["CONTRIBUTING.md", "CODE_OF_CONDUCT.md", ".github/ISSUE_TEMPLATE/bug_report.md", ".github/pull_request_template.md"])
    add(checks, "contribution", "Contribution/issue metadata exists", bool(contrib), 4, ", ".join(str(p.relative_to(root)) for p in contrib) or "Optional: add contribution or issue templates")

    scripts = exists_any(root, ["Makefile", "justfile", "Taskfile.yml"])
    pkg = root / "package.json"
    scripts_ok = bool(scripts) or (pkg.exists() and package_json_has_scripts(pkg))
    add(checks, "tasks", "Common dev tasks are scripted", scripts_ok, 6, ", ".join(p.name for p in scripts) or ("package.json contains useful scripts" if scripts_ok else "Add Makefile/justfile/package scripts for test/lint/build"))

    score = sum(c.points for c in checks)
    max_score = sum(c.max_points for c in checks)
    pct = round(score / max_score * 100)
    grade = "A" if pct >= 90 else "B" if pct >= 75 else "C" if pct >= 60 else "D" if pct >= 40 else "F"
    return AuditResult(str(root), score, max_score, grade, checks)


def render_text(result: AuditResult) -> str:
    lines = [f"Agent readiness score: {result.score}/{result.max_score} ({result.percent}%, {result.grade})", ""]
    for c in result.checks:
        lines.append(f"{c.status:4} {c.title} (+{c.points}/{c.max_points})")
        lines.append(f"     {c.detail}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent-readiness-kit", description="Score a repo for AI coding-agent readiness.")
    sub = parser.add_subparsers(dest="command")
    audit = sub.add_parser("audit", help="audit a repository")
    audit.add_argument("path", nargs="?", default=".", help="repository path (default: current directory)")
    audit.add_argument("--format", choices=("text", "json"), default="text")
    audit.add_argument("--min-score", type=int, default=0, help="fail if percentage score is below this threshold")
    args = parser.parse_args(argv)

    if args.command in (None, "audit"):
        try:
            result = audit_repo(args.path)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if args.format == "json":
            payload = asdict(result)
            payload["percent"] = result.percent
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(render_text(result))
        return 1 if result.percent < args.min_score else 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
