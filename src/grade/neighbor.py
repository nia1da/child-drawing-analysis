"""python -m src.grade.neighbor : komşu toleranslı ek deney raporu (CPU; docs/plan_komsu_tolerans.md bölüm 9).

Adaylar eğitimden önce sabitlendi: e1s075, e1s100 (Gauss etiket yumuşatma, yalnız eğitim hedefi), e2 (kare-CDF + 0,1 CE).
Referans: C2 ham, tohum 42, aynı katlar. Başarı ölçütü kural 2.2 (tek tohum ön değerlendirme: GA üst < 0, ΔMAE ≤ -0,03, ±1 düşüşü ≤ 0,005).
Keşifsel C2 üç-tohum topluluğu ayrı raporlanır, karar kuralına girmez. Çıktılar: sonuc_K_*.csv, egriler_komsu.png.
"""
import json

import numpy as np
import pandas as pd

from . import cnn
from .data import load_pool
from .metrics import K, MAX_PM1_DROP, MIN_DELTA_MAE, median_class, paired_bootstrap, summarize
from .paths import out_path
from .report_c import expected_grade, level_restricted, load_cnn, within_spearman
from .seeds import SEEDS, load_seed

REF = "C2_ham"
CANDS = cnn.NEIGHBOR_HEADS


def load_head(head, pool):
    frames = [pd.read_csv(out_path("oof_cnn", f"{cnn.run_name(head, 'ham', f)}.csv"), encoding="utf-8") for f in range(5)]
    d = pd.concat(frames).set_index("dosya").loc[pool.dosya]
    assert (d.sinif.values == pool.sinif.values).all()
    return d[[f"p{c}" for c in range(1, K + 1)]].values


def calibration(p, y, bins=10):
    onehot = np.eye(K)[y - 1]
    conf, hit = p.max(1), (p.argmax(1) + 1 == y)
    edges = np.linspace(0, 1, bins + 1)
    ece = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            ece += m.mean() * abs(hit[m].mean() - conf[m].mean())
    return {"log_loss": float(-np.log(np.clip(p[np.arange(len(y)), y - 1], 1e-12, 1)).mean()),
            "brier": float(((p - onehot) ** 2).sum(1).mean()), "ece10": float(ece),
            "ort_max_olasilik": float(conf.mean()), "ort_entropi": float(-(p * np.log(np.clip(p, 1e-12, 1))).sum(1).mean())}


def row(name, p, y):
    pred = median_class(p)
    s = summarize(y, pred, p.argmax(1) + 1)
    e = np.abs(y - pred)
    sp = within_spearman(y, expected_grade(p))
    lr = summarize(y, level_restricted(p, y))
    return {"model": name, "mae": s["mae"], "qwk": s["qwk"], "tam": (e == 0).mean(), "pm1": (e <= 1).mean(), "pm2": (e <= 2).mean(),
            "hata_0": (e == 0).mean(), "hata_1": (e == 1).mean(), "hata_2": (e == 2).mean(), "hata_3plus": (e >= 3).mean(),
            "ortanca_hata": float(np.median(e)), "p90_hata": float(np.percentile(e, 90)), "acc_argmax": s["acc"], "macro_f1": s["macro_f1"],
            "seviye_hata": s["seviye_hata"], "spearman_tum": sp["tum"], "spearman_ilk": sp["ilk"], "spearman_orta": sp["orta"],
            "mae_ilk": s["mae_ilk"], "mae_orta": s["mae_orta"], "seviyeli_mae(ayricalikli)": lr["mae"],
            "seviyeli_qwk(ayricalikli)": lr["qwk"], **calibration(p, y)}


def run():
    pool = load_pool()
    y, groups = pool.sinif.values, pool.sube.values
    P = {REF: load_cnn("c2", "ham", pool)[[f"p{c}" for c in range(1, K + 1)]].values}
    for h in CANDS:
        P[h] = load_head(h, pool)
    for n, p in P.items():
        assert np.allclose(p.sum(1), 1, atol=1e-5) and p.min() >= -1e-9, n
    tab = pd.DataFrame([row(n, p, y) for n, p in P.items()])
    tab.to_csv(out_path("sonuc_K_birincil.csv"), index=False, encoding="utf-8")
    print(tab.round(3).to_string(index=False))
    preds = {n: (median_class(p), p.argmax(1) + 1) for n, p in P.items()}
    ci, delta, full = paired_bootstrap(y, preds, groups, reference=REF, stats=("mae", "qwk", "pm1", "far3"))
    rows = []
    for n in CANDS:
        d = delta[n]
        g1, g2, g4 = d["mae"][2] < 0, d["mae"][0] <= -MIN_DELTA_MAE, d["pm1"][0] >= -MAX_PM1_DROP
        rows.append({"aday": n, "referans": REF, "mae": full[n]["mae"], "mae_lo": ci[n]["mae"][1], "mae_hi": ci[n]["mae"][2],
                     "dMAE": d["mae"][0], "dMAE_lo": d["mae"][1], "dMAE_hi": d["mae"][2], "dQWK": d["qwk"][0], "dQWK_lo": d["qwk"][1],
                     "dQWK_hi": d["qwk"][2], "dPM1": d["pm1"][0], "dPM1_lo": d["pm1"][1], "dPM1_hi": d["pm1"][2],
                     "dFar3": d["far3"][0], "dFar3_lo": d["far3"][1], "dFar3_hi": d["far3"][2],
                     "kural1_GA_ust<0": bool(g1), "kural2a_dMAE<=-0.03": bool(g2), "kural4_pm1_dusmez": bool(g4),
                     "ANLAMLI_IYILESME(3_tohum_planlanir)": bool(g1 and g2 and g4)})
    dr = pd.DataFrame(rows)
    dr.to_csv(out_path("sonuc_K_farklar.csv"), index=False, encoding="utf-8")
    print(dr.round(4).T.to_string())
    kat = pd.read_csv(out_path("folds.csv"), encoding="utf-8")["kat_sube_s42"].values
    byk = pd.DataFrame({n: [np.abs(y[kat == k] - preds[n][0][kat == k]).mean() for k in range(5)] for n in P}).T
    byk.columns = [f"kat{k}" for k in range(5)]
    byk.to_csv(out_path("sonuc_K_kat_mae.csv"), encoding="utf-8")
    print(byk.round(3).to_string())
    # süre, VRAM, eğriler
    meta, hist = [], []
    for h in (("c2",) + CANDS):
        for f in range(5):
            j = json.loads(out_path("oof_cnn", f"{cnn.run_name(h, 'ham', f)}.json").read_text(encoding="utf-8"))
            meta.append({"kosul": h, "kat": f, "dakika": j["dakika"], "vram_gb": j["max_reserved_vram_gb"]})
            hist += [{"kosul": h, "kat": f, **g} for g in j["gecmis"]]
    m, hh = pd.DataFrame(meta), pd.DataFrame(hist)
    m.to_csv(out_path("sonuc_K_sure_vram.csv"), index=False, encoding="utf-8")
    curve = hh.groupby(["kosul", "epoch"])[["train_loss", "heldout_loss", "mae", "qwk", "pm1"]].mean().reset_index()
    curve.to_csv(out_path("sonuc_K_egriler.csv"), index=False, encoding="utf-8")
    print(m.groupby("kosul")[["dakika", "vram_gb"]].agg(["mean", "max"]).round(2).to_string(), "\ntoplam dk:", round(m.dakika.sum(), 1))
    print(curve[curve.epoch.isin([1, 3, 6])].round(3).to_string(index=False))
    # keşifsel: C2 üç-tohum topluluğu (karar kuralına girmez) ve tohum ortalaması, aynı tablo biçimiyle
    ens = np.mean([load_seed("c2", s, pool) for s in SEEDS], axis=0)
    er = row("C2_3tohum_topluluk(kesifsel)", ens, y)
    pd.DataFrame([er]).to_csv(out_path("sonuc_K_kesifsel_topluluk.csv"), index=False, encoding="utf-8")
    _, dd, _ = paired_bootstrap(y, {"ens": (median_class(ens), ens.argmax(1) + 1), REF: preds[REF]}, groups, reference=REF)
    print("keşifsel topluluk vs C2 s42: dMAE", np.round(dd["ens"]["mae"], 4), "dQWK", np.round(dd["ens"]["qwk"], 4))
    print(pd.DataFrame([er]).round(3).T.to_string())
    pd.DataFrame([{"dMAE": dd["ens"]["mae"][0], "lo": dd["ens"]["mae"][1], "hi": dd["ens"]["mae"][2]}]).to_csv(
        out_path("sonuc_K_kesifsel_fark.csv"), index=False, encoding="utf-8")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(15, 4))
        for k, g in curve.groupby("kosul"):
            ax[0].plot(g.epoch, g.train_loss, label=k)
            ax[1].plot(g.epoch, g.heldout_loss, label=k)
            ax[2].plot(g.epoch, g.mae, label=k)
        for a, t in zip(ax, ("eğitim kaybı (kayıplar farklı ölçekte)", "held-out kaybı", "held-out MAE (kat ortalaması)")):
            a.set_title(t)
            a.set_xlabel("epoch")
        ax[0].legend()
        fig.tight_layout()
        fig.savefig(out_path("egriler_komsu.png"), dpi=110)
        # mutlak sınıf hatası dağılımı (medyan tahmini): komşu tolerans uzak hataları azaltıyor mu?
        fig, ax = plt.subplots(1, 2, figsize=(12, 4))
        labels = ["0", "1", "2", "≥3"]
        w = 0.2
        for i, (n, (pr, _)) in enumerate(preds.items()):
            e = np.abs(y - pr)
            share = [(e == 0).mean(), (e == 1).mean(), (e == 2).mean(), (e >= 3).mean()]
            ax[0].bar(np.arange(4) + (i - 1.5) * w, share, w, label=n)
            ax[1].bar(np.arange(1, 8) + (i - 1.5) * w, [(e == d).mean() if d < 7 else (e >= d).mean() for d in range(1, 8)], w, label=n)
        ax[0].set_xticks(range(4), labels)
        ax[0].set_title("mutlak sınıf hatası oranı")
        ax[1].set_title("hata ≥ 1 ayrıntısı (7 = ≥7)")
        ax[1].set_xlabel("mutlak hata")
        ax[0].legend()
        fig.tight_layout()
        fig.savefig(out_path("hata_dagilimi_komsu.png"), dpi=110)
    except ImportError:
        print("matplotlib yok")


if __name__ == "__main__":
    run()
