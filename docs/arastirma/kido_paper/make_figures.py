"""Makale şekilleri: yalnız mevcut deney çıktılarından (toplu sayılar) üretilir; yeni deney yok, çocuk görüntüsü yok.
Girdi (yerel, git dışı): data/ciktilar/sinif_duzeyi/*.csv, docs/final_model/test_once_result.json, data/composition/degerlendirme_dev15*.json.
Çıktı: docs/arastirma/kido_paper/figures/*.svg (metin tabanlı SVG; pre-commit denetimi PNG'yi reddeder).
Çalıştırma: .venv/Scripts/python docs/arastirma/kido_paper/make_figures.py"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[3]
GR = ROOT / "data" / "ciktilar" / "sinif_duzeyi"
CO = ROOT / "data" / "composition"
OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"svg.fonttype": "path", "svg.hashsalt": "kido", "font.family": "DejaVu Sans", "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25})
BLUE, ORANGE, GRAY, GREEN, RED = "#3b6ea8", "#d98b2b", "#8a8a8a", "#4c9a6a", "#c0504d"


def save(fig, name):
    fig.savefig(OUT / f"{name}.svg", format="svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)


def box(ax, x, y, w, h, text, fc="#eef3f9", ec=BLUE, fs=7.2, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", color="#444", lw=1.1))


def fig_arch_grade():
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.set_xlim(0, 22); ax.set_ylim(0, 10.5); ax.axis("off"); ax.grid(False)
    box(ax, 0.2, 4.4, 2.6, 1.8, "KIDO drawing\n(512x362, RGB)\n9,228 pool\n(train+val)", fc="#f4f4f4", ec=GRAY)
    box(ax, 3.8, 7.4, 3.6, 2.2, "Approach B\n26 interpretable measures\n(composition, colour, line/structure)", fc="#fbf1e3", ec=ORANGE)
    box(ax, 8.2, 7.4, 3.6, 2.2, "Logistic / ridge /\nHistGradientBoosting\n(+ ordinal variants)", fc="#fbf1e3", ec=ORANGE)
    box(ax, 3.8, 3.7, 3.6, 3.2, "Input condition\nraw  |  trace-neutral\n(paper/edge/scan trace\nwhitened by drawing mask)")
    box(ax, 8.2, 4.7, 3.6, 1.6, "ConvNeXt-Tiny (ImageNet)\n320 px, 6 epochs, AdamW")
    box(ax, 12.6, 5.6, 3.4, 1.3, "C1: 8-way softmax\n(label smoothing 0.1)")
    box(ax, 12.6, 3.8, 3.4, 1.3, "C2: 7 cumulative logits\n(CORAL-like ordinal head)")
    box(ax, 16.8, 4.7, 2.2, 1.6, "Median of\nclass distribution\n(or soft vote D1)", fs=6.4)
    box(ax, 19.4, 4.7, 2.4, 1.6, "Ordinal temperature\nscaling (T=1.628)\n+ 80% interval", fc="#e8f3ec", ec=GREEN, fs=7)
    for a, b in [((2.8, 5.3), (3.8, 5.3)), ((7.4, 5.3), (8.2, 5.5)), ((11.8, 5.5), (12.6, 6.2)), ((11.8, 5.5), (12.6, 4.4)),
                 ((16, 6.2), (16.8, 5.6)), ((16, 4.4), (16.8, 5.4)), ((19, 5.5), (19.4, 5.5)), ((2.8, 5.9), (3.8, 8.1)), ((7.4, 8.5), (8.2, 8.5))]:
        arrow(ax, *a, *b)
    box(ax, 0.2, 0.5, 21.6, 1.7,
        "Evaluation protocol: 5-fold StratifiedGroupKFold, group = school+section (seed 42; extra training seeds 1, 2); school/section never split.  "
        "Out-of-fold (OOF) results are model-selection evidence.\nOfficial test split (1,632) locked; opened once, after the final configuration was frozen, only as a gross-failure check "
        "(98.7% of test drawings come from sections also in train).", fc="#fdf1f0", ec=RED, fs=6.8)
    ax.set_title("Fig. 1. Grade-level estimation pipeline and evaluation protocol", loc="left", fontsize=10)
    save(fig, "fig1_architecture_grade")


def fig_arch_comp():
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.set_xlim(0, 22); ax.set_ylim(0, 9.5); ax.axis("off"); ax.grid(False)
    box(ax, 0.2, 3.6, 2.8, 2.0, "Drawing\n(15 development\nsamples only)", fc="#f4f4f4", ec=GRAY)
    box(ax, 4.0, 6.2, 4.2, 2.2, "A: deterministic measures\n(colour hue bins, 3x3 ink map)\nno semantic fields", fc="#fbf1e3", ec=ORANGE)
    box(ax, 4.0, 1.0, 4.2, 2.2, "B: local VLM only\nQwen3-VL-4B (nf4)\nprompt v2 / v3", fc="#eef3f9", ec=BLUE)
    box(ax, 9.2, 3.6, 4.2, 2.2, "C: VLM prompt + measured facts\n(colours present, inked regions)", fc="#eef3f9", ec=BLUE)
    box(ax, 14.4, 3.6, 3.4, 2.2, "Optional constrained\ndecoding (JSON schema,\nlm-format-enforcer)", fc="#e8f3ec", ec=GREEN)
    box(ax, 18.6, 3.6, 3.2, 2.2, "Structured JSON:\nfigures, objects,\nscene, colours, unclear")
    box(ax, 9.2, 0.2, 12.6, 1.8, "Scoring against one human annotator (closed lexicon, 3x3 regions): object P/R, hallucination, region, colour Jaccard, schema validity, "
        "time, VRAM.\nNo psychological or emotional inference; the frozen emotion classifier is not used.", fc="#fdf1f0", ec=RED, fs=6.8)
    for a, b in [((3.0, 4.6), (4.0, 7.2)), ((3.0, 4.6), (4.0, 2.1)), ((8.2, 7.0), (9.2, 5.2)), ((8.2, 2.3), (9.2, 4.3)),
                 ((13.4, 4.7), (14.4, 4.7)), ((17.8, 4.7), (18.6, 4.7)), ((20.2, 3.6), (20.2, 2.0))]:
        arrow(ax, *a, *b)
    ax.set_title("Fig. 2. Composition-summary pilot (exploratory)", loc="left", fontsize=10)
    save(fig, "fig2_architecture_composition")


def fig_models():
    c = pd.read_csv(GR / "sonuc_D1_birincil.csv").set_index("model")
    s = pd.read_csv(GR / "sonuc_S_ozet.csv").set_index("model")
    rows = [("Always-median (4)", "hep_medyan", GRAY), ("B: HGB regression (26 measures)", "B_hgb_regresyon", ORANGE),
            ("B: ordinal HGB (26 measures)", "B_ordinal_hgb", ORANGE), ("C1 raw (8-way)", "C1_ham", BLUE), ("C2 raw (ordinal)", "C2_ham", BLUE),
            ("D1a raw (C1+C2)", "D1a_ham", BLUE), ("C1 neutral", "C1_notr", "#7aa5d2"), ("C2 neutral", "C2_notr", "#7aa5d2"),
            ("D1a neutral", "D1a_notr", "#7aa5d2")]
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    for i, (lab, key, col) in enumerate(rows):
        r = c.loc[key]
        ax.errorbar(r.mae, i, xerr=[[r.mae - r.mae_lo], [r.mae_hi - r.mae]], fmt="o", color=col, capsize=3)
    pr = c.loc["seviye_bilen_medyan(ayricalikli)"]
    ax.axvspan(pr.mae_lo, pr.mae_hi, color=GREEN, alpha=0.15)
    ax.axvline(pr.mae, color=GREEN, ls="--", lw=1)
    ax.text(pr.mae + 0.01, len(rows) - 0.55, "level-aware median\n(privileged: uses true level) 0.825", color=GREEN, fontsize=7.5, va="top")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows]); ax.invert_yaxis()
    ax.set_xlabel("Out-of-fold MAE in grades (95% section-bootstrap CI; seed 42)")
    ax.set_title("Fig. 3. Grade-level MAE across approaches (lower is better; D1a not adopted)", loc="left", fontsize=10)
    save(fig, "fig3_model_comparison")


def fig_raw_neutral():
    d = pd.read_csv(GR / "sonuc_C_farklar.csv").set_index(["a", "b"])
    keys = [("C1_notr", "C1_ham", "C1: neutral - raw"), ("C2_notr", "C2_ham", "C2: neutral - raw")]
    fig, ax = plt.subplots(figsize=(5.8, 2.6))
    for i, (a, b, lab) in enumerate(keys):
        r = d.loc[(a, b)]
        ax.errorbar(r.dMAE, i, xerr=[[r.dMAE - r.lo], [r.hi - r.dMAE]], fmt="o", color=BLUE, capsize=3)
        ax.text(r.hi + 0.005, i, f"+{r.dMAE:.3f}", va="center", fontsize=8)
    ax.axvline(0, color="#444", lw=0.8)
    ax.set_yticks(range(len(keys))); ax.set_yticklabels([k[2] for k in keys]); ax.invert_yaxis(); ax.set_xlim(-0.02, 0.2)
    ax.set_xlabel("Paired difference in OOF MAE (grades), 95% CI; >0 = neutral input worse")
    ax.set_title("Fig. 4. Raw vs. trace-neutral input (seed 42)", loc="left", fontsize=10)
    save(fig, "fig4_raw_vs_neutral")


def fig_seeds():
    t = pd.read_csv(GR / "sonuc_S_seed_tablo.csv")
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    for i, (m, col) in enumerate([("C1", BLUE), ("C2", ORANGE), ("D1a", GREEN)]):
        v = t[t.model == m].sort_values("seed")
        ax.scatter([i] * len(v), v.mae, color=col, zorder=3)
        ax.hlines(v.mae.mean(), i - 0.25, i + 0.25, color=col)
        ax.text(i + 0.3, v.mae.mean(), f"{v.mae.mean():.3f}\n±{v.mae.std(ddof=1):.3f}", fontsize=7.5, va="center")
    ax.set_xticks(range(3)); ax.set_xticklabels(["C1 raw", "C2 raw", "D1a raw"]); ax.set_xlim(-0.5, 2.9)
    ax.set_ylabel("OOF MAE (3 training seeds: 42, 1, 2)")
    ax.set_title("Fig. 5. Seed validation", loc="left", fontsize=10)
    save(fig, "fig5_seeds")


def fig_neighbor():
    d = pd.read_csv(GR / "sonuc_K_farklar.csv").set_index("aday")
    names = {"e1s075": "Gaussian soft labels σ=0.75", "e1s100": "Gaussian soft labels σ=1.0", "e2": "squared-CDF + 0.1·CE"}
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    for i, k in enumerate(names):
        r = d.loc[k]
        ax.errorbar(r.dMAE, i, xerr=[[r.dMAE - r.dMAE_lo], [r.dMAE_hi - r.dMAE]], fmt="o", color=BLUE, capsize=3)
    ax.axvline(0, color="#444", lw=0.8); ax.axvline(-0.03, color=RED, ls="--", lw=1)
    ax.text(-0.031, 2.45, "pre-specified (author-defined)\nthreshold -0.03", color=RED, fontsize=7.5, ha="right", va="bottom")
    ax.set_yticks(range(3)); ax.set_yticklabels(list(names.values())); ax.invert_yaxis(); ax.set_xlim(-0.06, 0.07)
    ax.set_xlabel("ΔMAE vs. C2 raw (seed 42), 95% CI; <0 = better")
    ax.set_title("Fig. 6. Neighbour-tolerant objectives", loc="left", fontsize=10)
    save(fig, "fig6_neighbour_tolerant")


def fig_calibration():
    test = json.load(open(ROOT / "docs" / "final_model" / "test_once_result.json", encoding="utf-8"))["metrikler"]
    oof = pd.read_csv(GR / "sonuc_T_aralik.csv").set_index("durum")
    panels = [("OOF: predicted ±1 mass", [oof.loc["once", "ort_pm1_kutlesi"], oof.loc["sonra", "ort_pm1_kutlesi"]], oof.loc["sonra", "gozlenen_pm1"], "observed"),
              ("OOF: 80% interval coverage", [oof.loc["once", "kapsama"], oof.loc["sonra", "kapsama"]], 0.8, "nominal"),
              ("TEST (one-time): predicted ±1 mass", [test["kalibrasyon_once"]["ort_pm1_kutlesi"], test["kalibrasyon_sonra"]["ort_pm1_kutlesi"]], test["kalibrasyon_sonra"]["gozlenen_pm1"], "observed"),
              ("TEST (one-time): 80% interval coverage", [test["kalibrasyon_once"]["aralik80_kapsama"], test["kalibrasyon_sonra"]["aralik80_kapsama"]], 0.8, "nominal")]
    fig, axs = plt.subplots(1, 4, figsize=(11.5, 3.0))
    for ax, (title, vals, ref, rl), col in zip(axs, panels, [BLUE, BLUE, ORANGE, ORANGE]):
        ax.bar([0, 1], vals, color=col, width=0.55)
        ax.axhline(ref, color=RED, ls="--", lw=1); ax.text(1.4, ref + 0.02, f"{rl} {ref:.3f}", color=RED, fontsize=7, ha="right")
        for i, v in enumerate(vals):
            ax.text(i, v / 2, f"{v:.3f}", ha="center", color="white", fontsize=8)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["before T", "after T"]); ax.set_ylim(0, 1.05); ax.set_title(title, fontsize=8, loc="left")
    fig.suptitle("Fig. 7. Ordinal temperature scaling (C2 raw). OOF: cross-fitted T. TEST: T=1.628 from OOF, test labels unused; test shares sections with training (optimistic)", x=0.01, y=1.04, ha="left", fontsize=8.5)
    save(fig, "fig7_calibration")


def fig_composition():
    ev = {}
    for f in ("degerlendirme_dev15_v3.json", "degerlendirme_dev15_cd.json", "degerlendirme_dev15.json"):
        ev.update(json.load(open(CO / f, encoding="utf-8"))["yaklasimlar"])
    sm = {}
    for n in ["qwen3vl4b_B_v2", "qwen3vl4b_B_v3", "qwen3vl4b_B_v3_cd", "qwen3vl4b_C_v2", "qwen3vl4b_C_v3", "qwen3vl4b_C_v3_cd"]:
        sm[n] = json.load(open(CO / "runs" / f"summary_{n}.json", encoding="utf-8"))["sema_uyumlu"] / 15
    names = ["qwen3vl4b_B_v2", "qwen3vl4b_B_v3", "qwen3vl4b_B_v3_cd", "qwen3vl4b_C_v2", "qwen3vl4b_C_v3", "qwen3vl4b_C_v3_cd"]
    labs = ["B\nv2", "B\nv3", "B v3\n+constr.", "C\nv2", "C\nv3", "C v3\n+constr."]
    key = "katı_tum_ayristirilan"
    fig, axs = plt.subplots(1, 3, figsize=(10, 3.1))
    spec = [("Schema validity (first attempt; no CI)", [sm[n] for n in names], 0.95, "threshold ≥ 0.95", True),
            ("Hallucination rate (lower better)", [ev[n][key]["halusinasyon_orani"] for n in names], 0.20, "threshold ≤ 0.20", False),
            ("Recall of reference objects", [ev[n][key]["recall"] for n in names], 0.50, "threshold ≥ 0.50", True)]
    for ax, (title, vals, thr, tl, higher) in zip(axs, spec):
        cols = [GREEN if (v >= thr if higher else v <= thr) else RED for v in vals]
        ax.bar(range(6), vals, color=cols)
        if "Hallucination" in title or "Recall" in title:
            k2 = "halusinasyon_orani" if "Hallucination" in title else "recall"
            lo = [ev[n][key]["ga95"][k2][0] for n in names]; hi = [ev[n][key]["ga95"][k2][1] for n in names]
            ax.errorbar(range(6), vals, yerr=[[v - l for v, l in zip(vals, lo)], [h - v for v, h in zip(vals, hi)]], fmt="none", ecolor="#222", capsize=2, lw=0.9)
        ax.axhline(thr, color="#444", ls="--", lw=1); ax.text(-0.4, thr + 0.02, tl, fontsize=7, va="bottom", ha="left")
        for i, v in enumerate(vals):
            ax.text(i, v + 0.015, f"{v:.2f}", ha="center", fontsize=7)
        ax.set_xticks(range(6)); ax.set_xticklabels(labs, fontsize=7); ax.set_ylim(0, 1.1); ax.set_title(title, fontsize=9, loc="left")
    fig.suptitle("Fig. 8. Composition pilot, n = 15 development drawings, one annotator; prompt v3 tuned on these drawings (exploratory). Green = point estimate meets threshold; bars = 95% CI where computed", x=0.01, y=1.06, ha="left", fontsize=9)
    save(fig, "fig8_composition_pilot")


if __name__ == "__main__":
    for f in (fig_arch_grade, fig_arch_comp, fig_models, fig_raw_neutral, fig_seeds, fig_neighbor, fig_calibration, fig_composition):
        f()
    print(sorted(p.name for p in OUT.glob("*.svg")))
