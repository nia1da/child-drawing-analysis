"""Aşama A (veri/sızıntı denetimi, katlar) ve B (klasik taban çizgisi). Yalnız CPU.

    python -m src.grade.run_ab audit      # A1-A2: etiket ve tarama izi denetimi, A4: katlar
    python -m src.grade.run_ab probes     # A3: kenar izi / okul olumsuz kontrolleri
    python -m src.grade.run_ab models     # B2: klasik modeller, 3 protokol, 3 kat tohumu
    python -m src.grade.run_ab report     # B tabloları, bootstrap, B3 özellik grubu katkısı
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.model_selection import StratifiedGroupKFold

from src.measurements.metrics import MEASURE_INFO

from . import folds as folds_mod
from . import models as M
from .data import load_pool
from .features import FEATURES, load as load_features
from .metrics import K, paired_bootstrap, per_grade_mae, summarize
from .paths import OUT, out_path

PRIMARY = ("sube", 42)
PROTOCOL_LABEL = {"sube": "P-şube", "ogrenci": "P-öğrenci", "okul": "D-okul"}
LOG = "grade_experiments.csv"
LOG_COLUMNS = ["tarih", "deney", "aile", "protokol", "kat_tohumu", "n", "mae", "qwk", "macro_f1", "acc", "pm1", "not"]


def pool_table():
    pool = load_pool()
    feat = load_features()
    t = pool.merge(feat, on="dosya", how="left", validate="one_to_one")
    other = [c for c in FEATURES if c != "sicak_ton_payi"]  # renksiz çizimde sıcak ton payı tanımsız (NaN) olabilir
    assert t[other].notna().all().all(), "özellik tablosunda eksik"
    return t


def get_folds(pool):
    path = out_path("folds.csv")
    f = folds_mod.build(pool)
    f.to_csv(path, index=False, encoding="utf-8")
    return f


def append_log(rows):
    path = out_path(LOG)
    new = pd.DataFrame(rows, columns=LOG_COLUMNS)
    if path.exists():
        new = pd.concat([pd.read_csv(path, encoding="utf-8"), new], ignore_index=True)
    new.to_csv(path, index=False, encoding="utf-8")


def log_row(name, family, protocol, seed, y, pred, pa, note=""):
    s = summarize(y, pred, pa)
    return [datetime.now().strftime("%Y-%m-%d %H:%M"), name, family, PROTOCOL_LABEL[protocol], seed, len(y),
            round(s["mae"], 4), round(s["qwk"], 4), round(s["macro_f1"], 4), round(s["acc"], 4), round(s["pm1"], 4), note]


# ------------------------------------------------------------------ A1, A2, A4

def audit():
    t = pool_table()
    lines = []
    # A1: etiket doğrulama
    assert t.groupby("ogrenci").sinif.nunique().max() == 1, "öğrenci birden fazla sınıfta"
    assert t.groupby("sube").sinif.nunique().max() == 1, "şube birden fazla sınıfta"
    assert ((t.sinif <= 4) == (t.egitim == "Primary")).all(), "sınıf-eğitim seviyesi uyumsuz"
    assert t.groupby("ogrenci").size().eq(2).all(), "öğrencinin çizim sayısı 2 değil"
    lines.append("A1 etiket kontrolleri geçti: öğrenci/şube tek sınıf, 1-4=Primary 5-8=Secondary, öğrenci başına 2 çizim")
    # A2: boyut, kenar izi
    size = t.groupby(["artifact_genislik", "artifact_yukseklik"]).size()
    lines.append(f"A2 görüntü boyutları: {size.to_dict()}")
    cols = [c for c in t.columns if c.startswith("artifact_") and c not in ("artifact_genislik", "artifact_yukseklik")]
    by = t.groupby("sinif")[cols].mean()
    from scipy.stats import spearmanr
    sp = {c: spearmanr(t[c], t.sinif, nan_policy="omit")[0] for c in cols}
    top = sorted(sp.items(), key=lambda kv: -abs(kv[1]))[:8]
    lines.append("A2 kenar/kâğıt izi ile sınıf Spearman (en büyük 8): " + ", ".join(f"{k}={v:+.2f}" for k, v in top))
    by.round(3).to_csv(out_path("audit_artifact_by_grade.csv"), encoding="utf-8")
    pd.Series(sp).round(3).to_csv(out_path("audit_artifact_spearman.csv"), encoding="utf-8")
    corner = [c for c in cols if "kose_koyu" in c]
    lines.append("A2 köşe koyu piksel payı (yazı/etiket şüphesi) sınıfa göre ortalama: " +
                 str(t.groupby("sinif")[corner].mean().mean(axis=1).round(4).to_dict()))
    lines.append(f"A2 köşe koyu pay > 0.02 olan çizim sayısı: {int((t[corner].max(axis=1) > 0.02).sum())}")
    # A4: katlar
    pool = t[["dosya", "ogrenci", "sube", "okul", "sinif"]]
    f = get_folds(pool)
    sha = hashlib.sha256(open(out_path("folds.csv"), "rb").read()).hexdigest()
    lines.append(f"A4 folds.csv sha256 {sha}")
    for seed in folds_mod.FOLD_SEEDS:
        for proto in folds_mod.PROTOCOLS:
            summ = folds_mod.check(f, proto, seed)
            summ.to_csv(out_path(f"folds_ozet_{proto}_s{seed}.csv"), index=False, encoding="utf-8")
    lines.append("A4 sızıntı kontrolü geçti: her protokol ve tohumda grup tek katta (şube, öğrenci, okul)")
    print(folds_mod.check(f, "sube", 42).to_string(index=False))
    out_path("audit.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


# ------------------------------------------------------------------ A3

def _cv_predict(X, y, kat, make):
    pred = np.zeros(len(y))
    for k in sorted(set(kat)):
        te = kat == k
        m = make().fit(X[~te], y[~te])
        pred[te] = m.predict(X[te])
    return pred


def probes():
    t = pool_table()
    f = pd.read_csv(out_path("folds.csv"), encoding="utf-8")
    assert (f.dosya == t.dosya).all()
    art = [c for c in t.columns if c.startswith("artifact_") and c not in ("artifact_genislik", "artifact_yukseklik")]
    sets = {"olcum": FEATURES, "artifact": art, "olcum+artifact": FEATURES + art}
    y = t.sinif.values
    rows = []
    # A3a: kenar/kâğıt izinden sınıf
    for proto in ("sube", "ogrenci", "okul"):
        kat = f[f"kat_{proto}_s42"].values
        base = int(np.median(y))
        for name, cols in sets.items():
            X = t[cols].values.astype(float)
            pred = np.clip(np.rint(_cv_predict(X, y, kat, lambda: HistGradientBoostingRegressor(random_state=0, **M.HGB))), 1, K).astype(int)
            s = summarize(y, pred)
            rows.append({"deney": "sinif_tahmini", "protokol": PROTOCOL_LABEL[proto], "ozellik": name,
                         "mae": s["mae"], "qwk": s["qwk"], "pm1": s["pm1"], "mae_hep_medyan": np.abs(y - base).mean()})
    a3a = pd.DataFrame(rows)
    a3a.to_csv(out_path("probe_sinif_kenar.csv"), index=False, encoding="utf-8")
    print(a3a.round(3).to_string(index=False))
    # A3b: okul kimliği (sınıf sabit): öğrenci bazlı 5 kat, okula göre tabakalı
    rows = []
    for grade in (3, 5):
        sub = t[t.sinif == grade].reset_index(drop=True)
        counts = sub.okul.value_counts()
        sub = sub[sub.okul.isin(counts[counts >= 20].index)].reset_index(drop=True)  # çok küçük okullar tabakalamayı bozar
        yy = sub.okul.astype("category").cat.codes.values
        kat = np.zeros(len(sub), int)
        for k, (_, te) in enumerate(StratifiedGroupKFold(5, shuffle=True, random_state=42).split(sub, yy, groups=sub.ogrenci)):
            kat[te] = k
        major = np.bincount(yy).max() / len(yy)
        for name, cols in sets.items():
            X = sub[cols].values.astype(float)
            pred = _cv_predict(X, yy, kat, lambda: HistGradientBoostingClassifier(random_state=0, **M.HGB))
            rows.append({"sinif": grade, "okul_sayisi": int(sub.okul.nunique()), "n": len(sub), "ozellik": name,
                         "dogruluk": float((pred == yy).mean()), "cogunluk_taban": float(major),
                         "sans": 1 / sub.okul.nunique()})
    a3b = pd.DataFrame(rows)
    a3b.to_csv(out_path("probe_okul.csv"), index=False, encoding="utf-8")
    print(a3b.round(3).to_string(index=False))



def artifact_detail():
    """A3c: kenar/kâğıt izinin hangi özellikten geldiği ve seviye içinde de sürüp sürmediği (P-şube, tohum 42)."""
    t = pool_table()
    f = pd.read_csv(out_path("folds.csv"), encoding="utf-8")
    kat = f["kat_sube_s42"].values
    art = [c for c in t.columns if c.startswith("artifact_") and c not in ("artifact_genislik", "artifact_yukseklik")]
    y = t.sinif.values
    rows = []

    def mae_of(cols, sel):
        X = t.loc[sel, cols].values.astype(float)
        yy, kk = y[sel], kat[sel]
        pred = np.clip(np.rint(_cv_predict(X, yy, kk, lambda: HistGradientBoostingRegressor(random_state=0, **M.HGB))), 1, K).astype(int)
        return summarize(yy, pred)["mae"], np.abs(yy - int(np.median(yy))).mean()
    groups = {"tum": np.ones(len(t), bool), "ilkokul(1-4)": (y <= 4), "ortaokul(5-8)": (y >= 5)}
    sets = {"kagit_rengi": ["artifact_kagit_r", "artifact_kagit_g", "artifact_kagit_b", "artifact_kagit_std", "artifact_kagit_oran"],
            "dosya_boyutu": ["artifact_dosya_boyutu"], "kenar_seritleri": [c for c in art if "kenar" in c or "_ic_" in c],
            "kose": [c for c in art if "kose" in c], "hepsi_artifact": art}
    for gname, sel in groups.items():
        for sname, cols in sets.items():
            m, b = mae_of(cols, sel)
            rows.append({"kume": gname, "artifact_grubu": sname, "mae": m, "mae_hep_medyan": b, "kazanc": b - m})
    out = pd.DataFrame(rows)
    out.to_csv(out_path("probe_artifact_detay.csv"), index=False, encoding="utf-8")
    print(out.round(3).to_string(index=False))


# ------------------------------------------------------------------ B2

def run_cv(t, f, name, protocol, seed, cols=None):
    """OOF tahmin: dönen (pred, pred_argmax, proba|None)."""
    y = t.sinif.values
    kat = f[f"kat_{protocol}_s{seed}"].values
    cols = cols or FEATURES
    X = t[cols].values.astype(float)
    pred, pa = np.zeros(len(y), int), np.zeros(len(y), int)
    proba = np.zeros((len(y), K)) if name not in M.BASELINES and not name.endswith("regresyon") else None
    for k in sorted(set(kat)):
        te = kat == k
        if name in M.BASELINES:
            p = M.baseline_predict(name, y[~te], te.sum())
            pred[te] = pa[te] = p
            continue
        r = M.fit_predict(name, X[~te], y[~te], X[te], seed=seed, cols=cols)
        pred[te], pa[te] = r["pred"], r["pred_argmax"]
        if proba is not None:
            proba[te] = r["proba"]
    return pred, pa, proba


def models():
    t = pool_table()
    f = pd.read_csv(out_path("folds.csv"), encoding="utf-8")
    assert (f.dosya == t.dosya).all()
    y = t.sinif.values
    log = []
    oof = {}
    runs = [(p, s) for s in folds_mod.FOLD_SEEDS for p in ("sube",)] + [("ogrenci", 42), ("okul", 42)]
    for protocol, seed in runs:
        for name in M.BASELINES + M.CANDIDATES:
            pred, pa, proba = run_cv(t, f, name, protocol, seed)
            key = f"{name}__{protocol}__s{seed}"
            oof[key] = pred
            df = pd.DataFrame({"dosya": t.dosya, "sinif": y, "pred": pred, "pred_argmax": pa})
            if proba is not None:
                for c in range(K):
                    df[f"p{c + 1}"] = proba[:, c]
            df.to_csv(out_path("oof", f"{key}.csv"), index=False, encoding="utf-8")
            s = summarize(y, pred, pa)
            print(f"{key:45s} MAE {s['mae']:.3f} QWK {s['qwk']:.3f} acc {s['acc']:.3f} ±1 {s['pm1']:.3f}", flush=True)
            log.append(log_row(name, "klasik", protocol, seed, y, pred, pa))
    # P-öğrenci-val: resmi train -> val (öğrenci bazlı, şube sızıntısına açık)
    tr, va = (t.bolum == "train").values, (t.bolum == "val").values
    X = t[FEATURES].values.astype(float)
    for name in M.BASELINES + M.CANDIDATES:
        if name in M.BASELINES:
            p = pa = M.baseline_predict(name, y[tr], va.sum())
        else:
            r = M.fit_predict(name, X[tr], y[tr], X[va], seed=42)
            p, pa = r["pred"], r["pred_argmax"]
        s = summarize(y[va], p, pa)
        print(f"{name+'__val':45s} MAE {s['mae']:.3f} QWK {s['qwk']:.3f} acc {s['acc']:.3f}", flush=True)
        log.append(log_row(name, "klasik", "ogrenci", 42, y[va], p, pa, "resmi train->val"))
    append_log(log)


# ------------------------------------------------------------------ rapor, B3

def load_oof(name, protocol, seed):
    d = pd.read_csv(out_path("oof", f"{name}__{protocol}__s{seed}.csv"), encoding="utf-8")
    return d.pred.values, d.pred_argmax.values


def report():
    t = pool_table()
    y, groups = t.sinif.values, t.sube.values
    names = M.BASELINES + M.CANDIDATES
    # 1) birincil tablo: P-şube, kat tohumu 42, şube bootstrap
    preds = {n: load_oof(n, *PRIMARY) for n in names}
    ci, delta, full = paired_bootstrap(y, preds, groups, reference="hep_medyan")
    rows = []
    for n in names:
        row = {"model": n, **{f"{s}": ci[n][s][0] for s in ("mae", "qwk", "pm1")},
               **{f"{s}_lo": ci[n][s][1] for s in ("mae", "qwk", "pm1")}, **{f"{s}_hi": ci[n][s][2] for s in ("mae", "qwk", "pm1")},
               "acc": full[n]["acc"], "macro_f1": full[n]["macro_f1"], "far3": full[n]["far3"],
               "seviye_hata": full[n]["seviye_hata"], "mae_ilk": full[n]["mae_ilk"], "mae_orta": full[n]["mae_orta"],
               "qwk_ilk": full[n]["qwk_ilk"], "qwk_orta": full[n]["qwk_orta"]}
        if n in delta:
            row["dMAE_vs_hep_medyan"] = delta[n]["mae"][0]
            row["dMAE_lo"], row["dMAE_hi"] = delta[n]["mae"][1], delta[n]["mae"][2]
        rows.append(row)
    main = pd.DataFrame(rows)
    main.to_csv(out_path("sonuc_B_birincil.csv"), index=False, encoding="utf-8")
    cand = main[main.model.isin(M.CANDIDATES)].sort_values("mae")
    best = cand.iloc[0].model
    print(main.round(3).to_string(index=False))
    print("en iyi klasik (P-şube, tohum 42, MAE):", best)
    # 2) en iyi klasik vs diğer adaylar (eşleştirilmiş)
    ci2, d2, _ = paired_bootstrap(y, {n: preds[n] for n in M.CANDIDATES}, groups, reference=best)
    pd.DataFrame([{"model": n, "dMAE": d[ "mae"][0], "lo": d["mae"][1], "hi": d["mae"][2],
                   "dQWK": d["qwk"][0], "qlo": d["qwk"][1], "qhi": d["qwk"][2]} for n, d in d2.items()]) \
        .to_csv(out_path("sonuc_B_en_iyiye_karsi.csv"), index=False, encoding="utf-8")
    # 3) protokol karşılaştırması (sızıntı tahmini)
    rows = []
    for protocol in ("sube", "ogrenci", "okul"):
        for n in names:
            p, pa = load_oof(n, protocol, 42)
            s = summarize(y, p, pa)
            rows.append({"protokol": PROTOCOL_LABEL[protocol], "model": n, **{k: s[k] for k in ("mae", "qwk", "pm1", "acc", "macro_f1", "seviye_hata", "mae_ilk", "mae_orta", "qwk_ilk", "qwk_orta")}})
    prot = pd.DataFrame(rows)
    prot.to_csv(out_path("sonuc_B_protokol.csv"), index=False, encoding="utf-8")
    print(prot.pivot(index="model", columns="protokol", values="mae").round(3).to_string())
    # 4) kat tohumu duyarlılığı
    rows = []
    for n in names:
        maes = [summarize(y, *load_oof(n, "sube", s))["mae"] for s in folds_mod.FOLD_SEEDS]
        rows.append({"model": n, **{f"mae_s{s}": m for s, m in zip(folds_mod.FOLD_SEEDS, maes)},
                     "mae_ort": np.mean(maes), "mae_sd": np.std(maes, ddof=1)})
    seeds = pd.DataFrame(rows)
    seeds.to_csv(out_path("sonuc_B_tohum.csv"), index=False, encoding="utf-8")
    print(seeds.round(4).to_string(index=False))
    # 5) sınıf başına MAE ve karışıklık matrisi (en iyi klasik)
    p, pa = preds[best]
    pd.Series(per_grade_mae(y, p)).round(3).to_csv(out_path("sonuc_B_sinif_mae.csv"), header=["mae"], encoding="utf-8")
    from .metrics import confusion
    c = confusion(y, p)
    pd.DataFrame(c / c.sum(1, keepdims=True), index=range(1, 9), columns=range(1, 9)).round(3) \
        .to_csv(out_path("sonuc_B_karisiklik.csv"), encoding="utf-8")
    print("karışıklık (satır-normalize):\n", pd.DataFrame(c / c.sum(1, keepdims=True), index=range(1, 9), columns=range(1, 9)).round(2))
    # 6) B3: özellik grubu katkısı (en iyi klasik model; P-şube, tohum 42)
    f = pd.read_csv(out_path("folds.csv"), encoding="utf-8")
    groups_of = {}
    for k, (g, _) in MEASURE_INFO.items():
        groups_of.setdefault(g, []).append(k)
    sets = {"hepsi": FEATURES}
    for g, cols in groups_of.items():
        sets[f"yalniz {g}"] = cols
        sets[f"{g} haric"] = [c for c in FEATURES if c not in cols]
    rows = []
    sub_preds = {}
    for n, cols in sets.items():
        pr, pa2, _ = run_cv(t, f, best, "sube", 42, cols)
        sub_preds[n] = (pr, pa2)
    ci3, d3, full3 = paired_bootstrap(y, sub_preds, groups, reference="hepsi")
    for n in sets:
        rows.append({"ozellik_kumesi": n, "n_ozellik": len(sets[n]), "model": best, "mae": full3[n]["mae"], "qwk": full3[n]["qwk"],
                     "pm1": full3[n]["pm1"], **({"dMAE_vs_hepsi": d3[n]["mae"][0], "lo": d3[n]["mae"][1], "hi": d3[n]["mae"][2]} if n in d3 else {})})
    abl = pd.DataFrame(rows)
    abl.to_csv(out_path("sonuc_B3_grup.csv"), index=False, encoding="utf-8")
    print(abl.round(3).to_string(index=False))
    # 7) permütasyon önemi (held-out kat içinde, 5 tekrar), şube bazlı katlar
    rng = np.random.default_rng(0)
    kat = f["kat_sube_s42"].values
    X = t[FEATURES].values.astype(float)
    imp = {c: [] for c in FEATURES}
    for k in sorted(set(kat)):
        te = kat == k
        predict = M.fit(best, X[~te], y[~te], seed=42)
        base = np.abs(y[te] - predict(X[te])["pred"]).mean()
        for j, c in enumerate(FEATURES):
            vals = []
            for _ in range(5):
                Xp = X[te].copy()
                Xp[:, j] = rng.permutation(Xp[:, j])
                vals.append(np.abs(y[te] - predict(Xp)["pred"]).mean() - base)
            imp[c].append(np.mean(vals))
    pi = pd.DataFrame({"ozellik": FEATURES, "grup": [MEASURE_INFO[c][0] for c in FEATURES],
                       "dMAE_ort": [np.mean(imp[c]) for c in FEATURES], "dMAE_sd_kat": [np.std(imp[c], ddof=1) for c in FEATURES]}) \
        .sort_values("dMAE_ort", ascending=False)
    pi.to_csv(out_path("sonuc_B3_permutasyon.csv"), index=False, encoding="utf-8")
    print(pi.round(4).head(15).to_string(index=False))
    out_path("rapor_meta.json").write_text(json.dumps({"en_iyi_klasik": best, "tarih": datetime.now().isoformat()}), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["audit", "probes", "artifact", "models", "report"])
    a = ap.parse_args()
    {"audit": audit, "probes": probes, "artifact": artifact_detail, "models": models, "report": report}[a.stage]()
