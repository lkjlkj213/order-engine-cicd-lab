"""Notification stage builder for Slack/Telegram/GitHub summary alerts."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"


def build_notification(
    stages: dict[str, str],
    commit: str,
    branch: str,
) -> dict:
    """Create a structured webhook-compatible notification payload."""
    failed_stages = [name for name, status in stages.items() if status == "failure"]
    overall_status = "FAILED" if failed_stages else "SUCCESS"
    emoji = "[FAIL]" if failed_stages else "[OK]"

    summary_lines = [
        f"{emoji} CI/CD Pipeline {overall_status} on `{branch}` ({commit[:7]})",
        *(f"- {name}: {status}" for name, status in stages.items()),
    ]
    text_body = "\n".join(summary_lines)

    return {
        "channel": "ci-cd-alerts",
        "overall_status": overall_status,
        "branch": branch,
        "commit": commit,
        "failed_stages": failed_stages,
        "stages": stages,
        "text": text_body,
        "telegram_payload": {
            "parse_mode": "Markdown",
            "text": text_body,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    """CLI entrypoint for building notification artifact."""
    parser = argparse.ArgumentParser(description="Build CI/CD pipeline notification payload.")
    parser.add_argument("--build", required=True)
    parser.add_argument("--test", required=True)
    parser.add_argument("--analysis", required=True)
    parser.add_argument("--quality-gate", required=True)
    parser.add_argument("--deploy", required=True)
    parser.add_argument("--commit", default="local")
    parser.add_argument("--branch", default="main")
    args = parser.parse_args()

    stages = {
        "Git & Build": args.build,
        "Test & Coverage": args.test,
        "Static Analysis": args.analysis,
        "Quality Gate": args.quality_gate,
        "Deploy": args.deploy,
    }
    payload = build_notification(stages, args.commit, args.branch)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS_DIR / "notification-payload.json").write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )
    print(payload["text"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
