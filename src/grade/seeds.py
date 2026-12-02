"""python -m src.grade.seeds : 3 seed (42, 1, 2) doğrulaması, ham girdi, C1/C2/D1a (CPU, mevcut OOF).

Kural 2.2 (`metrics.py` sabitleri): aday, referans tekilin yerine ancak hepsi sağlanırsa geçer:
(1) eşleştirilmiş şube-bootstrap ΔMAE GA üst sınırı < 0 (burada: 3 seed'in ortalama ΔMAE'si; her seed için de ayrıca),
(2) ortalama ΔMAE ≤ -MIN_DELTA_MAE ve |ortalama ΔMAE| > SEED_SPREAD_FACTOR x referans tekilin 3 seed'lik MAE SD'si (ddof=1),
(3) her seed'de aynı-seed ΔMAE < 0, (4) ortalama ±1 doğruluğu MAX_PM1_DROP'tan fazla düşmez.
Karşılaştırmalar (önceden sabit): C2 vs C1 (tekil C1'in yerine C2), D1a vs C2 (en iyi tekil). Aynı tohumlar (42, 1, 2), aynı katlar.
Keşifsel (karar kuralına girmez, aday sayısına dahil değil): C2 üç tohumunun olasılık ortalaması.
Çıktılar: sonuc_S_seed_tablo.csv, sonuc_S_ozet.csv, sonuc_S_kural.csv.
"""
import numpy as np
import pandas as pd

from . import cnn
from .data import load_pool
from .metrics import (BOOTSTRAP_B, BOOTSTRAP_SEED, K, MAX_PM1_DROP, MIN_DELTA_MAE, SEED_SPREAD_FACTOR, median_class,
                      summarize)
from .paths import out_path
from .report_c import expected_grade, level_restricted, load_cnn, within_spearman

SEEDS = (42, 1, 2)


def load_seed(head, seed, pool):
    frames = [pd.read_csv(out_path("oof_cnn", f"{cnn.run_name(head, 'ham', f, seed)}.csv"), encoding="utf-8") for f in range(5)]
    d = pd.concat(frames).set_index("dosya").loc[pool.dosya]
    assert (d.sinif.values == pool.sinif.values).all()
    return d[[f"p{c}" for c in range(1, K + 1)]].values


def joint_bootstrap(y, groups, pred_a, pred_b, b=BOOTSTRAP_B, seed=BOOTSTRAP_SEED):
    """Seed'ler üzerinden ortalama ΔMAE ve Δ±1 için ortak şube-bootstrap (aynı şube örneği tüm seed'lere uygulanır).
    pred_a, pred_b: {seed: tahmin dizisi}."""
    uniq, inv = np.unique(groups, return_inverse=True)
    idx_by_group = [np.flatnonzero(inv == i) for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    dm, dp = [], []
    for _ in range(b):
        idx = np.concatenate([idx_by_group[i] for i in rng.integers(0, len(uniq), len(uniq))])
        yy = y[idx]
        dm.append(np.mean([np.abs(yy - pred_a[s][idx]).mean() - np.abs(yy - pred_b[s][idx]).mean() for s in pred_a]))
        dp.append(np.mean([(np.abs(yy - pred_a[s][idx]) <= 1).mean() - (np.abs(yy - pred_b[s][idx]) <= 1).mean() for s in pred_a]))
    return np.percentile(dm, [2.5, 97.5]), np.percentile(dp, [2.5, 97.5])


def rule(y, groups, pred_a, pred_b, name_a, name_b):
    """Kural 2.2: a adayı b referansının yerine geçer mi."""
    seeds = list(pred_a)
    mae_a = {s: np.abs(y - pred_a[s]).mean() for s in seeds}
    mae_b = {s: np.abs(y - pred_b[s]).mean() for s in seeds}
    d = {s: mae_a[s] - mae_b[s] for s in seeds}
    pm1 = np.mean([(np.abs(y - pred_a[s]) <= 1).mean() - (np.abs(y - pred_b[s]) <= 1).mean() for s in seeds])
    sd_ref = float(np.std([mae_b[s] for s in seeds], ddof=1))
    mean_d = float(np.mean(list(d.values())))
    ci, ci_pm1 = joint_bootstrap(y, groups, pred_a, pred_b)
    checks = {"1_GA_ust<0": bool(ci[1] < 0), "2a_ort_dMAE<=-0.03": bool(mean_d <= -MIN_DELTA_MAE),
              "2b_|ort_dMAE|>2xSD": bool(abs(mean_d) > SEED_SPREAD_FACTOR * sd_ref),
              "3_her_seed_dMAE<0": bool(all(v < 0 for v in d.values())), "4_pm1_dusmez": bool(pm1 >= -MAX_PM1_DROP)}
    return {"aday": name_a, "referans": name_b, **{f"dMAE_s{s}": d[s] for s in seeds}, "ort_dMAE": mean_d,
            "GA_lo": float(ci[0]), "GA_hi": float(ci[1]), "referans_MAE_SD": sd_ref, "ort_dPM1": float(pm1),
            "dPM1_GA_lo": float(ci_pm1[0]), "dPM1_GA_hi": float(ci_pm1[1]), **checks, "KARAR_gecer": bool(all(checks.values()))}


def run():
    pool = load_pool()
    y, groups = pool.sinif.values, pool.sube.values
    levels = np.where(y <= 4, 3, 6)
    P = {("C1", s): load_seed("c1", s, pool) for s in SEEDS}
    P.update({("C2", s): load_seed("c2", s, pool) for s in SEEDS})
    P.update({("D1a", s): (P[("C1", s)] + P[("C2", s)]) / 2 for s in SEEDS})
    for p in P.values():
        assert np.allclose(p.sum(1), 1, atol=1e-5) and p.min() >= -1e-9
    P[("C2_3tohum_ort(kesifsel)", 0)] = np.mean([P[("C2", s)] for s in SEEDS], axis=0)
    preds = {k: median_class(p) for k, p in P.items()}
    rows = []
    for (m, s), p in P.items():
        r = summarize(y, preds[(m, s)], p.argmax(1) + 1)
        sp = within_spearman(y, expected_grade(p))
        lr = summarize(y, level_restricted(p, y))
        e = np.abs(y - preds[(m, s)])
        rows.append({"model": m, "seed": s, "mae": r["mae"], "qwk": r["qwk"], "pm1": r["pm1"], "pm2": (e <= 2).mean(),
                     "tam": (e == 0).mean(), "far3": r["far3"], "seviye_hata": r["seviye_hata"], "spearman_tum": sp["tum"],
                     "spearman_ilk": sp["ilk"], "spearman_orta": sp["orta"], "mae_ilk": r["mae_ilk"], "mae_orta": r["mae_orta"],
                     "seviyeli_mae(ayricalikli)": lr["mae"], "seviyeli_qwk(ayricalikli)": lr["qwk"]})
    tab = pd.DataFrame(rows)
    tab.to_csv(out_path("sonuc_S_seed_tablo.csv"), index=False, encoding="utf-8")
    print(tab.round(3).to_string(index=False))
    main = tab[tab.model.isin(["C1", "C2", "D1a"])]
    cols = [c for c in tab.columns if c not in ("model", "seed")]
    summ = main.groupby("model")[cols].agg(["mean", lambda x: x.std(ddof=1)])
    summ.columns = [f"{a}_{'ort' if b == 'mean' else 'sd'}" for a, b in summ.columns]
    summ.to_csv(out_path("sonuc_S_ozet.csv"), encoding="utf-8")
    print(summ[["mae_ort", "mae_sd", "qwk_ort", "qwk_sd", "pm1_ort", "pm1_sd", "tam_ort", "tam_sd", "spearman_tum_ort", "spearman_tum_sd"]].round(4).to_string())
    pa = lambda m: {s: preds[(m, s)] for s in SEEDS}
    res = [rule(y, groups, pa("C2"), pa("C1"), "C2", "C1"), rule(y, groups, pa("D1a"), pa("C2"), "D1a", "C2")]
    kr = pd.DataFrame(res)
    kr.to_csv(out_path("sonuc_S_kural.csv"), index=False, encoding="utf-8")
    print(kr.T.to_string())
    # seviyeli (ayrıcalıklı) fark, 3 seed ortalaması: C2 - seviyeyi bilen medyan
    lr_c2 = {s: level_restricted(P[("C2", s)], y) for s in SEEDS}
    lv = {s: levels for s in SEEDS}
    ci, _ = joint_bootstrap(y, groups, lr_c2, lv)
    d = np.mean([np.abs(y - lr_c2[s]).mean() - np.abs(y - levels).mean() for s in SEEDS])
    print(f"seviyeli C2 - seviyeyi bilen medyan (3 seed ort): {d:.4f} GA ({ci[0]:.4f}; {ci[1]:.4f})")
    pd.DataFrame([{"dMAE_ort": d, "lo": ci[0], "hi": ci[1]}]).to_csv(out_path("sonuc_S_seviyeli_fark.csv"), index=False, encoding="utf-8")


if __name__ == "__main__":
    run()
