#!/usr/bin/env python3
"""Clone upstream OWASP PyGoat into target/pygoat (git-ignored), pinned by SHA.

Upstream: https://github.com/adeyosemanputra/pygoat (OWASP/www-project-pygoat is
only the website). PYGOAT_REF is the exact commit audited for the demo
(2026-12-15); bump deliberately, then re-run the scans. Re-running is a no-op
if the pinned checkout is already present.
"""
import subprocess
import sys
from pathlib import Path

URL = "https://github.com/adeyosemanputra/pygoat.git"
PYGOAT_REF = "2aa4cc14f251e4a780e94e200aed6b36a5b15c21"
DEST = Path(__file__).resolve().parent.parent / "target" / "pygoat"


def run(cmd: list[str]) -> int:
    print("+", " ".join(cmd))
    return subprocess.run(cmd).returncode


def main() -> int:
    if (DEST / "manage.py").is_file():
        head = subprocess.run(["git", "-C", str(DEST), "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
        if head == PYGOAT_REF:
            print(f"PyGoat @{PYGOAT_REF[:12]} already present at {DEST}")
            return 0
        print(f"PyGoat present at {head[:12]}, fetching pinned {PYGOAT_REF[:12]}")
        rc = run(["git", "-C", str(DEST), "fetch", "--depth", "1", "origin", PYGOAT_REF])
        return rc or run(["git", "-C", str(DEST), "checkout", "--detach", PYGOAT_REF])
    DEST.parent.mkdir(exist_ok=True)
    rc = run(["git", "clone", "--depth", "1", "--no-checkout", URL, str(DEST)])
    if rc:
        return rc
    rc = run(["git", "-C", str(DEST), "fetch", "--depth", "1", "origin", PYGOAT_REF])
    return rc or run(["git", "-C", str(DEST), "checkout", "--detach", PYGOAT_REF])


if __name__ == "__main__":
    sys.exit(main())
