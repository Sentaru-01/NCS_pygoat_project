# Automated Vulnerability Scanning and Tracking for PyGoat

This Network and Cyber Security project scans pinned upstream OWASP PyGoat and a deliberately vulnerable Flask training app. GitHub Actions runs Bandit, pip-audit and Trivy. DefectDojo tracks the results by target and scanner.

## Final demonstration

The team repository contains the [baseline scan](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49956700659) and a [successful remediation scan](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49953252965). The latter ran only the scan job. Tracking and publication require a push to the demo branch.

The following end-to-end runs used the team's [demo fork](https://github.com/tikhonmakeev/NCS_pygoat_project/tree/192bb9557fb061fde3e05c21e685d1f953352303) with a configured DefectDojo gateway and Docker Hub credentials.

| Run | Flask and image gate | DefectDojo REST API | Docker Hub |
| --- | --- | --- | --- |
| [Baseline 71c6f9a](https://github.com/tikhonmakeev/NCS_pygoat_project/actions/runs/50022045427) | Failed with 3 Critical and 201 High | Six reports accepted | Skipped |
| [Remediated 192bb95](https://github.com/tikhonmakeev/NCS_pygoat_project/actions/runs/50023113530) | Passed with 0 Critical and 0 High | Six reports accepted | Published |

See the [code changes](https://github.com/tikhonmakeev/NCS_pygoat_project/compare/71c6f9a...192bb95), [REST reimport log](https://github.com/tikhonmakeev/NCS_pygoat_project/actions/runs/50023113530/job/154202350239) and [published image](https://hub.docker.com/r/tikhonmakeev2/ncs-pygoat/tags). The image tag is `192bb9557fb061fde3e05c21e685d1f953352303`.

The recording uses a local DefectDojo instance to replay both sets of CI reports. Match imports by build ID and commit SHA. The first pip-audit import recorded PYSEC-2023-62 against Flask 2.2.3. After the upgrade to 3.1.3, the next import closed the finding. The history remains visible with status Inactive, Mitigated.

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
