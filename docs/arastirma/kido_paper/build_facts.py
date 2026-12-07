"""paper_facts.md üretici: makalede kullanılan her sayısal sonucu kaynak dosyadan OKUYUP kaynak yoluyla eşleştirir.
Yeni deney yok. Girdi (yerel, git dışı): data/ciktilar/sinif_duzeyi/*.csv, data/composition/*.json; (git içi) docs/final_model/*.json.
'recomputed' = bu betik dosyadan okudu; 'documented' = yalnız belgede (docs/*.md) kayıtlı, bu betikle yeniden hesaplanmadı.
Çalıştırma: .venv/Scripts/python docs/arastirma/kido_paper/build_facts.py"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
GR, CO, FM = ROOT / "data/ciktilar/sinif_duzeyi", ROOT / "data/composition", ROOT / "docs/final_model"
rows = []


def add(sec, fid, desc, val, src, kind="recomputed"):
    rows.append((sec, fid, desc, val, src, kind))


def f3(x):
    return f"{x:.3f}"


def ci(m, lo, hi):
    return f"{m:.3f} ({lo:.3f}–{hi:.3f})"


D = pd.read_csv(GR / "sonuc_D1_birincil.csv").set_index("model")
add("1 Dataset and protocol", "D1", "KIDO: 5,430 students, 10,860 drawings, exactly 2 per student (happy + sad), grade 1–8; 32 schools, 492 sections; section determines grade", "see value",
    "docs/plan_sinif_duzeyi.md §1 (measured 2026-11-30 from data/kido_metadata.csv)", "documented")
add("1 Dataset and protocol", "D2", "Drawings per grade (train / val / test)", "1: 516/88/140; 2: 648/106/130; 3: 1392/268/272; 4: 1366/230/274; 5: 1316/232/292; 6: 1088/186/206; 7: 912/166/200; 8: 604/110/118 (train/val/test sums 7,842/1,386/1,632)",
    "docs/plan_sinif_duzeyi.md §1 table", "documented")
add("1 Dataset and protocol", "D3", "Development pool = train+val: 9,228 drawings, 4,614 students; test 1,632; 98.7% of test drawings (99.6% of val) from sections also present in train", "9,228 / 4,614 / 1,632 / 98.7%",
    "docs/plan_sinif_duzeyi.md §1, §2.1; docs/sinif_duzeyi_nihai.md §2", "documented")
add("1 Dataset and protocol", "D4", "folds.csv (5-fold StratifiedGroupKFold, group = school+section, seed 42) SHA-256", "aa71e2aa2f3bd99b8bda0ef7b6ff58129c74aa17e824dcd0c76e03fe0add832f", "docs/sinif_duzeyi_ab.md §A4", "documented")
add("1 Dataset and protocol", "D5", "26 measures in 3 groups: composition 13, colour 8, line/structure 5", "13 + 8 + 5 = 26", "data/ciktilar/sinif_duzeyi/sonuc_B3_grup.csv (n_ozellik)")

# B classical
B = pd.read_csv(GR / "sonuc_B_birincil.csv").set_index("model")
for k, lab in [("hep_medyan", "always-median (grade 4)"), ("hgb_regresyon", "HGB regression"), ("ordinal_hgb", "ordinal HGB"), ("lojistik", "logistic (8-class)")]:
    r = B.loc[k]
    add("2 Classical 26-measure models (OOF, P-section, seed 42)", f"B-{k}", f"{lab}: MAE (95% section-bootstrap CI) / QWK / ±1", f"{ci(r.mae, r.mae_lo, r.mae_hi)} / {r.qwk:.2f} / {r.pm1:.3f}", "sonuc_B_birincil.csv")
r = B.loc["hgb_regresyon"]
add("2 Classical 26-measure models (OOF, P-section, seed 42)", "B-delta", "HGB regression ΔMAE vs always-median (paired, CI)", f"{r.dMAE_vs_hep_medyan:.3f} ({r.dMAE_lo:.3f}–{r.dMAE_hi:.3f})", "sonuc_B_birincil.csv")
G = pd.read_csv(GR / "sonuc_B3_grup.csv")
for _, g in G.iterrows():
    if pd.notna(g.dMAE_vs_hepsi):
        add("2 Classical 26-measure models (OOF, P-section, seed 42)", "B3-" + g.ozellik_kumesi.replace(" ", "_"), f"Feature-group ablation '{g.ozellik_kumesi}' ({int(g.n_ozellik)} feats): MAE; ΔMAE vs all-26 (CI)",
            f"{g.mae:.3f}; {g.dMAE_vs_hepsi:+.3f} ({g.lo:+.3f}–{g.hi:+.3f})", "sonuc_B3_grup.csv")
P = pd.read_csv(GR / "sonuc_B_protokol.csv")
for _, g in P[P.model == "hgb_regresyon"].iterrows():
    add("2 Classical 26-measure models (OOF, P-section, seed 42)", "BP-" + g.protokol, f"HGB regression under protocol {g.protokol}: MAE", f3(g.mae), "sonuc_B_protokol.csv")
pr = pd.read_csv(GR / "probe_sinif_kenar.csv")
for _, g in pr[pr.protokol == "P-şube"].iterrows():
    add("2 Classical 26-measure models (OOF, P-section, seed 42)", "A3-" + g.ozellik, f"Leakage probe, features = {g.ozellik} (artifact = edge strip/paper colour only): MAE / QWK (always-median 4 baseline MAE {g.mae_hep_medyan:.3f})", f"{g.mae:.3f} / {g.qwk:.2f}", "probe_sinif_kenar.csv")
add("2 Classical 26-measure models (OOF, P-section, seed 42)", "A3-school", "School-identity probe at fixed grade 3 (13 schools; majority 15.7%, chance 7.7%): measures 18.3%, trace features 31.0%, both 32.9%; grade 5: baseline 25.3%, measures 25.6%, trace 33.9%",
    "see value", "docs/sinif_duzeyi_ab.md §A3 (probe_okul.csv)", "documented")

# C
C = pd.read_csv(GR / "sonuc_C_birincil.csv").set_index("model")
for k in ["C1_ham", "C2_ham", "C1_notr", "C2_notr"]:
    r = C.loc[k]
    add("3 CNN, ordinal CNN, raw vs neutral (OOF, seed 42)", f"C-{k}", f"{k}: MAE (CI) / QWK / ±1 / ≥3-class error / Spearman all", f"{ci(r.mae, r.mae_lo, r.mae_hi)} / {r.qwk:.3f} / {r.pm1:.3f} / {r.far3:.3f} / {r.spearman_tum:.2f}", "sonuc_C_birincil.csv")
r = C.loc["seviye_bilen_medyan(ayricalikli)"]
add("3 CNN, ordinal CNN, raw vs neutral (OOF, seed 42)", "C-level-median", "Privileged level-aware median (uses true education level, not a deployable model): MAE (CI) / QWK", f"{ci(r.mae, r.mae_lo, r.mae_hi)} / {r.qwk:.3f}", "sonuc_C_birincil.csv")
F = pd.read_csv(GR / "sonuc_C_farklar.csv").set_index(["a", "b"])
for (a, b), lab in [(("C2_ham", "C1_ham"), "C2 raw − C1 raw"), (("C2_notr", "C1_notr"), "C2 neutral − C1 neutral"), (("C1_notr", "C1_ham"), "C1 neutral − raw"), (("C2_notr", "C2_ham"), "C2 neutral − raw"),
                    (("C2_ham", "B_ordinal_hgb"), "C2 raw − ordinal HGB")]:
    r = F.loc[(a, b)]
    add("3 CNN, ordinal CNN, raw vs neutral (OOF, seed 42)", f"CΔ-{a}-{b}", f"Paired ΔMAE {lab} (95% CI); ΔQWK", f"{r.dMAE:+.3f} ({r.lo:+.3f}–{r.hi:+.3f}); {r.dQWK:+.3f}", "sonuc_C_farklar.csv")
add("3 CNN, ordinal CNN, raw vs neutral (OOF, seed 42)", "C-neutral-check", "Neutralisation fidelity: 26-measure raw–neutral Spearman mean 0.997 (min 0.98); trace probe MAE raw 1.451 (QWK 0.28) → neutral 1.586 (QWK 0.09)", "see value",
    "docs/sinif_duzeyi_c.md (notr_uyum.csv, notr_iz_sondasi.csv)", "documented")
V = pd.read_csv(GR / "sonuc_C_sure_vram.csv")
add("3 CNN, ordinal CNN, raw vs neutral (OOF, seed 42)", "C-cost", "Training cost per run (min, mean over 20 runs) / peak VRAM (GB)", f"{V.dakika.mean():.1f} / {V.vram_gb.max():.2f}", "sonuc_C_sure_vram.csv")

# D1 + seeds
for k in ["D1a_ham", "D1b_ham", "D1a_notr", "D1b_notr"]:
    r = D.loc[k]
    add("4 Soft voting and 3-seed validation", f"D-{k}", f"{k} (seed 42): MAE (CI) / QWK / ±1", f"{ci(r.mae, r.mae_lo, r.mae_hi)} / {r.qwk:.3f} / {r.pm1:.3f}", "sonuc_D1_birincil.csv")
S = pd.read_csv(GR / "sonuc_S_ozet.csv").set_index("model")
for k in ["C1", "C2", "D1a"]:
    r = S.loc[k]
    add("4 Soft voting and 3-seed validation", f"S-{k}", f"{k} raw, 3 training seeds (42,1,2): MAE mean ± SD / QWK / ±1", f"{r.mae_ort:.3f} ± {r.mae_sd:.4f} / {r.qwk_ort:.3f} / {r.pm1_ort:.3f}", "sonuc_S_ozet.csv")
R = pd.read_csv(GR / "sonuc_S_kural.csv")
for _, g in R.iterrows():
    add("4 Soft voting and 3-seed validation", f"Srule-{g.aday}-vs-{g.referans}", f"Rule 2.2 {g.aday} vs {g.referans}: ΔMAE per seed (42/1/2); mean (CI); decision",
        f"{g.dMAE_s42:+.3f}/{g.dMAE_s1:+.3f}/{g.dMAE_s2:+.3f}; {g.ort_dMAE:+.3f} ({g.GA_lo:+.3f}–{g.GA_hi:+.3f}); {'PASS' if g.KARAR_gecer else 'FAIL'}", "sonuc_S_kural.csv")
L = pd.read_csv(GR / "sonuc_S_seviyeli_fark.csv").iloc[0]
add("4 Soft voting and 3-seed validation", "S-level", "C2 raw − level-aware median (privileged), 3-seed mean ΔMAE (CI)", f"{L.dMAE_ort:+.3f} ({L.lo:+.3f}–{L.hi:+.3f})", "sonuc_S_seviyeli_fark.csv")

# K
K = pd.read_csv(GR / "sonuc_K_farklar.csv")
KB = pd.read_csv(GR / "sonuc_K_birincil.csv").set_index("model")
for _, g in K.iterrows():
    kb = KB.loc[g.aday]
    add("5 Neighbour-tolerant objectives (OOF, seed 42)", f"K-{g.aday}", f"{g.aday} vs C2 raw: ΔMAE (CI); ΔQWK; ≥3 error; ECE10; log-loss",
        f"{g.dMAE:+.3f} ({g.dMAE_lo:+.3f}–{g.dMAE_hi:+.3f}); {g.dQWK:+.3f}; {kb.hata_3plus:.3f}; {kb.ece10:.3f}; {kb.log_loss:.2f}", "sonuc_K_farklar.csv, sonuc_K_birincil.csv")
kb = KB.loc["C2_ham"]
add("5 Neighbour-tolerant objectives (OOF, seed 42)", "K-C2", "C2 raw reference: ≥3 error / ECE10 / log-loss", f"{kb.hata_3plus:.3f} / {kb.ece10:.3f} / {kb.log_loss:.2f}", "sonuc_K_birincil.csv")

# T
T = pd.read_csv(GR / "sonuc_T_birincil.csv", index_col=0)
for k in ["ece10", "nll", "brier"]:
    r = T.loc[k]
    add("6 Temperature scaling (OOF, cross-fitted T)", f"T-{k}", f"C2 raw {k}: before → after; Δ (CI)", f"{r.once:.3f} → {r.sonra:.3f}; {r.delta:+.3f} ({r.delta_lo:+.3f}–{r.delta_hi:+.3f})", "sonuc_T_birincil.csv")
A = pd.read_csv(GR / "sonuc_T_aralik.csv").set_index("durum")
add("6 Temperature scaling (OOF, cross-fitted T)", "T-pm1", "±1 mass: predicted before/after vs observed; ECE of ±1 mass before→after; 80% interval coverage before→after; mean width",
    f"{A.loc['once','ort_pm1_kutlesi']:.3f}/{A.loc['sonra','ort_pm1_kutlesi']:.3f} vs {A.loc['sonra','gozlenen_pm1']:.3f}; {A.loc['once','ece_pm1_kutlesi']:.3f}→{A.loc['sonra','ece_pm1_kutlesi']:.3f}; {A.loc['once','kapsama']:.3f}→{A.loc['sonra','kapsama']:.3f}; {A.loc['once','ort_genislik']:.1f}→{A.loc['sonra','ort_genislik']:.1f}",
    "sonuc_T_aralik.csv")
TB = pd.read_csv(GR / "sonuc_T_bantlar.csv")
for _, g in TB.iterrows():
    add("6 Temperature scaling (OOF, cross-fitted T)", "T-band-" + g.bant.split()[0], f"Confidence band {g.bant}: share / observed ±1 / MAE / ≥3 error", f"{g.pay:.3f} / {g.gozlenen_pm1:.3f} / {g.mae:.2f} / {g.hata_3plus:.3f}", "sonuc_T_bantlar.csv")
TS = pd.read_csv(GR / "sonuc_T_tohumlar.csv")
for _, g in TS.iterrows():
    add("6 Temperature scaling (OOF, cross-fitted T)", f"T-seed{int(g.tohum)}", f"Seed {int(g.tohum)}: T / ΔNLL / ΔECE10", f"{g.T_tum:.3f} / {g.d_nll:+.3f} / {g.d_ece10:+.3f}", "sonuc_T_tohumlar.csv")

# Final
man = json.load(open(FM / "final_manifest.json", encoding="utf-8"))
cfg = json.load(open(FM / "final_config.json", encoding="utf-8"))
tr = json.load(open(FM / "test_once_result.json", encoding="utf-8"))
m, ga = tr["metrikler"], tr["ga_sube_bootstrap"]
add("7 Final model and one-time test check (TEST, not OOF)", "F-model", "Final model: ConvNeXt-Tiny, C2 raw, 320 px, 9,228 drawings, seed 42, 6 epochs; checkpoint SHA-256; T", f"{man['checkpoint_sha256']}; T = {cfg['kalibrasyon']['T']:.4f}", "docs/final_model/final_manifest.json, final_config.json")
add("7 Final model and one-time test check (TEST, not OOF)", "F-test", "Test (n = 1,632): MAE (CI) / QWK (CI) / ±1 (CI) / ≥3 error (CI)",
    f"{m['mae']:.3f} ({ga['mae'][0]:.3f}–{ga['mae'][1]:.3f}) / {m['qwk']:.3f} ({ga['qwk'][0]:.3f}–{ga['qwk'][1]:.3f}) / {m['pm1']:.3f} ({ga['pm1'][0]:.3f}–{ga['pm1'][1]:.3f}) / {m['far3']:.3f} ({ga['far3'][0]:.3f}–{ga['far3'][1]:.3f})", "docs/final_model/test_once_result.json")
add("7 Final model and one-time test check (TEST, not OOF)", "F-test2", "Test: MAE primary/secondary school; ±2; exact; per-grade MAE 1..8", f"{m['mae_ilk']:.3f} / {m['mae_orta']:.3f}; {m['pm2']:.3f}; {m['tam']:.3f}; " + ", ".join(f"{v:.2f}" for v in m["sinif_mae"].values()), "test_once_result.json")
kb_, ka = m["kalibrasyon_once"], m["kalibrasyon_sonra"]
add("7 Final model and one-time test check (TEST, not OOF)", "F-cal", "Test calibration before → after T: ECE10; NLL; Brier; predicted vs observed ±1; 80% coverage; width",
    f"{kb_['ece10']:.3f}→{ka['ece10']:.3f}; {kb_['nll']:.3f}→{ka['nll']:.3f}; {kb_['brier']:.3f}→{ka['brier']:.3f}; {kb_['ort_pm1_kutlesi']:.3f}→{ka['ort_pm1_kutlesi']:.3f} vs {ka['gozlenen_pm1']:.3f}; {kb_['aralik80_kapsama']:.3f}→{ka['aralik80_kapsama']:.3f}; {kb_['aralik80_genislik']:.1f}→{ka['aralik80_genislik']:.1f}", "test_once_result.json")
add("7 Final model and one-time test check (TEST, not OOF)", "F-verdict", "Pre-specified verdict", tr["hukum"]["hukum"] + "; label: " + tr["etiket"], "test_once_result.json")
add("7 Final model and one-time test check (TEST, not OOF)", "F-oof-range", "Development OOF reference for the check (mean / worst fold): MAE 1.072 / 1.164; QWK 0.680 / 0.625; ±1 0.731 / 0.696; ≥3 0.075 / 0.092", "see value", "docs/sinif_duzeyi_nihai.md §2 (sonuc_N_kat_araliklari.csv)", "documented")

# supplementary facts quoted in the text (added after the audit)
for k in ["B_ordinal_hgb", "C2_ham"]:
    r = C.loc[k]
    add("3 CNN, ordinal CNN, raw vs neutral (OOF, seed 42)", f"C-level-{k}", f"{k}: primary/secondary level-confusion rate; within-level Spearman primary / secondary; privileged level-restricted MAE", f"{r.seviye_hata:.3f}; {r.spearman_ilk:.2f} / {r.spearman_orta:.2f}; {r['seviyeli_mae(ayricalikli)']:.3f}", "sonuc_C_birincil.csv")
add("3 CNN, ordinal CNN, raw vs neutral (OOF, seed 42)", "C-pm2", "C2 raw ±2-grade accuracy", f"{D.loc['C2_ham'].pm2:.3f}", "sonuc_D1_birincil.csv")
r = F.loc[("C2_notr", "B_ordinal_hgb")]
add("3 CNN, ordinal CNN, raw vs neutral (OOF, seed 42)", "CΔ-neutral-vs-B", "Paired ΔMAE C2 trace-neutral − ordinal HGB (95% CI)", f"{r.dMAE:+.3f} ({r.lo:+.3f}–{r.hi:+.3f})", "sonuc_C_farklar.csv")
add("4 Soft voting and 3-seed validation", "S-ensemble", "Exploratory (not pre-registered): mean of the 3 C2 seeds' probabilities: MAE 1.037, QWK 0.703, ±1 0.750 (−0.033 vs mean single C2)", "see value", "docs/sinif_duzeyi_seed.md (keşifsel)", "documented")
add("2 Classical 26-measure models (OOF, P-section, seed 42)", "B-perm", "Permutation importance (held-out fold), total line length: ΔMAE +0.092 ± 0.018", "see value", "docs/sinif_duzeyi_ab.md (sonuc_B3_permutasyon.csv)", "documented")
add("2 Classical 26-measure models (OOF, P-section, seed 42)", "A3-within", "Trace features: gain concentrated in the all-grades contrast; within primary and within secondary levels gain ≤ 0 (−0.02…+0.004 MAE)", "see value", "docs/sinif_duzeyi_ab.md §A3 (probe_artifact_detay.csv)", "documented")
add("8 Composition pilot (n = 15 development drawings, 1 annotator)", "P-cons", "Prompt-v2 measure-consistency (not accuracy): C: 1/112 region claims in empty regions, 9/53 colour claims unsupported by pixels; B2: 6/109 and 24/61", "see value", "docs/arastirma/kompozisyon/05_sonuclar.md §2b", "documented")
add("8 Composition pilot (n = 15 development drawings, 1 annotator)", "P-err", "Prompt-v2 absent-category objects, B2 / C: written text 8/3, window-door 7/4, balloon 4/5, rain-snow 4/4, cloud – /7 (C), road – /3 (C)", "see value", "docs/arastirma/kompozisyon/05_sonuclar.md §3", "documented")

# composition
ev = {}
for f in ("degerlendirme_dev15.json", "degerlendirme_dev15_v3.json", "degerlendirme_dev15_cd.json"):
    ev.update(json.load(open(CO / f, encoding="utf-8"))["yaklasimlar"])
base = json.load(open(CO / "degerlendirme_dev15.json", encoding="utf-8"))
add("8 Composition pilot (n = 15 development drawings, 1 annotator)", "P-ref", "Reference: 15 drawings; 46 certain + 1 uncertain objects (7 free-text 'other'); 33 figures; scene: 8 outdoor / 7 uncertain", f"{base['referans']['nesne_kesin']} certain; {base['referans']['nesne_belirsiz']} uncertain; {base['referans']['figur']} figures",
    "data/composition/degerlendirme_dev15.json (local)")
add("8 Composition pilot (n = 15 development drawings, 1 annotator)", "P-A", "Approach A (rule) colour Jaccard vs annotator", f3(base["A_kural"]["renk_jaccard_ort"]), "degerlendirme_dev15.json")
for run, lab in [("smolvlm2_B_v2", "B1 SmolVLM2 v2"), ("qwen3vl4b_B_v2", "B2 Qwen3-VL-4B v2"), ("qwen3vl4b_C_v2", "C v2"), ("qwen3vl4b_B_v3", "B v3"), ("qwen3vl4b_C_v3", "C v3"), ("qwen3vl4b_B_v3_cd", "B v3 + constrained"), ("qwen3vl4b_C_v3_cd", "C v3 + constrained")]:
    a = ev[run]["katı_tum_ayristirilan"]
    s = json.load(open(CO / "runs" / f"summary_{run}.json", encoding="utf-8"))
    g = a["ga95"]
    add("8 Composition pilot (n = 15 development drawings, 1 annotator)", f"P-{run}", f"{lab}: schema valid; precision; recall; hallucination (CI); region exact/±1-cell; colour Jaccard; median s; peak VRAM GB",
        f"{s['sema_uyumlu']}/15; {a['precision']:.3f}; {a['recall']:.3f}; {a['halusinasyon_orani']:.3f} ({g['halusinasyon_orani'][0]:.2f}–{g['halusinasyon_orani'][1]:.2f}); "
        f"{(a['bolge_tam'] if a['bolge_tam'] is not None else float('nan')):.3f}/{(a['bolge_komsu'] if a['bolge_komsu'] is not None else float('nan')):.3f} (n={a['bolge_n']}); {a['renk_jaccard_ort']:.3f}; {s['sn_medyan']:.1f}; {s['tepe_vram_gb_maks']:.2f}",
        f"degerlendirme_dev15*.json, runs/summary_{run}.json")
add("8 Composition pilot (n = 15 development drawings, 1 annotator)", "P-thr", "Pre-registered thresholds (author-set): schema ≥ 0.95; hallucination ≤ 0.20; recall ≥ 0.50; forbidden content 0; peak VRAM ≤ 7 GB; median ≤ 30 s",
    "see value", "docs/arastirma/kompozisyon/04_protokol.md §6", "documented")
add("8 Composition pilot (n = 15 development drawings, 1 annotator)", "P-v3", "Prompt v3 rules were derived from the dev-15 error analysis (tuned on the evaluated drawings); 35 evaluation drawings remain closed", "see value",
    "docs/arastirma/kompozisyon/deney_kaydi.md (v3 row), 05_sonuclar.md §3b", "documented")

out = ["# paper_facts.md: verified numerical results mapped to source files", "",
       "Generated by `build_facts.py` (reads the experiment outputs; no new experiments). `recomputed` = read from the source file by the script; `documented` = recorded in a project document, not recomputed here.",
       "Source files under `data/ciktilar/sinif_duzeyi/` and `data/composition/` are local (git-ignored); `docs/final_model/*.json` and `docs/*.md` are in git.",
       "All CIs: 95% bootstrap resampling sections (grade-level) or drawings (composition). OOF = out-of-fold on the 9,228-drawing development pool; TEST = official test split (opened once; optimistic).", ""]
cur = None
for sec, fid, desc, val, src, kind in rows:
    if sec != cur:
        out += ["", f"## {sec}", "", "| ID | Fact | Value | Source | Status |", "|---|---|---|---|---|"]
        cur = sec
    out.append(f"| {fid} | {desc} | {val} | `{src}` | {kind} |")
(Path(__file__).parent / "paper_facts.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(rows), "facts")
