# Network and Cyber Security project report

## Automated Vulnerability Scanning and Tracking for PyGoat

**Team:** Tikhon Makeev, Nikita Vasilev and Kamil Khusnutdinov. The team must confirm the individual contribution paragraph before submitting. [Approved team and project, CS-02 row 3](https://docs.google.com/spreadsheets/d/1Kmhcqtf3FOhfIy0hdVDqG2cJ9Dl25FFyEsiQW2PZawM/edit#gid=1092363981&range=G3)

## 1. Goal and tasks

We built a pipeline to compare complementary vulnerability scanners, centralize their findings and prevent publication of a training image above the configured severity limits. The experiment has two targets: a pinned commit of upstream OWASP PyGoat and a synthetic Flask application with documented, intentionally vulnerable source and dependencies. The second target lets us verify that individual findings change state after a controlled remediation commit.

## 2. Method and infrastructure

GitHub Actions runs Bandit over both source trees, uses pip-audit to inspect Python dependencies and scans the two built image archives with Trivy. Docker Compose provides the local DefectDojo environment. The reports are validated, archived with scanner versions and sent through DefectDojo REST. Its `demo` and `demo-app` engagements keep upstream results and the controlled experiment distinct. Reimport into stable Tests preserves their history.

The release gate allows zero CRITICAL and zero HIGH results in the synthetic app scope. The policy treats pip-audit advisory entries as HIGH. MEDIUM, LOW and UNKNOWN results remain available for triage. The pipeline uses a protected `demo` environment for imports and publication. After a successful gate, the workflow smoke-tests the scanned image and its versioned health endpoint. The release job verifies the artifact identity before an authorized registry push. [Architecture](ARCHITECTURE.md) · [Workflow](../.github/workflows/security.yml)

## 3. Development and PoC results

| Scope and state | Bandit | pip-audit | Trivy |
|---|---:|---:|---:|
| Upstream PyGoat at the pinned revision | 130 | 299 | 717 |
| Synthetic baseline, active in DefectDojo | 20 | 85 | 483 |
| Synthetic after remediation, active in DefectDojo | 4 | 0 | 0 |
| Synthetic baseline records mitigated after reimport | 20 | 85 | 483 |

The baseline scan and archive steps passed. The baseline gate failed with 3 CRITICAL and 193 HIGH entries. The corrected revision passed the same gate with 0 CRITICAL and 0 HIGH. Four Bandit findings remained, one MEDIUM and three LOW. The team replayed the actual GitHub artifacts into local DefectDojo and verified the results in the same three Tests. [Baseline run](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49568469632) · [Fixed run](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49568669018) · [Acceptance evidence](DEMO_TESTS.md)

## 4. Difficulties and skills acquired

Static checks flag code patterns without full context. For example, a hash used only as a cache key can be flagged even though the code does not rely on it for security. The training sample also illustrates classes of issues missed by the selected static rules, including logic and taint-dependent behavior. These results call for triage of individual findings.

Package and image scans overlap, but Trivy also sees operating-system packages. In the baseline, 81 of 85 pip-audit records matched a Python Trivy finding through package name and an advisory ID or alias. We learned to track tool and advisory database versions, distinguish implementation issues from scanner limitations, handle repeat imports and promote the exact image that passed the gate. [Scanner comparison and limitations](ANALYSIS.md)

## 5. Conclusion and submission evidence

The proof of concept demonstrates automatic scanning, a failing and a passing gate, and the change from active to mitigated after REST reimport. A passing gate represents the stated policy and the scanner data at the time of the run. Residual findings still require review.

Before submission, attach the recorded PoC link and the Docker Hub link with its image digest, add the run URLs for the owner's two configured `demo` executions, and complete the individual contributions. [Application repository](https://github.com/Sentaru-01/NCS_pygoat_project) · [Owner setup and replay](LIFECYCLE.md)
