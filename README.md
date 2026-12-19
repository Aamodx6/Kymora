# Kymora

**Fast time-series feature extraction for Python, powered by a native Rust engine.**

[![PyPI](https://img.shields.io/pypi/v/kymora.svg?color=blue)](https://pypi.org/project/kymora/)
[![Python](https://img.shields.io/pypi/pyversions/kymora.svg)](https://pypi.org/project/kymora/)
[![Downloads](https://img.shields.io/pypi/dm/kymora)](https://pypi.org/project/kymora/)
[![CI](https://github.com/Kymora-org/Kymora/actions/workflows/ci.yml/badge.svg)](https://github.com/Kymora-org/Kymora/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-mkdocs-blue)](https://kymora-org.github.io/Kymora/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Kymora borrows contiguous NumPy buffers directly via PyO3, releases the GIL, and computes curated feature catalogs in parallel with Rayon — extracting **1,000 × 500** series in **2.90 ms** (**345,399 series/s**) with zero input copies.

[Docs](https://kymora-org.github.io/Kymora/) · [Website](https://github.com/Kymora-org/kymora-web) · [PyPI](https://pypi.org/project/kymora/) · [Install](#install) · [Quickstart](#quickstart) · [Benchmarks](#benchmarks) · [Examples](examples/) · [Changelog](CHANGELOG.md)

---

## Benchmarks

![Batch Feature Extraction Runtime — Kymora vs Competitors](docs/img/benchmark_comparison.svg)

| Library | Features | Median Runtime (1k × 500) | Throughput | vs. Kymora (`core33`) | Per-Feature |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Kymora (`core33`)** | **33** | **2.90 ms** | **345,399 series/s** | **1.0×** | **0.088 µs** |
| **Kymora (`full`)** | **543** | **10.92 ms** | **91,573 series/s** | **3.8×** | **0.020 µs** |
| `catch22` | 22 | 183.19 ms | 5,459 series/s | **63.3× slower** | 8.33 µs (94.9×) |
| `TSFEL` | 156 | 8,836.50 ms | 113 series/s | **3,052× slower** | 56.64 µs (645.7×) |
| `tsfresh` | 777 | 19,009.38 ms | 53 series/s | **6,566× slower** | 24.47 µs (278.8×) |

![Kymora Profiles and Multi-Core Scaling](docs/img/benchmark_scaling.svg)

| Profile | Features | Median (1k × 500) | Best | Throughput |
| :--- | :---: | :---: | :---: | :---: |
| `minimal` | 10 | 0.77 ms | 0.70 ms | **1,294,163 series/s** |
| `core33` | 33 | 2.90 ms | 2.77 ms | **345,399 series/s** |
| `extended` | 143 | 9.69 ms | 8.09 ms | **103,245 series/s** |
| `full` | 543 | 10.92 ms | 9.94 ms | **91,573 series/s** |

> **Conditions:** Measured 2026-12-20 on Intel Core i7-13620H (10 cores / 16 threads), Windows 11, Python 3.14.6, Kymora `0.8.3`. Identical `1,000 × 500` `float64` Gaussian dataset (`seed=42`), isolated subprocesses, 16 threads (Kymora via Rayon) / 16 worker processes (`catch22`, `TSFEL`, `tsfresh` with `EfficientFCParameters`). Different libraries compute different feature counts, so both raw wall-clock and per-feature ratios are shown. See [docs/benchmarks.md](docs/benchmarks.md) for full methodology and [benchmarks/README.md](benchmarks/README.md) to reproduce.

---

## Install

```bash
pip install kymora
```

Prebuilt wheels are published for Linux (`x86_64`, `aarch64`), macOS (`arm64`, `x86_64`), and Windows (`x64`) — no Rust compiler required.

Optional extras:

```bash
pip install "kymora[pandas]"   # extract_features_df()
pip install "kymora[polars]"   # Polars integration
pip install "kymora[sklearn]"  # KymoraTransformer
pip install "kymora[all]"      # everything above
```

From source:

```bash
git clone https://github.com/Kymora-org/Kymora.git
cd Kymora
pip install maturin
maturin develop --release
```

---

## Quickstart

### Batch extraction (NumPy)

```python
import numpy as np
import kymora as km

X = np.random.randn(1000, 500)
features = km.extract_features(X)          # (1000, 33) float64
print(features.shape, km.feature_names()[:5])
```

Choose a profile: `"minimal"` (10), `"core33"` (33, default), `"extended"` (143), or `"full"` (543).

### Pandas DataFrame & ragged sequences

```python
df = km.extract_features_df(X)             # labeled DataFrame

# Variable-length series supported directly
ragged = [np.random.randn(300), np.random.randn(500), np.random.randn(120)]
out = km.extract_features(ragged)          # (3, 33)
```

### Sliding windows & streaming

```python
signal = np.random.randn(100_000)
windowed = km.sliding_features(signal, window=256, stride=64)

stream = km.StreamingExtractor(window=256)
for sample in signal[:500]:
    stream.push(float(sample))
row = stream.compute()
```

### Scikit-Learn & TSFEL drop-in

```python
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from kymora.sklearn import KymoraTransformer

pipe = Pipeline([
    ("features", KymoraTransformer()),
    ("scale", StandardScaler()),
    ("clf", LogisticRegression()),
])
```

Migrating from TSFEL? Use `from kymora.compat import tsfel` or `kymora.domains` — see [docs/migrating.md](docs/migrating.md).

---

## Core Feature Set (`core33`)

- **Moments:** `mean`, `std`, `var`, `skewness`, `kurtosis`
- **Extrema & quantiles:** `min`, `max`, `median`, `quantile_10`, `quantile_25`, `quantile_75`, `quantile_90`
- **Energy & shape:** `abs_energy`, `root_mean_square`, `number_of_peaks`
- **Differences & trend:** `mean_abs_change`, `mean_change`, `cid_ce`, `mean_second_derivative_central`, `trend_slope`, `trend_r2`
- **Crossings & runs:** `zero_crossings`, `mean_crossings`, `longest_strike_above_mean`, `longest_strike_below_mean`
- **Autocorrelation:** `autocorr_lag_1`, `autocorr_lag_2`, `autocorr_lag_5`, `autocorr_lag_10`
- **Spectral:** `dominant_frequency`, `spectral_centroid`, `spectral_entropy`
- **Complexity:** `permutation_entropy`

Full catalog across all profiles: [docs/features.md](docs/features.md) (or `kymora.feature_names(profile=...)`).

---

## Documentation & Examples

- **Docs:** https://kymora-org.github.io/Kymora/
- **Examples & notebooks:** [examples/](examples/)
- **Roadmap:** [ROADMAP.md](ROADMAP.md)
- **When *not* to use Kymora:** [docs/when-not-to-use.md](docs/when-not-to-use.md)

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## License

MIT — see [LICENSE](LICENSE).
