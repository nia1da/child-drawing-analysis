"""A4: katlar. Birincil P-şube = şube bazlı StratifiedGroupKFold (sınıfa göre tabakalı).
Karşılaştırma: P-öğrenci (öğrenci bazlı), D-okul (okul bazlı)."""
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

N_FOLDS = 5
FOLD_SEEDS = (42, 1, 2)  # 42 dondurulur; 1 ve 2 kat atamasına duyarlılık için
PROTOCOLS = {"sube": "sube", "ogrenci": "ogrenci", "okul": "okul"}  # protokol -> grup sütunu


def assign(pool, group_col, seed):
    kat = pd.Series(-1, index=pool.index)
    sgkf = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=seed)
    for k, (_, te) in enumerate(sgkf.split(pool, pool.sinif, groups=pool[group_col])):
        kat.iloc[te] = k
    assert (kat >= 0).all()
    return kat


def build(pool, seeds=FOLD_SEEDS):
    out = pool[["dosya", "ogrenci", "sube", "okul", "sinif"]].copy()
    for seed in seeds:
        for name, col in PROTOCOLS.items():
            out[f"kat_{name}_s{seed}"] = assign(pool, col, seed)
    return out


def check(folds, protocol, seed):
    """Sızıntı kontrolü: grup hiçbir zaman iki katta yok. Döner: kat başına özet tablo."""
    col = f"kat_{protocol}_s{seed}"
    n_folds = folds.groupby(PROTOCOLS[protocol])[col].nunique()
    if (n_folds > 1).any():
        raise AssertionError(f"{protocol}: {int((n_folds > 1).sum())} grup birden fazla katta")
    if folds.groupby("ogrenci")[col].nunique().max() > 1:
        raise AssertionError(f"{protocol}: öğrenci birden fazla katta")
    rows = []
    for k, g in folds.groupby(col):
        rows.append({"kat": k, "cizim": len(g), "ogrenci": g.ogrenci.nunique(), "sube": g.sube.nunique(),
                     "okul": g.okul.nunique(), **{f"s{c}": int((g.sinif == c).sum()) for c in range(1, 9)},
                     "sube_sinif1": g[g.sinif == 1].sube.nunique()})
    return pd.DataFrame(rows)
