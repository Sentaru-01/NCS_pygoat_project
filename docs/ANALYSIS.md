# Analysis: false positives, false negatives, tool comparison

## False positives / noise (Bandit)

| Candidate | Why it is (probably) not exploitable | Mitigation |
|---|---|---|
| B403/B404/B405 (LOW) on `import pickle/subprocess/xml` | Import-only informational warnings; the *use* sites are the real findings (B301/B602/B314) | Triage in DefectDojo; severity LOW keeps them out of the blocking gate |
| FP-1: B324 on `hashlib.md5()` cache checksum (app.py:131) | Digest is a cache key, never stored/compared as a credential | `# noqa` is **not** used silently — documented here; in prod, rename/comment and suppress consciously |
| FP-2: B603/B607 on constant-argv diagnostic (app.py:140) | `shell=False`, fixed `["echo", name]`, timeout set | Same subprocess-hardening pattern as the fix in `examples/fixed_app.py` |
| B104 `0.0.0.0` bind (MEDIUM) | Behind Docker port publishing on a training host; still wrong for a public deploy | Bind `127.0.0.1` or rely on container network policy; documented residual in the fixed example |

Net: 3 of 20 Bandit findings on `app/` are import-level noise; 2 are deliberate
FP candidates. Effective true-positive rate ≈ 15/20 before triage.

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
| Finds | Dangerous APIs & patterns (eval, shell=True, pickle, weak crypto, hardcoded secrets, debug mode) | Known CVEs in pinned Python packages | CVEs in OS packages **and** Python packages inside the image; secret scanning |
| Severity | HIGH/MEDIUM/LOW per rule | **none** (DefectDojo parser → Medium) | CRITICAL/HIGH/MEDIUM/LOW/UNKNOWN per vendor |
| app findings | 20 | 85 entries / 48 unique IDs / 8 pkgs | 451 on the image (incl. OS) |
| Blind spots | XSS, open redirect, authz logic, argument injection | Code flaws; runtime-only reachability | Source patterns; double-counts SCA CVEs |
| Overlap | — | Subset of Trivy's image findings | Superset of pip-audit for the built image |

Key insight for the report: **the three tools are complements, not substitutes.**
Zero overlap between Bandit and pip-audit on `app/` (code vs dependencies), while
Trivy re-reports pip-audit's CVEs from inside the image — summing all three into one
gate number (91 HIGH for app+deps alone) double-counts. The gate therefore fails on
**any** tool exceeding its threshold, and DefectDojo deduplicates by CVE/tool ID on
the single dashboard. Counting caveat: pip-audit/Trivy counts inflate via
CVE↔GHSA↔PYSEC aliases (85 entries = 48 unique IDs on our app).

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
   Verified end-to-end locally: 556 findings imported (20+85+451), and re-importing the
   fixed reports closed exactly the 105 removed findings (see LIFECYCLE.md §5).
