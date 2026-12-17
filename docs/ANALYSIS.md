# Analysis: false positives, false negatives, tool comparison

## False positives / noise (Bandit)

| Candidate | Why it is (probably) not exploitable | Mitigation |
|---|---|---|
| B403/B404/B405 (LOW) on `import pickle/subprocess/xml` | Import-only informational warnings; the *use* sites are the real findings (B301/B602/B314) | Triage in DefectDojo; severity LOW keeps them out of the blocking gate |
| FP-1: B324 on `hashlib.md5()` cache checksum (app.py:131) | Digest is a cache key, never stored/compared as a credential | `# noqa` is **not** used silently — documented here; in prod, rename/comment and suppress consciously |
| FP-2: B603/B607 on constant-argv diagnostic (app.py:140) | `shell=False`, fixed `["echo", name]`, timeout set | Same subprocess-hardening pattern as the fix in `examples/fixed_app.py` |
| B104 `0.0.0.0` bind (MEDIUM) | Behind Docker port publishing on a training host; still wrong for a public deploy | Bind `127.0.0.1` or rely on container network policy; documented residual in the fixed example |

The baseline has 20 Bandit records. Three flag imports and two examples
illustrate candidate false positives in context. The constant-argument example
can produce two separate rule records. These observations are qualitative
triage and do not establish precision or recall.

## False negatives (what the tools missed)

| Missed flaw | Why |
|---|---|
| Reflected XSS (`index()`, VULN-02) | Bandit does not track taint into HTTP responses |
| Open redirect (`redirect()`, VULN-04) | No rule for `Location`/JS redirect sinks |
| Argument injection in the *fixed* `ping` (host starting with `-`) | Bandit sees `shell=False` and stops; needs allowlist validation / `--` |

These are exactly the classes a DAST or a taint-tracking SAST (e.g. Semgrep/CodeQL
rules) would be needed for — noted as future work, not hidden.

## Tool comparison (same target, different surfaces)

| | Bandit (SAST) | pip-audit (SCA) | Trivy (container) |
|---|---|---|---|
| Input | Python source (`app/`, PyGoat tree) | `requirements.txt` / environment | Built Docker image (OS + language pkgs) |
| Finds | Dangerous APIs & patterns (eval, shell=True, pickle, weak crypto, hardcoded secrets, debug mode) | Known CVEs in pinned Python packages | Known vulnerabilities in OS and language packages inside the built image |
| Severity | HIGH/MEDIUM/LOW per rule | **none** (DefectDojo parser → Medium) | CRITICAL/HIGH/MEDIUM/LOW/UNKNOWN per vendor |
| app findings | 20 | 85 entries / 48 unique IDs / 8 pkgs | 483 on the GitHub Actions image (428 OS and 55 Python) |
| Blind spots | XSS, open redirect, authz logic, argument injection | Code flaws; runtime-only reachability | Source patterns; double-counts SCA CVEs |
| Overlap | — | 81 of 85 rows match a Trivy package/advisory or alias | Includes separate OS coverage |

Matching took place on the baseline artifacts by lowercased package name and
advisory ID, including pip-audit aliases. 81 of 85 pip-audit rows match a Trivy
language finding. The four unmatched rows remain unclassified by this join.
Counts vary with the two advisory databases, package metadata and aliases.
The gate uses report severity entries and the configured thresholds. It does
not interpret that count as the number of unique vulnerabilities.

[Baseline reports](https://github.com/Sentaru-01/NCS_pygoat_project/actions/runs/49568469632)

## Difficulties encountered (real, from the build)

1. `pip-audit -r` performs a pip dry-run resolution: conflicting pins
   (`requests==2.25.1` + `idna==3.4`) abort the audit entirely → fixed by pinning `idna==2.10`.
2. Bandit's `-ll` flag silently drops LOW findings from the JSON `results` →
   removed; LOW is handled by the gate threshold instead.
3. pip-audit stdout mixes the human summary with JSON on some versions → always use `--output file.json`.
4. "Fixed" pins age: versions that were clean when chosen (Flask 3.1.0, cryptography 44)
   accumulated advisories within a year → `requirements-fixed.txt` uses the then-latest
   pins and must be refreshed before each demo (`pip-audit` itself tells you the fix versions).
5. Upstream PyGoat moved (`OWASP/PyGoat` 404 → `adeyosemanputra/pygoat`) → clone URL lives in one script.
6. DefectDojo auto-create needs `product_type_name` in the import payload, otherwise
   HTTP 400 ("Product … does not exist and no product_type_name provided") — now sent
   by `upload_to_defectdojo.py` (`DEFECTDOJO_PRODUCT_TYPE_NAME`, default `Security Scans`).
   The later replay verified closure for all three reports in the same Tests. See [acceptance checks](DEMO_TESTS.md).
