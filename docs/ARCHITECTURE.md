# Architecture

The workflow scans two targets: upstream PyGoat and the training app. After it uploads six validated reports, the security gate and DefectDojo import take separate paths.

```mermaid
flowchart TD
    Start["Push to main or demo, pull request, or manual run"]
    Start --> Scan["Scan both targets with Bandit, pip-audit and Trivy"]
    Scan --> Reports["Six validated JSON reports"]

    subgraph GatePath["1. Decide whether the training image can ship"]
        Gate{"Training app and image<br/>meet the severity thresholds?"}
        Gate -->|Pass| Smoke["Smoke-test the scanned image"]
        Gate -->|Fail| ScanFailed["Scan job fails"]
        Smoke -->|Fail| ScanFailed
    end

    subgraph TrackingPath["2. Track findings for both targets"]
        Demo{"Push to demo or manual run<br/>on demo with import enabled?"}
        Demo -->|Yes| Import["Reimport all six reports into the same Tests"]
        Demo -->|No| Skip["Import skipped"]
        Import -->|Fail| TrackFailed["Track job fails"]
    end

    Reports -->|"Training app reports"| Gate
    Reports -->|"All six reports"| Demo
    Smoke -->|Pass| Release["Publish only on a push to demo<br/>Both scan and track must succeed"]
    Import -->|Success| Release
    Release --> Hub["Docker Hub: publish the verified image"]
```

A failed gate blocks publication. On an eligible `demo` run, DefectDojo can still receive the reports so reviewers can see what failed the gate. A passing gate on `main` or on a pull request verifies the image without publishing it.

- **Targets.** The pipeline runs Bandit on Python source, pip-audit against Python dependency metadata and Trivy against the saved image archives. The upstream commit and scanner versions are pinned. The workflow records the Trivy database metadata with the reports.
- **Tracking.** One DefectDojo product has two engagements. `demo` is upstream, `demo-app` is the synthetic target. Stable titles give each scanner one Test per target. Reimport closes findings absent from the newer report within that Test. The workflow supplies build, branch and commit metadata.
- **Gate.** The policy allows zero CRITICAL and zero HIGH entries in the training app scope. pip-audit results count as HIGH for the gate. MEDIUM, LOW and UNKNOWN remain visible for triage. Upstream PyGoat provides tracking evidence independently of the synthetic gate.
- **Release.** After a passing gate, the scan job checks the image's OCI revision and smoke-tests it in an isolated container. The health endpoint must return the run's source SHA. On a push to `demo`, the verified image becomes a release artifact. The publishing job loads that exact artifact and verifies the Docker image ID. The image is tagged with that SHA on Docker Hub, and the registry digest is captured in the run summary.
- **Trust boundaries.** PRs can run the scan job without deployment secrets. DefectDojo and Docker Hub credentials are limited to jobs using the protected `demo` environment. Dojo uses verified HTTPS from the hosted runner. The local Compose endpoints bind to loopback. The intentionally vulnerable baseline remains a training target.
