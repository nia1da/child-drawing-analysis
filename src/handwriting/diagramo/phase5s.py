"""DiaGraMo Faz 5: S1/S2 (ve ölçeksiz kol S1s/S2s) iç içe dış-CV prosedürleri (plan: docs/plan_diagramo_faz5.md; ön-kayıt: docs/faz5_sonuclar/s12_onkayit.md).

Akış (her dış kat için, yalnız dış-eğitim kümesinde):
  Aşama A  her aday (model x özellik havuzu) için iç OOF sürekli tahminler: 4 kat okul gruplu iç CV x 2 tohum (S0n ile aynı iç katlar) → cache/s12_in_*.csv
  Aşama B  aday x son-işlem (none | spread | cuts; son-işlem parametreleri yalnız diğer iç katların OOF'unda öğrenilir = çapraz uydurma) iç skoru J = QWK − λ·MAE;
           1-SE kuralı (en basit yapı) ile seçim; seçilen aday tüm dış-eğitimde yeniden uydurulur, son-işlem parametreleri tüm iç OOF'tan; dış test bir kez tahmin edilir.
  λ ∈ {0 (S?P: yalnız QWK), 1 (S?B: dengeli, ön-kayıtlı birincil), 0.5 ve 2 (yalnız Pareto, keşifsel)}.
Dış kat sonuçlarına bakarak ayar YOK; aday listeleri aşağıda sabit (iç-CV pilotlarına dayanır).
"""
import os
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import geom2
from . import models as M
from . import phase5 as P5
from .io import OUT, out_path

PH, CACHE, T, ORIG = P5.PH, P5.CACHE, P5.T, P5.ORIG
LAMBDAS = {"P": 0.0, "B": 1.0, "l0.5": 0.5, "l2": 2.0}
POSTS = ("none", "spread", "cuts")                      # basitten karmaşığa
# Aday modeller: basitten karmaşığa (1-SE bağ kırma sırası). Ön-kayıt: iç-CV pilotları (docs/faz5_sonuclar/ozet.md).
MODELS = ["OL_tum_C0.03", "OL_secilen_C0.1", "OL_secilen_C0.3", "OLc", "RF_secilen", "RF_tum", "RFg_l5_m0.3", "ETg_l2_m0.6", "XGB_a", "CB_a"]
MODELS_SF = ["OL_tum_C0.03", "OL_secilen_C0.3", "RF_tum", "ETg_l2_m0.6", "XGB_a"]     # ölçeksiz kol: artırmalı eğitim 6x veri → maliyet nedeniyle alt küme (pilot: P4a/RF/ET)
POOLS_S1 = ["p2", "a"]
POOLS_S2 = POOLS_S1 + ["a+B1", "p2+B1", "a+B1+B2+B3+B4", "a+B1+B5"]
POOLS_S1S = ["sf", "sfa"]
POOLS_S2S = POOLS_S1S + ["sfa+B1"]
ARMS = {"S1": POOLS_S1, "S2": POOLS_S2, "S1s": POOLS_S1S, "S2s": POOLS_S2S}


def cand_list(proc):
    pools = ARMS[proc]
    return [(m, p) for p in pools for m in (MODELS_SF if sf_arm(proc) else MODELS)]      # havuz sırası da basitten karmaşığa


def sf_arm(proc):
    return proc.endswith("s")


def all_pools(arm):
    return POOLS_S2S if arm == "sf" else POOLS_S2


def rank_of(proc):
    cl = cand_list(proc)
    return {c: i for i, c in enumerate(cl)}


def _init():
    os.environ["LOKY_MAX_CPU_COUNT"] = "1"
    warnings.filterwarnings("ignore")


_C = {}


def _data(arm):
    """arm 'o' (özgün 4 px/tb) ya da 'sf' (ölçeksiz kol: eğitim satırları render artırmalı)."""
    if arm not in _C:
        if arm == "o":
            X, pl = P5._ctx(); _C[arm] = (X, pl, None)
        else:
            Xa, pl = P5._ctx_aug()
            ba = OUT / PH / "block_features_aug.csv"
            if ba.exists():
                bo = pd.read_csv(OUT / PH / "block_features.csv", encoding="utf-8").drop(columns=["error"], errors="ignore"); bo["variant"] = ORIG
                bb = pd.concat([bo, pd.read_csv(ba, encoding="utf-8").drop(columns=["error"], errors="ignore")], ignore_index=True)
                Xa = Xa.merge(bb, on=["image", "variant"], how="left")
            base = Xa[Xa.variant == ORIG].reset_index(drop=True)
            _C[arm] = (base, pl, Xa[Xa.variant.isin(geom2.TRAIN_AUG)])
    return _C[arm]


def _cols(pl, pool, X):
    return P5.pool_cols(pl, pool, X)


def _fit_pred(arm, method, otr_L, t, cols, aug):
    """Eğitim kümesi otr_L (özgün satırlar); sf kolunda eğitim satırları artırılmış kopyalardır. Döner predict(df)."""
    if arm == "o":
        return P5.fit_method(method, otr_L, t, cols)
    tra = aug[aug.image.isin(otr_L.image)]
    if method in P5.TUNED or method in ("ET", "HGB") or method in P5.WEIGHT_OF:
        return P5.fit_method(method, tra, t, cols)
    return P5.fit_method(method, tra, t, cols, sel=otr_L)


def in_file(proc_arm, rep, f, m, p):
    return CACHE / f"s12_in_{proc_arm}_r{rep}_f{f}_{m}@{p}.csv"


def inner_job(args):
    arm, rep, f, m, p = args
    fn = in_file(arm, rep, f, m, p)
    if fn.exists():
        return str(fn), 0.0
    X, pl, aug = _data(arm)
    cols = _cols(pl, p, X)
    col = f"fold_r{rep}"
    otr = X[X[col] != f].reset_index(drop=True)
    t0 = time.time(); rows = []
    for s in (0, 1):
        inner = P5.inner_folds(otr, 5000 + 100 * rep + 10 * f + s)
        for t in T:
            c = np.zeros(len(otr))
            for j in range(4):
                L, Tm = inner != j, inner == j
                c[Tm] = _fit_pred(arm, m, otr[L], t, cols, aug)(otr[Tm])
            rows.append(pd.DataFrame(dict(hedef=t, seed=s, image=otr.image.values, inner=inner, cont=c)))
    out = pd.concat(rows, ignore_index=True); out["secs"] = time.time() - t0
    os.makedirs(CACHE, exist_ok=True)
    out.to_csv(out_path(f"{PH}/cache/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")
    return str(fn), time.time() - t0


def run_inner(arm, reps=(0, 1, 2)):
    pools = all_pools(arm)
    jobs = [(arm, r, f, m, p) for r in reps for f in range(5) for p in pools for m in (MODELS_SF if arm == "sf" else MODELS)]
    t0 = time.time(); n = 0
    with ProcessPoolExecutor(P5.WORKERS, initializer=_init) as ex:
        for i, (fn, secs) in enumerate(ex.map(inner_job, jobs, chunksize=1)):
            if secs:
                n += 1
                if n % 20 == 0:
                    print(f"{i + 1}/{len(jobs)} {os.path.basename(fn)} {secs:.0f}s toplam {time.time() - t0:.0f}s", flush=True)
    print("aşama A bitti", f"{time.time() - t0:.0f}s")


# ----------------------------------------------------------------------------- aşama B: seçim
def _post_fit(post, c, y):
    if post == "spread":
        return P5.fit_spread(c, y)
    if post == "cuts":
        return P5.fit_cuts(c, y)
    return None


def _post_apply(post, par, c):
    if post == "none":
        return M.to_class(c)
    if post == "spread":
        m, k = par; return M.to_class(m + k * (c - m))
    return P5.apply_cuts(c, par)


def _post_cont(post, par, c):
    """Raporlanacak sürekli/sınıf değeri (report M.to_class ile yuvarlar)."""
    if post == "spread":
        m, k = par; return m + k * (c - m)
    if post == "cuts":
        return P5.apply_cuts(c, par).astype(float)
    return c


def _score_options(arm, rep, f, proc, X):
    """Her (aday, son-işlem, hedef) için 8 iç skor (QWK, MAE) → dict[(cand, post, t)] = (8,2) dizi. Kümelenmiş y: dış-eğitim etiketleri."""
    col = f"fold_r{rep}"
    otr = X[X[col] != f].reset_index(drop=True)
    yv = {t: otr.set_index("image")[t] for t in T}
    sc, oof = {}, {}
    for cand in cand_list(proc):
        d = pd.read_csv(in_file(arm, rep, f, *cand), encoding="utf-8")
        for t in T:
            g = d[d.hedef == t]
            oof[(cand, t)] = g
            for post in POSTS:
                vals = []
                for s in (0, 1):
                    gs = g[g.seed == s]; c = gs.cont.values; inn = gs.inner.values; y = yv[t].loc[gs.image.values].values.astype(int)
                    for j in range(4):
                        L, Tm = inn != j, inn == j
                        par = _post_fit(post, c[L], y[L]) if post != "none" else None
                        vals.append(P5.conf_metrics(y[Tm], _post_apply(post, par, c[Tm])))
                sc[(cand, post, t)] = np.array(vals)
    return sc, oof, otr


def select(sc, proc, t, lam):
    rk = rank_of(proc); best, rows = None, []
    for (cand, post, tt), v in sc.items():
        if tt != t or cand not in rk:
            continue
        J = v[:, 0] - lam * v[:, 1]
        rows.append((cand, post, J.mean(), J.std(ddof=1) / np.sqrt(len(J)), rk[cand] * 3 + POSTS.index(post)))
    jb = max(rows, key=lambda r: r[2])
    thr = jb[2] - jb[3]
    ok = [r for r in rows if r[2] >= thr]
    ch = min(ok, key=lambda r: r[4])
    return ch, jb


def final_job(args):
    arm, rep, f, procs = args
    fn = CACHE / f"s12_out_{arm}_r{rep}_f{f}.csv"
    if fn.exists():
        return str(fn), 0.0
    t0 = time.time()
    X, pl, aug = _data(arm)
    col = f"fold_r{rep}"
    sc, oof, otr = _score_options(arm, rep, f, procs[-1], X)          # procs[-1] = en geniş aday kümesi (S2/S2s); S1 alt küme
    ote = X[X[col] == f].reset_index(drop=True)
    yv = {t: otr.set_index("image")[t] for t in T}
    final_cache, rows = {}, []
    for proc in procs:
        for tag, lam in LAMBDAS.items():
            for t in T:
                ch, jb = select(sc, proc, t, lam)
                cand, post = ch[0], ch[1]
                if (cand, t) not in final_cache:
                    final_cache[(cand, t)] = _fit_pred(arm, cand[0], otr, t, _cols(pl, cand[1], X), aug)(ote)
                g = oof[(cand, t)]
                c = np.concatenate([g[g.seed == s].cont.values for s in (0, 1)])
                y = np.concatenate([yv[t].loc[g[g.seed == s].image.values].values.astype(int) for s in (0, 1)])
                par = _post_fit(post, c, y) if post != "none" else None
                out = _post_cont(post, par, final_cache[(cand, t)])
                for i in range(len(ote)):
                    rows.append(dict(pipeline=f"{proc}{tag}", proc=proc, tag=tag, lam=lam, hedef=t, rep=rep, fold=f, image=ote.image[i], pid=ote.pid[i], school=ote.school[i],
                                     y=ote[t][i], cont=out[i], secim=f"{cand[0]}@{cand[1]}+{post}", ic_J_secilen=ch[2], ic_J_en_iyi=jb[2]))
    pd.DataFrame(rows).to_csv(out_path(f"{PH}/cache/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")
    return str(fn), time.time() - t0


def run_final(arm, reps=(0, 1, 2)):
    procs = ["S1s", "S2s"] if arm == "sf" else ["S1", "S2"]
    jobs = [(arm, r, f, procs) for r in reps for f in range(5)]
    t0 = time.time()
    with ProcessPoolExecutor(P5.WORKERS, initializer=_init) as ex:
        for i, (fn, secs) in enumerate(ex.map(final_job, jobs, chunksize=1)):
            if secs:
                print(f"{i + 1}/{len(jobs)} {os.path.basename(fn)} {secs:.0f}s toplam {time.time() - t0:.0f}s", flush=True)
    for r in reps:
        parts = [pd.read_csv(CACHE / f"s12_out_{arm}_r{r}_f{f}.csv", encoding="utf-8") for f in range(5)]
        pd.concat(parts).to_csv(out_path(f"{PH}/oof_s12_{arm}_rep{r}.csv"), index=False, encoding="utf-8", lineterminator="\n")
    print("aşama B bitti", f"{time.time() - t0:.0f}s")


# ----------------------------------------------------------------------------- rapor
def load_s12(arms=("o", "sf")):
    parts = []
    for arm in arms:
        for r in (0, 1, 2):
            fn = OUT / PH / f"oof_s12_{arm}_rep{r}.csv"
            if fn.exists():
                parts.append(pd.read_csv(fn, encoding="utf-8"))
    return pd.concat(parts, ignore_index=True)


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0.0
    for rank, i in enumerate(o):
        run = max(run, (len(p) - rank) * p[i]); adj[i] = min(run, 1.0)
    return adj


def report(B=1000):
    """S0n (ref.), S0 (tarihsel) ve tüm S1/S2/S1s/S2s sonuçları: QWK/MAE (3 madde + madde bazlı), okul bootstrap, S0n'e farklar, Holm (8 birincil), Pareto."""
    S12 = load_s12()
    procs = {"S0 (tarihsel)": P5.load_oof("P2a", "phase3"), "S0n": P5.load_oof("S0n", PH)}
    for name, g in S12.groupby("pipeline"):
        procs[name] = g.reset_index(drop=True)
    for K in procs.values():
        K.reset_index(drop=True, inplace=True); P5._index(K)
    schools = np.array(sorted(procs["S0n"].school.unique()))
    rng = np.random.default_rng(0)
    draws = [rng.choice(schools, len(schools)) for _ in range(B)]
    point = {n: P5.school_stat(K, list(schools)) for n, K in procs.items()}
    boot = {n: np.stack([P5.school_stat(K, d) for d in draws]) for n, K in procs.items()}
    rows, drows = [], []
    for n in procs:
        for ti, t in enumerate(T + ["ortalama"]):
            for mi, met in enumerate(["qwk", "mae"]):
                lo, hi = np.nanpercentile(boot[n][:, ti, mi], [2.5, 97.5])
                rows.append(dict(yontem=n, hedef=t, metrik=met, deger=point[n][ti, mi], ga_lo=lo, ga_hi=hi))
    for n in procs:
        if n in ("S0n",):
            continue
        for ti, t in enumerate(T + ["ortalama"]):
            for mi, met in enumerate(["qwk", "mae"]):
                dd = boot[n][:, ti, mi] - boot["S0n"][:, ti, mi]
                lo, hi = np.nanpercentile(dd, [2.5, 97.5])
                drows.append(dict(yontem=n, hedef=t, metrik=met, fark_S0n=point[n][ti, mi] - point["S0n"][ti, mi], ga_lo=lo, ga_hi=hi, p_leq0=float((dd <= 0).mean())))
    res, dif = pd.DataFrame(rows), pd.DataFrame(drows)
    prim = [f"{p}{k}" for p in ("S1", "S2", "S1s", "S2s") for k in ("P", "B")]
    prim = [n for n in prim if n in procs]
    q = dif[(dif.hedef == "ortalama") & (dif.metrik == "qwk") & dif.yontem.isin(prim)].set_index("yontem")
    mae = dif[(dif.hedef == "ortalama") & (dif.metrik == "mae") & dif.yontem.isin(prim)].set_index("yontem").fark_S0n
    item_min = dif[(dif.metrik == "qwk") & (dif.hedef != "ortalama") & dif.yontem.isin(prim)].groupby("yontem").fark_S0n.min()
    adj = pd.Series(holm(np.maximum(q.p_leq0.values, 1 / (B + 1))), index=q.index)
    dec = pd.DataFrame(dict(d_qwk=q.fark_S0n, ga_lo=q.ga_lo, ga_hi=q.ga_hi, p_holm=adj, d_mae=mae, en_kotu_madde_d_qwk=item_min))
    dec["karar"] = np.where((dec.d_qwk >= 0.03) & (dec.p_holm < 0.05) & (dec.en_kotu_madde_d_qwk >= -0.03) & (dec.d_mae <= 0.01), "doğrulanmış iyileşme", "keşifsel")
    sel = S12.groupby(["pipeline", "hedef", "secim"]).size().rename("n").reset_index()
    for df_, nm in ((res, "tablo_s12_ana"), (dif, "tablo_s12_fark"), (dec.reset_index(), "tablo_s12_karar"), (sel, "tablo_s12_secim")):
        df_.to_csv(out_path(f"{PH}/{nm}.csv"), index=False, encoding="utf-8", lineterminator="\n")
    return res, dif, dec, S12


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    cmd, arm = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "o")
    if cmd == "inner":
        run_inner(arm)
    elif cmd == "final":
        run_final(arm)
    elif cmd == "report":
        pd.set_option("display.width", 250)
        res, dif, dec, S12 = report()
        print(res[res.hedef == "ortalama"].round(3).to_string(index=False)); print(dec.round(3).to_string())
    else:
        sys.exit(__doc__)
