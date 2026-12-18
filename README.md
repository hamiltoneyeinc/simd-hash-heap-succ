# Engineering Notes on Three SIMD Data-Structure Kernels

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25392133.svg)](https://doi.org/10.5281/zenodo.25392133)

**Author:** Christopher Hamilton (Independent Researcher, ORCID [0009-0007-5367-8615](https://orcid.org/0009-0007-5367-8615))  
**Contact:** `christopherhamiltonresearch@gmail.com`  
**Zenodo DOI (`v1.0.0`):** [`10.5281/zenodo.25392133`](https://doi.org/10.5281/zenodo.25392133)  
**Technical Note PDF (8 pages, `v1.0.0`):** [`main.pdf`](main.pdf) ([LaTeX source](main.tex), [bibliography](refs.bib), [figure script](scripts/make_figures.py))  
**Overview:** https://hamiltoneyeinc.github.io/posts/simd-hash-heap-succ-20261218/

*Technical note notice: This note has not undergone formal peer review. All benchmarks were measured on one Intel Core Ultra 7 265 workstation (x86-64 AVX2, `rustc 1.100.1`) without exclusive CPU reservation or frequency locking; negative results and scope limitations are documented in `main.pdf`. AI tools assisted with implementation, benchmark scripting, and manuscript preparation, and the author takes full responsibility for all claims.*

## Abstract

We document three AVX2 engineering studies and reproducible Rust benchmarks measured on one Intel Core Ultra 7 265 workstation covering static $k$-perfect hashing, comparison-based priority queues, and dense integer successor search. First, a 32-lane AVX2 byte-shuffle scorer for non-greedy $k$-PtrHash construction achieves $3.76\times$ to $5.14\times$ build speedups across $10^6$ to $10^8$ distinct keys with bit-identical seeds, salts, recursive bump tables, and lookups. Second, `BalancedSimdQuickHeap` combines a deterministic ninther pivot, an exact-median fallback on $1:15$ skew, and a 48-layer merge cap to cap depth on decreasing-duplicate traces ($48$ versus $10{,}194$ layers at $n = 262{,}144$, where `BinaryHeap` remains fastest at $6.86$ versus $9.92\text{ ns/op}$) while reducing pinned single-core time by $1.12\times$ to $1.27\times$ over default `SimdQuickHeap` and $1.03\times$ to $1.22\times$ over `LayerSizeDependentPivot` across six configurations (three workloads at $2^{15}$ and $2^{20}$) under `#[inline(never)]`. Third, for dense 31-bit value-only successor queries (space crossover $N \approx 71.6\text{M}$; tested at $2.5 \times 10^8$ and $10^9$ keys), a 480-bit cache-line bitmap with distance-32 prefetching improves median wall time per query (inverse throughput) by $3.63\times$ single-threaded and $2.75\times$ on six threads over an extracted 16-way static search tree at $N = 10^9$ in $14.88\times$ less memory ($286.3\text{ MB}$ versus $4.26\text{ GB}$).

## Upstream Patches & Summary

| Component | Baseline Pinned | Patch / Artifact | Key Verified Result |
|---|---|---|---|
| `k-PtrHash` AVX2 scorer | `static-hash-sets@9264c07` | [`patches/kphf-avx2-scoring.patch`](patches/kphf-avx2-scoring.patch) (`+234/-5`) | $3.76\times$–$5.14\times$ faster build ($10^6$–$10^8$ keys); bit-identical seeds, salts, and lookups |
| `BalancedSimdQuickHeap` | `quickheap@aeced38` | [`patches/quickheap-balanced.patch`](patches/quickheap-balanced.patch) (`+237/-3`) | Caps decreasing-duplicate depth at 48 vs. 10,194 layers ($n=262{,}144$); $1.12\times$–$1.27\times$ vs. default and $1.03\times$–$1.22\times$ vs. LSD across six pinned workloads (`1.09×`–`1.20×` / `1.02×`–`1.18×` in standalone PR harness) |
| `BitmapSucc480` (specialized) | `static-search-tree@e05b215` (extracted hot loop) | Documented in `main.pdf` + `results/` | $3.63\times$ (1T) / $2.75\times$ (6T) faster inverse throughput at $N=10^9$ dense 31-bit keys in $14.88\times$ less memory (value-only; space crossover $N \approx 71.6\text{M}$) |
| Negative results | — | Documented in `main.pdf` | Explicit null/negative findings for cubic $k$-PtrHash remap, 24-bit prefix directory, and `QuadRank3C` compact rank layout |

## Contents

- `main.tex`, `refs.bib`, `main.pdf`: Single canonical LaTeX source, bibliography, and deterministic compiled PDF.
- `figures/`: True vector PDF figures (`fig1_kptrhash_build.pdf`, `fig2_quickheap_perf_and_adversary.pdf`, `fig3_successor_pareto.pdf`).
- `assets/visual_proof_card.png`: Summary visual exhibit (`1200x675`).
- `scripts/make_figures.py`: Reproducible figure generator reading `results/*.json`.
- `results/`: Frozen JSON receipts (`bench1_results.json`, `bench2_results.json`, `opus_falsifier_results.json`).
- `patches/`: Clean, backwards-compatible upstream patches (`kphf-avx2-scoring.patch`, `quickheap-balanced.patch`) and standalone PR descriptions (`PR_static_hash_sets.md`, `PR_quickheap.md`).
- `CITATION.cff`, `zenodo.json`, `SHA256SUMS`, `LICENSE`: Citation, archive metadata, checksums, and CC-BY-4.0 license.

## Reproduction Commands

### 1. Apply and Test Upstream Patches

```bash
# Patch 1: static-hash-sets (commit 9264c07)
git clone --recurse-submodules https://github.com/RagnarGrootKoerkamp/static-hash-sets
cd static-hash-sets && git checkout 9264c07
git apply ../patches/kphf-avx2-scoring.patch
RUSTFLAGS="-C target-cpu=native" cargo test -p kphf --release

# Patch 2: quickheap (commit aeced38)
git clone https://github.com/RagnarGrootKoerkamp/quickheap
cd quickheap && git checkout aeced38
git apply ../patches/quickheap-balanced.patch
RUSTFLAGS="-C target-cpu=native" cargo test -p quickheap --release
```

### 2. Regenerate Figures and Compile Technical Note

```bash
python3 scripts/make_figures.py
SOURCE_DATE_EPOCH=1797552000 pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
SOURCE_DATE_EPOCH=1797552000 pdflatex -interaction=nonstopmode -halt-on-error main.tex
SOURCE_DATE_EPOCH=1797552000 pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

## Citation

```bibtex
@misc{hamilton2026simdkernels,
  author    = {Christopher Hamilton},
  title     = {Engineering Notes on Three SIMD Data-Structure Kernels: Bit-Identical k-PtrHash Construction, Rebalanced QuickHeaps, and Dense 31-Bit Static Successor Search},
  year      = {2026},
  month     = dec,
  publisher = {Zenodo},
  version   = {1.0.0},
  doi       = {10.5281/zenodo.25392133},
  url       = {https://doi.org/10.5281/zenodo.25392133}
}
```
