# Architecture

```
push / PR
   │
   ▼
GitHub Actions (.github/workflows/security.yml)
   ├─ Bandit ──────► reports/bandit-*.json ──────┐
   ├─ pip-audit ───► reports/pip-audit-*.json ───┤
   ├─ docker build ► Trivy ► reports/trivy-image.json
   │                                   │         │
   │                                   ▼         ▼
   │                            DefectDojo  ◄── REST API v2 /import-scan/
   │                            (one product: PyGoat,
   │                             tests per scanner, dedupe by CVE/rule)
   ▼
security_gate.py  (CRITICAL=0, HIGH=0, MEDIUM tracked not blocking;
                   pip-audit counted as HIGH if --pip-severity HIGH)
   │ pass                          │ fail
   ▼                               ▼
deploy job (needs: scan)     build/deploy BLOCKED (exit 1)
```

Local equivalent: `scripts/run_scans.py` → `scripts/upload_to_defectdojo.py` →
`scripts/security_gate.py` (all stdlib-only Python, Windows/macOS/Linux).

## Components

| Piece | Role | Where |
|---|---|---|
| `app/app.py` + `app/requirements.txt` | Deterministic vulnerable PyGoat-style target | `app/` |
| Upstream OWASP PyGoat | Real training app, second scan target | `target/pygoat/` (cloned, git-ignored) |
| Bandit | SAST on `app/` and PyGoat | `scripts/run_scans.py` |
| pip-audit | SCA on both `requirements.txt` | `scripts/run_scans.py` |
| Trivy (`aquasec/trivy-action` / image) | Container OS+language CVE scan | workflow / `--image` flag |
| DefectDojo | Central tracking: product → engagements (CI runs) → tests (per scanner) | `docker-compose.defectdojo.yml`, `scripts/upload_to_defectdojo.py` |
| Security gate | Thresholds → exit code → blocks deploy job | `scripts/security_gate.py` |
| Fixes | Secure counterparts proving the lifecycle | `examples/fixed_app.py`, `app/requirements-fixed.txt` |

## Decisions & assumptions

- **Container scanner = Trivy**: resolves the assignment's open question (pip-audit
  scans Python packages, not images). Trivy covers OS CVEs + language packages +
  secrets in one JSON format DefectDojo ingests (`Trivy Scan`).
- **DefectDojo via prebuilt images** (`registry.defectdojo.com/...-django/-nginx`)
  instead of building from upstream source — the upstream compose needs a source
  checkout for nginx; images-only keeps this repo self-contained. Local/demo use
  only; change `DD_SECRET_KEY` etc. before any real deployment.
- **Gate scope**: blocking gate on `app/` + image by default. PyGoat is
  intentionally vulnerable, so its findings are uploaded for tracking; including
  `reports/*-pygoat.json` in the gate step is a one-line change.
- **pip-audit severity**: pip-audit assigns none; DefectDojo's parser uses Medium.
  Our gate exposes `--pip-severity` so SCA can block like HIGH when required.
- **Upload is best-effort in CI** (`|| true`, skipped unless repo vars/secrets set):
  the gate must not depend on a dashboard being reachable, and forks shouldn't fail.
- **No Docker Hub push** is configured; add a registry login step after the gate
  in `deploy` if a public image link is required for submission.
