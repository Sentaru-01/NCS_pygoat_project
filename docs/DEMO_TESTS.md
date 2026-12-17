# Acceptance checks

Approval is recorded in the [CS-02 project table, row 3](https://docs.google.com/spreadsheets/d/1Kmhcqtf3FOhfIy0hdVDqG2cJ9Dl25FFyEsiQW2PZawM/edit#gid=1092363981&range=G3). The Moodle assignment additionally calls for links to the repository, Docker Hub and the proof-of-concept video. [Moodle assignment](https://moodle.innopolis.university/mod/assign/view.php?id=152813)

| Approval criterion | Evidence |
|---|---|
| Automatic SAST and image scanning when code changes | Push and pull request executions produce Bandit, pip-audit and Trivy reports for both targets. [Baseline](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49568469632) · [PR check](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49944938769) |
| Automated DefectDojo REST upload and tracking | The uploader and persisted Test matching were exercised with real CI artifacts against the local REST API. The hosted `track` job requires the owner-configured environment and HTTPS endpoint. |
| Severity gate | Baseline failed with 3 CRITICAL and 193 HIGH. The corrected image passed with 0 CRITICAL and 0 HIGH. The workflow prevents the release smoke test and publishing when the gate fails. [Remediated run](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49568669018) |
| Intentionally vulnerable test app | Training app, pinned vulnerable dependencies, fixed example and expected findings are included. [Expected findings](EXPECTED_FINDINGS.md) |
| Tool comparison, false positives and missed flaws | [Scanner analysis](ANALYSIS.md) |
| Detect, report, remediate, rescan, verify closed | Verified in the local `PyGoat-CI-Verification` product. Tests 13/14/15 changed from **20 / 85 / 483** active to **4 / 0 / 0**. DefectDojo recorded **20 / 85 / 483** mitigated on the same IDs. |
| Working pipeline and evidence | Hosted scan and gate evidence and local tracking evidence exist. The hosted import and Docker Hub link are pending the two runs on `demo`. [Runbook](LIFECYCLE.md) |

The two reference runs used the same Trivy database revision. Upstream PyGoat recorded 130 Bandit, 299 pip-audit and 717 Trivy finds. DefectDojo keeps these under `demo` and the training app results under `demo-app`.
