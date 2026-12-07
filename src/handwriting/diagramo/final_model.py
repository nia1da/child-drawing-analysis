"""DiaGraMo nihai model: ön-kayıtlı S2B (ölçekli) ve S2sB (ölçeksiz) prosedürünün TÜM geliştirme verisinde (train+val, 227 çocuk, 28 okul) eğitilmesi.

Yeni optimizasyon YOK: aday listeleri, iç CV (4 kat okul gruplu x 2 tohum), son-işlem seçenekleri (none|spread|cuts), 1-SE kuralı ve λ=1 (dengeli) Faz 5 S2 ile aynıdır
(`phase5s.py`, ön-kayıt `docs/faz5_sonuclar/s12_onkayit.md`). Fark: dış test katı yoktur; iç OOF ve seçim tüm geliştirme verisi üzerindedir.
Tek bilinçli sapma: B5 havuzu (`a+B1+B5`, 8 px/mm render gerektirir) çıkarıldı; çünkü girdi 4 px/tb görüntüdür. Dış-CV'de ölçülen S2B bu havuzu içeriyordu (seçimlerin ≈ %4'ü).
Eski test kümesi açılmaz (`load_inputs` yalnız train+val verir). Çıktılar `{OUT}/final_model/` (git dışı); küçük bildirim `docs/faz5_sonuclar/final_model_manifest.json`.

Komutlar:  python -m src.handwriting.diagramo.final_model inner|fit|summary  (CPU; ProcessPool)
"""
import hashlib
import json
import os
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import geom5
from . import phase5 as P5
from . import phase5s as S
from .io import OUT, out_path

FM = "final_model"
CACHE = OUT / FM / "cache"
T = P5.T
LAMBDA = 1.0                                  # dengeli (S2B): J = QWK − MAE
POOLS = {"o": [p for p in S.POOLS_S2 if "B5" not in p], "sf": list(S.POOLS_S2S)}
MODEL_LIST = {"o": S.MODELS, "sf": S.MODELS_SF}
PROC = {"o": "S2B−B5", "sf": "S2sB"}
VERSION = "final-1"
INNER_SEEDS = (0, 1)


def cands(arm):
    return [(m, p) for p in POOLS[arm] for m in MODEL_LIST[arm]]            # S2 ile aynı sıra: havuz, sonra model (basitten karmaşığa)


def _file(arm, m, p):
    return CACHE / f"in_{arm}_{m}@{p}.csv"


def inner_job(args):
    arm, m, p = args
    fn = _file(arm, m, p)
    if fn.exists():
        return str(fn), 0.0
    X, pl, aug = S._data(arm)
    cols = S._cols(pl, p, X)
    t0 = time.time(); rows = []
    for s in INNER_SEEDS:
        inner = P5.inner_folds(X, 7000 + s)
        for t in T:
            c = np.zeros(len(X))
            for j in range(4):
                L, Tm = inner != j, inner == j
                c[Tm] = S._fit_pred(arm, m, X[L], t, cols, aug)(X[Tm])
            rows.append(pd.DataFrame(dict(hedef=t, seed=s, image=X.image.values, inner=inner, cont=c)))
    out = pd.concat(rows, ignore_index=True); out["secs"] = time.time() - t0
    os.makedirs(CACHE, exist_ok=True)
    out.to_csv(fn, index=False, encoding="utf-8", lineterminator="\n")
    return str(fn), time.time() - t0


def run_inner(arm):
    jobs = [(arm, m, p) for m, p in cands(arm)]
    t0 = time.time()
    with ProcessPoolExecutor(P5.WORKERS, initializer=S._init) as ex:
        for i, (fn, secs) in enumerate(ex.map(inner_job, jobs, chunksize=1)):
            if secs:
                print(f"{arm} {i + 1}/{len(jobs)} {os.path.basename(fn)} {secs:.0f}s toplam {time.time() - t0:.0f}s", flush=True)


def score_options(arm, X):
    """(aday, son-işlem, hedef) → (8,2) iç skorlar; son-işlem parametreleri yalnız diğer iç katlarda öğrenilir (S2 ile aynı)."""
    yv = {t: X.set_index("image")[t] for t in T}
    sc, oof = {}, {}
    for cand in cands(arm):
        d = pd.read_csv(_file(arm, *cand), encoding="utf-8")
        for t in T:
            g = d[d.hedef == t]; oof[(cand, t)] = g
            for post in S.POSTS:
                vals = []
                for s in INNER_SEEDS:
                    gs = g[g.seed == s]; c = gs.cont.values; inn = gs.inner.values; y = yv[t].loc[gs.image.values].values.astype(int)
                    for j in range(4):
                        L, Tm = inn != j, inn == j
                        par = S._post_fit(post, c[L], y[L]) if post != "none" else None
                        vals.append(P5.conf_metrics(y[Tm], S._post_apply(post, par, c[Tm])))
                sc[(cand, post, t)] = np.array(vals)
    return sc, oof


def select(sc, arm, t):
    rk = {c: i for i, c in enumerate(cands(arm))}
    rows = []
    for (cand, post, tt), v in sc.items():
        if tt != t:
            continue
        J = v[:, 0] - LAMBDA * v[:, 1]
        rows.append((cand, post, J.mean(), J.std(ddof=1) / np.sqrt(len(J)), rk[cand] * 3 + S.POSTS.index(post)))
    jb = max(rows, key=lambda r: r[2])
    thr = jb[2] - jb[3]
    ch = min([r for r in rows if r[2] >= thr], key=lambda r: r[4])
    return ch, jb


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cv_summary(arm):
    """Dış-CV (Faz 5, 3 tekrar birleşik) tahmin–gerçek tablosu: S2B (ölçekli) ya da S2sB; yalnız betimleyici (tablet render'ı)."""
    name = "S2B" if arm == "o" else "S2sB"
    g = pd.concat([pd.read_csv(OUT / "phase5" / f"oof_s12_{arm}_rep{r}.csv", encoding="utf-8") for r in (0, 1, 2)], ignore_index=True)
    g = g[g.pipeline == name]
    out = {}
    from . import models as M
    for t in T:
        h = g[g.hedef == t]
        pred = M.to_class(h.cont.values).astype(int); y = h.y.values.astype(int)
        qwk, mae = P5.conf_metrics(y, pred)
        conf = np.bincount((pred - 1) * 5 + (y - 1), minlength=25).reshape(5, 5)               # satır: tahmin sınıfı, sütun: gerçek puan
        out[t] = dict(n=int(len(h)), qwk=float(qwk), mae=float(mae), acc_exact=float((pred == y).mean()), acc_pm1=float((np.abs(pred - y) <= 1).mean()),
                      pred_vs_true=conf.tolist(), pipeline=name)
    return out


def fit_final(arm):
    import joblib  # noqa: F401  (cloudpickle sürümü için)
    import cloudpickle
    X, pl, aug = S._data(arm)
    sc, oof = score_options(arm, X)
    yv = {t: X.set_index("image")[t] for t in T}
    art = dict(arm=arm, version=VERSION, procedure=PROC[arm], lam=LAMBDA, targets={}, n_records=int(len(X)), n_children=int(X.pid.nunique()), n_schools=int(X.school.nunique()))
    for t in T:
        ch, jb = select(sc, arm, t)
        cand, post = ch[0], ch[1]
        cols = S._cols(pl, cand[1], X)
        predict = S._fit_pred(arm, cand[0], X, t, cols, aug)
        g = oof[(cand, t)]
        c = np.concatenate([g[g.seed == s].cont.values for s in INNER_SEEDS])
        y = np.concatenate([yv[t].loc[g[g.seed == s].image.values].values.astype(int) for s in INNER_SEEDS])
        par = S._post_fit(post, c, y) if post != "none" else None
        art["targets"][t] = dict(model=cand[0], pool=cand[1], post=post, post_par=None if par is None else [float(x) for x in np.atleast_1d(np.asarray(par, float).ravel())],
                                 post_par_raw=par, cols=cols, predict=predict, inner_J_selected=float(ch[2]), inner_J_best=float(jb[2]),
                                 inner_qwk_mae=[float(v) for v in sc[(cand, post, t)].mean(0)])
    art["cv_summary"] = cv_summary(arm)
    d = OUT / FM; d.mkdir(parents=True, exist_ok=True)
    fn = d / f"model_{arm}.pkl"
    with open(fn, "wb") as f:
        cloudpickle.dump(art, f)
    return art, fn


def build_reference():
    """Geliştirme verisinin (train+val; özgün görünüm) ölçüm tablosu: yüzdelik referansı için (git dışı)."""
    X, _ = P5._ctx()
    keep = ["image", "family", "is_copy", "school", *T] + [c for c in X.columns if c not in ("image", "family", "is_copy", "school", *T) and X[c].dtype != object]
    fn = OUT / FM / "reference_dev.csv"
    (OUT / FM).mkdir(parents=True, exist_ok=True)
    X.drop(columns=[c for c in X.columns if c.startswith("fold_")], errors="ignore").to_csv(fn, index=False, encoding="utf-8", lineterminator="\n")
    return fn


def summary():
    import sklearn
    man = dict(version=VERSION, sapma="B5 havuzu çıkarıldı (girdi 4 px/tb görüntü); dış-CV'deki S2B bu havuzu içeriyordu", prosedur="docs/faz5_sonuclar/s12_onkayit.md (S2B, S2sB)",
               kutuphane=dict(python=sys.version.split()[0], numpy=np.__version__, pandas=pd.__version__, sklearn=sklearn.__version__), kollar={})
    import joblib
    import cloudpickle
    for arm in ("o", "sf"):
        fn = OUT / FM / f"model_{arm}.pkl"
        with open(fn, "rb") as f:
            art = cloudpickle.load(f)
        man["kollar"][arm] = dict(prosedur=art["procedure"], n_kayit=art["n_records"], n_cocuk=art["n_children"], n_okul=art["n_schools"], sha256=sha256(fn),
                                  secimler={t: dict(model=v["model"], havuz=v["pool"], son_islem=v["post"], son_islem_param=v["post_par"], ic_J_secilen=round(v["inner_J_selected"], 4),
                                                    ic_J_en_iyi=round(v["inner_J_best"], 4), ic_qwk_mae=[round(x, 3) for x in v["inner_qwk_mae"]]) for t, v in art["targets"].items()},
                                  dis_cv=art["cv_summary"])
    ref = OUT / FM / "reference_dev.csv"
    man["referans_sha256"] = sha256(ref)
    p = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "faz5_sonuclar", "final_model_manifest.json")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(man, f, ensure_ascii=False, indent=1, default=float)
    return man


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inner":
        for arm in sys.argv[2:] or ["o", "sf"]:
            run_inner(arm)
    elif cmd == "fit":
        for arm in sys.argv[2:] or ["o", "sf"]:
            art, fn = fit_final(arm)
            print(arm, fn, {t: (v["model"], v["pool"], v["post"], round(v["inner_J_selected"], 3)) for t, v in art["targets"].items()}, flush=True)
        build_reference()
    elif cmd == "summary":
        print(json.dumps(summary(), ensure_ascii=False)[:1500])
    else:
        sys.exit(__doc__)
