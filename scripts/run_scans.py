#!/usr/bin/env python3
"""Run Bandit + pip-audit (+ optional Trivy) and write JSON reports.

Cross-platform (Windows/macOS/Linux), stdlib only. Scanner exit code 1
means "findings present" and is NOT treated as a runner failure: the
reports are the product, the security gate decides pass/fail.

Examples:
  python scripts/run_scans.py
  python scripts/run_scans.py --include-pygoat --image pygoat-devsecops:local
  python scripts/run_scans.py --fixed   # also scan examples/fixed_app.py + fixed requirements
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"


def run(cmd: list[str], label: str) -> None:
    print(f"\n=== {label} ===\n$ {' '.join(cmd)}")
    rc = subprocess.run(cmd, cwd=ROOT).returncode
    print(f"[{label}] exit={rc} (1 = findings, expected for the vulnerable target)")


def bandit(target: Path, out: Path) -> None:
    run([sys.executable, "-m", "bandit", "-r", str(target), "-f", "json", "-o", str(out)],
        f"Bandit: {target.name}")


def pip_audit(req: Path, out: Path) -> None:
    run([sys.executable, "-m", "pip_audit", "-r", str(req), "--format", "json", "--output", str(out)],
        f"pip-audit: {req.name}")


def trivy_image(image: str, out: Path) -> None:
    if shutil.which("trivy"):
        run(["trivy", "image", "--format", "json", "--output", str(out), image], "Trivy (binary)")
    elif shutil.which("docker"):
        run(["docker", "run", "--rm",
             "-v", "/var/run/docker.sock:/var/run/docker.sock",
             "-v", f"{REPORTS}:/reports",
             "aquasec/trivy:latest", "image", "--format", "json",
             "--output", f"/reports/{out.name}", image], "Trivy (docker)")
    else:
        print("[Trivy] SKIPPED: no trivy binary and no docker found")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--include-pygoat", action="store_true", help="also scan target/pygoat (scripts/clone_pygoat.py first)")
    p.add_argument("--image", help="docker image name for Trivy image scan")
    p.add_argument("--fixed", action="store_true", help="also scan the fixed examples (lifecycle demo)")
    args = p.parse_args(argv)

    REPORTS.mkdir(exist_ok=True)
    bandit(ROOT / "app", REPORTS / "bandit-app.json")
    pip_audit(ROOT / "app" / "requirements.txt", REPORTS / "pip-audit-app.json")

    pygoat = ROOT / "target" / "pygoat"
    if args.include_pygoat and pygoat.is_dir():
        bandit(pygoat, REPORTS / "bandit-pygoat.json")
        req = pygoat / "requirements.txt"
        if req.is_file():
            pip_audit(req, REPORTS / "pip-audit-pygoat.json")
    elif args.include_pygoat:
        print(f"[PyGoat] SKIPPED: {pygoat} not found - run: python scripts/clone_pygoat.py")

    if args.fixed:
        bandit(ROOT / "examples" / "fixed_app.py", REPORTS / "bandit-fixed.json")
        pip_audit(ROOT / "app" / "requirements-fixed.txt", REPORTS / "pip-audit-fixed.json")

    if args.image:
        trivy_image(args.image, REPORTS / "trivy-image.json")

    print(f"\nReports written to {REPORTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
