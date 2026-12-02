"""Sıralı sınıf metrikleri ve eşleştirilmiş küme (şube) bootstrap'ı.

Karar kuralı (deneylerden ÖNCE sabit, plan §2.2 v3 ve docs/kararlar.md):
- tahmin kuralı: olasılık veren modellerde tahmin dağılımın MEDYANI (MAE'yi en aza indirir), Accuracy / Macro-F1
  için argmax; regresyonda yuvarlanmış değer.
- bootstrap birimi şube, eşleştirilmiş (aynı yeniden örnekler iki modele de uygulanır), B = BOOTSTRAP_B, seed 42.
"""
import numpy as np

GRADES = np.arange(1, 9)
K = 8
BOOTSTRAP_B = 1000
BOOTSTRAP_SEED = 42

# Birleşik yöntemin tekile üstünlük ölçütü (plan §2.2 v3): hepsi birden sağlanmalı
MIN_DELTA_MAE = 0.03  # mutlak MAE iyileşmesi en az
SEED_SPREAD_FACTOR = 2.0  # ve ortalama iyileşme > 2 x (tekil modelin tohumlar arası MAE SD'si)
MAX_PM1_DROP = 0.005  # ve ±1 doğruluğu bundan fazla düşmemeli


def median_class(proba):
    """Olasılık matrisi (n, 8) -> dağılımın medyan sınıfı (1..8)."""
    return (np.cumsum(proba, axis=1) >= 0.5).argmax(axis=1) + 1


def argmax_class(proba):
    return proba.argmax(axis=1) + 1


def confusion(y, p):
    return np.bincount((y - 1) * K + (p - 1), minlength=K * K).reshape(K, K)


def qwk_from_confusion(c):
    c = c.astype(float)
    n = c.sum()
    if n == 0:
        return np.nan
    i, j = np.meshgrid(GRADES, GRADES, indexing="ij")
    w = (i - j) ** 2 / (K - 1) ** 2
    e = np.outer(c.sum(1), c.sum(0)) / n
    denom = (w * e).sum()
    return 1 - (w * c).sum() / denom if denom > 0 else np.nan


def macro_f1_from_confusion(c):
    tp = np.diag(c).astype(float)
    prec = np.divide(tp, c.sum(0), out=np.zeros(K), where=c.sum(0) > 0)
    rec = np.divide(tp, c.sum(1), out=np.zeros(K), where=c.sum(1) > 0)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros(K), where=(prec + rec) > 0)
    present = c.sum(1) > 0
    return f1[present].mean()


def summarize(y, pred, pred_argmax=None):
    """y, pred: 1..8. pred = karar kuralına göre tahmin (MAE/QWK/±1/seviye içi); pred_argmax: Accuracy/F1 için."""
    y, pred = np.asarray(y), np.asarray(pred)
    pa = pred if pred_argmax is None else np.asarray(pred_argmax)
    c = confusion(y, pred)
    ca = confusion(y, pa)
    err = np.abs(y - pred)
    cross = (y <= 4) != (pred <= 4)  # ilkokul/ortaokul sınırını geçen hata
    out = {"mae": err.mean(), "qwk": qwk_from_confusion(c), "pm1": (err <= 1).mean(),
           "far3": (err >= 3).mean(), "acc": (pa == y).mean(), "macro_f1": macro_f1_from_confusion(ca),
           "seviye_hata": cross.mean()}
    for name, sel in (("ilk", y <= 4), ("orta", y >= 5)):  # seviye içi: gerçek sınıf aynı seviyede
        e = err[sel]
        out[f"mae_{name}"] = e.mean()
        out[f"qwk_{name}"] = qwk_from_confusion(confusion(y[sel], pred[sel]))
    return out


def per_grade_mae(y, pred):
    return {int(g): float(np.abs(y[y == g] - pred[y == g]).mean()) for g in GRADES if (y == g).any()}


def paired_bootstrap(y, preds, groups, reference, b=BOOTSTRAP_B, seed=BOOTSTRAP_SEED, stats=("mae", "qwk", "pm1")):
    """preds: {ad: (pred, pred_argmax)}; groups: şube. Döner: {ad: {stat: (nokta, lo, hi)}} ve
    {ad: {stat: (delta_nokta, lo, hi)}} (ad - reference)."""
    y = np.asarray(y)
    groups = np.asarray(groups)
    uniq, inv = np.unique(groups, return_inverse=True)
    idx_by_group = [np.flatnonzero(inv == i) for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    draws = {n: {s: [] for s in stats} for n in preds}
    for _ in range(b):
        pick = rng.integers(0, len(uniq), len(uniq))
        idx = np.concatenate([idx_by_group[i] for i in pick])
        for n, (p, pa) in preds.items():
            r = summarize(y[idx], np.asarray(p)[idx], np.asarray(pa)[idx])
            for s in stats:
                draws[n][s].append(r[s])
    full = {n: summarize(y, np.asarray(p), np.asarray(pa)) for n, (p, pa) in preds.items()}
    ci, delta = {}, {}
    for n in preds:
        ci[n] = {s: (full[n][s], *np.percentile(draws[n][s], [2.5, 97.5])) for s in stats}
        if n != reference:
            delta[n] = {}
            for s in stats:
                d = np.array(draws[n][s]) - np.array(draws[reference][s])
                delta[n][s] = (full[n][s] - full[reference][s], *np.percentile(d, [2.5, 97.5]))
    return ci, delta, full
