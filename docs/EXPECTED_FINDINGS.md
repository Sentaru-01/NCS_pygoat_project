# Expected findings: planted flaws vs actual scanner output

Recorded run: 2026-12-15, Bandit 1.9.4 (`python -m bandit -r app -f json`, all severities),
pip-audit 2.10.1 (`-r app/requirements.txt --format json`), Trivy via `aquasec/trivy:latest`.

## Code flaws in `app/app.py` (SAST surface: Bandit)

| ID | Flaw | Location | Expected Bandit | Actual result |
|---|---|---|---|---|
| VULN-01 | Hardcoded `SECRET_KEY` / passwords | lines 21-22, 116 | B105 LOW | ✅ 3× B105 (lines 21, 22, 116) |
| VULN-02 | Reflected XSS (`return f"<h1>Hello {name}"`) | `index()` | — (Bandit has no XSS rule) | ❌ **false negative** — no finding |
| VULN-03 | SQL injection via `%` formatting | line 41 | B608 MEDIUM | ✅ B608 |
| VULN-04 | Open redirect (`location.href = next`) | `redirect()` | — | ❌ **false negative** |
| VULN-05 | `eval()` on user input | line 56 | B307 MEDIUM | ✅ B307 |
| VULN-06 | Shell injection (`subprocess.getoutput(f"ping … {host}")`) | line 63 | B605 HIGH | ✅ B605 |
| VULN-07 | `subprocess.run(cmd, shell=True)` on user input | line 71 | B602 HIGH | ✅ B602 |
| VULN-08 | `pickle.loads()` on user data | line 79 | B301 MEDIUM (+B403 import LOW) | ✅ B301, B403 |
| VULN-09 | `requests.get(verify=False)` | line 87 | B501 HIGH | ✅ B501 |
| VULN-10 | `random.randint` security token | line 94 | B311 LOW | ✅ B311 |
| VULN-11 | MD5 password hashing | line 101 | B324 HIGH | ✅ B324 |
| VULN-12 | Unsafe XML parsing | line 108 | B314 MEDIUM (+B405 import LOW) | ✅ B314, B405 |
| VULN-13 | Hardcoded password comparison | line 116 | B105 LOW | ✅ (counted in VULN-01) |
| VULN-14 | Flask `debug=True` + bind `0.0.0.0` | line 146 | B201 HIGH, B104 MEDIUM | ✅ B201, B104 |
| — | `import subprocess` | line 12 | B404 LOW | ✅ B404 (import noise, see ANALYSIS) |
| FP-1 | MD5 for a *cache checksum*, not security | line 131 | B324 fires | ✅ B324 — **candidate false positive** |
| FP-2 | Constant-argv `subprocess.run(..., shell=False)` diagnostic | line 140 | B603/B607 LOW may fire | ✅ B603+B607 — **candidate false positive** |

Total Bandit on `app/`: **20 findings — 6 HIGH, 5 MEDIUM, 9 LOW.** All planted
Bandit-detectable flaws were found; the two web-semantic flaws (XSS, open redirect)
were not (expected: Bandit is a pattern-based Python SAST, not a web-flow analyser).

## Dependency flaws (SCA surface: pip-audit) — `app/requirements.txt`

85 vulnerability entries, **48 unique IDs**, **8 packages**: Flask 2.2.3 (4),
Werkzeug 2.2.3 (15), Jinja2 3.1.2 (10), requests 2.25.1 (8), urllib3 1.26.5 (18),
idna 2.10 (4), certifi 2022.12.7 (6), cryptography 41.0.1 (20). pip-audit reports no
severity and lists CVE/GHSA/PYSEC aliases separately — hence entries > unique IDs.
The DefectDojo `pip-audit Scan` parser assigns every finding severity **Medium**;
our gate can instead treat them as HIGH (`--pip-severity HIGH`).

## Container flaws (image surface: Trivy) — `pygoat-devsecops:local`

451 findings (3 CRITICAL, 102 HIGH, 195 MEDIUM, 135 LOW, 16 UNKNOWN): Debian OS
packages from `python:3.11-slim-bookworm` **plus** the same Python CVEs pip-audit
found (Flask/Werkzeug/Jinja2/requests/urllib3/idna/certifi/cryptography).
Overlap is expected and must not be summed naively (see ANALYSIS.md).

## Upstream PyGoat (real-world target)

- Bandit over the whole cloned tree: **130 findings (23 HIGH, 32 MEDIUM, 75 LOW)** —
  PyGoat is a training app, so most are by design; the pipeline surfaces, not judges, them.
- pip-audit over PyGoat `requirements.txt`: **343 entries / 232 unique IDs in 16
  packages** (worst: Django 4.2 ×95 entries, Pillow ×79, Werkzeug ×19).
- Gate tutorial: by default the blocking gate applies to `app/` + image; PyGoat
  findings are uploaded to DefectDojo for tracking. Set the workflow to include
  `reports/*-pygoat.json` in the gate step to block on PyGoat too (it will fail
  until PyGoat's own pins are upgraded).
