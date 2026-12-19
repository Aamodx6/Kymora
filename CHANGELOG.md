# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Versioning note specific to this project: the order and length of
`feature_names()` is part of the public API. Reordering, renaming, or removing a
feature is a **major** version change; appending a new feature at the end is a
**minor** one. See [CONTRIBUTING.md](CONTRIBUTING.md#versioning-policy).

## [0.8.3] - 2026-11-24

Zero-dependency core installation fix and release pipeline attestation update.

### Fixed
- Core installation purity: removed top-level `pandas` imports from `kymora.domains`,
  `kymora.feature_extraction.calc_features`, and `kymora.utils.correlation`. `kymora` can
  now be imported and executed in clean environments with only `numpy` installed.
- Release workflow provenance: updated `actions/attest-build-provenance` action pin to
  `v4.2.2` (`4d101475d8b20a2381f78447822ac1eab6504dd8`) for reliable SLSA attestations.

## [0.8.2] - 2026-11-24

Release hardening, small-batch execution fast path, multi-session throughput
protocol, reproducible benchmarking suite, TSFEL-compatible subpackage APIs,
canonical real-world UCR benchmark telemetry, and comprehensive multi-competitor
ecosystem evaluations. Numerics, feature names/order, and the NaN/error contracts
are unchanged (`feature_names()` sha256 `8a1e27942b370ec886130db4f19ca973b2a1b36ea17823723c9d7afd1431af2e`).

### Added
- `kymora.extract_one(x)`: minimal-validation single-series fast path bypassing batch
  dispatch, achieving 3.90 µs median latency at 1×100 (p99 6.40 µs, meeting the <8 µs
  single-call target).
- Dynamic sequential execution fast path: batch calls automatically run inline on the
  caller thread with zero Rayon pool dispatch overhead when `n_series * len < THRESH`
  (default 8,000 points, configurable via `KYMORA_SERIAL_THRESHOLD` environment variable)
  or when `n_series < threads`. Verified bit-identical to parallel dispatch.
- `kymora.feature_extraction` and `kymora.domains` subpackages providing drop-in
  compatibility with TSFEL workflows (`get_features_by_domain`, `time_series_features_extractor`,
  `spectral`, `temporal`, `statistical`).
- Canonical real-world empirical UCR benchmarks (`GunPoint`, `ECG200`, `ItalyPowerDemand`, `Coffee`)
  measuring equal-feature speedups (100.7×–1,316.9× vs TSFEL, 5,309.0×–13,755.7× vs tsfresh) and
  downstream classification accuracy.
- Comprehensive multi-competitor benchmark suite (`benchmarks/benchmark_all_competitors.py`,
  `benchmarks/results/ALL_COMPETITORS_BENCHMARK_REPORT.md`) evaluating Kymora vs `tsfresh`,
  `TSFEL`, `pycatch22`, `antropy`, `sktime`, `tsfeatures`, `numba`, `numpy`, and `tsrocket`.
- `kymora._core._exec_mode(n_series, length)`: runtime introspection helper reporting
  `"sequential"` or `"parallel"` dispatch mode.
- One-command benchmark reproduction script `reproduce.sh` automating environment
  verification, parity checks, and benchmark execution.
- Zenodo archival metadata (`.zenodo.json`) and automated cross-file version
  consistency checker (`tools/check_versions.py`).

### Performance
- Multi-session headline throughput (3 sessions × 4 rounds × 30 runs, 360 runs total
  with inter-method cooldowns under Windows High Performance plan): pooled median
  1.94 ms / 514,245 series/s (95% CI [495,050, 529,605] series/s; isolated baseline
  358,654 series/s / 2.79 ms). Same-session interleaved raw ratios: 95.4× catch22,
  1,291× TSFEL, 12,106× tsfresh.
- Parity-gated equal-feature 33-feature benchmark (1,000 × 500, 16 threads): Kymora is
  fastest on all 16 evaluated shapes, with 1,000 × 500 ratios of 6.0× vs Numba
  [5.7, 6.5], 165.1× vs NumPy [157.2, 170.5], 1,089.1× vs TSFEL [1,007.3, 1,132.2],
  and 2,812.4× vs tsfresh [2,584.3, 2,914.1].
- Streaming re-validation on HEAD: per-push cost is 0.20 µs flat across window sizes
  $W \in \{64, 256, 4096, 65536\}$; `compute(kind="fast")` is 0.30 µs flat across all $W$.
  Periodic drift-guard re-anchoring measured at 3.6 µs ($W=64$) to 182.4 µs ($W=65,536$;
  amortized O(1), worst-case O(W)).
- Memory usage: bounded worker scratch of 2.29–3.33 MiB across 16 threads (0.20–2.52 MiB
  on 4 threads) for $N \le 10,000$. Peak RSS delta of 406.86 MiB at 100,000 × 500
  (381.47 MiB input buffer + 25.18 MiB output buffer + 25.38 MiB worker scratch/commit).
  Direct buffer borrowing with no copy of the input.
- UCR-42 accuracy-vs-extraction evaluation: Kymora core33 attains 0.771 accuracy
  (mean rank 2.76) at ~100× lower extraction cost than catch22 (0.767, rank 2.69);
  tsfresh (0.824, rank 1.48) and TSFEL (0.812, rank 2.07) achieve higher accuracy
  reflecting their larger feature catalogs (777 and 285 features vs 33).
- Documented losses retained in public ledger:
  - Small-batch 1×10: Numba JIT is faster than Kymora (Numba 3.00 µs vs Kymora 5.90 µs).
  - 16-thread scaling plateau: 16 threads (2.30 ms) vs 8 threads (2.22 ms) on hybrid
    Intel 13620H (6P+4E / 16T) shows scheduling inefficiency on E-cores; documented
    with core affinity guidance.

### Fixed
- Replaced ambiguous "zero-copy" terminology with precise "direct buffer borrowing
  (no copy of the input)".
- Streaming complexity clarified as "amortized O(1), worst-case O(W) during periodic
  drift-guard re-anchoring".
- Re-baselined all profile, scaling, and memory rows in documentation and removed
  outdated dagger (†) markers.

### Breaking Changes
- None. API, binary signatures, and feature output order remain strictly backwards-compatible.

### Upgrade Notes
- Documentation and benchmark figures published in 0.8.1 and 0.8.0 are superseded by
  the 2026-11-22 high-performance multi-session measurements recorded in `CLAIMS.md`.

## [0.8.1] - 2026-11-22

Benchmark re-baseline and documentation sync. No change to numerics, API,
feature names/order, or the NaN/error contracts (`feature_names()` sha256
unchanged).

### Changed
- Published benchmarks re-measured on the 0.8.0 release wheel: matched-feature
  ratios 6.0x-2,812.4x across four shapes (1,000 x 500 headline: numba 6.0x,
  numpy 165.1x, TSFEL 1,089.1x, tsfresh 2,812.4x); pooled headline 1.94 ms /
  514,245 series/s; profiles, thread scaling, and memory refreshed. README,
  docs/benchmarks.md, CLAIMS.md, the landing page, and the launch drafts now
  cite the 2026-11-22 artifacts; the 0.7.0 rows remain in CLAIMS as
  superseded.

### Fixed
- Small-batch loss wording: the superseded "up to ~40x" claim against numba
  at 1x100 is replaced everywhere by the measured 1.43x-1.78x.

## [0.8.0] - 2026-10-05

New extraction options, ecosystem integration, and correctness hardening.
Numerics, feature names/order, and the NaN/error contracts are unchanged
(`feature_names()` sha256 `8a1e27942b370ec886130db4f19ca973b2a1b36ea17823723c9d7afd1431af2e`).

### Added
- `StreamingExtractor` fast tier is now truly O(1): anchored shifted power
  sums with a drift guard (re-anchor past 0.25σ) plus periodic re-anchoring
  every `anchor_interval` pushes (default 4096, configurable). `compute(kind="fast")`
  reads accumulators with no window scan; windows containing ±inf take an
  exact O(W) fallback. Window size 1 is now accepted.
- `nan_policy="propagate"` (default, unchanged) / `"raise"` (fail fast naming
  the series) on `extract_features`, `extract_features_ragged`,
  `sliding_features`, `extract_features_mc`, and `StreamingExtractor`.
  `"omit"` and unknown policies raise with guidance.
- `contiguous="error"` (default) / `"copy"` (one explicit C-order copy plus
  a `UserWarning`) on all batch entry points and `push_many`.
- `extract_features_mc` accepts a list of 2D arrays for ragged channel
  lengths (uniform channel count), bit-identical to stacked 3D input.
- `kymora.sklearn.KymoraTransformer` (optional `kymora[sklearn]`): fit/
  transform, `get_feature_names_out`, `set_output` pandas/polars,
  clone/pickle-safe, 50/50 sklearn estimator checks.
- Optional extras `[polars]`, `[sklearn]`, `[all]`, `[dev-parity]`;
  verified sktime adapter example in `docs/examples/`.
- `tools/perf_gate.py` + CI perf gate (7% median + lower-quartile rule),
  `tools/gen_feature_docs.py` (generates `docs/features.md` from registry
  metadata, CI-checked), `tools/streaming_report.py`.
- `tests/parity/` external parity suite (tsfresh/TSFEL matched sets) and
  `tests/property/test_invariances.py`.
- In-process proptest fuzz targets plus `fuzz/` cargo-fuzz scaffolding;
  `docs/internal/` audits (unsafe, thread scaling, experiments).

### Changed
- Thread pools are cached per thread count (explicit `n_jobs` no longer
  pays ~200 µs pool construction per call).
- `precision` is validated (`float64`/`float32`, else `ValueError`).
- CI: arch matrix (linux x64/aarch64, macos arm64, windows x64) ×
  Python 3.10–3.14, built-wheel smoke tests, fuzz smoke, perf gate.

### Fixed
- float32 input with non-core33 plans/profiles/views raised
  `PanicException` across the FFI boundary; now a `ValueError` (core33,
  `minimal`, and core33 subsets work zero-copy via gather).
- Fortran-ordered multichannel input and Fortran `out=` buffers produced
  silently wrong results; all borrows are now strict C-order (error or
  explicit copy).
- Constant-window `abs_energy` could cancel to ~1e-16 residue (rms ~6e-9
  vs batch 0.0) under a stale anchor; constant windows use exact
  `W·first²`.
- Length-1 `trend_slope` returned ±inf instead of NaN.
- Numerically-degenerate windows (non-constant but
  `var <= (eps·mean)²`, e.g. a 1-ulp window) emitted rounding garbage for
  `skewness`/`kurtosis` (batch ~√2 vs streaming 0.0); both paths now
  return NaN, mirroring `scipy.stats.skew`/`kurtosis` (gh-15905).
  Guard-produced NaN is an output value: `nan_policy="raise"` does not
  fire on it. `cid_ce` on such windows stays defined but may disagree
  between batch and streaming (different center rounding).

## [0.7.0] - 2026-10-04

### Changed
- **Renamed `tsxtract` → `Kymora`.** PyPI distribution `kymora`
  (`pip install kymora`), import `kymora` (conventional alias `km`),
  extension module `kymora._core`, Rust crate `kymora`, `KymoraSelector`,
  `KYMORA_*` environment variables, repository `Kymora-org/Kymora`.
  Numerics, feature names/order, and the NaN/error contracts are unchanged
  (`feature_names()` sha256 `8a1e27942b370ec886130db4f19ca973b2a1b36ea17823723c9d7afd1431af2e`).
- Environment variables renamed `TSXTRACT_WISDOM` → `KYMORA_WISDOM` and
  `TSXTRACT_POOL` → `KYMORA_POOL`; the wisdom cache moved to
  `~/.cache/kymora` (`%LOCALAPPDATA%\kymora` on Windows). Old names and
  paths are not read — re-run `tune()` after upgrading.
- `TsxError` → `KymoraError` (Rust-internal only; Python callers still
  receive `ValueError` with identical messages).

### Removed
- Every old name is gone with no shim and no re-export: `import tsxtract`,
  `import tsxtractor`, and the `TsxSelector` alias were deleted outright.
  Migrate with: `pip install kymora` + `import kymora as km`
  (was `import tsxtract as tsx`).
- `tsxtract-rs` was deleted from PyPI (deleted names can never be
  re-registered, so there will be no deprecation release under that name).
  `pip install tsxtract-rs` no longer resolves — install `kymora` instead.

## [0.6.0] - 2026-10-04

### Fixed
- **PyPI distribution name is `tsxtract-rs`.** The `v0.5.0` tag carried
  `name = "tsxtract"`, which would publish into the unrelated JAX project's
  namespace; `pyproject.toml` now sets `name = "tsxtract-rs"` with the
  version single-sourced from `Cargo.toml` (maturin injects the crate
  version into the wheel metadata; `pyproject.toml` carries no `version`).
- **Import name is `tsxtract`, extension module `tsxtract._core`.** The
  `v0.5.0` tag still built `tsxtractor._core`; real code now lives in
  `python/tsxtract/` and the Rust crate was renamed `tsxtractor` ->
  `tsxtract`. The bare PyPI name `tsxtract` belongs to an unrelated JAX
  project and must not be installed in the same environment (both provide
  a top-level `tsxtract` import and will shadow each other).

### Deprecated
- `import tsxtractor` is a thin shim that re-exports `tsxtract` and emits a
  `DeprecationWarning` on first import. Removal scheduled no earlier than
  **0.7.0**.

## [0.5.0] - 2026-10-04

### Added
- **Multi-Select Quantiles ($O(n)$):**
  - Linear-interpolation multi-quantile selection (`multi_select`) replaces sorting passes for Core33 and minimal profiles.
  - Split between `Needs::SELECT` and `Needs::SORTED` prevents unnecessary order-statistic computations.
- **SIMD & Structure-of-Arrays (SoA) Vectorization:**
  - 4-lane SoA transpositions (`aos_to_soa_4x`), Pass 1 moments, Pass 2 central moments, and fused autocorrelation loops.
  - Dedicated fast-path `run_core33_f32_out32` for single-precision execution.
- **Persistent Spin-Then-Park Thread Pool:**
  - Low-latency custom worker pool (`src/pool.rs`) eliminates thread wake-up overhead during high-frequency micro-batch processing.
  - Environment variable fallback `TSXTRACT_POOL=rayon` and automatic panic unwinding boundaries.
- **Multi-View Transform Engine:**
  - 8 mathematical domain views (`raw`, `diff`, `diff2`, `detrend`, `znorm`, `abs`, `logret`, `rank`) exposed via `extract_features(..., views=[...])`.
  - Invariance tracking (`Invariances::SHIFT`, `SCALE`, `MONOTONE`) prunes redundant feature computations automatically.
- **Multichannel & Cross-Channel Dynamics:**
  - `extract_features_mc` and `extract_features_mc_df` for 3D time-series batches `(samples, channels, length)`.
  - Pairwise cross-correlation peak, lag offset, cross-covariance, Pearson coefficient, plus global spectral coherence and eigenvalue spread.
- **Fleet Real-Time Streaming (`MultiStreamExtractor`):**
  - Streaming extractor managing thousands of concurrent time-series signals with sub-microsecond $O(1)$ state updates.
- **Supervised Feature Selection (`select_features`, `TsxSelector`):**
  - ANOVA F and correlation relevance statistics, Benjamini-Hochberg FDR control, and correlation-threshold redundancy clustering.
  - Scikit-learn transformer integration for machine learning pipelines.
- **Wisdom Auto-Tuner (`tune`):**
  - Automatic hardware micro-benchmarking and local profile caching.

### Changed
- `Cargo.toml` and `pyproject.toml` version bumped to `0.5.0`.
- Scratchpad memory buffers aligned to 64-byte boundaries (`#[repr(align(64))]`) to prevent false sharing and cache line splits.

## [0.4.0] - 2026-10-04

### Added
- **Dynamic Feature Planning & Profiles:**
  - `profile="minimal"` (10 core statistical features, avoiding sorting and FFT entirely: ~0.51 ms per 1k series, ~2,000,000 series/sec).
  - `profile="core33"` (frozen authoritative v1.0 default: ~1.80 ms per 1k series, 555,000 series/sec).
  - `profile="extended"` (143 features across distribution+, counts, crossings, nonlinear stats, PACF, linear trend, spectral agg, chunk ratios).
  - `profile="full"` (543 features, including all 400 FFT coefficient parameters extracted directly from precomputed spectrum).
  - `list_profiles()` and `describe_feature(name)` APIs with full alias resolution.
- **Native Float32 Ingestion Path:**
  - Zero-copy read view of 2D/1D `float32` arrays, accumulating with register precision in `float64`.
- **In-Place Output Buffer (`out=`):**
  - Zero-allocation extraction support across `extract_features`, `extract_features_ragged`, and `sliding_features`.
- **CSR Ragged Series Extraction:**
  - `extract_features_ragged(values, offsets)` for flat contiguous CSR representations with zero per-series Python overhead.
- **Thread Pool Control (`n_jobs`):**
  - Optional `n_jobs` parameter supporting fine-grained Rayon thread-pool scoping and preventing thread oversubscription.
- **Real-Time Streaming O(1) Fast Tier:**
  - `StreamingExtractor.compute(kind="fast")` computes 12 true online features (`mean`, `std`, `var`, `skewness`, `kurtosis`, `abs_energy`, `root_mean_square`, `mean_abs_change`, `mean_change`, `cid_ce`, `zero_crossings`, `trend_slope`) in sub-microsecond time with zero heap allocations, zero sorting, and zero FFT.
  - Periodic accumulator re-anchoring every 4096 steps preventing IEEE 754 drift.
  - Centered two-pass moment formulation immune to catastrophic cancellation even on $10^9 + \text{noise}$ series.
  - `StreamingExtractor.fast_feature_names()` static API.
- **Block-Parallel Sliding Windows:**
  - Rayon block-parallelized `sliding_features` with per-worker reusable `Scratch` buffers.


### Changed

- Extraction is roughly **1.8x faster** end to end, with no change to any
  feature value, the output column order, or the NaN contract. Measured on a
  16-core Windows machine: 1000 x 500 series 2.46 ms -> 1.34 ms, 5000 x 500
  11.07 ms -> 7.43 ms, 1000 x 2000 10.08 ms -> 5.32 ms. The reference tests
  (`rtol=1e-9` against numpy/scipy) and the bit-exactness property tests are
  unchanged and passing, and the Rust unit tests now assert that each rewritten
  stage agrees with the readable form it replaced.

  What changed inside:

  - The spectral features use a real-to-complex FFT (`realfft`) instead of a
    complex FFT over a zero-imaginary buffer, halving the transform work.
  - Quantiles come from selection (`select_nth_unstable_by`) on the ten order
    statistics they actually need, instead of a full sort -- 2.1x faster on the
    largest single stage. Min and max moved into the first pass, which keeps
    them out of the selection set for the cost of two comparisons per element.
  - The per-series traversals are fused: one pass for the sums, extremes, NaN
    check and constant check; one for the second, third and fourth central
    moments; one for the difference features; one for all four threshold
    features; one for all four autocorrelation lags.
  - Permutation entropy and the peak count are branchless (an ordinal-pattern
    lookup table, and non-short-circuiting comparisons), which removes the
    mispredicted branches that dominated both on real data: 2.11 -> 0.67 and
    1.98 -> 0.73 us/series respectively.
  - The FFT workspace and the order-statistics buffer are thread-local, so
    allocations scale with the number of threads rather than the number of
    series.

### Removed

- The direct `rustfft` dependency, replaced by `realfft`. `realfft` wraps
  `rustfft`, so the dependency tree is not shorter -- the transform is just the
  right one for real input.

### Fixed

- Spectral entropy and spectral centroid now return NaN, rather than a value
  derived from a non-finite total, when the power spectrum sums to something
  that is not a positive finite number (reachable with infinities in the input).
- Shannon entropy no longer produces NaN when a probability share underflows to
  zero while its weight is positive.

## [0.2.1] - 2026-08-29

A packaging-only release. No library code changed, so features, output order,
and the NaN contract are identical to 0.2.0. 0.2.0 was tagged but never reached
PyPI — its release run failed before the publish step — so this is the first
0.2.x on PyPI, and the first release with wheels for Linux and macOS there.

### Fixed
- CI: every Python job aborted at `maturin develop` because `setup-python`
  provides a bare interpreter and maturin requires a virtualenv. Jobs now create
  and activate one, using a native Windows path on Windows runners where bash's
  MSYS-style path was unreadable to maturin and silently ignored by PowerShell.
- Release: the wheel smoke test passed `--no-index`, which also blocked numpy, so
  the install could never resolve. numpy now comes from PyPI while tsxtractor
  still comes only from the freshly built wheel.
- `cargo fmt` drift in `src/extract.rs`, `src/features/temporal.rs`, and
  `src/ffi.rs`.
- `mypy` could not find pandas stubs; `pandas-stubs` is now installed in that
  job.
- Docs: `mkdocs build --strict` aborted on a `contributing.md` nav entry with no
  corresponding page. Added `docs/contributing.md`, and the documentation site is
  now published at https://aamod007.github.io/Tsxtract/.

## [0.2.0] - 2026-08-29

The first release installable without a Rust toolchain on Linux and macOS.
0.1.0 shipped a Windows-only wheel, so anyone else was silently falling back to
an sdist build; that is fixed here.

### Added
- Prebuilt wheels for Linux (x86_64, aarch64), macOS (x86_64, arm64), and
  Windows (x86_64). Built as abi3-py310, so one wheel per platform covers
  Python 3.10 through 3.13+.
- `extract_features_df()` — same output as `extract_features()`, returned as a
  `pandas.DataFrame` with `feature_names()` as columns. pandas is an optional
  extra (`pip install "tsxtractor[pandas]"`), not a hard dependency.
- `tsxtractor.__version__`.
- Type stubs (`_core.pyi`) and a `py.typed` marker, so IDEs and mypy see real
  signatures instead of `Any`.
- Structural input validation at the PyO3 boundary: empty input, zero-length
  series, non-contiguous arrays, `window`/`stride` < 1, and `window` longer than
  the series now raise `ValueError`; wrong dtype or shape raises `TypeError`.
  Previously these could reach the compute path.
- A documented, tested NaN contract (`tests/test_nan_policy.py`): any NaN in a
  series makes all 33 of that series' features NaN; individually-undefined
  features are NaN on their own.
- Property-based tests (`hypothesis`) asserting no panic crosses the FFI
  boundary for adversarial series, plus sliding-window boundary fuzzing.
- GitHub Actions: cross-platform test matrix, wheel build matrix, PyPI
  publishing via Trusted Publishing (OIDC, no long-lived tokens), and a docs
  deploy.
- Benchmark now covers `catch22` and `TSFEL` alongside `tsfresh`, and emits
  machine-readable JSON so published numbers are reproducible.
- A reference-validation report (`scripts/validation_report.py`) recording
  max absolute error per feature against numpy/scipy.
- Documentation site (MkDocs Material), `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, and issue templates.

### Changed
- Rust core split into `lib.rs` (module registration only), `ffi.rs` (the PyO3
  boundary), `error.rs` (`TsxError` -> `PyErr`), and `extract.rs` (dispatch and
  validation). No math moved; `features/` remains the single source of truth.
- README leads with batch throughput rather than a per-feature multiplier
  against `tsfresh` alone, and states when *not* to use this library.
- Classifier moved from `Development Status :: 3 - Alpha` to `4 - Beta`.
- `sliding_features` `stride` now defaults to `1`.

### Fixed
- Exactly-constant series no longer emit float-noise variance (~1e-31), which
  previously leaked into std-guarded features.

## [0.1.1] - 2026-07-31

### Added
- PyPI metadata: long description from README, license, keywords, and project
  URLs.

## [0.1.0] - 2026-07-31

### Added
- Initial release. 33 features across six groups (stats, change, counts,
  correlation, entropy, spectral), computed in a Rust core with zero-copy numpy
  ingestion and `rayon` parallelism across the series dimension.
- `extract_features()` (2D arrays and ragged lists), `feature_names()`,
  `sliding_features()`.
- Windows x86_64 wheel and sdist only — see 0.2.0 for the full platform matrix.

[Unreleased]: https://github.com/Kymora-org/Kymora/compare/v0.7.0...HEAD
[0.8.1]: https://github.com/Kymora-org/Kymora/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/Kymora-org/Kymora/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/Kymora-org/Kymora/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/Kymora-org/Kymora/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/Kymora-org/Kymora/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Kymora-org/Kymora/compare/v0.3.2...v0.4.0
[0.3.2]: https://github.com/Kymora-org/Kymora/compare/v0.3.0...v0.3.2
[0.3.0]: https://github.com/Kymora-org/Kymora/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/Kymora-org/Kymora/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/Kymora-org/Kymora/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/Kymora-org/Kymora/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Kymora-org/Kymora/releases/tag/v0.1.0
