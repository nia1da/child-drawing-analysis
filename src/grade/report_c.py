"""python -m src.grade.report_c : C1/C2 sonuçlarını A/B ile karşılaştırmalı tablolar halinde toplar (CPU).

Hepsi P-şube OOF (folds.csv, kat tohumu 42), şube-bootstrap (B = 1000, seed 42, eşleştirilmiş).
"Seviyeyi bilen" ölçütler gerçek eğitim seviyesini (ayrıcalıklı bilgi) kullanır; model girdisi değildir, yalnız çizimin
seviye içi ayrımına katkısını görmek için referans/ayrıştırmadır.
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from . import cnn
from .data import load_pool
from .metrics import K, median_class, paired_bootstrap, summarize
from .paths import out_path

C_CONDITIONS = [(h, i) for i in cnn.INPUTS for h in cnn.HEADS]  # (bas, girdi)


def cname(head, inp):
    return f"C{head[1]}_{inp}"


def load_cnn(head, inp, pool):
    frames = [pd.read_csv(out_path("oof_cnn", f"{cnn.run_name(head, inp, f)}.csv"), encoding="utf-8") for f in range(5)]
    d = pd.concat(frames).set_index("dosya").loc[pool.dosya]
    return d


def level_restricted(proba, y):
    """Gerçek seviyeye (1-4 / 5-8) kısıtlanmış tahmin: seviye dışı sınıf olasılıkları 0, kalan yeniden normalleştirilir (ayrıcalıklı)."""
    p = proba.copy()
    low = (y <= 4)[:, None]
    cls = np.arange(1, K + 1)[None, :]
    p[(low & (cls > 4)) | (~low & (cls <= 4))] = 0
    p = p / np.clip(p.sum(1, keepdims=True), 1e-12, None)
    return median_class(p)


def expected_grade(proba):
    return proba @ np.arange(1, K + 1)


def within_spearman(y, score):
    return {"tum": spearmanr(score, y)[0], "ilk": spearmanr(score[y <= 4], y[y <= 4])[0],
            "orta": spearmanr(score[y >= 5], y[y >= 5])[0]}


def run():
    pool = load_pool()
    y, groups = pool.sinif.values, pool.sube.values
    levels = np.where(y <= 4, 3, 6)  # seviyeyi bilen medyan (ayrıcalıklı)
    preds, probas, scores = {}, {}, {}
    d0 = pd.read_csv(out_path("oof", "hep_medyan__sube__s42.csv"), encoding="utf-8")  # A/B ile aynı: medyan eğitim katından
    preds["hep_medyan"] = (d0.pred.values, d0.pred.values)
    preds["seviye_bilen_medyan(ayricalikli)"] = (levels, levels)
    # A/B: klasik en iyi ikisi (P-şube, tohum 42)
    for n in ("hgb_regresyon", "ordinal_hgb"):
        d = pd.read_csv(out_path("oof", f"{n}__sube__s42.csv"), encoding="utf-8")
        preds[f"B_{n}"] = (d.pred.values, d.pred_argmax.values)
        if "p1" in d:
            probas[f"B_{n}"] = d[[f"p{c}" for c in range(1, 9)]].values
        scores[f"B_{n}"] = d.pred.values.astype(float)
    for head, inp in C_CONDITIONS:
        d = load_cnn(head, inp, pool)
        assert (d.sinif.values == y).all()
        n = cname(head, inp)
        preds[n] = (d.pred.values, d.pred_argmax.values)
        probas[n] = d[[f"p{c}" for c in range(1, 9)]].values
        scores[n] = expected_grade(probas[n])
    ci, delta, full = paired_bootstrap(y, preds, groups, reference="hep_medyan")
    rows = []
    for n in preds:
        sp = within_spearman(y, scores[n]) if n in scores else {"tum": np.nan, "ilk": np.nan, "orta": np.nan}
        if n in probas:
            lr = level_restricted(probas[n], y)
        elif n == "B_hgb_regresyon":
            lr = np.where(y <= 4, np.clip(preds[n][0], 1, 4), np.clip(preds[n][0], 5, 8))
        else:
            lr = None
        s_lr = summarize(y, lr) if lr is not None else None
        rows.append({"model": n, "mae": full[n]["mae"], "mae_lo": ci[n]["mae"][1], "mae_hi": ci[n]["mae"][2],
                     "qwk": full[n]["qwk"], "pm1": full[n]["pm1"], "acc": full[n]["acc"], "macro_f1": full[n]["macro_f1"],
                     "far3": full[n]["far3"], "seviye_hata": full[n]["seviye_hata"],
                     "spearman_tum": sp["tum"], "spearman_ilk": sp["ilk"], "spearman_orta": sp["orta"],
                     "mae_ilk": full[n]["mae_ilk"], "mae_orta": full[n]["mae_orta"],
                     "seviyeli_mae(ayricalikli)": s_lr["mae"] if s_lr else np.nan,
                     "seviyeli_qwk(ayricalikli)": s_lr["qwk"] if s_lr else np.nan})
    main = pd.DataFrame(rows)
    main.to_csv(out_path("sonuc_C_birincil.csv"), index=False, encoding="utf-8")
    print(main.round(3).to_string(index=False))
    # eşleştirilmiş farklar
    pairs = [("C1_notr", "C1_ham"), ("C2_notr", "C2_ham"), ("C2_ham", "C1_ham"), ("C2_notr", "C1_notr"),
             ("C1_ham", "B_ordinal_hgb"), ("C2_ham", "B_ordinal_hgb"), ("C1_notr", "B_ordinal_hgb"), ("C2_notr", "B_ordinal_hgb")]
    out = []
    for a, b in pairs:
        _, d, _ = paired_bootstrap(y, {a: preds[a], b: preds[b]}, groups, reference=b)
        out.append({"a": a, "b": b, "dMAE": d[a]["mae"][0], "lo": d[a]["mae"][1], "hi": d[a]["mae"][2],
                    "dQWK": d[a]["qwk"][0], "qlo": d[a]["qwk"][1], "qhi": d[a]["qwk"][2],
                    "dPM1": d[a]["pm1"][0]})
    pr = pd.DataFrame(out)
    pr.to_csv(out_path("sonuc_C_farklar.csv"), index=False, encoding="utf-8")
    print(pr.round(3).to_string(index=False))
    # kat bazında MAE (kat yayılımı)
    kat = pd.read_csv(out_path("folds.csv"), encoding="utf-8")["kat_sube_s42"].values
    rows = []
    for n in preds:
        for k in range(5):
            m = kat == k
            rows.append({"model": n, "kat": k, "mae": np.abs(y[m] - preds[n][0][m]).mean()})
    byk = pd.DataFrame(rows).pivot(index="model", columns="kat", values="mae")
    byk.to_csv(out_path("sonuc_C_kat_mae.csv"), encoding="utf-8")
    print(byk.round(3).to_string())
    # eğitim eğrileri, süre, VRAM
    hist, meta = [], []
    for head, inp in C_CONDITIONS:
        for f in range(5):
            j = json.loads(out_path("oof_cnn", f"{cnn.run_name(head, inp, f)}.json").read_text(encoding="utf-8"))
            meta.append({"kosul": cname(head, inp), "kat": f, "dakika": j["dakika"], "vram_gb": j["max_reserved_vram_gb"],
                         "egitim_n": j["egitim_n"]})
            for h in j["gecmis"]:
                hist.append({"kosul": cname(head, inp), "kat": f, **h})
    h = pd.DataFrame(hist)
    h.to_csv(out_path("sonuc_C_egriler_ham.csv"), index=False, encoding="utf-8")
    curve = h.groupby(["kosul", "epoch"])[["train_loss", "heldout_loss", "mae", "qwk", "pm1"]].mean().reset_index()
    curve.to_csv(out_path("sonuc_C_egriler.csv"), index=False, encoding="utf-8")
    print(curve.round(3).to_string(index=False))
    m = pd.DataFrame(meta)
    m.to_csv(out_path("sonuc_C_sure_vram.csv"), index=False, encoding="utf-8")
    print(m.groupby("kosul")[["dakika", "vram_gb"]].agg(["mean", "max"]).round(2).to_string())
    print("toplam eğitim dk:", round(m.dakika.sum(), 1))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(15, 4))
        for k, g in curve.groupby("kosul"):
            ax[0].plot(g.epoch, g.train_loss, label=k)
            ax[1].plot(g.epoch, g.heldout_loss, label=k)
            ax[2].plot(g.epoch, g.mae, label=k)
        for a, t in zip(ax, ("eğitim kaybı", "held-out kaybı (kat ortalaması)", "held-out MAE (kat ortalaması)")):
            a.set_title(t)
            a.set_xlabel("epoch")
        ax[0].legend()
        fig.tight_layout()
        fig.savefig(out_path("egriler.png"), dpi=110)
    except ImportError:
        print("matplotlib yok; yalnız CSV")


if __name__ == "__main__":
    run()
