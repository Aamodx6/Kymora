# tools/ — maintainer and CI scripts

Scripts only — no packages, no vendored code. Run from the repo root
(`python tools/<script>.py`); several require the built wheel installed
(`pip install target/wheels/kymora-*.whl` after `maturin build --release`).

| Script | Purpose |
|---|---|
| `check_docs_links.py` | Validate internal Markdown links and anchors across `docs/` and `README.md`. |
| `check_perf_instructions.py` | Instruction-count regression gate comparing base vs head under callgrind. |
| `check_repo_hygiene.py` | Repository hygiene gate (root layout, forbidden outputs, file sizes, denylist). |
| `check_snippets.py` | Execute every `python` snippet in `README.md` + `docs/*.md` (stdlib only). |
| `check_versions.py` | Verify version strings agree across `Cargo.toml`, `pyproject.toml`, `CITATION.cff`, and docs. |
| `ci_gate.py` | Evaluate the CI `needs` context JSON for the `ci-gate` job. |
| `gen_feature_docs.py` | Generate `docs/features.md` from the built library. |
| `gen_quickstart_notebook.py` | Generate `examples/notebooks/00_quickstart.ipynb`. |
| `perf_gate.py` | Performance regression gate for the `core33` hot path. |
| `streaming_report.py` | Build the streaming benchmark report artifact. |
| `validation_report.py` | Generate the reference-validation report (max abs error per feature). |
| `verify_clean_install.py` | Clean-environment wheel verification gate (used by `wheels.yml`). |
| `verify_live_site.py` | Audit rendered docs and landing pages against deprecated numbers/claims. |
| `verify_release.py` | Cross-platform post-release & distribution asset verification. |
