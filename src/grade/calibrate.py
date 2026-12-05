"""python -m src.grade.calibrate : C2 ordinal modeli için sıcaklık ölçekleme (CPU, mevcut OOF; docs/plan_sicaklik.md).

Ordinal yapı: kayıtlı olasılıklardan kümülatif eşik lojitleri z_k = logit(P(y>k)) geri kazanılır, tek skaler T ile z_k / T ölçeklenir,
sigmoid + monotonluk (cummin) + fark alma ile sınıf olasılıkları yeniden kurulur (eğitimdeki `cnn.to_proba` ile aynı).
Sızıntı önlemi: dış kat f için T yalnız diğer katların OOF olasılık ve etiketlerinden öğrenilir (çapraz-uydurma).
Çıktılar: sonuc_T_*.csv, sicaklik_c2.json, guvenilirlik_c2.png.
"""
import json

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from .data import load_pool
from .metrics import K, median_class, qwk_from_confusion, confusion, BOOTSTRAP_B, BOOTSTRAP_SEED
from .paths import out_path
from .seeds import SEEDS, load_seed

EPS = 1e-7
FOLD_COLUMN = "kat_sube_s42"
CENTRAL_MASS = 0.80
CONF_BANDS = (0.60, 0.80)  # ±1 kütlesine göre düşük / orta / yüksek (betimsel, keşifsel)


def cumulative_logits(p):
    """(n, K) sınıf olasılıkları -> (n, K-1) kümülatif eşik lojitleri z_k = logit(P(y>k)), k = 1..K-1."""
    gt = np.cumsum(p[:, ::-1], axis=1)[:, ::-1][:, 1:]  # gt[:, k-1] = sum_{j>k} p_j
    gt = np.clip(gt, EPS, 1 - EPS)
    return np.log(gt) - np.log1p(-gt)


def from_logits(z):
    """(n, K-1) lojit -> (n, K) olasılık; `cnn.to_proba` (c2) ile aynı işlem."""
    gt = np.ones((len(z), K + 1))
    gt[:, K] = 0
    gt[:, 1:K] = 1 / (1 + np.exp(-z))
    gt = np.minimum.accumulate(gt, axis=1)
    return gt[:, :-1] - gt[:, 1:]


def scale(p, temperature):
    return from_logits(cumulative_logits(p) / temperature)


def nll(p, y):
    return float(-np.log(np.clip(p[np.arange(len(y)), y - 1], 1e-12, 1)).mean())


def brier(p, y):
    return float(((p - np.eye(K)[y - 1]) ** 2).sum(1).mean())


def ece(p, y, bins=10):
    conf, hit = p.max(1), (p.argmax(1) + 1 == y)
    edges = np.linspace(0, 1, bins + 1)
    out = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            out += m.mean() * abs(hit[m].mean() - conf[m].mean())
    return float(out)


def fit_temperature(p, y):
    """Held-out NLL'i en aza indiren skaler T (log T üzerinde sınırlı arama)."""
    z = cumulative_logits(p)
    res = minimize_scalar(lambda lt: nll(from_logits(z / np.exp(lt)), y), bounds=(-2.0, 3.0), method="bounded",
                          options={"xatol": 1e-6})
    return float(np.exp(res.x))


def crossfit(p, y, kat):
    """Dış kat f için T yalnız diğer katlardan öğrenilir; döner: kalibre olasılıklar ve kat başına T."""
    out, temps = np.zeros_like(p), {}
    for f in sorted(np.unique(kat)):
        te = kat == f
        temps[int(f)] = fit_temperature(p[~te], y[~te])
        out[te] = scale(p[te], temps[int(f)])
    return out, temps


def metrics(p, y):
    pred = median_class(p)
    e = np.abs(y - pred)
    return {"ece10": ece(p, y), "nll": nll(p, y), "brier": brier(p, y), "mae": float(e.mean()),
            "qwk": float(qwk_from_confusion(confusion(y, pred))), "pm1": float((e <= 1).mean()),
            "ort_max_olasilik": float(p.max(1).mean())}


def within1_mass(p):
    """Medyan tahminin ±1 sınıf komşuluğundaki olasılık kütlesi (ordinal güven)."""
    med = median_class(p) - 1
    csum = np.concatenate([np.zeros((len(p), 1)), np.cumsum(p, 1)], 1)
    lo, hi = np.clip(med - 1, 0, K - 1), np.clip(med + 1, 0, K - 1)
    return csum[np.arange(len(p)), hi + 1] - csum[np.arange(len(p)), lo]


def central_interval(p, mass=CENTRAL_MASS):
    """Medyandan başlayıp olasılığı yüksek komşuya genişleyen en küçük bitişik sınıf aralığı (kütle >= mass). Döner: lo, hi (1..K)."""
    lo_a, hi_a = np.zeros(len(p), int), np.zeros(len(p), int)
    for i, row in enumerate(p):
        lo = hi = int(median_class(row[None])[0]) - 1
        m = row[lo]
        while m < mass and (lo > 0 or hi < K - 1):
            left = row[lo - 1] if lo > 0 else -1
            right = row[hi + 1] if hi < K - 1 else -1
            if left >= right:
                lo -= 1
                m += row[lo]
            else:
                hi += 1
                m += row[hi]
        lo_a[i], hi_a[i] = lo + 1, hi + 1
    return lo_a, hi_a


def interval_stats(p, y, mass=CENTRAL_MASS):
    lo, hi = central_interval(p, mass)
    return {"kapsama": float(((y >= lo) & (y <= hi)).mean()), "ort_genislik": float((hi - lo + 1).mean())}


def reliability(conf, hit, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            rows.append((conf[m].mean(), hit[m].mean(), int(m.sum())))
    return np.array(rows)


def paired_bootstrap(y, p0, p1, groups, b=BOOTSTRAP_B, seed=BOOTSTRAP_SEED):
    """Şube bazlı eşleştirilmiş bootstrap: Δ = sonra − önce, %95 GA."""
    uniq, inv = np.unique(groups, return_inverse=True)
    idx_by = [np.flatnonzero(inv == i) for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    keys = ("ece10", "nll", "brier", "mae", "qwk", "pm1")
    d = {k: [] for k in keys}
    for _ in range(b):
        idx = np.concatenate([idx_by[i] for i in rng.integers(0, len(uniq), len(uniq))])
        a, c = metrics(p0[idx], y[idx]), metrics(p1[idx], y[idx])
        for k in keys:
            d[k].append(c[k] - a[k])
    m0, m1 = metrics(p0, y), metrics(p1, y)
    return {k: (m1[k] - m0[k], *np.percentile(d[k], [2.5, 97.5])) for k in keys}


def evaluate(p, y, kat, groups, name):
    pc, temps = crossfit(p, y, kat)
    full_T = fit_temperature(p, y)
    boot = paired_bootstrap(y, p, pc, groups)
    perfold = pd.DataFrame([{"kosul": name, "kat": f, "T_capraz": temps[f], "nll_once": nll(p[kat == f], y[kat == f]),
                             "nll_sonra": nll(pc[kat == f], y[kat == f])} for f in sorted(temps)])
    return pc, temps, full_T, boot, perfold


def criteria(boot, perfold):
    c1 = all(boot[k][2] < 0 for k in ("nll", "ece10", "brier"))
    c2 = boot["mae"][0] <= 0.01 and boot["pm1"][0] >= -0.005
    c3 = bool((perfold.nll_sonra < perfold.nll_once).all())
    return {"olcut1_GA_ust<0 (NLL,ECE,Brier)": c1, "olcut2_MAE<=+0.01_ve_pm1>=-0.005": c2, "olcut3_5_katta_NLL_duser": c3}


def plot(y, p0, p1, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 2, figsize=(10, 9))
    for j, (p, t) in enumerate(((p0, "önce"), (p1, "sonra (çapraz-uydurulmuş T)"))):
        for i, (conf, hit, lab) in enumerate(((p.max(1), p.argmax(1) + 1 == y, "en yüksek sınıf olasılığı"),
                                              (within1_mass(p), np.abs(y - median_class(p)) <= 1, "tahminin ±1 içinde olma olasılığı"))):
            r = reliability(conf, hit)
            a = ax[i, j]
            a.plot([0, 1], [0, 1], "k--", lw=1)
            a.scatter(r[:, 0], r[:, 1], s=20 + 400 * r[:, 2] / r[:, 2].sum(), alpha=0.8)
            a.plot(r[:, 0], r[:, 1], lw=1)
            a.set_xlim(0, 1)
            a.set_ylim(0, 1)
            a.set_xlabel("öngörülen: " + lab)
            a.set_ylabel("gözlenen oran")
            a.set_title(f"{t}\nECE10 = {ece_of(conf, hit):.3f}")
    fig.suptitle("C2 ham, tohum 42: güvenilirlik (nokta büyüklüğü = örnek sayısı)")
    fig.tight_layout()
    fig.savefig(path, dpi=110)


def ece_of(conf, hit, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    out = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            out += m.mean() * abs(hit[m].mean() - conf[m].mean())
    return out


def run():
    pool = load_pool()
    y, groups = pool.sinif.values, pool.sube.values
    folds = pd.read_csv(out_path("folds.csv"), encoding="utf-8").set_index("dosya").loc[pool.dosya]
    kat = folds[FOLD_COLUMN].values
    P = {s: load_seed("c2", s, pool) for s in SEEDS}
    z0 = from_logits(cumulative_logits(P[42]))  # T = 1 yeniden üretim kontrolü
    print("T=1 yeniden üretim, en büyük mutlak fark:", float(np.abs(z0 - P[42]).max()))

    pc, temps, full_T, boot, perfold = evaluate(P[42], y, kat, groups, "c2_s42")
    m0, m1 = metrics(P[42], y), metrics(pc, y)
    tab = pd.DataFrame({"once": m0, "sonra": m1, "delta": {k: m1[k] - m0[k] for k in m0}})
    for k, (d, lo, hi) in boot.items():
        tab.loc[k, ["delta_lo", "delta_hi"]] = lo, hi
    tab.to_csv(out_path("sonuc_T_birincil.csv"), encoding="utf-8")
    print(tab.round(4).to_string())
    perfold.to_csv(out_path("sonuc_T_kat.csv"), index=False, encoding="utf-8")
    print(perfold.round(4).to_string(index=False))
    crit = criteria(boot, perfold)
    print("tüm OOF T (dağıtım parametresi):", round(full_T, 4), "| kat T:", {k: round(v, 3) for k, v in temps.items()})

    # tohum dayanıklılığı
    rows = []
    for s in (1, 2):
        pcs, ts, ft, bs, pf = evaluate(P[s], y, kat, groups, f"c2_s{s}")
        a, b = metrics(P[s], y), metrics(pcs, y)
        rows.append({"tohum": s, "T_tum": ft, "T_kat_min": min(ts.values()), "T_kat_maks": max(ts.values()),
                     **{f"d_{k}": b[k] - a[k] for k in ("ece10", "nll", "brier", "mae", "qwk", "pm1")},
                     "d_nll_ga_ust": bs["nll"][2], "d_ece_ga_ust": bs["ece10"][2], "5_katta_nll_duser": bool((pf.nll_sonra < pf.nll_once).all())})
    seeds_df = pd.DataFrame(rows)
    seeds_df.to_csv(out_path("sonuc_T_tohumlar.csv"), index=False, encoding="utf-8")
    print(seeds_df.round(4).to_string(index=False))
    crit["tohum_1_2_dNLL<0"] = bool((seeds_df.d_nll < 0).all())

    # seviye ayrımı
    lv = (y <= 4)
    lvl = pd.DataFrame([{"seviye": n, "n": int(m.sum()), "ece_once": ece(P[42][m], y[m]), "ece_sonra": ece(pc[m], y[m]),
                         "nll_once": nll(P[42][m], y[m]), "nll_sonra": nll(pc[m], y[m])} for n, m in (("ilkokul", lv), ("ortaokul", ~lv))])
    lvl.to_csv(out_path("sonuc_T_seviye.csv"), index=False, encoding="utf-8")
    print(lvl.round(4).to_string(index=False))

    # ±1 kütlesi güvenilirliği, %80 aralık, güven bantları
    ext = []
    for name, p in (("once", P[42]), ("sonra", pc)):
        s = interval_stats(p, y)
        w1 = within1_mass(p)
        hit1 = np.abs(y - median_class(p)) <= 1
        ext.append({"durum": name, **s, "ece_pm1_kutlesi": ece_of(w1, hit1), "ort_pm1_kutlesi": float(w1.mean()), "gozlenen_pm1": float(hit1.mean())})
    pd.DataFrame(ext).to_csv(out_path("sonuc_T_aralik.csv"), index=False, encoding="utf-8")
    print(pd.DataFrame(ext).round(4).to_string(index=False))
    w1, pred = within1_mass(pc), median_class(pc)
    band = np.digitize(w1, CONF_BANDS)
    names = ["düşük (<%.2f)" % CONF_BANDS[0], "orta", "yüksek (>=%.2f)" % CONF_BANDS[1]]
    brow = [{"bant": names[b], "n": int((band == b).sum()), "pay": float((band == b).mean()), "ort_pm1_kutlesi": float(w1[band == b].mean()),
             "gozlenen_pm1": float((np.abs(y - pred) <= 1)[band == b].mean()), "mae": float(np.abs(y - pred)[band == b].mean()),
             "hata_3plus": float((np.abs(y - pred) >= 3)[band == b].mean())} for b in range(3) if (band == b).any()]
    pd.DataFrame(brow).to_csv(out_path("sonuc_T_bantlar.csv"), index=False, encoding="utf-8")
    print(pd.DataFrame(brow).round(3).to_string(index=False))
    print("±1 kütlesi yüzdelikleri (sonra):", np.round(np.percentile(w1, [5, 25, 50, 75, 95]), 3))

    sonuc = {"tum_OOF_sicaklik": full_T, "kat_sicakliklari_capraz": temps, "olcutler": crit,
             "iyilesme": bool(all(crit.values())), "yontem": "kümülatif eşik lojiti / T (ordinal), tohum 42 C2 ham"}
    out_path("sicaklik_c2.json").write_text(json.dumps(sonuc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(sonuc, indent=1, ensure_ascii=False))
    try:
        plot(y, P[42], pc, out_path("guvenilirlik_c2.png"))
    except ImportError:
        print("matplotlib yok")


if __name__ == "__main__":
    run()
