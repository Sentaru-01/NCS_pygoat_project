# Architecture

GitHub Actions builds the upstream PyGoat and training app images and runs Bandit, pip-audit and Trivy for both targets. The two paths below start when all six reports have been validated and uploaded.

```mermaid
flowchart LR
    Reports["Six validated<br/>JSON reports"]
    Reports -->|"Training app only"| Gate{"Security gate<br/>for the training app"}
    Gate -->|Pass| Smoke["Smoke-test<br/>the scanned image"]
    Gate -->|Fail| Block["Block publication"]
    Reports -->|"Both targets"| Demo{"DefectDojo import<br/>enabled for this run?"}
    Demo -->|Yes| Import["Reimport into<br/>the same Tests"]
    Demo -->|No| Skip["Skip import"]
    Smoke -->|Success| Publish["Publish to Docker Hub<br/>Only on a push to demo<br/>Both jobs must succeed"]
    Import -->|Success| Publish
```

DefectDojo import runs on a push to `demo` or a manual run on `demo` with import enabled. It can still receive reports after a failed gate. Publication requires a push to `demo`, a passing gate and smoke test, and a successful import. Failure or skip in either path prevents publication.

- **Targets.** The pipeline runs Bandit on Python source, pip-audit against Python dependency metadata and Trivy against the saved image archives. The upstream commit and scanner versions are pinned. The workflow records the Trivy database metadata with the reports.
- **Tracking.** One DefectDojo product has two engagements. `demo` is upstream, `demo-app` is the synthetic target. Stable titles give each scanner one Test per target. Reimport closes findings absent from the newer report within that Test. The workflow supplies build, branch and commit metadata.
- **Gate.** The policy allows zero CRITICAL and zero HIGH entries in the training app scope. pip-audit results count as HIGH for the gate. MEDIUM, LOW and UNKNOWN remain visible for triage. Upstream PyGoat provides tracking evidence independently of the synthetic gate.
- **Release.** After a passing gate, the scan job checks the image's OCI revision and smoke-tests it in an isolated container. The health endpoint must return the run's source SHA. On a push to `demo`, the verified image becomes a release artifact. The publishing job loads that exact artifact and verifies the Docker image ID. The image is tagged with that SHA on Docker Hub, and the registry digest is captured in the run summary.
- **Trust boundaries.** PRs can run the scan job without deployment secrets. DefectDojo and Docker Hub credentials are limited to jobs using the protected `demo` environment. Dojo uses verified HTTPS from the hosted runner. The local Compose endpoints bind to loopback. The intentionally vulnerable baseline remains a training target.
