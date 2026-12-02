"""DiaGraMo Faz 3: dönme düzeltmesi, geometri + donuk gömme füzyonu, metin sürümü karıştırıcısı, düzeltmeler tanıları, dinamik öğretmen tavanı (CPU).

Plan ve ön-kayıt: `docs/el_yazisi_diagramo_gelisim.md` ("Faz 3 ön-kayıt"). Komutlar (hepsi CPU; eski test kümesi kullanılmaz):
  extract      yeni varyantlar (dönme/düzeltme/zarar) için v2 özellikleri + tüm varyantlar için yerel yoğunluk özellikleri → {OUT}/phase3/
  dynamic      SVC'den dinamik özellikler (yalnız öğretmen tavanı) → {OUT}/phase3/dynamic_features.csv
  embed        varyant görüntülerinin donuk ResNet18 gömmeleri (CPU) → {OUT}/phase3/embeddings_variants.npz
  run          bütün adaylar, Faz 1/2 katları → {OUT}/phase3/oof_<aday>_rep<r>.csv
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import analysis as A
from . import geom2, geom3
from . import models as M
from . import phase1 as P1
from . import protocol as P
from .io import OUT, SVC_DIR, out_path
from .phase2 import feature_lists

PH = "phase3"
T = A.TARGETS
ORIG = geom2.ORIGINAL
OLD_VARIANTS = list(geom2.STD_VARIANTS) + geom2.UNSEEN + geom2.UNSEEN_EXTRA + geom2.EXPLORATORY
EMB_VARIANTS = list(geom2.STD_VARIANTS) + geom2.UNSEEN + geom2.UNSEEN_EXTRA + geom2.EXPLORATORY    # gömme hesaplanan varyantlar (14)
COUNT_FEATS = ["n_lines", "n_comps"]


# ----------------------------------------------------------------------------- çıkarma
def _job(args):
    path, image = args
    from .render import render_strokes, split_strokes
    from .io import read_svc
    V = geom2.record_variants(SVC_DIR / path)
    st = split_strokes(read_svc(SVC_DIR / path))
    base_img = render_strokes(st, px_per_mm=4.0, line_px=3, canvas="tablet").image
    N = geom3.new_variants(base_img)
    rows_new, rows_extra = [], []
    for name, (ink, ppu) in V.items():
        f = geom3.extra_features(ink, ppu); f["image"] = image; f["variant"] = name; rows_extra.append(f)
    for name, (ink, ppu, ang) in N.items():
        try:
            f = geom2.features_v2(ink, ppu, True)
        except Exception as e:  # noqa: BLE001
            f = dict(ok=False, error=str(e)[:60])
        f["image"] = image; f["variant"] = name; f["angle_est"] = ang; rows_new.append(f)
        g = geom3.extra_features(ink, ppu); g["image"] = image; g["variant"] = name; rows_extra.append(g)
    return rows_new, rows_extra


def extract(workers=10, limit=None):
    dv, _, _ = P1.load_inputs()
    assert not (dv.bolum == "test").any()
    jobs = list(zip(dv.path, dv.image))[:limit]
    t0 = time.time(); rn, re_ = [], []
    with ProcessPoolExecutor(workers) as ex:
        for i, (a, b) in enumerate(ex.map(_job, jobs, chunksize=2)):
            rn += a; re_ += b
            if i % 50 == 0:
                print(i, f"{time.time() - t0:.0f}s", flush=True)
    tag = "" if limit is None else "_pilot"
    pd.DataFrame(rn).to_csv(out_path(f"{PH}/variant_features_new{tag}.csv"), index=False, encoding="utf-8", lineterminator="\n")
    pd.DataFrame(re_).to_csv(out_path(f"{PH}/variant_extra{tag}.csv"), index=False, encoding="utf-8", lineterminator="\n")
    print("bitti", len(rn), len(re_), f"{time.time() - t0:.0f}s")


def _dyn_job(args):
    path, image = args
    f = geom3.dynamic_features(SVC_DIR / path); f["image"] = image
    return f


def dynamic(workers=10):
    dv, _, _ = P1.load_inputs()
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_dyn_job, list(zip(dv.path, dv.image)), chunksize=4))
    pd.DataFrame(rows).to_csv(out_path(f"{PH}/dynamic_features.csv"), index=False, encoding="utf-8", lineterminator="\n")
    print("bitti", len(rows))


def embed(limit=None):
    """Varyant görüntüleri (ink maskesi → gri) için gömme: cnn.embed ile aynı ağ ve havuzlama (avg+max, 1024). Özgün görünüm de bu maskeden (ikili) yeniden hesaplanır
    ki eğitim ve değerlendirme aynı işleme tabi olsun (Faz 1'in anti-alias'lı PNG gömmesinden küçük farkla ayrışır)."""
    import torch
    import torchvision
    from . import cnn as C
    torch.set_num_threads(10)
    dv, _, _ = P1.load_inputs()
    net = torchvision.models.resnet18(weights=torchvision.models.ResNet18_Weights.DEFAULT)
    body = torch.nn.Sequential(*list(net.children())[:-2]).eval()
    keys, embs = [], []
    t0 = time.time()
    recs = list(zip(dv.path, dv.image))[:limit]
    for i, (p, im) in enumerate(recs):
        V = geom2.record_variants(SVC_DIR / p, only=set(EMB_VARIANTS))
        for name in EMB_VARIANTS:
            ink, _ = V[name]
            a = (~ink).astype(np.float32)
            x = (np.stack([a] * 3, 0) - C.MEAN[:, None, None]) / C.STD[:, None, None]
            with torch.no_grad():
                fm = body(torch.from_numpy(x)[None])
                embs.append(torch.cat([fm.mean((2, 3)), fm.amax((2, 3))], 1).numpy()[0]); keys.append((im, name))
        if i % 10 == 0:
            print(i, f"{time.time() - t0:.0f}s", flush=True)
    tag = "" if limit is None else "_pilot"
    np.savez_compressed(out_path(f"{PH}/embeddings_variants{tag}.npz"), emb=np.vstack(embs).astype(np.float32), image=np.array([k[0] for k in keys]), variant=np.array([k[1] for k in keys]))
    print("bitti", len(keys), f"{time.time() - t0:.0f}s")


# ----------------------------------------------------------------------------- tablo
def load_all(dv, feats_v1):
    """Satır = (image, variant): v2 özellikleri (Faz 2 + yeni varyantlar), yerel yoğunluk özellikleri, dinamik özellikler, öznitelikler, gömme indeksi."""
    v2 = pd.read_csv(OUT / "phase2" / "variant_features_v2.csv", encoding="utf-8")
    nw = pd.read_csv(OUT / PH / "variant_features_new.csv", encoding="utf-8")
    ex = pd.read_csv(OUT / PH / "variant_extra.csv", encoding="utf-8")
    X = pd.concat([v2, nw], ignore_index=True).merge(ex, on=["image", "variant"], how="left")
    dyn = pd.read_csv(OUT / PH / "dynamic_features.csv", encoding="utf-8")
    X = X.merge(dyn, on="image", how="left")
    att = ["image", "pid", "school", "family", "is_copy", "group", "class", *T, "fold_r0", "fold_r1", "fold_r2", "extra_content"]
    X = X.merge(dv[att], on="image", how="inner")
    X["comps_per_line"] = X.n_comps / X.n_lines.where(X.n_lines > 0)
    z = np.load(OUT / PH / "embeddings_variants.npz", allow_pickle=True)
    key = {(a, b): i for i, (a, b) in enumerate(zip(z["image"], z["variant"]))}
    X["eix"] = [key.get((a, b), -1) for a, b in zip(X.image, X.variant)]
    return X.reset_index(drop=True), z["emb"]


# ----------------------------------------------------------------------------- adaylar
EARLY_PCA, EARLY_C = 16, 0.1
BT_PCA, BT_C = 32, 0.1
TRAIN_AUG = geom2.TRAIN_AUG
DS_TRAIN = "orig_m1"


def pools(dv, feats_v1):
    fl = feature_lists(dv, feats_v1)
    all_, sf = fl["v2_all"], fl["v2_sf"]
    nrm = lambda L: [f for f in L if f not in COUNT_FEATS] + ["comps_per_line"]
    return dict(v2_all=all_, v2_sf=sf, v2_all_n=nrm(all_), v2_sf_n=nrm(sf), v2_all_a=all_ + geom3.EXTRA_FEATS, v2_sf_a=sf + geom3.EXTRA_FEATS,
                v2_all_d=all_ + geom3.DYN_FEATS, dyn=list(geom3.DYN_FEATS))


# aday: (özellik havuzu, eğitim görünümü, tür)  tür: fixed (A_FIXED yapılandırması) | ol (OL C 0,1, tüm özellikler) | bt | late:<a>,<b> | early
SPEC = {"P2": ("v2_all", "orig", "fixed"), "P4": ("v2_sf", "aug", "fixed"), "P2n": ("v2_all_n", "orig", "fixed"), "P4n": ("v2_sf_n", "aug", "fixed"),
        "P2a": ("v2_all_a", "orig", "fixed"), "P4a": ("v2_sf_a", "aug", "fixed"), "P2OL": ("v2_all", "orig", "ol"), "P4OL": ("v2_sf", "aug", "ol"),
        "Bt": (None, "orig", "bt"), "F2L": (None, None, "late:P2,Bt"), "F4L": (None, None, "late:P4,Bt"),
        "F2E": ("v2_all", "orig", "early"), "F4E": ("v2_sf", "aug", "early"), "P2c": ("v2_all", "ds", "fixed"),
        "P2D": ("v2_all_d", "orig", "fixed"), "DynOnly": ("dyn", "orig", "fixed")}
ORIG_ONLY = {"P2D", "DynOnly"}                      # dinamik özellikler yalnız özgün görünümde değerlendirilir (kayıt düzeyi)
NEEDS_EMB = {"Bt", "F2L", "F4L", "F2E", "F4E"}


def _prep():
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import QuantileTransformer
    return lambda n: make_pipeline(SimpleImputer(strategy="median"), QuantileTransformer(n_quantiles=min(200, n), output_distribution="normal", random_state=0))


def _fit_ol(cols, tr_fit, t, C=0.1):
    pre = _prep()(len(tr_fit))
    X = lambda d: d[cols + ["is_copy"]].astype(float)
    m = M.OrdinalLogit(C).fit(pre.fit_transform(X(tr_fit)), tr_fit[t].values)
    return lambda df: m.predict_cont(pre.transform(X(df)))


def _fit_bt(tr_fit, E, t):
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    ok = tr_fit.eix.values >= 0
    tr = tr_fit[ok]
    sc = StandardScaler().fit(E[tr.eix.values]); pca = PCA(BT_PCA, random_state=0).fit(sc.transform(E[tr.eix.values]))
    Z = pca.transform(sc.transform(E[tr.eix.values])); sd = Z.std(0) + 1e-9
    m = M.OrdinalLogit(BT_C).fit(np.c_[Z / sd, tr.is_copy.values], tr[t].values)

    def pred(df):
        out = np.full(len(df), np.nan)
        k = df.eix.values >= 0
        if k.any():
            Zt = pca.transform(sc.transform(E[df.eix.values[k]])) / sd
            out[k] = m.predict_cont(np.c_[Zt, df.is_copy.values[k]])
        return out
    return pred


def _fit_early(cols, tr_fit, E, t):
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    tr = tr_fit[tr_fit.eix.values >= 0]
    pre = _prep()(len(tr)); Xg = lambda d: d[cols + ["is_copy"]].astype(float)
    sc = StandardScaler().fit(E[tr.eix.values]); pca = PCA(EARLY_PCA, random_state=0).fit(sc.transform(E[tr.eix.values]))
    Ze = pca.transform(sc.transform(E[tr.eix.values])); sd = Ze.std(0) + 1e-9
    m = M.OrdinalLogit(EARLY_C).fit(np.c_[pre.fit_transform(Xg(tr)), Ze / sd], tr[t].values)

    def pred(df):
        out = np.full(len(df), np.nan)
        k = df.eix.values >= 0
        if k.any():
            d = df[k]
            out[k] = m.predict_cont(np.c_[pre.transform(Xg(d)), pca.transform(sc.transform(E[d.eix.values])) / sd])
        return out
    return pred


def _fit_fixed(cfgname, tr_sel, tr_fit, t, pool):
    from .phase2 import _fit_one
    return _fit_one(cfgname, tr_sel, tr_fit, t, pool)


def run(pipes=None, reps=(0, 1, 2), tag=""):
    dv, feats_v1, _ = P1.load_inputs()
    X, E = load_all(dv, feats_v1)
    PL = pools(dv, feats_v1)
    pipes = pipes or list(SPEC)
    for rep in reps:
        todo = [p for p in pipes if not (OUT / PH / f"oof_{p}_rep{rep}.csv").exists()]
        if not todo:
            continue
        rows = {p: [] for p in todo}; t0 = time.time()
        for fold in range(P.OUTER_K):
            te_m = X[f"fold_r{rep}"] == fold
            tr, te = X[~te_m], X[te_m]
            base = tr[tr.variant == ORIG]; aug = tr[tr.variant.isin(TRAIN_AUG)]; ds = tr[tr.variant == DS_TRAIN]
            te_o = te[te.variant == ORIG]
            for t in T:
                comp = {}
                need = [p for p in todo if not SPEC[p][2].startswith("late")]
                for p in todo:
                    if SPEC[p][2].startswith("late"):
                        need += [q for q in SPEC[p][2].split(":")[1].split(",") if q not in need]
                for p in need:
                    pool_name, view, kind = SPEC[p]
                    fit_rows = {"orig": base, "aug": aug, "ds": ds}[view]
                    sel = ds if view == "ds" else base
                    if kind == "fixed":
                        f = _fit_fixed(P1.A_FIXED[t], sel, fit_rows, t, PL[pool_name])
                    elif kind == "ol":
                        f = _fit_ol(PL[pool_name], fit_rows, t)
                    elif kind == "bt":
                        f = _fit_bt(fit_rows, E, t)
                    else:
                        f = _fit_early(PL[pool_name], fit_rows, E, t)
                    d = te_o if p in ORIG_ONLY else te
                    comp[p] = (d, f(d))
                for p in todo:
                    kind = SPEC[p][2]
                    if kind.startswith("late"):
                        a, b = kind.split(":")[1].split(",")
                        d = comp[a][0]; cont = (comp[a][1] + comp[b][1]) / 2
                    else:
                        d, cont = comp[p]
                    k = np.isfinite(cont)
                    rows[p].append(pd.DataFrame(dict(pipeline=p, hedef=t, rep=rep, fold=fold, image=d.image.values[k], variant=d.variant.values[k], pid=d.pid.values[k], school=d.school.values[k],
                                                     y=d[t].values[k], cont=cont[k])))
            print(f"rep{rep} kat{fold} {time.time() - t0:.0f}s", flush=True)
        for p in todo:
            pd.concat(rows[p]).to_csv(out_path(f"{PH}/oof_{p}_rep{rep}.csv"), index=False, encoding="utf-8", lineterminator="\n")


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "extract":
        extract(limit=int(sys.argv[2]) if len(sys.argv) > 2 else None)
    elif cmd == "dynamic":
        dynamic()
    elif cmd == "embed":
        embed(limit=int(sys.argv[2]) if len(sys.argv) > 2 else None)
    elif cmd == "run":
        run(pipes=sys.argv[2].split(",") if len(sys.argv) > 2 else None)
    else:
        sys.exit(__doc__)
