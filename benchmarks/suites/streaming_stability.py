"""Adversarial numerical stability benchmark for Kymora StreamingExtractor.

Compares Kymora's anchor-stabilized O(1) StreamingExtractor against naive
raw power-sum accumulators (S_k = sum(x^k)) across 5 adversarial regimes,
measuring max relative error vs. exact float64/longdouble batch reference.

Usage:
    python benchmarks/suites/streaming_stability.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import kymora


class NaiveRawPowerSum:
    """Textbook unanchored O(1) sliding-window moments (vulnerable to cancellation)."""

    def __init__(self, w: int) -> None:
        self.w = w
        self.buf = np.zeros(w, dtype=np.float64)
        self.head = 0
        self.count = 0
        self.s1 = 0.0
        self.s2 = 0.0
        self.s3 = 0.0
        self.s4 = 0.0

    def push(self, x: float) -> bool:
        if self.count < self.w:
            self.buf[self.count] = x
            self.s1 += x
            x2 = x * x
            self.s2 += x2
            self.s3 += x2 * x
            self.s4 += x2 * x2
            self.count += 1
            return self.count == self.w
        old = float(self.buf[self.head])
        self.buf[self.head] = x
        self.head = (self.head + 1) % self.w
        self.count += 1
        x2, o2 = x * x, old * old
        self.s1 += x - old
        self.s2 += x2 - o2
        self.s3 += x2 * x - o2 * old
        self.s4 += x2 * x2 - o2 * o2
        return True

    def stats(self) -> dict[str, float]:
        w = self.w
        mu = self.s1 / w
        var = self.s2 / w - mu * mu
        if not math.isfinite(var) or var < 0.0:
            return {"mean": mu, "std": float("nan"), "var": var, "skew": float("nan"), "kurt": float("nan")}
        if var == 0.0:
            return {"mean": mu, "std": 0.0, "var": 0.0, "skew": float("nan"), "kurt": float("nan")}
        std = math.sqrt(var)
        m3 = self.s3 / w - 3.0 * mu * (self.s2 / w) + 2.0 * mu * mu * mu
        m4 = self.s4 / w - 4.0 * mu * (self.s3 / w) + 6.0 * mu * mu * (self.s2 / w) - 3.0 * mu**4
        return {"mean": mu, "std": std, "var": var, "skew": m3 / (std**3), "kurt": m4 / (var * var) - 3.0}


def ref_stats(window: np.ndarray) -> dict[str, float]:
    if not np.all(np.isfinite(window)):
        return {"mean": float("nan"), "std": float("nan"), "var": float("nan"), "skew": float("nan"), "kurt": float("nan")}
    # Use offset-centered arithmetic in longdouble to prevent cancellation on
    # large-offset regimes (e.g. 1e9 + N(0,1)).
    x = window.astype(np.longdouble)
    shift = x[0]
    y = x - shift
    y_mean = np.mean(y)
    mu = float(shift + y_mean)
    d = y - y_mean
    var_ld = np.mean(d * d)
    if var_ld == 0.0:
        return {"mean": mu, "std": 0.0, "var": 0.0, "skew": float("nan"), "kurt": float("nan")}
    std_ld = np.sqrt(var_ld)
    skew = float(np.mean(d**3) / (std_ld**3))
    kurt = float(np.mean(d**4) / (var_ld**2) - 3.0)
    return {"mean": mu, "std": float(std_ld), "var": float(var_ld), "skew": skew, "kurt": kurt}


def _json_safe(obj):
    """Normalize non-finite floats to documented string tokens for strict RFC 8259 JSON."""
    if isinstance(obj, float):
        if math.isnan(obj):
            return "NaN"
        if math.isinf(obj):
            return "Infinity" if obj > 0 else "-Infinity"
        return obj
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    return obj


def rel_err(val: float, ref: float) -> float:
    if math.isnan(ref):
        return 0.0 if math.isnan(val) else float("inf")
    if math.isnan(val) or not math.isfinite(val):
        return float("inf")
    denom = max(abs(ref), 1e-12)
    return abs(val - ref) / denom


def run_regime(name: str, data: np.ndarray, w: int = 256, check_every: int = 50) -> dict:
    km = kymora.StreamingExtractor(window_size=w)
    nv = NaiveRawPowerSum(w)
    km_max = {k: 0.0 for k in ("mean", "std", "var", "skew", "kurt")}
    nv_max = {k: 0.0 for k in ("mean", "std", "var", "skew", "kurt")}

    for i, x in enumerate(data):
        xf = float(x)
        ready = km.push(xf)
        nv.push(xf)
        if ready and ((i - w + 1) % check_every == 0 or i == len(data) - 1):
            win = data[i - w + 1 : i + 1]
            rf = ref_stats(win)
            kf = km.compute(kind="fast")
            km_map = {
                "mean": float(kf[0]),
                "std": float(kf[1]),
                "var": float(kf[2]),
                "skew": float(kf[3]),
                "kurt": float(kf[4]),
            }
            nv_map = nv.stats()
            for k in km_max:
                km_max[k] = max(km_max[k], rel_err(km_map[k], rf[k]))
                nv_max[k] = max(nv_max[k], rel_err(nv_map[k], rf[k]))

    return {"regime": name, "window": w, "n_samples": len(data), "kymora_max_rel_err": km_max, "naive_max_rel_err": nv_max}


def main() -> None:
    rng = np.random.default_rng(42)
    w = 256
    n = 10_000

    regimes = [
        ("large_offset_1e9", 1e9 + rng.standard_normal(n)),
        ("large_offset_1e6", 1e6 + rng.standard_normal(n)),
        ("random_walk", np.cumsum(rng.standard_normal(n))),
        ("step_jump_1e6", np.concatenate([rng.standard_normal(n // 2), 1e6 + rng.standard_normal(n // 2)])),
        ("constant_42", np.full(n, 42.0)),
    ]

    # Burst NaN / inf & recovery test
    burst = rng.standard_normal(2000)
    burst[400] = float("nan")
    burst[450] = float("inf")
    burst[500] = float("-inf")
    km_b = kymora.StreamingExtractor(window_size=w)
    nan_during = False
    clean_after = True
    for i, x in enumerate(burst):
        ready = km_b.push(float(x))
        if not ready:
            continue
        if i == 500:
            kf = km_b.compute(kind="fast")
            nan_during = math.isnan(float(kf[0]))
        if i >= 500 + w + 10 and (i % 25 == 0 or i == len(burst) - 1):
            kf = km_b.compute(kind="fast")
            rf = ref_stats(burst[i - w + 1 : i + 1])
            if rel_err(float(kf[1]), rf["std"]) > 1e-9:
                clean_after = False

    results = [run_regime(name, arr, w=w) for name, arr in regimes]
    out_dir = Path("benchmarks/results/2026-12-19_streaming_stability")
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "kymora_version": kymora.__version__,
        "regimes": results,
        "nan_inf_recovery": {"nan_during_burst": nan_during, "clean_after_eviction": clean_after},
    }
    (out_dir / "stability_results.json").write_text(
        json.dumps(_json_safe(summary), indent=2, allow_nan=False), encoding="utf-8"
    )

    # Print markdown table
    print(f"# Adversarial Streaming Stability Results (kymora {kymora.__version__}, W={w}, N={n})")
    print()
    print("| Regime | Kymora max rel err (std) | Naive raw max rel err (std) | Kymora max rel err (kurt) | Naive raw max rel err (kurt) |")
    print("| :--- | :---: | :---: | :---: | :---: |")
    for r in results:
        km_s, nv_s = r["kymora_max_rel_err"]["std"], r["naive_max_rel_err"]["std"]
        km_k, nv_k = r["kymora_max_rel_err"]["kurt"], r["naive_max_rel_err"]["kurt"]
        print(f"| `{r['regime']}` | `{km_s:.2e}` | `{nv_s:.2e}` | `{km_k:.2e}` | `{nv_k:.2e}` |")
    print()
    print(f"NaN/inf burst -> NaN reported during burst: `{nan_during}`, clean recovery (rel err <= 1e-9) after eviction: `{clean_after}`")


if __name__ == "__main__":
    main()
