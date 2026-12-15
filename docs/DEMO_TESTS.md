# Demo environment & CI/CD tests (teammate checklist execution)

Executed locally 2026-12-15 against `NCS_pygoat_project` following
`PROJECT_DEMO_ENV_AND_CICD.md` steps 1–8. Status: ✅ verified locally ·
◐ partial · ❌ not done (needs GitHub push/secrets — see end).

## What was changed to match the plan

- **Upload flow**: first report per scanner → `import-scan` (Test id stored in
  `reports/dojo-tests.json`); later reports → `reimport-scan` to the **same Test**
  with `close_old_findings=true` (`scripts/upload_to_defectdojo.py --test-ids` /
  state file, scope-aware: `app` vs `pygoat` analyses keep separate Tests).
- **Engagements**: `demo` = upstream PyGoat scope (Tests 9/10/11),
  `demo-app` = synthetic lifecycle scope (Tests 12/13/14). Mixing both scopes in
  one engagement triggered cross-test CVE deduplication (Trivy app 451→13 active,
  observed) — hence separate engagements.
- **Product** name is `PyGoat` (teammate spec), product type `Security Scans`.
- **CI security split**: PRs run scans+gate with **no secrets**; import runs only
  on push to trusted `demo` branch (or manual dispatch input) using GitHub
  Environment `demo` secrets `DOJO_API_TOKEN` + vars `DOJO_URL`, `DOJO_TEST_IDS_*`.
  No `pull_request_target`. Actions pinned by SHA (checkout/setup-python/upload-artifact),
  tools pinned (`bandit==1.9.4`, `pip-audit==2.10.1`, `trivy:0.77.0` via pinned Docker image).
- **Gate policy** (repo-level, `.github/workflows/security.yml` env): block
  CRITICAL>0 and HIGH>0 across Bandit/Trivy; pip-audit counts as HIGH so **any**
  advisory blocks; MEDIUM/LOW tracked, not blocking. Publish job `needs: scan`,
  `demo` branch + `demo` environment only, publishes by image digest.
- **Compose hardening**: DefectDojo images pinned by digest (django/nginx/postgres/valkey),
  nginx ports bound to `127.0.0.1`; separate `docker-compose.pygoat.yml` for the
  upstream app on loopback, own network, no DD token / no Docker socket.
- **PyGoat pinned**: clone script checks out commit `2aa4cc14f251…` exactly.

## Checklist results (steps 1–8)

| Step | Test | Result | Evidence |
|---|---|---|---|
| 1 | `docker compose config --quiet` for all three compose files; workflow YAML parses; unit tests | ✅ | all exit 0; `python -m unittest` green (incl. reimport/state tests) |
| 2 | `docker compose pull` (pinned digests); image pulls cached | ✅ | warm pull 5 s; cold pulls recorded during first runs (images ≈12 GB total on host) |
| 3 | DD first `up -d`: initializer, `ps`, logs, browser/API | ✅ | initializer `Exited (0)`; HTTP 200 on `127.0.0.1:18080` (8080 was busy on this host → `DD_PORT=18080`); API answers with token |
| 4 | CI→API route + no-token refusal | ◐ | Local equivalent ✅: POST without token → `403 {"detail":"Authentication credentials were not provided."}`; with token → findings visible. GitHub-hosted runner route ❌ pending push+secrets (no `gh`, nothing pushed yet) |
| 5 | Baseline full import: 3 Tests, red gate, publish skipped | ✅ locally | App scope: Tests 12/13/14 (20 Bandit + 85 pip-audit + 451 Trivy). PyGoat scope: Tests 9/10/11 (130 + 343 + 685). Gate on baseline: **FAIL exit 1** (CRITICAL=3, HIGH=193 incl. Trivy). Publish job is gated by `needs:` in workflow |
| 6 | Fix → rescan same paths/settings → reimport same Tests → gate green | ✅ locally | `bandit-fixed`+`pip-audit-fixed` reimported into Tests 12/13: inactive **20 Bandit + 85 pip-audit**, active residuals 4; Trivy Test 14 untouched (451). Gate on fixed: **PASS exit 0** |
| 7 | Failure modes | ✅ | see below |
| 8 | Rehearsal timings/links | ◐ | Warm: pull 5 s, baseline import 8 s, reimport ~1 s, stack restart→HTTP 200 ≈10 s (+initializer). Cold: PyGoat image build 287 s, Trivy DB download ~1 min. Video/links ❌ (team records) |

### Step 7 failure tests (all behaved as required)

| Scenario | Expected | Actual |
|---|---|---|
| POST import without token | 401/403, nothing imported | ✅ 403 "Authentication credentials were not provided." |
| API unreachable (wrong port) | upload fails visibly, DD state unchanged | ✅ exit 1 `urlopen error … 10061`; counts unchanged |
| Report file missing | upload exit 1; gate exit 2 (technical failure, not pass) | ✅ both |
| Corrupt JSON report | gate exit 2; reimport HTTP 400 and **findings not closed** | ✅ gate 2; reimport-test12 `400 Expecting value…`, Test 12 still 24 total/4 active |
| Duplicate reimport of same fixed report | counts unchanged | ✅ Test 12 stays 24/4 |
| Stack restart (`down` without `-v`, `up -d`) | data persists | ✅ Tests 12/13/14 counts identical after restart; HTTP 200 |

## PyGoat image (CI step, local equivalent)

`docker build target/pygoat` ✅ (287 s cold) → `pygoat-upstream:pinned`;
Trivy 0.77.0: **685 findings (15 CRITICAL, 178 HIGH, 269 MEDIUM, 207 LOW, 16 UNKNOWN)**.
Bandit on upstream tree: 130 (23H/32M/75L); pip-audit: 343 entries/232 unique IDs.
These are tracked in engagement `demo`; the blocking gate applies to the
synthetic `app/` scope (documented narrow policy — upstream PyGoat is
intentionally vulnerable, fixing all its blockers is out of demo scope).

## Remaining GitHub-side steps (need a push — intentionally not done here)

1. Commit and push `main`, create/push trusted `demo` branch.
2. Create GitHub Environment `demo` with secret `DOJO_API_TOKEN` and vars
   `DOJO_URL`, `DOJO_TEST_IDS_APP`, `DOJO_TEST_IDS_PYGOAT` (from
   `reports/dojo-tests.json` of the demo VM, scope groups separated).
3. Decide DD exposure: private route/VPN preferred; otherwise HTTPS reverse proxy
   limited to the import API paths (UI via SSH/VPN) — verify TLS + refusal without token from a GitHub-hosted runner.
4. Enable branch protection: required status check = the `scan` job (name it
   consistently if a separate gate check is preferred).
5. Two demo commits on `demo` (baseline → fixes) through Actions, record both
   run URLs/SHAs, then record the video. Confirm no secrets in artifacts
   (reports contain file paths/snippets only — check `reports/*.json` before upload).
