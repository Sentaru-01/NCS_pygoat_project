# Vulnerability lifecycle

## Owner setup

1. Deploy the DefectDojo Compose stack on the approved demo host and secure its credentials. Provide the hosted runner with an HTTPS route to its REST API. Use a URL with valid TLS and no login redirect.
2. In [repository Environments](https://github.com/Sentaru-01/NCS_pygoat_project/settings/environments), create `demo` and restrict it to the `demo` branch. Set the environment values below. Enter secrets directly in GitHub Settings.
3. For an existing product with pre-created Tests, give the service account only the permissions needed to import into it. Provide exact Test IDs for each scanner and each scope.

| Kind | Name | Value |
|---|---|---|
| Variable | `DOJO_URL` | HTTPS base URL reachable from the GitHub runner |
| Secret | `DOJO_API_TOKEN` | Service account token permitted to import into the demo product |
| Variable | `DOJO_PRODUCT_NAME` | Optional product name, default `PyGoat` |
| Variable | `DOJO_TEST_IDS_APP` | Optional existing IDs in `demo-app`, for example `Bandit Scan=101,pip-audit Scan=102,Trivy Scan=103` |
| Variable | `DOJO_TEST_IDS_PYGOAT` | Optional existing IDs in `demo` using the same format |
| Variable | `DOCKERHUB_IMAGE` | Docker Hub repository in `namespace/name` form |
| Variable | `DOCKERHUB_USERNAME` | Account with access to that repository |
| Secret | `DOCKERHUB_TOKEN` | Registry token authorized to push the image |

## Record the two revisions

1. Push the workflow updates with the vulnerable baseline to `demo`. Wait for the run to finish. Expect the scan gate to fail and the `track` job to succeed. Save the run URL, all six Test IDs and a view of active findings. The publishing job must be skipped on this revision.
2. Push a descendant commit that copies `examples/fixed_app.py` to `app/app.py`, `app/requirements-fixed.txt` to `app/requirements.txt` and `examples/Dockerfile.fixed` to the root `Dockerfile`. Wait until all three jobs pass. Capture the Docker Hub link, digest and source revision from the job summary.
3. Open the same DefectDojo Tests. Compare the baseline and remediation records in **Import History**. In the **Findings** filter, use **Open** and **Closed** to verify the change. Include examples from all three scanners and show upstream Bandit and pip-audit findings in the `demo` engagement.

## Local replay from GitHub Actions artifacts

The baseline and the remediated scan use the same six file names. Unpack each set separately and set `DOJO_URL` and `DOJO_API_TOKEN` in the running shell.

```bash
python scripts/upload_to_defectdojo.py --track-by-name --engagement-name demo \
  reports/bandit-pygoat.json reports/pip-audit-pygoat.json reports/trivy-pygoat-image.json
python scripts/upload_to_defectdojo.py --track-by-name --engagement-name demo-app \
  reports/bandit-app.json reports/pip-audit-app.json reports/trivy-image.json
```

Run the commands for the baseline before running them for the corrected artifacts. Use a dedicated product name for testing when the existing demo history should be preserved. Explicit `--commit-hash`, `--build-id` and `--branch-tag` options can record the source when moving reports manually.

[Verified counts and boundaries](DEMO_TESTS.md)
