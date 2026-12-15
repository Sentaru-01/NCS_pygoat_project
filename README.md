# Automated Vulnerability Scanning and Tracking for PyGoat

Network and Cyber Security project (DevSecOps): **Bandit** (SAST) + **pip-audit** (SCA)
+ **Trivy** (container scan) → **DefectDojo** (tracking, REST API) → **security gate**
in GitHub Actions, on Docker Compose.

Targets: upstream OWASP PyGoat (`adeyosemanputra/pygoat`, cloned into `target/pygoat/`)
and a small deterministic vulnerable app in [`app/`](app/app.py) whose every flaw is
catalogued in [docs/EXPECTED_FINDINGS.md](docs/EXPECTED_FINDINGS.md).

## Quick start

```bash
pip install bandit pip-audit
python scripts/clone_pygoat.py                 # target/pygoat (git-ignored)
python scripts/run_scans.py --include-pygoat --fixed
python scripts/security_gate.py reports/bandit-app.json reports/pip-audit-app.json --pip-severity HIGH  # expect FAIL
python scripts/security_gate.py reports/bandit-fixed.json reports/pip-audit-fixed.json --pip-severity HIGH # expect PASS
python -m unittest discover -s tests -v

docker build -t pygoat-devsecops:local .
docker run -p 5000:5000 pygoat-devsecops:local   # intentionally vulnerable TRAINING app

docker compose -f docker-compose.defectdojo.yml up -d   # http://localhost:8080
python scripts/upload_to_defectdojo.py --dry-run reports/bandit-app.json reports/pip-audit-app.json
DEFECTDOJO_API_KEY=<key from DefectDojo profile> python scripts/upload_to_defectdojo.py \
  reports/bandit-app.json reports/pip-audit-app.json reports/trivy-image.json
```

## Pipeline (GitHub Actions)

[`.github/workflows/security.yml`](.github/workflows/security.yml) runs on push/PR touching
code, `Dockerfile`, compose or itself: Bandit + pip-audit on the app **and** PyGoat →
unit tests → Docker build → Trivy image scan → artifact upload → DefectDojo import
ONLY if `vars.DEFECTDOJO_URL` + `secrets.DEFECTDOJO_API_KEY` are set → security gate
(`CRITICAL=0, HIGH=0, MEDIUM<=10`; pip-audit findings counted as HIGH via
`--pip-severity HIGH`). The `deploy` job `needs: scan`, so a failed gate blocks it.

## Results of the recorded local run (2026-12-15)

| Target | Tool | Findings |
|---|---|---|
| `app/` | Bandit | 20 (6 HIGH, 5 MEDIUM, 9 LOW) — see EXPECTED_FINDINGS |
| `app/requirements.txt` | pip-audit | 85 vuln entries / 48 unique IDs in 8 packages |
| PyGoat (upstream) | Bandit | 130 (23 HIGH, 32 MEDIUM, 75 LOW) |
| PyGoat `requirements.txt` | pip-audit | 343 entries / 232 unique IDs in 16 packages |
| `pygoat-devsecops:local` image | Trivy | 451 (3 CRITICAL, 102 HIGH, 195 MEDIUM, 135 LOW, 16 UNKNOWN) |
| `examples/fixed_app.py` + `requirements-fixed.txt` | Bandit + pip-audit | 4 residual LOW/MEDIUM, **0** pip-audit vulns → gate PASSES |

Numbers depend on the advisory DB date and alias deduplication (pip-audit lists the
same CVE under GHSA/CVE/PYSEC aliases); unique-ID counts are given alongside.

**Verified end-to-end locally (2026-12-15):** DefectDojo imported all three reports
(556 findings = 20+85+451). Re-importing the fixed Bandit/pip-audit reports into the
same engagement closed exactly the 105 removed findings (455 active = 451 Trivy +
4 residuals) — see [docs/LIFECYCLE.md](docs/LIFECYCLE.md) §5.

## Docs

- [docs/EXPECTED_FINDINGS.md](docs/EXPECTED_FINDINGS.md) — every planted flaw, expected tool/severity, detected?
- [docs/ANALYSIS.md](docs/ANALYSIS.md) — false positives, false negatives, tool comparison, limitations
- [docs/LIFECYCLE.md](docs/LIFECYCLE.md) — detect → report → fix → rescan → verify closed, with commands
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — components, data flow, thresholds, assumptions
- [docs/DEMO_TESTS.md](docs/DEMO_TESTS.md) — teammate checklist (steps 1–8) execution results, failure tests, what remains on GitHub side

> ⚠️ `app/app.py` is **intentionally vulnerable training code** (debug on, secrets in
> source, `eval`, shell injection). Never deploy it outside an isolated training network.
