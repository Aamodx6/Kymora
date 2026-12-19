# FAQ

## Install / names

**What do I install?** `pip install kymora`, then `import kymora`.
The distribution, import, crate, and repo are all one name now.

**What about older package names?** All former development names are deleted — no shims, no
aliases. `import kymora` is the only supported spelling.

**Which Python versions?** 3.10–3.13, via prebuilt wheels (no Rust needed).
See [Install](install.md).

## Stability

**Is `feature_names()` order stable?** Yes — order and length are public
API. Reordering or removing a feature is a major-version change.

**What happens on NaN / bad input?** NaN is a value (row-wide propagation);
structural problems raise `ValueError`/`TypeError`. See
[Numerics and NaN policy](numerics.md).

## Performance

**What do the headline numbers mean?** `core33` medians from the committed
benchmark artifacts on one laptop (exploratory — hardware and threads are always
stated beside a number). Every published number traces to an artifact via
[CLAIMS.md](https://github.com/Kymora-org/Kymora/blob/main/CLAIMS.md).

**When should I *not* use this?** See
[When NOT to use Kymora](when-not-to-use.md).
