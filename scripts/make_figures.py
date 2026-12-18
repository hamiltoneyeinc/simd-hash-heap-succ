#!/usr/bin/env python3
"""Generate publication-grade true vector PDF figures for the Zenodo Technical Note
on AVX2 k-PtrHash construction, Balanced SimdQuickHeap, and dense 31-bit Static Successor.

Strict style compliance:
- Liberation Sans + DejaVu Sans mathtext (zero serif, zero Type 3 fonts).
- TrueType font embedding (pdf.fonttype = 42), zero raster elements.
- Exact placed width (6.2 in), 8.5-9.5 pt labels, Okabe-Ito colorblind-safe palette.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Liberation Sans"],
    "mathtext.fontset": "dejavusans",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.size": 8.5,
    "axes.titlesize": 9.2,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "legend.fontsize": 7.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.8,
})

C_BLUE = "#1f5a99"
C_ORANGE = "#d95f02"
C_TEAL = "#1b9e77"
C_PURPLE = "#7570b3"
C_SLATE = "#4a5568"
C_RED = "#c53030"

ROOT = Path(__file__).resolve().parent.parent
RDIR = ROOT / "results"
FDIR = ROOT / "figures"
FDIR.mkdir(parents=True, exist_ok=True)


def make_fig1_kptrhash() -> None:
    """Bit-identical AVX2 vs scalar k-PtrHash SortBump build time across 10^6, 10^7, 10^8 keys."""
    b2 = json.loads((RDIR / "bench2_results.json").read_text(encoding="utf-8"))
    f2 = json.loads((RDIR / "opus_falsifier_results.json").read_text(encoding="utf-8"))

    # Collect (n, k, scalar, avx2, ratio) from bench2 (1e6, 1e7) and falsifier (1e8)
    k8_rows, k16_rows = [], []
    for row in b2["kphf"]["e4a"]:
        sc = row["ns_per_key"]["scalar"]
        av = row["ns_per_key"]["avx2"]
        entry = (row["n"], sc, av, sc / av)
        if row["k"] == 8:
            k8_rows.append(entry)
        elif row["k"] == 16:
            k16_rows.append(entry)
    for row in f2["e4a_100m_table3_scale"]:
        entry = (row["n"], row["scalar_ns_per_key"], row["avx2_ns_per_key"], row["speedup"])
        if row["k"] == 8:
            k8_rows.append(entry)
        elif row["k"] == 16:
            k16_rows.append(entry)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.2, 2.45), sharey=True)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.86, bottom=0.19, wspace=0.12)

    for ax, rows, title in [
        (ax1, k8_rows, "(a) $k = 8, \\alpha = 0.9$ (0.231 b/k)"),
        (ax2, k16_rows, "(b) $k = 16, \\alpha = 0.8$ (0.041 b/k)"),
    ]:
        labels = ["$10^6$", "$10^7$", "$10^8$"]
        x = np.arange(len(rows))
        w = 0.34
        sc = [r[1] for r in rows]
        av = [r[2] for r in rows]
        sp = [r[3] for r in rows]
        ax.bar(x - w / 2, sc, w, color=C_SLATE, alpha=0.82, label="Upstream scalar")
        ax.bar(x + w / 2, av, w, color=C_BLUE, label="Bit-identical AVX2")
        for i in range(len(rows)):
            ax.text(x[i] - w / 2, sc[i] + 5, f"{sc[i]:.0f}", ha="center", va="bottom", fontsize=7.2, color=C_SLATE)
            ax.text(x[i] + w / 2, av[i] + 5, f"{av[i]:.1f}", ha="center", va="bottom", fontsize=7.2, color=C_BLUE, fontweight="bold")
            ax.text(x[i] + w / 2, av[i] + 32, f"{sp[i]:.2f}$\\times$", ha="center", va="bottom", fontsize=7.6, color=C_ORANGE, fontweight="bold")
        ax.set_title(title, loc="left", fontweight="bold", pad=5)
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_xlabel("Distinct keys ($n$)")
        ax.set_ylim(0, 405)
        ax.set_yticks([0, 100, 200, 300, 400])
        ax.grid(True, axis="y", color="#e2e8f0", lw=0.6)

    ax1.set_ylabel("Construction time (ns / key)")
    ax1.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.9, loc="upper left", handlelength=1.4)

    fig.savefig(FDIR / "fig1_kptrhash_build.pdf", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def make_fig2_quickheap() -> None:
    """Two-panel QuickHeap figure:
    (a) Pinned P-core 7-rep #[inline(never)] benchmark (Balanced vs Default vs LayerSizeDependentPivot).
    (b) Adversarial decreasing-duplicate layer growth (10,194 vs 48 layers).
    """
    f2 = json.loads((RDIR / "opus_falsifier_results.json").read_text(encoding="utf-8"))
    b2 = json.loads((RDIR / "bench2_results.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.2, 2.65), gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.subplots_adjust(left=0.09, right=0.98, top=0.86, bottom=0.22, wspace=0.28)

    rows = f2["e3b_opus_f1_f2_falsifier"]
    short_labels = [
        "Mono\n$2^{15}$", "Mono\n$2^{20}$",
        "Sort\n$2^{15}$", "Sort\n$2^{20}$",
        "Rand\n$2^{15}$", "Rand\n$2^{20}$",
    ]
    x = np.arange(len(rows))
    w = 0.26

    def_med = [r["upstream_default_med"] for r in rows]
    lsd_med = [r["upstream_lsd_med"] for r in rows]
    bal_med = [r["balanced_noinline_med"] for r in rows]

    def_err = [[m - min(r["raw_default"]) for m, r in zip(def_med, rows)],
               [max(r["raw_default"]) - m for m, r in zip(def_med, rows)]]
    lsd_err = [[m - min(r["raw_lsd"]) for m, r in zip(lsd_med, rows)],
               [max(r["raw_lsd"]) - m for m, r in zip(lsd_med, rows)]]
    bal_err = [[m - min(r["raw_balanced_noinline"]) for m, r in zip(bal_med, rows)],
               [max(r["raw_balanced_noinline"]) - m for m, r in zip(bal_med, rows)]]

    ax1.bar(x - w, def_med, w, color=C_SLATE, alpha=0.82, label="Upstream Default")
    ax1.errorbar(x - w, def_med, yerr=def_err, fmt="none", ecolor="#1a202c", elinewidth=0.75, capsize=1.5)
    ax1.bar(x, lsd_med, w, color=C_ORANGE, alpha=0.85, label="Upstream LSD Pivot")
    ax1.errorbar(x, lsd_med, yerr=lsd_err, fmt="none", ecolor="#1a202c", elinewidth=0.75, capsize=1.5)
    ax1.bar(x + w, bal_med, w, color=C_BLUE, label="Balanced (no-inline)")
    ax1.errorbar(x + w, bal_med, yerr=bal_err, fmt="none", ecolor="#1a202c", elinewidth=0.75, capsize=1.5)

    ax1.set_title("(a) Pinned P-core i64 queues (7 reps, min–max)", loc="left", fontweight="bold", pad=5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(short_labels, fontsize=7.4)
    ax1.set_ylabel("Median time (ns / push+pop)")
    ax1.set_ylim(0, 39)
    ax1.set_yticks([0, 10, 20, 30])
    ax1.grid(True, axis="y", color="#e2e8f0", lw=0.6)
    ax1.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.92, loc="upper right", fontsize=7.0, handlelength=1.2)

    # Panel B: Adversarial layer growth (log y)
    adv = b2["simdquickheap"]["e3a"]
    ns = [r["n"] for r in adv]
    up_l = [r["upstream_layers"] for r in adv]
    bal_l = [r["balanced_layers"] for r in adv]

    ax2.loglog(ns, up_l, color=C_RED, lw=1.7, marker="o", ms=4.0, label="Upstream SimdQuickHeap")
    ax2.loglog(ns, bal_l, color=C_BLUE, lw=1.7, marker="^", ms=4.2, label="Balanced (48-layer cap)")
    ax2.annotate("10,194 layers\n(20.97 ns/op)", xy=(262144, 10194), xytext=(22000, 3200),
                 fontsize=7.1, color=C_RED, fontweight="bold", ha="center",
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=0.8))
    ax2.annotate("48 layers\n(9.92 ns/op)", xy=(262144, 48), xytext=(45000, 180),
                 fontsize=7.1, color=C_BLUE, fontweight="bold", ha="center",
                 arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=0.8))

    ax2.set_title("(b) Adversarial duplicate trace", loc="left", fontweight="bold", pad=5)
    ax2.set_xlabel("Trace scale ($n$)")
    ax2.set_ylabel("Active heap layers (log scale)")
    ax2.set_xticks(ns)
    ax2.set_xticklabels(["$2^{12}$", "$2^{14}$", "$2^{16}$", "$2^{18}$"])
    ax2.set_ylim(25, 90000)
    ax2.grid(True, which="major", axis="y", color="#e2e8f0", lw=0.6)
    ax2.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.92, loc="upper left", fontsize=6.9, handlelength=1.4)

    fig.savefig(FDIR / "fig2_quickheap_perf_and_adversary.pdf", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def make_fig3_successor() -> None:
    """Dense 31-bit static successor: BitmapSucc480 vs verbatim STree16 (1 GB & 4 GB, 1t & 6t)."""
    b1 = json.loads((RDIR / "bench1_results.json").read_text(encoding="utf-8"))
    # Extract AVX2 rows from bench1_results.json
    m = {}
    for case in b1["static_search_tree"]["cases"]:
        nkeys = case["n"]
        for t in case["timings"]:
            m[(nkeys, t["threads"])] = {
                "stree_ns": t["STree16"]["ns_per_query"],
                "bitmap_prefetch_ns": t["BitmapSucc480_prefetch32"]["ns_per_query"],
            }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.2, 2.35), gridspec_kw={"width_ratios": [1.3, 1.0]})
    fig.subplots_adjust(left=0.09, right=0.98, top=0.86, bottom=0.20, wspace=0.28)

    configs = [
        (250_000_000, 1, "1 GB\n1 thread"),
        (250_000_000, 6, "1 GB\n6 threads"),
        (1_000_000_000, 1, "4 GB\n1 thread"),
        (1_000_000_000, 6, "4 GB\n6 threads"),
    ]
    x = np.arange(len(configs))
    w = 0.34
    st = [m[(k, t)]["stree_ns"] for k, t, _ in configs]
    bm = [m[(k, t)]["bitmap_prefetch_ns"] for k, t, _ in configs]
    sp = [s / b for s, b in zip(st, bm)]

    ax1.bar(x - w / 2, st, w, color=C_SLATE, alpha=0.82, label="Extracted STree16")
    ax1.bar(x + w / 2, bm, w, color=C_TEAL, label="BitmapSucc480 (pf=32)")
    for i in range(len(configs)):
        ax1.text(x[i] - w / 2, st[i] + 0.6, f"{st[i]:.1f}", ha="center", va="bottom", fontsize=7.1, color=C_SLATE)
        ax1.text(x[i] + w / 2 + 0.03, bm[i] + 0.6, f"{bm[i]:.1f}", ha="center", va="bottom", fontsize=7.1, color=C_TEAL, fontweight="bold")
        ax1.text(x[i] + w / 2 + 0.06, bm[i] + 3.8, f"{sp[i]:.2f}$\\times$", ha="center", va="bottom", fontsize=7.2, color=C_ORANGE, fontweight="bold")

    ax1.set_title("(a) Dense 31-bit successor wall time (AVX2)", loc="left", fontweight="bold", pad=5)
    ax1.set_xticks(x)
    ax1.set_xticklabels([c[2] for c in configs], fontsize=7.6)
    ax1.set_ylabel("Median wall time (ns / query)")
    ax1.set_ylim(0, 42)
    ax1.set_yticks([0, 10, 20, 30, 40])
    ax1.grid(True, axis="y", color="#e2e8f0", lw=0.6)
    ax1.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.92, loc="upper left", handlelength=1.4)

    # Panel B: Memory footprint crossover vs N (31-bit keys)
    n_grid = np.logspace(6, 9, 80)  # 1M to 1B keys
    stree_gb = (4.2614 * n_grid / 1e9)  # ~4.26 bytes/key
    bitmap_gb = np.full_like(n_grid, 0.28633)  # fixed 286.3 MB

    ax2.loglog(n_grid, stree_gb, color=C_SLATE, lw=1.6, label="STree16 (~4.26 B/key)")
    ax2.loglog(n_grid, bitmap_gb, color=C_TEAL, lw=1.7, label="BitmapSucc480 (286 MB)")
    ax2.axvline(71.6e6, color=C_ORANGE, ls=":", lw=1.1)
    ax2.scatter([71.6e6], [0.28633], color=C_ORANGE, s=26, zorder=5)
    ax2.annotate("Crossover\n$N \\approx 71.6\\mathrm{M}$", xy=(71.6e6, 0.28633), xytext=(4e6, 1.0),
                 fontsize=7.1, color=C_ORANGE, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=0.8))
    ax2.annotate("14.9$\\times$ smaller\nat $10^9$ keys", xy=(1e9, 0.28633), xytext=(1.1e8, 0.03),
                 fontsize=7.1, color=C_TEAL, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=0.8))

    ax2.set_title("(b) Space scope (31-bit dense universe)", loc="left", fontweight="bold", pad=5)
    ax2.set_xlabel("Number of keys ($N$)")
    ax2.set_ylabel("Index footprint (GB, log scale)")
    ax2.set_ylim(0.003, 10)
    ax2.set_xticks([1e6, 1e7, 1e8, 1e9])
    ax2.grid(True, which="major", axis="y", color="#e2e8f0", lw=0.6)
    ax2.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.94, loc="lower right", fontsize=6.9, handlelength=1.4)

    fig.savefig(FDIR / "fig3_successor_pareto.pdf", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    make_fig1_kptrhash()
    make_fig2_quickheap()
    make_fig3_successor()
    print("TECHNOTE_FIGURES_OK")
