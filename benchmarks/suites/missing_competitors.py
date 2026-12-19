"""Benchmark Kymora against previously unbenchmarked competitors:
- Nixtla `tsfeatures`
- `aeon` `SummaryTransformer` (pandas/numpy summary stats)
- `aeon` `Catch22`
- `aeon` `MiniRocket` (reference transform speed, NOT handcrafted stats)
- `polars` rolling/group-by summary stats (mean, std, var, min, max, median)

Single-machine exploratory benchmark (1,000 x 500 float64 C-contiguous).
"""
from __future__ import annotations

import gc
import json
import time
from pathlib import Path

import numpy as np
import kymora


def time_fn(fn, warmup: int = 1, repeats: int = 5) -> float:
    for _ in range(warmup):
        fn()
    gc.disable()
    times = []
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            fn()
            t1 = time.perf_counter()
            times.append((t1 - t0) * 1000.0)
    finally:
        gc.enable()
    return float(np.median(times))


def main() -> None:
    rng = np.random.default_rng(42)
    n_series, length = 1000, 500
    X = np.ascontiguousarray(rng.standard_normal((n_series, length)), dtype=np.float64)
    results = []

    # 1. Kymora core33 (16T Rayon)
    out = kymora.extract_features(X, n_jobs=16)
    km_ms = time_fn(lambda: kymora.extract_features(X, n_jobs=16), warmup=3, repeats=15)
    results.append({
        "library": "kymora (core33, 16T)",
        "features": int(out.shape[1]),
        "median_ms": km_ms,
        "series_per_sec": n_series / (km_ms / 1000.0),
        "ratio_vs_kymora": 1.0,
        "note": "default catalog, zero input copy",
    })
    print(f"kymora (core33, 16T): {km_ms:.2f} ms ({out.shape[1]} feats)", flush=True)

    # 2. Kymora minimal (10 feats, closest to polars summary)
    out_min = kymora.extract_features(X, profile="minimal", n_jobs=16)
    km_min_ms = time_fn(lambda: kymora.extract_features(X, profile="minimal", n_jobs=16), warmup=3, repeats=15)
    results.append({
        "library": "kymora (minimal, 16T)",
        "features": int(out_min.shape[1]),
        "median_ms": km_min_ms,
        "series_per_sec": n_series / (km_min_ms / 1000.0),
        "ratio_vs_kymora": km_min_ms / km_ms,
        "note": "10 basic stats, no sort/FFT",
    })
    print(f"kymora (minimal, 16T): {km_min_ms:.2f} ms ({out_min.shape[1]} feats)", flush=True)

    # 3. Polars group_by summary stats (long-format DataFrame)
    try:
        import polars as pl
        ids = np.repeat(np.arange(n_series, dtype=np.int32), length)
        vals = X.ravel()
        df_pl = pl.DataFrame({"unique_id": ids, "y": vals})

        def run_polars():
            return df_pl.group_by("unique_id").agg([
                pl.col("y").mean().alias("mean"),
                pl.col("y").std().alias("std"),
                pl.col("y").var().alias("var"),
                pl.col("y").min().alias("min"),
                pl.col("y").max().alias("max"),
                pl.col("y").median().alias("median"),
                pl.col("y").quantile(0.1).alias("q10"),
                pl.col("y").quantile(0.25).alias("q25"),
                pl.col("y").quantile(0.75).alias("q75"),
                pl.col("y").quantile(0.9).alias("q90"),
            ])

        pl_ms = time_fn(run_polars, warmup=1, repeats=5)
        results.append({
            "library": "polars (group_by, 10 stats)",
            "features": 10,
            "median_ms": pl_ms,
            "series_per_sec": n_series / (pl_ms / 1000.0),
            "ratio_vs_kymora": pl_ms / km_ms,
            "note": "pre-built long DataFrame (reshape excluded)",
        })
        print(f"polars (group_by, 10 stats): {pl_ms:.2f} ms", flush=True)
    except Exception as e:
        print(f"polars failed: {e}")

    # 4. aeon SevenNumberSummary (single-threaded)
    try:
        from aeon.transformations.collection.feature_based import SevenNumberSummary
        X3 = X[:, None, :]
        st = SevenNumberSummary()
        st_out = st.fit_transform(X3)
        st_ms = time_fn(lambda: st.transform(X3), warmup=1, repeats=3)
        results.append({
            "library": "aeon SevenNumberSummary (1T)",
            "features": int(st_out.shape[1]),
            "median_ms": st_ms,
            "series_per_sec": n_series / (st_ms / 1000.0),
            "ratio_vs_kymora": st_ms / km_ms,
            "note": "aeon 1.6.0 fit already excluded",
        })
        print(f"aeon SevenNumberSummary (1T): {st_ms:.2f} ms ({st_out.shape[1]} feats)", flush=True)
    except Exception as e:
        print(f"aeon SevenNumberSummary failed: {e}")

    # 5. aeon Catch22 (16T)
    try:
        from aeon.transformations.collection.feature_based import Catch22
        X3 = X[:, None, :]
        c22 = Catch22(n_jobs=16)
        c22_out = c22.fit_transform(X3)
        c22_ms = time_fn(lambda: c22.transform(X3), warmup=1, repeats=3)
        results.append({
            "library": "aeon Catch22 (16T)",
            "features": int(c22_out.shape[1]),
            "median_ms": c22_ms,
            "series_per_sec": n_series / (c22_ms / 1000.0),
            "ratio_vs_kymora": c22_ms / km_ms,
            "note": "aeon 1.6.0 wrapper",
        })
        print(f"aeon Catch22 (16T): {c22_ms:.2f} ms ({c22_out.shape[1]} feats)", flush=True)
    except Exception as e:
        print(f"aeon Catch22 failed: {e}")

    # 6. aeon MiniRocket (transform-only after fit; randomized conv reference)
    try:
        from aeon.transformations.collection.convolution_based import MiniRocket
        X3 = X[:, None, :]
        mr = MiniRocket(n_jobs=16, random_state=42)
        mr.fit(X3)
        mr_out = mr.transform(X3)
        mr_ms = time_fn(lambda: mr.transform(X3), warmup=1, repeats=3)
        results.append({
            "library": "aeon MiniRocket (16T)",
            "features": int(mr_out.shape[1]),
            "median_ms": mr_ms,
            "series_per_sec": n_series / (mr_ms / 1000.0),
            "ratio_vs_kymora": mr_ms / km_ms,
            "note": "randomized conv transform (not handcrafted stats); fit excluded",
        })
        print(f"aeon MiniRocket (16T): {mr_ms:.2f} ms ({mr_out.shape[1]} feats)", flush=True)
    except Exception as e:
        print(f"aeon MiniRocket failed: {e}")

    # 7. Nixtla tsfeatures (16 threads)
    try:
        import pandas as pd
        from tsfeatures import tsfeatures as nix_tsfeatures
        df_pd = pd.DataFrame({
            "unique_id": np.repeat(np.arange(n_series, dtype=np.int32), length),
            "ds": np.tile(np.arange(length, dtype=np.int32), n_series),
            "y": X.ravel(),
        })
        t0 = time.perf_counter()
        tf_out = nix_tsfeatures(df_pd, freq=1, threads=16)
        tf_ms = (time.perf_counter() - t0) * 1000.0
        results.append({
            "library": "tsfeatures (Nixtla, 16T)",
            "features": int(tf_out.shape[1] - 1),
            "median_ms": tf_ms,
            "series_per_sec": n_series / (tf_ms / 1000.0),
            "ratio_vs_kymora": tf_ms / km_ms,
            "note": "single run, pre-built long DataFrame (reshape excluded)",
        })
        print(f"tsfeatures (Nixtla, 16T): {tf_ms:.2f} ms ({tf_out.shape[1] - 1} feats)", flush=True)
    except Exception as e:
        print(f"tsfeatures failed: {e}")

    out_dir = Path("benchmarks/results/2026-12-19_missing_competitors")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(
        json.dumps({"shape": [n_series, length], "kymora_version": kymora.__version__, "results": results}, indent=2),
        encoding="utf-8",
    )

    print("\n# Missing Competitors Benchmark (1,000 x 500, float64, single-machine exploratory)")
    print("| Library | Features | Median (ms) | Series/s | Ratio vs Kymora core33 | Note |")
    print("| :--- | :---: | :---: | :---: | :---: | :--- |")
    for r in results:
        print(f"| `{r['library']}` | {r['features']} | {r['median_ms']:.2f} | {r['series_per_sec']:,.0f} | {r['ratio_vs_kymora']:.1f}× | {r['note']} |")


if __name__ == "__main__":
    main()
