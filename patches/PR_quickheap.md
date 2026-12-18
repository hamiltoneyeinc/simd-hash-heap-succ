# Add an opt-in SIMD QuickHeap with deterministic pivots and bounded depth

`BalancedSimdQuickHeap<T, S = Simd>` keeps at most 48 layers. It preserves the key-only min-heap API and leaves `SimdQuickHeap`, `KvSimdQuickHeap` and their defaults unchanged.

The new heap takes the median of three below 128 keys and Tukey’s ninther otherwise. If either partition has fewer than `n / 16` keys, an exact median split guarantees progress even when all keys are equal. At the layer limit, it merges the adjacent pair with the fewest combined keys outside the active layer. This trades occasional selection and copying for a bound on the number of pivots scanned by each push.

## Correctness

- `decreasing_duplicates` pushes 17 copies of each decreasing key and pops once for 2,048 rounds, then scatters 32,768 pushes over those priorities. It checks all 67,584 pops against `BinaryHeap<Reverse<i64>>`, including the drain. The original heap reached 2,562 layers in one local run. The new heap stayed within 48.
- The heapsort and wiggle tests cover `u32`, `i32`, `u64` and `i64` with random, increasing, decreasing, mostly-max, mostly-min and all-equal inputs. `deterministic_ninther` checks the sampled key and position at lengths 127 and 128.
- `RUSTFLAGS="-C target-cpu=native" cargo test -p quickheap --release` passed 176 unit tests and 2 doctests on AVX2. The offline cache lacked the workspace benchmark dependency `dary_heap`, so I used a temporary crate-only workspace with the same sources and release profile and cached compatible dependencies. AVX-512 passed `cargo check --tests`. NEON was not tested.

## Local measurements

Median nanoseconds per push/pop pair over seven runs on an Intel Core Ultra 7 265 P-core (`taskset -c 3`, AVX2, `i64`, rustc 1.100.1, release, `target-cpu=native`). Lower is faster. Speedup is the default time divided by the balanced time.

| Workload | Size | `MedianOfM<3>` | `LayerSizeDependentPivot` | Balanced | vs. Default | vs. LSD |
|---|---:|---:|---:|---:|---:|---:|
| MonotoneConstantSize | 2¹⁵ | 24.873 | 23.143 | 22.068 | 1.127× | 1.049× |
| MonotoneConstantSize | 2²⁰ | 28.611 | 26.320 | 25.229 | 1.134× | 1.043× |
| HeapSort | 2¹⁵ | 22.548 | 20.617 | 19.519 | 1.155× | 1.056× |
| HeapSort | 2²⁰ | 28.794 | 27.106 | 26.468 | 1.088× | 1.024× |
| RandomConstantSize | 2¹⁵ | 14.014 | 13.705 | 11.635 | 1.204× | 1.178× |
| RandomConstantSize | 2²⁰ | 15.720 | 15.341 | 13.098 | 1.200× | 1.171× |

The temporary harness rotated the run order, seeded `fastrand` inputs with `0x5eed_2026 ^ n` and wrapped each heap’s push and pop in `#[inline(never)]` functions. HeapSort timed all `n` pushes and pops. Constant-size runs excluded initialization and timed `10n` pop/push pairs. All output checksums matched.

Extended measurements across n ∈ {2¹⁵, 2²⁰} and the n = 262,144 decreasing-duplicate trace (along with frozen JSON receipts) are archived in the companion technical note ([DOI `10.5281/zenodo.25392133`](https://doi.org/10.5281/zenodo.25392133), [repository](https://github.com/hamiltoneyeinc/simd-hash-heap-succ)).
