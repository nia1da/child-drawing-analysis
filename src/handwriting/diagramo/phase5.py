"""DiaGraMo Faz 5: model optimizasyonu altyapısı (plan: docs/plan_diagramo_faz5.md).

Komutlar (CPU; GPU yok; eski test kümesi kullanılmaz; ana veri salt okunur; çıktılar {OUT}/phase5/):
  h0            S0 yeniden üretimi: P2a (Faz 3 OOF) ile bu altyapının P2a uydurması aynı mı (dış kat tekrar 0, kat 0..4)
  pilot [grup]  iç-CV pilotu (dış-eğitim kümeleri üzerinde; dış test kayıtlarına HİÇ tahmin yapılmaz) → cache/pilot_*.csv
  analyze       pilot tablosu (ΔQWK, işaret tutarlılığı, maliyet) → pilot_ozet.csv/.md
  s0n [rep]     S0n = P2a-nested: yapılandırma x özellik havuzu iç CV ile seçilir; dış test bir kez tahmin edilir → oof_S0n_rep*.csv
  report        S0 / S0n tabloları (QWK, MAE, madde bazlı, okul bootstrap)
Önbellek: her iş tek dosya; var olan atlanır (kesintiden devam).
"""
import os
import re
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import analysis as A
from . import geom2, geom5
from . import models as M
from . import phase1 as P1
from . import phase2 as P2
from . import phase3 as P3
from . import protocol as PR
from .io import OUT, out_path

PH = "phase5"
CACHE = OUT / PH / "cache"
T = A.TARGETS
ORIG = geom2.ORIGINAL
LAB = np.arange(1, 6)
WORKERS = 4
W = np.array([[(i - j) ** 2 / 16 for j in range(5)] for i in range(5)])


# ----------------------------------------------------------------------------- metrikler
def conf_metrics(y, p):
    """y, p: 1..5 tam sayı. Döner [qwk, mae]."""
    y = np.asarray(y, int); p = np.asarray(p, int)
    if len(y) == 0:
        return np.array([np.nan, np.nan])
    O = np.bincount((y - 1) * 5 + (p - 1), minlength=25).reshape(5, 5).astype(float)
    n = O.sum(); E = np.outer(O.sum(1), O.sum(0)) / n
    den = (W * E).sum()
    return np.array([1 - (W * O).sum() / den if den > 0 else np.nan, np.abs(y - p).mean()])


def qwk(y, cont):
    return conf_metrics(y, M.to_class(cont))[0]


# ----------------------------------------------------------------------------- iç katlar ve kesim noktaları
def inner_folds(df, seed, k=4):
    """Okul gruplu iç katlar: okullar karıştırılır, kayıt sayısı en az olan kata atanır (kayıt dengeli). Döner: kat numarası dizisi (df sırasıyla)."""
    rng = np.random.default_rng(seed)
    cnt = df.groupby("school").size()
    schools = list(cnt.index); rng.shuffle(schools)
    load = np.zeros(k); where = {}
    for s in sorted(schools, key=lambda s: -cnt[s] + rng.uniform(0, 0.5)):          # büyükten küçüğe, rastgele bağ kırma
        j = int(np.argmin(load)); where[s] = j; load[j] += cnt[s]
    return df.school.map(where).values.astype(int)


DEF_CUTS = np.array([1.5, 2.5, 3.5, 4.5])


def apply_cuts(c, cuts):
    return 1 + (np.asarray(c)[:, None] > np.asarray(cuts)[None, :]).sum(1)


def fit_cuts(c, y, min_n=15, grid=np.arange(1.2, 4.81, 0.1), passes=3):
    """QWK'yi en çoklayan monoton 4 kesim. Komşu iki düzeyden biri < min_n kayıtlıysa o kesim varsayılanda sabit kalır (seyrek uç kuralı)."""
    c = np.asarray(c, float); y = np.asarray(y, int)
    cuts = DEF_CUTS.copy()
    free = [k for k in range(4) if (y == k + 1).sum() >= min_n and (y == k + 2).sum() >= min_n]
    for _ in range(passes):
        for k in free:
            lo = cuts[k - 1] + 0.05 if k > 0 else grid[0] - 1
            hi = cuts[k + 1] - 0.05 if k < 3 else grid[-1] + 1
            best, bs = cuts[k], conf_metrics(y, apply_cuts(c, cuts))[0]
            for g in grid[(grid > lo) & (grid < hi)]:
                trial = cuts.copy(); trial[k] = g
                s = conf_metrics(y, apply_cuts(c, trial))[0]
                if s > bs + 1e-9 or (abs(s - bs) <= 1e-9 and abs(g - DEF_CUTS[k]) < abs(best - DEF_CUTS[k])):
                    best, bs = g, s
            cuts[k] = best
    return cuts


def fit_spread(c, y, ks=np.arange(1.0, 2.01, 0.1)):
    """Ortalamayı koruyan tek parametreli açılım c' = m + k (c − m); k QWK ile seçilir (eşitlikte küçük k)."""
    c = np.asarray(c, float); m = c.mean()
    best, bs = 1.0, -9
    for k in ks:
        s = conf_metrics(y, M.to_class(m + k * (c - m)))[0]
        if s > bs + 1e-9:
            best, bs = float(k), s
    return m, best


# ----------------------------------------------------------------------------- veri
def load_base():
    """Özgün görünüm satırları: v2 + yerel yoğunluk + (varsa) Faz 5 blokları + öznitelikler. Döner (X, havuzlar)."""
    dv, feats_v1, _ = P1.load_inputs()
    v2 = pd.read_csv(OUT / "phase2" / "variant_features_v2.csv", encoding="utf-8")
    v2 = v2[v2.variant == ORIG].drop(columns="variant")
    ex = pd.read_csv(OUT / "phase3" / "variant_extra.csv", encoding="utf-8")
    ex = ex[ex.variant == ORIG].drop(columns="variant")
    att = ["image", "pid", "school", "family", "is_copy", "group", "class", *T, "fold_r0", "fold_r1", "fold_r2", "extra_content"]
    X = v2.merge(ex, on="image", how="left").merge(dv[att], on="image", how="inner")
    X["comps_per_line"] = X.n_comps / X.n_lines.where(X.n_lines > 0)
    bf = OUT / PH / "block_features.csv"
    if bf.exists():
        X = X.merge(pd.read_csv(bf, encoding="utf-8").drop(columns=["error"], errors="ignore"), on="image", how="left")
    b5 = OUT / PH / "block_features_b5.csv"
    if b5.exists():
        X = X.merge(pd.read_csv(b5, encoding="utf-8").drop(columns=["error"], errors="ignore"), on="image", how="left")
    pl = P3.pools(dv, feats_v1)
    return X.reset_index(drop=True), pl


def pool_cols(pl, spec, X):
    """spec: 'p2' (P2), 'a' (P2a), 'a+B1+B2' (P2a + bloklar), 'sf'/'sfa' (ölçeksiz)."""
    parts = spec.split("+")
    base = {"p2": pl["v2_all"], "a": pl["v2_all_a"], "sf": pl["v2_sf"], "sfa": pl["v2_sf_a"]}[parts[0]]
    cols = list(base)
    for b in parts[1:]:
        cols += [c for c in geom5.BLOCKS[b] if c in X]
    return cols


# ----------------------------------------------------------------------------- yöntemler
class _OLw(M.OrdinalLogit):
    """Örnek ağırlıklı Frank–Hall ordinal lojistik (ağırlık: çocuk-eşit ya da sınıf dengeli)."""

    def fit(self, X, y, w=None):
        from sklearn.linear_model import LogisticRegression
        y = np.asarray(y)
        self.k_ = M.LABELS[:-1]; self.m_, self.const_ = [], []
        for k in self.k_:
            yk = (y > k).astype(int)
            if yk.sum() < 3 or (1 - yk).sum() < 3:
                self.m_.append(None); self.const_.append(float(yk.mean()))
            else:
                self.m_.append(LogisticRegression(C=self.C, max_iter=3000).fit(X, yk, sample_weight=w)); self.const_.append(None)
        return self


def _weights(tr, kind, t):
    if kind == "child":
        n = tr.groupby("pid").pid.transform("size").values
        return 1.0 / n * (len(tr) / (1.0 / n).sum())
    if kind == "class":
        f = tr[t].map(tr[t].value_counts(normalize=True)).values
        w = 1.0 / np.sqrt(f)
        return w * len(tr) / w.sum()
    return None


def _fit_generic(name, tr, t, cols, w=None):
    """name: ET | HGB | Ridge | ENet | RFw | OLw (özel); döner predict(df)."""
    from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
    from sklearn.linear_model import ElasticNetCV, Ridge
    pre = P3._prep()(len(tr))
    X = lambda d: d[cols + ["is_copy"]].astype(float)
    Xtr = pre.fit_transform(X(tr)); y = tr[t].values.astype(float)
    if name == "ET":
        m = ExtraTreesRegressor(n_estimators=300, min_samples_leaf=3, max_features=0.5, random_state=0, n_jobs=-1).fit(Xtr, y, sample_weight=w)
    elif name == "HGB":
        m = HistGradientBoostingRegressor(learning_rate=0.05, max_iter=120, max_depth=3, min_samples_leaf=15, l2_regularization=1.0, random_state=0).fit(Xtr, y, sample_weight=w)
    elif name == "Ridge":
        m = Ridge(alpha=30.0).fit(Xtr, y, sample_weight=w)
    elif name == "ENet":
        m = ElasticNetCV(l1_ratio=0.5, n_alphas=20, cv=4, random_state=0, max_iter=5000).fit(Xtr, y)
    elif name == "RFw":
        m = RandomForestRegressor(n_estimators=400, min_samples_leaf=5, max_features=0.4, random_state=0, n_jobs=-1).fit(Xtr, y, sample_weight=w)
    elif name == "OLw":
        m = _OLw(0.3).fit(Xtr, tr[t].values, w)
        return lambda df: m.predict_cont(pre.transform(X(df)))
    else:
        m = _fit_tuned(name, Xtr, y, w)
    return lambda df: m.predict(pre.transform(X(df)))


# Ön-kayıtlı küçük ızgaralar (Faz 5 ikinci tur): ad = aile_parametre. Tümü tek iş parçacıklı (işçi süreçleri paralel).
GRID = {
    "RFg": {f"RFg_l{l}_m{m}": dict(l=l, m=m) for l in (3, 5, 8) for m in (0.3, 0.5)},
    "ETg": {f"ETg_l{l}_m{m}": dict(l=l, m=m) for l in (2, 4) for m in (0.3, 0.6)},
    "HGBg": {"HGBg_d2": dict(d=2, lr=0.03, it=150, leaf=20, l2=3.0), "HGBg_d3": dict(d=3, lr=0.03, it=120, leaf=25, l2=5.0)},
    "LGB": {"LGB_a": dict(nl=4, mcs=20, lr=0.03, n=200, cs=0.5), "LGB_b": dict(nl=8, mcs=15, lr=0.03, n=150, cs=0.5)},
    "XGB": {"XGB_a": dict(d=2, lr=0.03, n=250, mcw=5, cs=0.5), "XGB_b": dict(d=3, lr=0.03, n=200, mcw=8, cs=0.5)},
    "CB": {"CB_a": dict(d=4, lr=0.04, n=300, l2=5.0), "CB_b": dict(d=6, lr=0.04, n=300, l2=10.0)},
}
TUNED = {k: fam for fam, d in GRID.items() for k in d}


def _fit_tuned(name, Xtr, y, w):
    fam, pr = TUNED[name], GRID[TUNED[name]][name]
    if fam == "RFg":
        from sklearn.ensemble import RandomForestRegressor
        return RandomForestRegressor(n_estimators=300, min_samples_leaf=pr["l"], max_features=pr["m"], random_state=0, n_jobs=1).fit(Xtr, y, sample_weight=w)
    if fam == "ETg":
        from sklearn.ensemble import ExtraTreesRegressor
        return ExtraTreesRegressor(n_estimators=300, min_samples_leaf=pr["l"], max_features=pr["m"], random_state=0, n_jobs=1).fit(Xtr, y, sample_weight=w)
    if fam == "HGBg":
        from sklearn.ensemble import HistGradientBoostingRegressor
        return HistGradientBoostingRegressor(learning_rate=pr["lr"], max_iter=pr["it"], max_depth=pr["d"], min_samples_leaf=pr["leaf"], l2_regularization=pr["l2"], random_state=0).fit(Xtr, y, sample_weight=w)
    if fam == "LGB":
        import lightgbm as lgb
        return lgb.LGBMRegressor(num_leaves=pr["nl"], min_child_samples=pr["mcs"], learning_rate=pr["lr"], n_estimators=pr["n"], colsample_bytree=pr["cs"], subsample=0.8, subsample_freq=1,
                                 reg_lambda=5.0, random_state=0, n_jobs=1, verbose=-1).fit(Xtr, y, sample_weight=w)
    if fam == "XGB":
        import xgboost as xgb
        return xgb.XGBRegressor(max_depth=pr["d"], learning_rate=pr["lr"], n_estimators=pr["n"], min_child_weight=pr["mcw"], colsample_bytree=pr["cs"], subsample=0.8, reg_lambda=5.0,
                                random_state=0, n_jobs=1, tree_method="hist").fit(Xtr, y, sample_weight=w)
    if fam == "CB":
        from catboost import CatBoostRegressor
        return CatBoostRegressor(depth=pr["d"], learning_rate=pr["lr"], iterations=pr["n"], l2_leaf_reg=pr["l2"], random_seed=0, thread_count=1, verbose=False, allow_writing_files=False).fit(Xtr, y, sample_weight=w)
    raise ValueError(name)


FIXED_CFG = {"RF_secilen", "RF_tum", "OL_secilen_C0.1", "OL_secilen_C0.3", "OL_tum_C0.03"}
WEIGHT_OF = {"RFw": "child", "OLw": "child", "RFc": "class", "OLc": "class"}


def fit_method(method, tr, t, pool, sel=None):
    """method: 'P2a_fixed' | FIXED_CFG adı | ET | HGB | Ridge | ENet | RFw/OLw (çocuk-eşit) | RFc/OLc (sınıf dengeli)."""
    if method in ("P2a_fixed", "P4a_fixed", "P4_fixed"):
        return P2._fit_one(P1.A_FIXED[t], tr if sel is None else sel, tr, t, pool)
    if method in FIXED_CFG:
        return P2._fit_one(method, tr if sel is None else sel, tr, t, pool)
    if method in WEIGHT_OF:
        return _fit_generic("RFw" if method.startswith("RF") else "OLw", tr, t, pool, _weights(tr, WEIGHT_OF[method], t))
    return _fit_generic(method, tr, t, pool)


def fit_mlp_multi(tr, cols, seeds=5):
    """Çok çıktılı sığ MLP (3 madde ortak gövde): ortalama 5 tohum. Döner predict(df) -> (n, 3)."""
    from sklearn.neural_network import MLPRegressor
    pre = P3._prep()(len(tr))
    X = lambda d: d[cols + ["is_copy"]].astype(float)
    Xtr = pre.fit_transform(X(tr)); Y = tr[T].values.astype(float)
    mu, sd = Y.mean(0), Y.std(0) + 1e-9
    ms = [MLPRegressor((32,), alpha=3.0, max_iter=600, early_stopping=False, random_state=s).fit(Xtr, (Y - mu) / sd) for s in range(seeds)]
    return lambda df: np.mean([m.predict(pre.transform(X(df))) for m in ms], 0) * sd + mu


# ----------------------------------------------------------------------------- pilot (yalnız iç CV)
def _init_worker():
    os.environ["LOKY_MAX_CPU_COUNT"] = "1"
    warnings.filterwarnings("ignore")


_CTX = {}


def _ctx():
    if not _CTX:
        X, pl = load_base()
        _CTX.update(X=X, pl=pl)
    return _CTX["X"], _CTX["pl"]


def pilot_file(method, pool, f, seed):
    return CACHE / f"pilot_{method}@{pool}_f{f}_s{seed}.csv"


def pilot_job(args):
    method, pool, f, seed = args
    fn = pilot_file(method, pool, f, seed)
    if fn.exists():
        return str(fn), 0.0, "var"
    X, pl = _ctx()
    cols = pool_cols(pl, pool, X)
    otr = X[X.fold_r0 != f].reset_index(drop=True)
    inner = inner_folds(otr, 1000 + 10 * f + seed)
    t0 = time.time(); out = otr[["image"]].copy(); out["inner"] = inner
    for t in T:
        out[f"c_{t}"] = np.nan
    for j in range(4):
        tr, te = otr[inner != j], otr[inner == j]
        if method == "MLPmt":
            P = fit_mlp_multi(tr, cols)(te)
            for k, t in enumerate(T):
                out.loc[inner == j, f"c_{t}"] = P[:, k]
        else:
            for t in T:
                out.loc[inner == j, f"c_{t}"] = fit_method(method, tr, t, cols)(te)
    out["secs"] = time.time() - t0
    os.makedirs(CACHE, exist_ok=True)
    out.to_csv(out_path(f"{PH}/cache/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")
    return str(fn), time.time() - t0, "yeni"


_CTXA = {}


def _ctx_aug():
    if not _CTXA:
        dv, feats_v1, _ = P1.load_inputs()
        Xall, _E = P3.load_all(dv, feats_v1)
        _CTXA.update(X=Xall[Xall.variant.isin([ORIG] + geom2.TRAIN_AUG)].reset_index(drop=True), pl=P3.pools(dv, feats_v1))
    return _CTXA["X"], _CTXA["pl"]


def pilot_job_sf(args):
    """Ölçeksiz kol (S1s/S2s pilotu): eğitim render artırmalı (TRAIN_AUG satırları), özellik seçimi özgün satırlarda; değerlendirme özgün görünümde."""
    method, pool, f, seed = args
    fn = pilot_file(method, pool, f, seed)
    if fn.exists():
        return str(fn), 0.0, "var"
    Xa, pl = _ctx_aug()
    cols = {"sf": pl["v2_sf"], "sfa": pl["v2_sf_a"]}[pool]
    base = Xa[Xa.variant == ORIG]
    otr = base[base.fold_r0 != f].reset_index(drop=True)
    inner = inner_folds(otr, 1000 + 10 * f + seed)
    t0 = time.time(); out = otr[["image"]].copy(); out["inner"] = inner
    for t in T:
        out[f"c_{t}"] = np.nan
    aug = Xa[Xa.variant.isin(geom2.TRAIN_AUG)]
    for j in range(4):
        trb, te = otr[inner != j], otr[inner == j]
        tra = aug[aug.image.isin(trb.image)]
        for t in T:
            if method in ("ET", "HGB"):
                pred = _fit_generic(method, tra, t, cols)
            else:
                pred = fit_method(method, tra, t, cols, sel=trb)
            out.loc[inner == j, f"c_{t}"] = pred(te)
    out["secs"] = time.time() - t0
    os.makedirs(CACHE, exist_ok=True)
    out.to_csv(out_path(f"{PH}/cache/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")
    return str(fn), time.time() - t0, "yeni"


PILOT_GROUPS = {
    "sf": [("P4a_fixed", "sfa"), ("P4_fixed", "sf"), ("RF_tum", "sfa"), ("ET", "sfa")],
    "base": [("P2a_fixed", "a"), ("P2a_fixed", "p2"), ("RF_tum", "a"), ("RF_secilen", "a"), ("OL_secilen_C0.1", "a"), ("OL_secilen_C0.3", "a"), ("OL_tum_C0.03", "a")],
    "models": [("ET", "a"), ("HGB", "a"), ("Ridge", "a"), ("ENet", "a"), ("MLPmt", "a")],
    "tuned": [(n, "a") for n in GRID["RFg"]] + [(n, "a") for n in GRID["ETg"]] + [(n, "a") for n in GRID["HGBg"]],
    "boost": [(n, "a") for n in list(GRID["LGB"]) + list(GRID["XGB"]) + list(GRID["CB"])],
    "b5": [(m, p) for p in ("a+B5", "a+B1+B5") for m in ("RF_tum", "OL_secilen_C0.3", "ET")] + [("ET", "a+B1")],
    "weights": [("RFw", "a"), ("OLw", "a"), ("RFc", "a"), ("OLc", "a")],
    "blocks": [(m, p) for p in ("a+B1", "a+B2", "a+B3", "a+B4", "a+B1+B2+B3+B4") for m in ("RF_tum", "OL_secilen_C0.3")] + [("ET", "a+B1+B2+B3+B4")],
}


def run_pilot(groups):
    jobs = [(m, p, f, s) for g in groups for (m, p) in PILOT_GROUPS[g] for f in range(5) for s in (0, 1)]
    t0 = time.time()
    fn_job = pilot_job_sf if groups == ["sf"] else pilot_job
    with ProcessPoolExecutor(WORKERS, initializer=_init_worker) as ex:
        for i, (fn, secs, st) in enumerate(ex.map(fn_job, jobs, chunksize=1)):
            if st == "yeni":
                print(f"{i + 1}/{len(jobs)} {os.path.basename(fn)} {secs:.0f}s toplam {time.time() - t0:.0f}s", flush=True)
    print("bitti", f"{time.time() - t0:.0f}s")


def _load_pilot(method, pool):
    parts = []
    for f in range(5):
        for s in (0, 1):
            fn = pilot_file(method, pool, f, s)
            if not fn.exists():
                return None
            d = pd.read_csv(fn, encoding="utf-8"); d["f"] = f; d["seed"] = s; parts.append(d)
    return pd.concat(parts, ignore_index=True)


def analyze(base=("P2a_fixed", "a"), only=None, out_name="pilot_ozet.csv"):
    """Pilot özeti. Türetilen yöntemler: kesim (CUTS), açılım (SPREAD), topluluk (ENS). Taban: P2a_fixed@a. Yalnız iç OOF."""
    X, _ = _ctx()
    y_of = X.set_index("image")[T]
    raw = {}
    for g in PILOT_GROUPS.values():
        for m, p in g:
            d = _load_pilot(m, p)
            if d is not None:
                raw[f"{m}@{p}"] = d
    names = [n for n in raw if (only is None or only(n))]
    raw = {n: raw[n] for n in names}
    if f"{base[0]}@{base[1]}" not in raw:
        sys.exit("taban pilot dosyaları yok (önce pilot base)")

    def scores(frame, derive=None):
        """(f, seed, hedef) → [qwk, mae]; derive: None (düz), 'cuts', 'spread'."""
        rows = []
        for (f, s), d in frame.groupby(["f", "seed"]):
            yy = y_of.loc[d.image.values]
            for t in T:
                c = d[f"c_{t}"].values; y = yy[t].values.astype(int); inn = d.inner.values
                if derive is None:
                    p = M.to_class(c)
                else:
                    p = np.zeros(len(c), int)
                    for j in range(4):
                        L, Tm = inn != j, inn == j
                        if derive == "cuts":
                            p[Tm] = apply_cuts(c[Tm], fit_cuts(c[L], y[L]))
                        else:
                            m_, k = fit_spread(c[L], y[L]); p[Tm] = M.to_class(m_ + k * (c[Tm] - m_))
                rows.append(dict(f=f, seed=s, hedef=t, **dict(zip(["qwk", "mae"], conf_metrics(y, p)))))
        return pd.DataFrame(rows)

    table = {}
    for n in names:
        table[n] = scores(raw[n])
    for b in [n for n in names if n.split("@")[0] in ("P2a_fixed", "RF_tum", "ET", "HGB") or n.split("@")[0] in TUNED]:
        table[f"CUTS({b})"] = scores(raw[b], "cuts")
    for b in names:
        if b.split("@")[0] not in ("Ridge", "ENet", "RFc"):
            table[f"SPREAD({b})"] = scores(raw[b], "spread")
    ens_sets = {"ENS(RF_tum+OL0.3)": ["RF_tum@a", "OL_secilen_C0.3@a"], "ENS(RF+OL+ET)": ["RF_tum@a", "OL_secilen_C0.3@a", "ET@a"], "ENS(RF+OL+ET+HGB)": ["RF_tum@a", "OL_secilen_C0.3@a", "ET@a", "HGB@a"]}
    for en, comps in ens_sets.items():
        if all(c in raw for c in comps):
            key = ["f", "seed", "image"]
            parts = [raw[c].set_index(key)[[f"c_{t}" for t in T]] for c in comps]
            avg = sum(parts) / len(parts)
            fr = raw[comps[0]].set_index(key)[["inner"]].join(avg).reset_index()
            table[en] = scores(fr)
            table[f"CUTS({en})"] = scores(fr, "cuts")
            table[f"SPREAD({en})"] = scores(fr, "spread")
    bn = f"{base[0]}@{base[1]}"
    b3 = table[bn].groupby(["f", "seed"])[["qwk", "mae"]].mean()
    out = []
    for n, d in table.items():
        m3 = d.groupby(["f", "seed"])[["qwk", "mae"]].mean()
        delta = (m3.qwk - b3.qwk)
        row = dict(yontem=n, qwk=m3.qwk.mean(), mae=m3.mae.mean(), d_qwk=delta.mean(), d_sd=delta.std(), pozitif=int((delta > 0).sum()), n=len(delta), d_mae=(m3.mae - b3.mae).mean())
        for t in T:
            tt = d[d.hedef == t].set_index(["f", "seed"]).qwk
            row[f"qwk_{t}"] = tt.mean(); row[f"d_{t}"] = (tt - table[bn][table[bn].hedef == t].set_index(["f", "seed"]).qwk).mean()
        secs = raw[n]["secs"].mean() if n in raw and "secs" in raw[n] else np.nan
        row["sn_fit_4kat"] = secs
        inner_b = n[n.index("(") + 1:-1] if n.startswith(("CUTS(", "SPREAD(")) else None
        if inner_b and inner_b in table:
            mb = table[inner_b].groupby(["f", "seed"])[["qwk", "mae"]].mean()
            row["d_qwk_kendi_tabani"] = (m3.qwk - mb.qwk).mean(); row["d_mae_kendi_tabani"] = (m3.mae - mb.mae).mean()
        row["karar"] = ("umut" if row["d_qwk"] >= 0.02 and row["pozitif"] >= 7 else "elendi" if (row["d_qwk"] <= 0 or row["pozitif"] <= 4) else "belirsiz") if n != bn else "taban"
        out.append(row)
    res = pd.DataFrame(out).sort_values("d_qwk", ascending=False)
    res.to_csv(out_path(f"{PH}/{out_name}"), index=False, encoding="utf-8", lineterminator="\n")
    return res


def chain_pilot(bases=(("P2a_fixed", "a"), ("RF_tum", "a"), ("OL_secilen_C0.3", "a"), ("RFg_l5_m0.3", "a"))):
    """Madde bağlama pilotu: bir maddenin sürekli tahmini = Ridge(üç maddenin iç-OOF sürekli tahminleri); Ridge yalnız diğer iç katların OOF'unda öğrenilir (çapraz uydurma).
    Karşılaştırma: aynı yöntemin kendi düz (NONE) ve açılımlı (SPREAD) hâli. Yalnız iç OOF."""
    from sklearn.linear_model import Ridge
    X, _ = _ctx(); y_of = X.set_index("image")[T]
    rows = []
    for m, p in bases:
        d = _load_pilot(m, p)
        if d is None:
            continue
        res = {k: [] for k in ("none", "chain", "spread")}
        for (f, s), g in d.groupby(["f", "seed"]):
            yy = y_of.loc[g.image.values]; inn = g.inner.values
            C = g[[f"c_{t}" for t in T]].values
            for ti, t in enumerate(T):
                y = yy[t].values.astype(int)
                pc, ps = np.zeros(len(g), int), np.zeros(len(g), int)
                for j in range(4):
                    L, Tm = inn != j, inn == j
                    r = Ridge(alpha=5.0).fit(C[L], y[L]); pc[Tm] = M.to_class(r.predict(C[Tm]))
                    m_, k = fit_spread(C[L, ti], y[L]); ps[Tm] = M.to_class(m_ + k * (C[Tm, ti] - m_))
                for key, pr in (("none", M.to_class(C[:, ti])), ("chain", pc), ("spread", ps)):
                    res[key].append((f, s, t, *conf_metrics(y, pr)))
        tab = {k: pd.DataFrame(v, columns=["f", "seed", "t", "qwk", "mae"]) for k, v in res.items()}
        b3 = tab["none"].groupby(["f", "seed"])[["qwk", "mae"]].mean()
        for k in ("chain", "spread"):
            m3 = tab[k].groupby(["f", "seed"])[["qwk", "mae"]].mean(); dq = m3.qwk - b3.qwk
            rows.append(dict(taban=f"{m}@{p}", post=k, qwk=m3.qwk.mean(), d_qwk_kendi_tabani=dq.mean(), pozitif=int((dq > 0).sum()), d_mae=(m3.mae - b3.mae).mean()))
    out = pd.DataFrame(rows)
    out.to_csv(out_path(f"{PH}/pilot_chain.csv"), index=False, encoding="utf-8", lineterminator="\n")
    return out


# ----------------------------------------------------------------------------- S0 yeniden üretimi ve S0n
def h0_check():
    """Dış kat tekrar 0 / kat 0..4: bu altyapının P2a uydurması ile Faz 3 OOF'u (oof_P2a_rep0) arasındaki en büyük fark."""
    X, pl = load_base()
    ref = pd.read_csv(OUT / "phase3" / "oof_P2a_rep0.csv", encoding="utf-8")
    ref = ref[ref.variant == ORIG].set_index(["hedef", "image"]).cont
    worst = 0.0
    for f in range(5):
        tr, te = X[X.fold_r0 != f], X[X.fold_r0 == f]
        for t in T:
            c = P2._fit_one(P1.A_FIXED[t], tr, tr, t, pool_cols(pl, "a", X))(te)
            r = ref.loc[[(t, i) for i in te.image]].values
            worst = max(worst, float(np.abs(c - r).max()))
    print("H0: P2a yeniden üretim, en büyük |fark| =", worst)
    return worst


S0N_CANDS = [(m, p) for p in ("p2", "a") for m in ("OL_tum_C0.03", "OL_secilen_C0.1", "OL_secilen_C0.3", "RF_secilen", "RF_tum")]   # basitten karmaşığa
S0N_RANK = {c: i for i, c in enumerate(S0N_CANDS)}


def s0n_job(args):
    rep, f = args
    fn = CACHE / f"s0n_r{rep}_f{f}.csv"
    if fn.exists():
        return str(fn), 0.0
    t0 = time.time()
    X, pl = _ctx()
    col = f"fold_r{rep}"
    otr = X[X[col] != f].reset_index(drop=True); ote = X[X[col] == f].reset_index(drop=True)
    inner = {s: inner_folds(otr, 5000 + 100 * rep + 10 * f + s) for s in (0, 1)}
    rows = []
    for t in T:
        sc = {}
        for cand in S0N_CANDS:
            m, p = cand; cols = pool_cols(pl, p, X)
            per_fold = []
            for s in (0, 1):
                oof = np.zeros(len(otr))
                for j in range(4):
                    L, Tm = inner[s] != j, inner[s] == j
                    oof[Tm] = fit_method(m, otr[L], t, cols)(otr[Tm])
                    per_fold.append(qwk(otr[t].values[Tm], oof[Tm]))
            sc[cand] = (float(np.mean(per_fold)), float(np.std(per_fold, ddof=1) / np.sqrt(len(per_fold))))
        best = max(sc, key=lambda c: sc[c][0])
        thr = sc[best][0] - sc[best][1]
        chosen = min([c for c in sc if sc[c][0] >= thr], key=lambda c: S0N_RANK[c])             # 1-SE kuralı: en basit yapı
        cols = pool_cols(pl, chosen[1], X)
        cont = fit_method(chosen[0], otr, t, cols)(ote)
        for i, c in zip(ote.index, cont):
            rows.append(dict(pipeline="S0n", hedef=t, rep=rep, fold=f, image=ote.image[i], variant=ORIG, pid=ote.pid[i], school=ote.school[i], y=ote[t][i], cont=c,
                             secim=f"{chosen[0]}@{chosen[1]}", ic_qwk_en_iyi=sc[best][0], ic_qwk_secilen=sc[chosen][0], blok_al=int(chosen[1] == "a")))
    pd.DataFrame(rows).to_csv(out_path(f"{PH}/cache/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")
    return str(fn), time.time() - t0


def run_s0n(reps=(0, 1, 2)):
    jobs = [(r, f) for r in reps for f in range(PR.OUTER_K)]
    t0 = time.time()
    with ProcessPoolExecutor(WORKERS, initializer=_init_worker) as ex:
        for i, (fn, secs) in enumerate(ex.map(s0n_job, jobs, chunksize=1)):
            if secs:
                print(f"{i + 1}/{len(jobs)} {os.path.basename(fn)} {secs:.0f}s toplam {time.time() - t0:.0f}s", flush=True)
    for r in reps:
        parts = [pd.read_csv(CACHE / f"s0n_r{r}_f{f}.csv", encoding="utf-8") for f in range(PR.OUTER_K)]
        pd.concat(parts).to_csv(out_path(f"{PH}/oof_S0n_rep{r}.csv"), index=False, encoding="utf-8", lineterminator="\n")


# ----------------------------------------------------------------------------- rapor
def load_oof(name, src):
    parts = []
    for r in (0, 1, 2):
        d = pd.read_csv(OUT / src / f"oof_{name}_rep{r}.csv", encoding="utf-8")
        parts.append(d[d.variant == ORIG] if "variant" in d else d)
    return pd.concat(parts, ignore_index=True)


def school_stat(K, schools):
    """K: tek yöntemin OOF tablosu (hedef, rep, image, school, y, cont); schools: okul listesi (yerine koyarak). Döner (3 hedef + ortalama) x (qwk, mae)."""
    out = np.zeros((4, 2))
    for ti, t in enumerate(T):
        v = []
        for r in (0, 1, 2):
            g = K[(K.hedef == t) & (K.rep == r)]
            idx = np.concatenate([BYSCH[(id(K), t, r, s)] for s in schools if (id(K), t, r, s) in BYSCH])
            gg = g.iloc[idx]
            v.append(conf_metrics(gg.y.values.astype(int), M.to_class(gg.cont.values)))
        out[ti] = np.mean(v, 0)
    out[3] = out[:3].mean(0)
    return out


BYSCH = {}


def _index(K):
    for t in T:
        for r in (0, 1, 2):
            g = K[(K.hedef == t) & (K.rep == r)].reset_index(drop=True)
            for s, ix in g.groupby("school").indices.items():
                BYSCH[(id(K), t, r, s)] = ix


def report(B=1000):
    """S0 (Faz 3 P2a OOF) ve S0n tablosu + okul bootstrap (aynı çekimler, eşli)."""
    procs = {"S0 (P2a, tarihsel)": load_oof("P2a", "phase3")}
    for n in ("S0n",):
        if all((OUT / PH / f"oof_{n}_rep{r}.csv").exists() for r in (0, 1, 2)):
            procs["S0n (P2a-nested)"] = load_oof(n, PH)
    for K in procs.values():
        K.reset_index(drop=True, inplace=True); _index(K)
    schools = np.array(sorted(next(iter(procs.values())).school.unique()))
    rng = np.random.default_rng(0)
    draws = [rng.choice(schools, len(schools)) for _ in range(B)]
    point = {n: school_stat(K, list(schools)) for n, K in procs.items()}
    boot = {n: np.stack([school_stat(K, d) for d in draws]) for n, K in procs.items()}
    rows = []
    for n in procs:
        for ti, t in enumerate(T + ["ortalama"]):
            for mi, met in enumerate(["qwk", "mae"]):
                lo, hi = np.nanpercentile(boot[n][:, ti, mi], [2.5, 97.5])
                rows.append(dict(yontem=n, hedef=t, metrik=met, deger=point[n][ti, mi], ga_lo=lo, ga_hi=hi))
    res = pd.DataFrame(rows)
    names = list(procs)
    drows = []
    if len(names) == 2:
        a, b = names[1], names[0]
        for ti, t in enumerate(T + ["ortalama"]):
            for mi, met in enumerate(["qwk", "mae"]):
                dd = boot[a][:, ti, mi] - boot[b][:, ti, mi]
                lo, hi = np.nanpercentile(dd, [2.5, 97.5])
                drows.append(dict(fark=f"{a} − {b}", hedef=t, metrik=met, deger=point[a][ti, mi] - point[b][ti, mi], ga_lo=lo, ga_hi=hi))
    res.to_csv(out_path(f"{PH}/tablo_ana.csv"), index=False, encoding="utf-8", lineterminator="\n")
    pd.DataFrame(drows).to_csv(out_path(f"{PH}/tablo_fark.csv"), index=False, encoding="utf-8", lineterminator="\n")
    return res, pd.DataFrame(drows), procs


def checks():
    """Sızıntı/yalıtım denetimleri (pilot ve S0n çıktıları üzerinde): (1) pilot dosyalarında dış test kaydı yok, (2) test kümesi çocuğu yok, (3) S0n her kayıt bir kez/tekrar,
    (4) okul gruplu iç katlar (bir okul tek kat), (5) OUT dışına yazılmadı."""
    X, _ = load_base()
    dv, _, _ = P1.load_inputs()
    res = {}
    bad = 0; n = 0
    for fn in sorted(CACHE.glob("pilot_*.csv")):
        f = int(re.search(r"_f(\d+)_s\d$", fn.stem).group(1))
        d = pd.read_csv(fn, encoding="utf-8")
        test_imgs = set(X[X.fold_r0 == f].image)
        bad += len(set(d.image) & test_imgs); n += 1
        sch = d.merge(X[["image", "school"]], on="image").groupby("school").inner.nunique()
        res.setdefault("okul_birden_cok_kat", 0); res["okul_birden_cok_kat"] += int((sch > 1).sum())
    res["pilot_dosya"] = n; res["pilot_dis_test_kaydi"] = bad
    res["test_kumesi_kaydi"] = int((dv.bolum == "test").sum())
    s0n = pd.concat([pd.read_csv(OUT / PH / f"oof_S0n_rep{r}.csv", encoding="utf-8") for r in (0, 1, 2)])
    res["s0n_satir"] = len(s0n); res["s0n_kayit_basina_tekrar_hedef"] = int(s0n.groupby(["rep", "hedef", "image"]).size().max())
    res["s0n_kayit_sayisi"] = int(s0n.image.nunique())
    print(res)
    return res


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "h0":
        h0_check()
    elif cmd == "pilot":
        run_pilot(sys.argv[2].split(",") if len(sys.argv) > 2 else ["base"])
    elif cmd == "analyze":
        pd.set_option("display.width", 250)
        if len(sys.argv) > 2 and sys.argv[2] == "sf":
            print(analyze(("P4a_fixed", "sfa"), lambda n: n.endswith(("@sf", "@sfa")), "pilot_ozet_sf.csv").round(3).to_string(index=False))
        else:
            print(analyze(only=lambda n: not n.endswith(("@sf", "@sfa"))).round(3).to_string(index=False))
    elif cmd == "chain":
        print(chain_pilot().round(3).to_string(index=False))
    elif cmd == "checks":
        checks()
    elif cmd == "s0n":
        run_s0n((int(sys.argv[2]),) if len(sys.argv) > 2 else (0, 1, 2))
    elif cmd == "report":
        r, d, procs = report()
        pd.set_option("display.width", 250)
        print(r.round(3).to_string(index=False)); print(d.round(3).to_string(index=False))
        if "S0n (P2a-nested)" in procs:
            K = procs["S0n (P2a-nested)"]
            print(K.groupby(["hedef", "secim"]).size().unstack(fill_value=0).T)
            print("blok al payı:", K.groupby("hedef").blok_al.mean().round(3).to_dict())
    else:
        sys.exit(__doc__)
