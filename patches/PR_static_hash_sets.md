# Accelerate kphf seed scoring with AVX2 for K=8 and K=16

This patch scores 32 candidate shifts at a time during non-greedy construction. It checks for AVX2 before the bucket loop on x86 and x86-64. Greedy modes, other bin capacities and CPUs without AVX2 keep the scalar scorer. The public API, table layout and lookup code are unchanged.

The scorer uses byte shuffles to sum the same powers of two as the scalar loop. It preserves the first-bucket restrictions, reserves seed zero when bumping, wraps AVX2 intrinsics in explicit `unsafe` blocks for Rust 2024 MSRV compatibility, and visits tied candidates in seed order. `Cargo.toml` and `Cargo.lock` are untouched.

## SortBump construction

Median wall time over nine interleaved release runs after warm-up, pinned to one Intel Core Ultra 7 265 core. Each build used the same 1,000,000 distinct `u32` keys, salt sequence and 1.5 times the space lower bound. The baseline was `9264c07` with deterministic salts.

| K | Load factor | Baseline (ns/key) | AVX2 (ns/key) | Speedup |
|---|---|---:|---:|---:|
| 8 | 0.9 | 201.89 | 43.07 | 4.69× |
| 16 | 0.8 | 201.39 | 36.69 | 5.49× |

Both configurations produced identical seed bytes and salts at every bump level. All one million lookups matched in each configuration.

## Verification

- Compared with exhaustive scalar scoring on randomized inputs, including ties, infeasible shifts and oversized final groups. A 65,538-group case exceeds the 32-bit accumulator range at K=16.
- Compared complete fixed-salt tables and every lookup for 100,000 keys with scalar and AVX2 scoring.
- All three release tests passed with default flags, `-C target-cpu=native` and `-C target-feature=-avx2`. The tests explicitly select scalar scoring because runtime AVX2 detection still succeeds on this CPU.

The checkout lacked the `ext/hashbrown` submodule, so full workspace verification remains open. Tests used the same sources and examples in an isolated offline workspace with Rust 1.100.1, cached compatible dependency versions and three unavailable unused dependencies omitted (`bitvec`, `fxhash`, `memsize`).

Full multi-scale benchmarks (10⁶ to 10⁸ keys) and frozen JSON receipts are archived in the companion technical note ([DOI `10.5281/zenodo.25392133`](https://doi.org/10.5281/zenodo.25392133), [repository](https://github.com/hamiltoneyeinc/simd-hash-heap-succ)).
