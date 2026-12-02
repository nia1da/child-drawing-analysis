"""python -m src.grade.ensemble : D1 soft voting (CPU; yeni eğitim yok, mevcut OOF olasılıkları).

Adaylar `docs/plan_sinif_duzeyi.md` bölüm 9'da sonuçlardan ÖNCE sabitlendi: her girdi türü (ham, notr) için
D1a = ortalama(C1, C2), D1b = ortalama(C1, C2, B ordinal HGB). Eşit ağırlık. Regresyon çıktıları sınıf olasılığına çevrilmez.
Çıktılar (data/ciktilar/sinif_duzeyi/): sonuc_D1_birincil.csv, sonuc_D1_farklar.csv, sonuc_D1_olasilik_uyumu.csv,
sonuc_D1_hata_dagilimi.csv, sonuc_D1_seviye_medyan_fark.csv.
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from . import cnn
from .data import load_pool
from .metrics import K, median_class, paired_bootstrap, summarize
from .paths import out_path
from .report_c import expected_grade, level_restricted, load_cnn, within_spearman

CANDIDATES = {"D1a": ("C1", "C2"), "D1b": ("C1", "C2", "B")}


def load_b_proba(pool):
    d = pd.read_csv(out_path("oof", "ordinal_hgb__sube__s42.csv"), encoding="utf-8")
    assert (d.dosya.values == pool.dosya.values).all() and (d.sinif.values == pool.sinif.values).all(), "B OOF satır sırası havuzla uyuşmuyor"
    return d[[f"p{c}" for c in range(1, K + 1)]].values


def proba_checks(name, p, y):
    """Olasılık uyumu: geçerlilik, güven, kalibrasyon özeti."""
    onehot = np.eye(K)[y - 1]
    freq = onehot.mean(0)
    return {"model": name, "toplam_sapma": float(np.abs(p.sum(1) - 1).max()), "min_olasilik": float(p.min()),
            "ort_max_olasilik": float(p.max(1).mean()), "ort_entropi": float(-(p * np.log(np.clip(p, 1e-12, 1))).sum(1).mean()),
            "log_loss": float(-np.log(np.clip(p[np.arange(len(y)), y - 1], 1e-12, 1)).mean()),
            "brier": float(((p - onehot) ** 2).sum(1).mean()),
            "sinif_dagilimi_L1": float(np.abs(p.mean(0) - freq).sum()),
            "acc_argmax": float((p.argmax(1) + 1 == y).mean())}


def error_distribution(y, pred):
    e = np.abs(y - pred)
    return {"tam": (e == 0).mean(), "pm1": (e <= 1).mean(), "pm2": (e <= 2).mean(), "hata_0": (e == 0).mean(), "hata_1": (e == 1).mean(),
            "hata_2": (e == 2).mean(), "hata_3plus": (e >= 3).mean(), "ortanca_hata": float(np.median(e)), "p90_hata": float(np.percentile(e, 90))}


def run():
    pool = load_pool()
    y, groups = pool.sinif.values, pool.sube.values
    levels = np.where(y <= 4, 3, 6)
    probas, preds = {}, {}
    b = load_b_proba(pool)
    probas["B_ordinal_hgb"] = b
    for inp in cnn.INPUTS:
        c = {"C1": load_cnn("c1", inp, pool), "C2": load_cnn("c2", inp, pool)}
        for k in c:
            assert (c[k].sinif.values == y).all()
        pr = {"C1": c["C1"][[f"p{i}" for i in range(1, K + 1)]].values, "C2": c["C2"][[f"p{i}" for i in range(1, K + 1)]].values, "B": b}
        for k in ("C1", "C2"):
            probas[f"{k}_{inp}"] = pr[k]
        for cand, parts in CANDIDATES.items():
            probas[f"{cand}_{inp}"] = np.mean([pr[p] for p in parts], axis=0)
    # olasılık uyumu
    chk = pd.DataFrame([proba_checks(n, p, y) for n, p in probas.items()])
    for inp in cnn.INPUTS:  # modeller arası beklenen sınıf uyumu ve medyan tahmin uyuşmazlığı
        e1, e2 = expected_grade(probas[f"C1_{inp}"]), expected_grade(probas[f"C2_{inp}"])
        chk.loc[chk.model == f"C2_{inp}", "spearman_beklenen_C1"] = spearmanr(e1, e2)[0]
        chk.loc[chk.model == f"C2_{inp}", "medyan_uyusmaz_C1"] = float((median_class(probas[f"C1_{inp}"]) != median_class(probas[f"C2_{inp}"])).mean())
        chk.loc[chk.model == f"C2_{inp}", "spearman_beklenen_B"] = spearmanr(expected_grade(b), e2)[0]
    chk.to_csv(out_path("sonuc_D1_olasilik_uyumu.csv"), index=False, encoding="utf-8")
    print(chk.round(3).to_string(index=False))
    for n, p in probas.items():
        assert np.allclose(p.sum(1), 1, atol=1e-5) and p.min() >= -1e-9, n
        preds[n] = (median_class(p), p.argmax(1) + 1)
    preds["hep_medyan"] = tuple([pd.read_csv(out_path("oof", "hep_medyan__sube__s42.csv"), encoding="utf-8").pred.values] * 2)
    preds["seviye_bilen_medyan(ayricalikli)"] = (levels, levels)
    hgb = pd.read_csv(out_path("oof", "hgb_regresyon__sube__s42.csv"), encoding="utf-8")
    preds["B_hgb_regresyon"] = (hgb.pred.values, hgb.pred_argmax.values)
    order = ["hep_medyan", "seviye_bilen_medyan(ayricalikli)", "B_hgb_regresyon", "B_ordinal_hgb"]
    for inp in cnn.INPUTS:
        order += [f"C1_{inp}", f"C2_{inp}", f"D1a_{inp}", f"D1b_{inp}"]
    preds = {n: preds[n] for n in order}
    ci, _, full = paired_bootstrap(y, preds, groups, reference="hep_medyan")
    rows, errs = [], []
    for n in order:
        p = preds[n][0]
        sp = within_spearman(y, expected_grade(probas[n])) if n in probas else {"tum": np.nan, "ilk": np.nan, "orta": np.nan}
        s_lr = summarize(y, level_restricted(probas[n], y)) if n in probas else None
        ed = error_distribution(y, p)
        rows.append({"model": n, "mae": full[n]["mae"], "mae_lo": ci[n]["mae"][1], "mae_hi": ci[n]["mae"][2], "qwk": full[n]["qwk"],
                     "pm1": full[n]["pm1"], "pm2": ed["pm2"], "tam_dogruluk": ed["tam"], "acc_argmax": full[n]["acc"],
                     "macro_f1": full[n]["macro_f1"], "far3": full[n]["far3"], "seviye_hata": full[n]["seviye_hata"],
                     "spearman_tum": sp["tum"], "spearman_ilk": sp["ilk"], "spearman_orta": sp["orta"],
                     "mae_ilk": full[n]["mae_ilk"], "mae_orta": full[n]["mae_orta"],
                     "seviyeli_mae(ayricalikli)": s_lr["mae"] if s_lr else np.nan, "seviyeli_qwk(ayricalikli)": s_lr["qwk"] if s_lr else np.nan})
        errs.append({"model": n, **ed})
    main = pd.DataFrame(rows)
    main.to_csv(out_path("sonuc_D1_birincil.csv"), index=False, encoding="utf-8")
    pd.DataFrame(errs).to_csv(out_path("sonuc_D1_hata_dagilimi.csv"), index=False, encoding="utf-8")
    print(main.round(3).to_string(index=False))
    # eşleştirilmiş farklar: her aday kendi girdi türündeki en iyi tekile (C2) ve C1'e karşı
    out = []
    for inp in cnn.INPUTS:
        for cand in CANDIDATES:
            for ref in (f"C2_{inp}", f"C1_{inp}"):
                a = f"{cand}_{inp}"
                _, d, _ = paired_bootstrap(y, {a: preds[a], ref: preds[ref]}, groups, reference=ref)
                dm = d[a]["mae"]
                out.append({"aday": a, "referans": ref, "dMAE": dm[0], "lo": dm[1], "hi": dm[2], "dQWK": d[a]["qwk"][0],
                            "dPM1": d[a]["pm1"][0], "kural1_ust_sinir_negatif": bool(dm[2] < 0),
                            "kural4_pm1_dusmez": bool(d[a]["pm1"][0] >= -0.005), "kural_dMAE_le_-0.03": bool(dm[0] <= -0.03)})
    pr = pd.DataFrame(out)
    pr.to_csv(out_path("sonuc_D1_farklar.csv"), index=False, encoding="utf-8")
    print(pr.round(3).to_string(index=False))
    # seviye bilgisi verildiğinde C2 ham ile seviyeyi bilen medyan (ayrıcalıklı) farkı: eşleştirilmiş şube-bootstrap
    lr = {f"{n}_seviyeli": (level_restricted(probas[n], y),) * 2 for n in ("C2_ham", "C1_ham", "C2_notr")}
    lr["seviye_bilen_medyan"] = (levels, levels)
    _, d, full2 = paired_bootstrap(y, lr, groups, reference="seviye_bilen_medyan")
    rows = [{"model": n, "dMAE_vs_seviye_medyan": d[n]["mae"][0], "lo": d[n]["mae"][1], "hi": d[n]["mae"][2],
             "dQWK": d[n]["qwk"][0], "qlo": d[n]["qwk"][1], "qhi": d[n]["qwk"][2]} for n in d]
    sm = pd.DataFrame(rows)
    sm.to_csv(out_path("sonuc_D1_seviye_medyan_fark.csv"), index=False, encoding="utf-8")
    print(sm.round(4).to_string(index=False))


if __name__ == "__main__":
    run()
