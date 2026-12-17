# Automated Vulnerability Scanning and Tracking for PyGoat

This Network and Cyber Security project scans pinned upstream OWASP PyGoat and a deliberately vulnerable Flask training app. GitHub Actions runs Bandit, pip-audit and Trivy. DefectDojo tracks the results by target and scanner.

## Run locally

Requires Git, Python 3.12 and Docker with the Compose plugin. The training app is bound to loopback in Compose.

```bash
python -m pip install bandit==1.9.4 pip-audit==2.10.1
python scripts/clone_pygoat.py
docker build -t pygoat-devsecops:local .
python scripts/run_scans.py --include-pygoat --image pygoat-devsecops:local
python -m unittest discover -s tests -v
docker compose -f docker-compose.defectdojo.yml up -d
```

Set `DOJO_URL` and `DOJO_API_TOKEN` in the shell. Upload the training app reports to the same named Tests for each revision.

```bash
python scripts/upload_to_defectdojo.py --track-by-name --engagement-name demo-app \
  reports/bandit-app.json reports/pip-audit-app.json reports/trivy-image.json
python scripts/security_gate.py --pip-severity HIGH \
  reports/bandit-app.json reports/pip-audit-app.json reports/trivy-image.json
```

Use the [lifecycle runbook](docs/LIFECYCLE.md) for all six reports and the order of the two demo commits. The app's `/healthz` returns JSON with `status` and `version`. GitHub Actions sets the version to the commit SHA. A local image can receive the same value as the `APP_VERSION` build argument.

## Evidence

| Check | Result |
|---|---|
| Baseline on GitHub Actions | All six reports produced. The training app scope had 3 CRITICAL and 193 HIGH entries, so the gate failed. |
| Remediated revision on GitHub Actions | 0 CRITICAL and 0 HIGH. The gate passed with 1 MEDIUM and 3 LOW. |
| Local DefectDojo replay of the GitHub JSON | The same three Tests show Bandit 20 → 4, pip-audit 85 → 0 and Trivy 483 → 0 active findings. DefectDojo retained 20, 85 and 483 mitigated findings. |

[Baseline run](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49568469632) · [Remediated run](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49568669018) · [Acceptance checks and remaining evidence](docs/DEMO_TESTS.md)

## Architecture and analysis

- [Workflow and security decisions](docs/ARCHITECTURE.md)
- [Planted flaws and scanner coverage](docs/EXPECTED_FINDINGS.md)
- [Noise, missed findings and comparison](docs/ANALYSIS.md)
- [Deploying the demo environment and replaying the lifecycle](docs/LIFECYCLE.md)

- [Project report draft and submission evidence](docs/PROJECT_REPORT.md)
