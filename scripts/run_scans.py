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
import tempfile
from pathlib import Path

from security_gate import count_report

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
TRIVY_IMAGE = "aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"


def run(cmd: list[str], label: str, out: Path, allowed: tuple[int, ...]) -> None:
    print(f"\n=== {label} ===\n$ {' '.join(cmd)}")
    out.unlink(missing_ok=True)
    try:
        rc = subprocess.run(cmd, cwd=ROOT).returncode
        if rc not in allowed or not out.is_file() or not out.stat().st_size:
            raise RuntimeError(f"{label}: scanner exit={rc} or no fresh report at {out}")
        count_report(out, "MEDIUM")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError):
        out.unlink(missing_ok=True)
        raise
    print(f"[{label}] exit={rc}")


def bandit(target: Path, out: Path) -> None:
    run([sys.executable, "-m", "bandit", "-r", str(target), "-f", "json", "-o", str(out)],
        f"Bandit: {target.name}", out, (0, 1))


def pip_audit(req: Path, out: Path) -> None:
    run([sys.executable, "-m", "pip_audit", "--strict", "-r", str(req), "--format", "json", "--output", str(out)],
        f"pip-audit: {req.name}", out, (0, 1))


def trivy_image(image: str, out: Path) -> None:
    if shutil.which("trivy"):
        run(["trivy", "image", "--scanners", "vuln", "--format", "json", "--output", str(out), image], "Trivy (binary)", out, (0,))
    elif shutil.which("docker"):
        out.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(dir=REPORTS) as tmp:
            archive = Path(tmp) / "image.tar"
            subprocess.run(["docker", "save", "-o", str(archive), image], cwd=ROOT, check=True)
            run(["docker", "run", "--rm", "-v", f"{REPORTS}:/reports",
                 TRIVY_IMAGE, "image", "--scanners", "vuln", "--format", "json",
                 "--input", f"/reports/{archive.parent.name}/{archive.name}",
                 "--output", f"/reports/{out.name}"], "Trivy (docker)", out, (0,))
    else:
        out.unlink(missing_ok=True)
        raise RuntimeError("Trivy requested, but neither trivy nor docker was found")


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
    if args.include_pygoat:
        req = pygoat / "requirements.txt"
        if not (pygoat / "manage.py").is_file() or not req.is_file():
            raise RuntimeError("PyGoat checkout is incomplete; run scripts/clone_pygoat.py")
        bandit(pygoat, REPORTS / "bandit-pygoat.json")
        pip_audit(req, REPORTS / "pip-audit-pygoat.json")

    if args.fixed:
        bandit(ROOT / "examples" / "fixed_app.py", REPORTS / "bandit-fixed.json")
        pip_audit(ROOT / "app" / "requirements-fixed.txt", REPORTS / "pip-audit-fixed.json")

    if args.image:
        trivy_image(args.image, REPORTS / "trivy-image.json")

    print(f"\nReports written to {REPORTS}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"SCAN ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
