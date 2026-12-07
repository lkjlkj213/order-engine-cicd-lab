"""Local CI/CD Pipeline runner mirroring .github/workflows/ci.yml DAG:
Git -> Build -> Test -> Analysis -> Quality Gate -> Deploy (+ Notify).
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"


def run_cmd(cmd: list[str], log_path: Path) -> tuple[int, float, str, str]:
    """Run a shell command, measure duration, and save full log."""
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    log_content = (
        f"$ {' '.join(cmd)}\n"
        f"[exit_code={proc.returncode}, duration={elapsed}s]\n\n"
        f"--- STDOUT ---\n{proc.stdout}\n"
        f"--- STDERR ---\n{proc.stderr}\n"
    )
    log_path.write_text(log_content, encoding="utf-8")
    return proc.returncode, elapsed, proc.stdout, proc.stderr


def git_info() -> tuple[str, str]:
    """Read current Git commit hash and branch name."""
    sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    branch = subprocess.check_output(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, text=True
    ).strip()
    return sha, branch


def main() -> int:
    """Execute full CI/CD pipeline stages locally and archive snapshot if requested."""
    parser = argparse.ArgumentParser(description="Run local CI/CD pipeline.")
    parser.add_argument("--run-label", default="latest", help="Label for archiving run artifacts.")
    parser.add_argument("--min-coverage", type=float, default=85.0)
    parser.add_argument("--min-pylint", type=float, default=8.5)
    args = parser.parse_args()

    if ARTIFACTS_DIR.exists():
        shutil.rmtree(ARTIFACTS_DIR)
    logs_dir = ARTIFACTS_DIR / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    commit_sha, branch = git_info()
    short_sha = commit_sha[:7]
    stages_status: dict[str, str] = {}
    stages_details: list[dict] = []

    def record(stage: str, status: str, duration: float, details: str = "") -> None:
        stages_status[stage] = status
        stages_details.append(
            {
                "stage": stage,
                "status": status,
                "duration_sec": duration,
                "details": details,
            }
        )
        print(f"[{stage.upper()}] {status.upper()} ({duration:.2f}s) {details}")

    # Stage 1: Git source verification
    rc, dur, out, _ = run_cmd(["git", "status", "--short"], logs_dir / "01_git.log")
    record("git", "success" if rc == 0 else "failure", dur, f"commit={short_sha}, branch={branch}")

    # Stage 2: Build
    rc, dur, _, _ = run_cmd(
        [sys.executable, "scripts/build_package.py", "--version", short_sha],
        logs_dir / "02_build.log",
    )
    record("build", "success" if rc == 0 else "failure", dur)

    # Stage 3: Test & Coverage
    if stages_status["build"] == "success":
        rc, dur, out, _ = run_cmd(
            [
                sys.executable,
                "-m",
                "pytest",
                "--junitxml=artifacts/junit-report.xml",
                "--cov=src/order_engine",
                "--cov-report=xml:artifacts/coverage.xml",
                "--cov-report=json:artifacts/coverage.json",
                "--cov-report=html:artifacts/htmlcov",
                "--cov-report=term-missing",
            ],
            logs_dir / "03_test.log",
        )
        summary_line = [ln for ln in out.splitlines() if "passed" in ln or "failed" in ln]
        detail = summary_line[-1].strip() if summary_line else ""
        record("test", "success" if rc == 0 else "failure", dur, detail)
    else:
        record("test", "skipped", 0.0, "Blocked by Build failure")

    # Stage 4: Static Analysis (Ruff, Pylint, Bandit)
    if stages_status["test"] == "success":
        rc_ruff, d1, ruff_out, _ = run_cmd(
            [sys.executable, "-m", "ruff", "check", "src", "tests", "--output-format=json"],
            logs_dir / "04a_ruff.log",
        )
        (ARTIFACTS_DIR / "ruff-report.json").write_text(ruff_out or "[]", encoding="utf-8")

        rc_pylint, d2, _, _ = run_cmd(
            [
                sys.executable,
                "-m",
                "pylint",
                "src/order_engine",
                f"--fail-under={args.min_pylint}",
                "--output-format=json2:artifacts/pylint-report.json",
            ],
            logs_dir / "04b_pylint.log",
        )

        rc_bandit, d3, _, _ = run_cmd(
            [
                sys.executable,
                "-m",
                "bandit",
                "-r",
                "src",
                "-f",
                "json",
                "-o",
                "artifacts/bandit-report.json",
            ],
            logs_dir / "04c_bandit.log",
        )

        total_dur = round(d1 + d2 + d3, 3)
        # Pylint exits with bitmask flags for minor conventions even when score >= fail-under;
        # check score vs fail-under threshold via json2 report or fail-under exit code 32.
        pylint_data = json.loads((ARTIFACTS_DIR / "pylint-report.json").read_text(encoding="utf-8"))
        pylint_score = round(float(pylint_data["statistics"]["score"]), 2)
        analysis_ok = (rc_ruff == 0) and (pylint_score >= args.min_pylint) and (rc_bandit == 0)
        record(
            "analysis",
            "success" if analysis_ok else "failure",
            total_dur,
            f"ruff_rc={rc_ruff}, pylint_score={pylint_score}, bandit_rc={rc_bandit}",
        )
    else:
        record("analysis", "skipped", 0.0, "Blocked by upstream failure")

    # Stage 5: Quality Gate
    if stages_status["analysis"] == "success":
        rc, dur, _, _ = run_cmd(
            [
                sys.executable,
                "scripts/quality_gate.py",
                "--min-coverage",
                str(args.min_coverage),
                "--min-pylint",
                str(args.min_pylint),
            ],
            logs_dir / "05_quality_gate.log",
        )
        record("quality_gate", "success" if rc == 0 else "failure", dur)
    else:
        record("quality_gate", "skipped", 0.0, "Blocked by upstream failure")

    # Stage 6: Deploy (only if Quality Gate passed and branch == main)
    if stages_status["quality_gate"] == "success" and branch == "main":
        t0 = time.perf_counter()
        deploy_dir = ARTIFACTS_DIR / "deploy"
        deploy_dir.mkdir(parents=True, exist_ok=True)
        archive_files = list((ARTIFACTS_DIR / "dist").glob("*.tar.gz"))
        for f in archive_files:
            shutil.copy2(f, deploy_dir / f.name)
            digest = hashlib.sha256((deploy_dir / f.name).read_bytes()).hexdigest()
            manifest = {
                "status": "DEPLOYED",
                "environment": "staging",
                "artifact": f.name,
                "sha256": digest,
                "commit": commit_sha,
                "branch": branch,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            (deploy_dir / "deployment-manifest.json").write_text(
                json.dumps(manifest, indent=2),
                encoding="utf-8",
            )
        dur = round(time.perf_counter() - t0, 3)
        record("deploy", "success", dur, "Deployed verified artifact to staging")
    else:
        record("deploy", "skipped", 0.0, "Deployment blocked until Quality Gate passes on main")

    # Notification stage (always executes)
    rc_notify, dur_notify, _, _ = run_cmd(
        [
            sys.executable,
            "scripts/notify.py",
            "--build",
            stages_status["build"],
            "--test",
            stages_status["test"],
            "--analysis",
            stages_status["analysis"],
            "--quality-gate",
            stages_status["quality_gate"],
            "--deploy",
            stages_status["deploy"],
            "--commit",
            commit_sha,
            "--branch",
            branch,
        ],
        logs_dir / "06_notify.log",
    )
    record("notify", "success" if rc_notify == 0 else "failure", dur_notify)

    overall_ok = stages_status["quality_gate"] == "success"
    summary = {
        "run_label": args.run_label,
        "commit": commit_sha,
        "short_sha": short_sha,
        "branch": branch,
        "overall_status": "PASSED" if overall_ok else "FAILED",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stages": stages_details,
    }
    (ARTIFACTS_DIR / "pipeline-summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    if args.run_label != "latest":
        snap_dir = ROOT / "artifacts_runs" / args.run_label
        if snap_dir.exists():
            shutil.rmtree(snap_dir)
        shutil.copytree(ARTIFACTS_DIR, snap_dir)

    print(f"\nPIPELINE RESULT ({args.run_label}, {short_sha}): {summary['overall_status']}")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
