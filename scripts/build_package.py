"""Build Stage script: verifies dependencies, compiles bytecode, and packages release."""

import argparse
import compileall
import hashlib
import json
import os
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
TESTS_DIR = ROOT / "tests"
DIST_DIR = ROOT / "artifacts" / "dist"


def verify_dependencies() -> None:
    """Verify installed Python packages have consistent dependencies."""
    result = subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Dependency check failed:\n{result.stdout}\n{result.stderr}")


def compile_sources() -> int:
    """Compile all source and test files to bytecode to catch syntax errors."""
    ok_src = compileall.compile_dir(SRC_DIR, force=True, quiet=1)
    ok_tests = compileall.compile_dir(TESTS_DIR, force=True, quiet=1)
    if not (ok_src and ok_tests):
        raise RuntimeError("Bytecode compilation failed.")
    return sum(1 for _ in SRC_DIR.rglob("*.py")) + sum(1 for _ in TESTS_DIR.rglob("*.py"))


def verify_package_import() -> str:
    """Verify that the order_engine package imports cleanly."""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(SRC_DIR)
    result = subprocess.run(
        [sys.executable, "-c", "import order_engine; print(order_engine.__version__)"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Package smoke import failed:\n{result.stderr}")
    return result.stdout.strip()


def create_release_archive(version: str) -> tuple[Path, Path, str]:
    """Create a reproducible tar.gz source distribution archive and SHA-256 checksum."""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    archive_name = f"order_engine-{version}.tar.gz"
    archive_path = DIST_DIR / archive_name

    include_paths = [
        ROOT / "src",
        ROOT / "pyproject.toml",
        ROOT / "requirements.txt",
        ROOT / "README.md",
    ]

    with tarfile.open(archive_path, "w:gz") as tar:
        for path in include_paths:
            tar.add(
                path,
                arcname=path.relative_to(ROOT),
                filter=lambda ti: None if "__pycache__" in ti.name else ti,
            )

    sha256 = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    checksum_path = DIST_DIR / f"{archive_name}.sha256"
    checksum_path.write_text(f"{sha256}  {archive_name}\n", encoding="utf-8")
    return archive_path, checksum_path, sha256


def main() -> int:
    """Execute Build Stage steps and write build metadata."""
    parser = argparse.ArgumentParser(description="Build Stage verifier and packager.")
    parser.add_argument("--version", default="1.0.0", help="Release version or commit short SHA.")
    args = parser.parse_args()

    verify_dependencies()
    compiled_count = compile_sources()
    pkg_version = verify_package_import()
    archive_path, checksum_path, sha256 = create_release_archive(args.version)

    manifest = {
        "stage": "build",
        "status": "PASSED",
        "package_version": pkg_version,
        "build_tag": args.version,
        "compiled_files": compiled_count,
        "artifact": archive_path.name,
        "checksum_file": checksum_path.name,
        "sha256": sha256,
        "size_bytes": archive_path.stat().st_size,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    (DIST_DIR / "build-manifest.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
