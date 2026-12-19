# Contributing to kymora

Thanks for looking. This project has a deliberately small surface, so the most
useful contributions are usually correctness work, docs, and platform support
rather than new features — please read [Adding a feature](#adding-a-feature)
before opening a PR that adds one.

## Setup

You need a [Rust toolchain](https://rustup.rs/) and Python 3.10+.

```bash
git clone https://github.com/Kymora-org/Kymora
cd Kymora
python -m venv .venv
. .venv/bin/activate          # .venv\Scripts\activate on Windows
pip install maturin
pip install -e ".[test]"
maturin develop --release
```

Always build with `--release`. A debug build is roughly an order of magnitude
slower, which makes every timing observation meaningless.

## Checks

Run all of these before opening a PR; CI runs the same set.

```bash
pytest tests/                        # Python-visible behaviour
cargo test --no-default-features     # pure-Rust unit tests
cargo fmt --all -- --check
cargo clippy --no-default-features --all-targets -- -D warnings
python tools/validation_report.py  # exits non-zero if a feature drifts
```

`--no-default-features` disables `pyo3/extension-module`, which omits libpython
at link time; a test binary cannot link without it, so `cargo test` needs the
flag.

After editing **any** source in `python/` or `src/`, rebuild and reinstall
before running `pytest` — the interpreter imports the installed package, not
the working tree, so a stale wheel makes tests silently run old code:

```bash
maturin develop --release
```

## CI

Same checks as above, split across workflows so PRs stay fast and releases
stay safe. Docs/landing-only changes run just the docs + hygiene jobs
(job-level path filter in `ci.yml`); code changes run everything.

| Workflow | Trigger | Purpose |
|---|---|---|
| `ci.yml` | push to `main`, PRs, manual | Gating: Rust fmt/clippy/tests, pytest matrix (py3.10–3.14 × linux/macOS/Windows + Intel Mac), external parity (tsfresh/TSFEL, skips fail), validation report, mypy, docs (mkdocs strict + claims + feature catalog + snippets), hygiene, dependency audit (when manifests change), wheels smoke via `wheels.yml` — aggregated by `ci-gate` |
| `wheels.yml` | called by `ci.yml`/`release.yml`, manual | Reusable: build all 5 wheels + sdist, install-test each wheel (lite on PRs: 3 OSes × py3.13; full on main/tags: + py3.10/3.14 extremes) |
| `release.yml` | push tags `v*`, manual (dry run) | Tag-only publish: version-check (tag == Cargo.toml), calls `wheels.yml`, then SBOM, PyPI publish (OIDC), attach to GitHub Release. Serialized per tag (`concurrency: release-<ref>`, no cancel) |
| `nightly.yml` | daily schedule, manual | Non-gating: cargo-audit/deny, pip-audit, external parity, 10-min fuzz smoke, core33 perf gate (files/updates a `perf-regression` issue after 2 consecutive failures, immediately past 15% regression) |
| `bench.yml` | manual only | Benchmarks: library comparison + equal-feature matrix (never gating, artifacts only) |
| `docs.yml` | `main` pushes touching docs, manual | Build + deploy the mkdocs site to GitHub Pages |

**The only required status check is `ci gate (all green)`.** It `needs`
every `ci.yml` job with `if: always()`: any failure or cancellation fails
the gate, path-gated skips are allowed. Never require individual jobs —
their names change with the matrix; require the gate.

Job-level detail (read it before renaming a job, since branch-protection
required checks reference job names):

| Job (display name) | What it runs |
|---|---|
| `rust fmt, clippy, tests (ubuntu-latest)` | `cargo fmt --check`, clippy `-D warnings`, `cargo test --no-default-features` |
| `test (pyX.Y, os)` (20 combos) + `test (py3.12, macos-15-intel)` | pytest matrix py3.10–3.14 × linux/arm/macOS/Windows + Intel Mac |
| `parity external (ubuntu-latest, py3.12)` | `pytest tests/parity` with `KYMORA_REQUIRE_PARITY=1` — a missing reference library fails instead of skipping |
| `validation report (ubuntu-latest, py3.12)` | `tools/validation_report.py`, published to the job summary |
| `mypy (ubuntu-latest, py3.12)` | `mypy python/kymora` |
| `docs (ubuntu-latest, py3.12)` | `mkdocs build --strict` + `check_claims.py` + `gen_feature_docs.py --check` + `check_snippets.py` |
| `repo hygiene (ubuntu-latest)` | `tools/check_repo_hygiene.py` |
| `dependency audit PR (ubuntu-latest)` | cargo-audit + pip-audit, only when `Cargo.toml`/`Cargo.lock`/`pyproject.toml`/`deny.toml` change (full suite also in nightly) |
| `wheels (reusable: build + install-test)` | calls `wheels.yml` (lite on PRs, full on main/tags) |
| `ci gate (all green)` | the only required check (see above) |

Runner notes: `macos-13` (Intel) is retired; `macos-15-intel` is the
supported Intel label until Aug 2027. Nightly (non-gating) runs the full
audit/deny suite, a 10-minute fuzz smoke, and the core33 perf gate — a
`perf-regression` issue is filed after 2 consecutive failures, or
immediately on a single repeat ≥15% regression (scheduler noise is below
that). Releases are serialized per tag (`concurrency: release-<ref>`,
no cancel) so two runs on one tag cannot race a duplicate PyPI publish;
the `vX.Y.Z` tag must equal `Cargo.toml [package] version` (enforced by
`release.yml` `version-check`).

## Benchmarks

The benchmark suite is plain Python; these commands work on any OS (the
`Makefile` and `reproduce.sh` are optional wrappers over the same sequence
for `make`/bash environments):

```bash
python benchmarks/setup_venvs.py --lib all  # isolated competitor environments
python benchmarks/smoke.py                  # B0 smoke test (all adapters)
python benchmarks/suites/agreement.py       # B1 feature agreement / parity
python benchmarks/reproduce.py --suite all  # full matrix (B1-B5)
python benchmarks/report/make_report.py     # REPORT.md + results.json
```

Run outputs under `benchmarks/results/` are artifacts — keep them out of
commits unless a phase record explicitly says otherwise.

## Benchmark Ledger Rules

Every numeric performance, latency, or throughput claim in `README.md`, `docs/`, or public materials must adhere to strict ledger rules:
1. **Single Source of Truth:** Every published number must trace directly to an entry in `CLAIMS.md` with an associated artifact path, git commit SHA, wheel SHA256, and hardware/environmental conditions. Run `python tools/check_claims.py` to verify traceability.
2. **Never Soften Losses:** If a re-measurement or architectural change regresses performance or loses against a competitor, the loss must be documented honestly in `LOSS_LEDGER.md` and `CLAIMS.md` alongside the wins.
3. **Strict Binary Provenance:** Benchmarks must be run on wheels built from the commit under test (`tools/check_env.py --strict-git`). Never benchmark against stale local wheels or unverified binaries.
4. **Accuracy Reporting Policy:** Use catch22-class accuracy language; tsfresh/TSFEL are reported as more accurate by their measured gaps on matched sets. Avoid banned phrases such as "beats", "outperforms", or "statistically significant" unless supported by Holm-adjusted $p$-values. Always report streaming ingestion as "amortized $O(1)$, worst-case $O(W)$ upon drift re-anchoring".

## Architecture rules

Three constraints keep the correctness story tractable. A PR that breaks one will
be asked to change approach, not just to fix a test.

1. **No numeric logic in Python.** `python/kymora/__init__.py` is a
   pass-through with docstrings. All math lives in `src/features/`, so there is
   exactly one implementation to validate.
2. **No panic may cross the FFI boundary.** No `unwrap`, `expect`, or panicking
   index on a user-reachable path in `src/ffi.rs` or `src/extract.rs`. Fallible
   steps return `Result<_, KymoraError>`; `src/error.rs` is the single conversion
   point to `PyErr`.
3. **Structural errors and NaN values stay separate.** `KymoraError` describes
   shapes, lengths, and layout — never the values in a series. NaN is a value
   with a documented propagation contract. Do not let those code paths merge.

Validation happens before the parallel region, so a bad input fails immediately
instead of after occupying worker threads.

## Repository map

One line per directory (see `docs/internal/arch.md` for the full picture):

- `src/` — Rust core: all numerics (`src/features/`), kernels, FFI boundary.
- `python/kymora/` — thin pass-through package (no numeric logic).
- `tests/` — unit (`test_*.py`), `golden/` (frozen), `parity/`, `property/`,
  `reference/`, `fixtures/`.
- `benchmarks/` — `suites/` (one script per area), `harness/`, `adapters/`,
  `results/` (frozen evidence — never edit in place), `datasets/`, `report/`.
- `tools/` — maintainer scripts, each with a one-line docstring.
- `docs/` — user docs (mkdocs site); `docs/internal/` — developer/process
  docs (`arch.md`, `hardening/`, `refactor/`).
- `paper/` — local-only JOSS draft (`paper.md`); gitignored, not part of the repo.
- `patent/` — local-only disclosure material; gitignored, not part of the repo.
- `landing/` — marketing site (Vercel, separate deploy).
- `fuzz/` — cargo-fuzz targets (corpora not committed).
- `proptest-regressions/` — proptest regression seeds (must stay at crate root).
- `.github/` — CI workflows (see OWNER_DECISIONS.md for the post-rebase list).

## Adding a feature

The 33-feature set is closed on purpose — the low-redundancy set *is* the product
differentiation, not a limitation to engineer around. Open a **New feature
proposal** issue first and get agreement before writing code; PRs that add a
feature without one may be closed on scope grounds regardless of quality.

Once agreed:

1. Implement it in the relevant `src/features/*.rs` (or a new module for a new
   group).
2. Register the name in `src/features/mod.rs`. `NAMES` is the single source of
   truth for `feature_names()` and column order — **append at the end**, never
   insert in the middle, and make sure the write order in `compute_all` matches.
3. Add a numpy/scipy reference to `reference()` in `tests/test_features.py`. The
   existing sample matrix (normal, trending, periodic, constant, two-element,
   single-element, heavily-tied) then covers it automatically.
4. Decide and document its undefined cases in `docs/features.md`, and add a case
   to `tests/test_nan_policy.py` if it introduces a new one.
5. Update `_core.pyi` only if a signature changed — adding a feature does not
   change one.
6. Add a `CHANGELOG.md` entry under `Unreleased`.

## Versioning policy

`feature_names()` order and length are public API.

| Change | Version bump |
|---|---|
| Reordering, renaming, or removing a feature | **major** |
| Appending a new feature at the end | minor |
| Changing which conditions produce a NaN row vs. a NaN cell | **major** |
| Changing output dtype away from float64 | **major** |
| Dropping a Python version or platform | **major** |
| New function, new optional parameter | minor |
| Bug fix with no contract change, docs, internals | patch |

If a PR's version impact is unclear, say so in the description rather than
guessing — see `docs/nan-policy.md#stability` and the compatibility table in
`docs/internal/arch.md`.

## Pull requests

- One logical change per PR. A feature and a refactor in one diff is two PRs.
- Explain *why*, not just what. The diff shows the what.
- New behaviour needs a test that fails without the change.
- Note the version impact per the table above.
- Match the surrounding style: `cargo fmt` for Rust, and comments that explain
  reasoning rather than restating the code.

Everyone participating agrees to follow the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Reporting bugs

Include your OS, Python version, `kymora.__version__`, and a runnable
snippet. For a wrong-value report, include what you expected and how you
computed it (a numpy/scipy expression is ideal) — that turns the report straight
into a test case.
