"""Quality Gate evaluator for CI/CD pipeline."""

import argparse
import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"


@dataclass
class GateCheck:
    """Represents a single measurable Quality Gate rule evaluation."""

    name: str
    actual: str
    threshold: str
    passed: bool


def parse_junit(junit_path: Path) -> dict[str, float | int]:
    """Parse pytest JUnit XML report into aggregate counts."""
    tree = ET.parse(junit_path)
    root = tree.getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    tests = sum(int(s.attrib.get("tests", 0)) for s in suites)
    failures = sum(int(s.attrib.get("failures", 0)) for s in suites)
    errors = sum(int(s.attrib.get("errors", 0)) for s in suites)
    skipped = sum(int(s.attrib.get("skipped", 0)) for s in suites)
    duration = sum(float(s.attrib.get("time", 0.0)) for s in suites)
    return {
        "tests": tests,
        "passed": tests - failures - errors - skipped,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "duration_sec": round(duration, 4),
    }


def parse_coverage(coverage_json_path: Path) -> dict[str, float | int]:
    """Parse pytest-cov JSON coverage report."""
    data = json.loads(coverage_json_path.read_text(encoding="utf-8"))
    totals = data["totals"]
    return {
        "percent_covered": round(float(totals["percent_covered"]), 2),
        "covered_lines": int(totals["covered_lines"]),
        "num_statements": int(totals["num_statements"]),
        "missing_lines": int(totals["missing_lines"]),
        "percent_branches": round(
            float(totals.get("covered_branches", 0)) / max(int(totals.get("num_branches", 1)), 1) * 100.0,
            2,
        ),
    }


def parse_ruff(ruff_json_path: Path) -> int:
    """Count Ruff lint issues from JSON report."""
    raw = ruff_json_path.read_text(encoding="utf-8").strip()
    if not raw:
        return 0
    issues = json.loads(raw)
    return len(issues)


def parse_pylint(pylint_json_path: Path) -> tuple[float, int]:
    """Extract Pylint score and message count from json2 report."""
    data = json.loads(pylint_json_path.read_text(encoding="utf-8"))
    score = round(float(data["statistics"]["score"]), 2)
    messages = len(data.get("messages", []))
    return score, messages


def parse_bandit(bandit_json_path: Path) -> dict[str, int]:
    """Count Bandit findings by severity."""
    data = json.loads(bandit_json_path.read_text(encoding="utf-8"))
    results = data.get("results", [])
    high = sum(1 for item in results if item.get("issue_severity") == "HIGH")
    medium = sum(1 for item in results if item.get("issue_severity") == "MEDIUM")
    low = sum(1 for item in results if item.get("issue_severity") == "LOW")
    return {"high": high, "medium": medium, "low": low, "total": len(results)}


def evaluate_gate(min_coverage: float, min_pylint: float) -> tuple[dict, str, bool]:
    """Evaluate all Quality Gate thresholds against saved artifacts."""
    junit = parse_junit(ARTIFACTS_DIR / "junit-report.xml")
    cov = parse_coverage(ARTIFACTS_DIR / "coverage.json")
    ruff_errors = parse_ruff(ARTIFACTS_DIR / "ruff-report.json")
    pylint_score, pylint_messages = parse_pylint(ARTIFACTS_DIR / "pylint-report.json")
    bandit = parse_bandit(ARTIFACTS_DIR / "bandit-report.json")

    checks = [
        GateCheck(
            name="Unit Tests (Failures + Errors)",
            actual=str(junit["failures"] + junit["errors"]),
            threshold="== 0",
            passed=(junit["failures"] == 0 and junit["errors"] == 0 and junit["tests"] > 0),
        ),
        GateCheck(
            name="Line Code Coverage (%)",
            actual=f"{cov['percent_covered']:.2f}%",
            threshold=f">= {min_coverage:.2f}%",
            passed=cov["percent_covered"] >= min_coverage,
        ),
        GateCheck(
            name="Pylint Quality Score",
            actual=f"{pylint_score:.2f} / 10.00",
            threshold=f">= {min_pylint:.2f}",
            passed=pylint_score >= min_pylint,
        ),
        GateCheck(
            name="Ruff Lint Violations",
            actual=str(ruff_errors),
            threshold="== 0",
            passed=ruff_errors == 0,
        ),
        GateCheck(
            name="Bandit Security Issues (HIGH/MEDIUM)",
            actual=str(bandit["high"] + bandit["medium"]),
            threshold="== 0",
            passed=(bandit["high"] == 0 and bandit["medium"] == 0),
        ),
    ]

    overall_passed = all(c.passed for c in checks)
    payload = {
        "status": "PASSED" if overall_passed else "FAILED",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "junit": junit,
            "coverage": cov,
            "ruff_errors": ruff_errors,
            "pylint_score": pylint_score,
            "pylint_messages": pylint_messages,
            "bandit": bandit,
        },
        "checks": [
            {
                "name": c.name,
                "actual": c.actual,
                "threshold": c.threshold,
                "status": "PASS" if c.passed else "FAIL",
            }
            for c in checks
        ],
    }

    lines = [
        f"## Quality Gate: {payload['status']}",
        "",
        "| Criterion | Actual | Threshold | Status |",
        "|---|---|---|---|",
    ]
    for c in checks:
        mark = "PASS" if c.passed else "FAIL"
        lines.append(f"| {c.name} | {c.actual} | {c.threshold} | **{mark}** |")
    summary_md = "\n".join(lines) + "\n"
    return payload, summary_md, overall_passed


def main() -> int:
    """CLI entrypoint for Quality Gate check."""
    parser = argparse.ArgumentParser(description="Evaluate CI/CD Quality Gate.")
    parser.add_argument("--min-coverage", type=float, default=85.0)
    parser.add_argument("--min-pylint", type=float, default=8.5)
    args = parser.parse_args()

    payload, summary_md, passed = evaluate_gate(args.min_coverage, args.min_pylint)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS_DIR / "quality-gate-result.json").write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )
    (ARTIFACTS_DIR / "quality-gate-summary.md").write_text(summary_md, encoding="utf-8")
    print(summary_md)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
