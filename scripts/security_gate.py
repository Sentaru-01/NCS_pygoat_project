#!/usr/bin/env python3
"""Security gate: fail (exit 1) when report severities exceed thresholds.

Reads Bandit, pip-audit and Trivy JSON reports (format auto-detected),
counts findings by severity and compares with configurable maxima.
Intended as the blocking step in CI after DefectDojo upload.

Examples:
  python scripts/security_gate.py reports/bandit-app.json reports/pip-audit-app.json
  python scripts/security_gate.py reports/trivy-image.json --max-critical 0 --max-high 0
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


def count_bandit(data: dict) -> Counter:
    return Counter((r.get("issue_severity") or "MEDIUM").upper() for r in data.get("results", []))


def count_pip_audit(data, pip_severity: str) -> Counter:
    deps = data.get("dependencies", []) if isinstance(data, dict) else data
    n = sum(len(d.get("vulns") or []) for d in deps)
    return Counter({pip_severity.upper(): n}) if n else Counter()


def count_trivy(data: dict) -> Counter:
    counts: Counter = Counter()
    for result in data.get("Results") or []:
        for vuln in result.get("Vulnerabilities") or []:
            counts[(vuln.get("Severity") or "MEDIUM").upper()] += 1
    return counts


def count_report(path: Path, pip_severity: str) -> Counter:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict) and "results" in data and "generated_at" in data:
        return count_bandit(data)
    if isinstance(data, dict) and "Results" in data:
        return count_trivy(data)
    if (isinstance(data, dict) and "dependencies" in data) or isinstance(data, list):
        return count_pip_audit(data, pip_severity)
    raise ValueError(f"{path}: unrecognised report format (not Bandit/pip-audit/Trivy JSON)")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reports", nargs="+", help="Bandit / pip-audit / Trivy JSON reports")
    p.add_argument("--max-critical", type=int, default=0)
    p.add_argument("--max-high", type=int, default=0)
    p.add_argument("--max-medium", type=int, default=-1, help="-1 = unlimited (team policy: MEDIUM does not block; see docs/ARCHITECTURE.md)")
    p.add_argument("--max-low", type=int, default=-1, help="-1 = unlimited")
    p.add_argument("--pip-severity", default="MEDIUM",
                   help="Severity assumed for pip-audit findings (DefectDojo parser uses Medium; "
                        "pip-audit itself reports no severity). Use HIGH to gate harder on SCA.")
    args = p.parse_args(argv)

    totals: Counter = Counter()
    for name in args.reports:
        path = Path(name)
        try:
            counts = count_report(path, args.pip_severity)
        except Exception as exc:  # missing/corrupt report must not silently pass
            print(f"SECURITY GATE ERROR: {exc}", file=sys.stderr)
            return 2
        totals.update(counts)
        print(f"{path.name}: " + ", ".join(f"{s}={counts.get(s, 0)}" for s in SEVERITIES))

    limits = {"CRITICAL": args.max_critical, "HIGH": args.max_high,
              "MEDIUM": args.max_medium, "LOW": args.max_low}
    failures = [f"{s}: {totals.get(s, 0)} > allowed {limits[s]}"
                for s in SEVERITIES if limits[s] >= 0 and totals.get(s, 0) > limits[s]]
    print("TOTAL: " + ", ".join(f"{s}={totals.get(s, 0)}" for s in SEVERITIES))
    if failures:
        print("SECURITY GATE FAILED (build/deploy blocked):")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("SECURITY GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
