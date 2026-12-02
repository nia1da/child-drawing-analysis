"""DiaGraMo Faz 2: kalınlık/çözünürlük/foto benzeri bozulmalara dayanıklı özellikler (v2), render artırma ve ölçeksiz yol (plan: `docs/plan_diagramo_gelistirme.md`).

Komutlar (hepsi CPU; GPU yok; eski test kümesi kullanılmaz, yalnız train+val kayıtları çizilir):
  extract      geliştirme kayıtlarının tüm render/bozulma varyantları için v1 ve v2 özellikleri → {OUT}/phase2/variant_features_{v1,v2}.csv
  stability    özellik kararlılığı tabloları (özgün ↔ varyant Spearman)
  run PIPELINE iç içe okul gruplu dış CV (Faz 1 ile aynı katlar), yalnız OOF tahminleri (özgün + tüm varyantlar) → {OUT}/phase2/oof_<pipeline>_rep<r>.csv
  report       tablolar ve çiftli farklar
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import analysis as A
from . import geom, geom2
from . import models as M
from . import phase1 as P1
from . import protocol as P
from .io import OUT, SVC_DIR, out_path

PH = "phase2"
T = A.TARGETS


def _job(args):
    path, image, only = args
    V = geom2.record_variants(SVC_DIR / path, only=only)
    r1, r2 = [], []
    for name, (ink, ppu) in V.items():
        for fn, rows in ((geom.features_from_ink, r1), (geom2.features_v2, r2)):
            try:
                f = fn(ink, ppu, True)
            except Exception as e:  # noqa: BLE001
                f = dict(ok=False, error=str(e)[:60])
            f["image"] = image; f["variant"] = name; rows.append(f)
    return r1, r2


def extract(workers=10, only=None):
    dv, feats, embs = P1.load_inputs()                                  # girdileri sabitler; yalnız train+val
    assert not (dv.bolum == "test").any()
    jobs = [(p, i, only) for p, i in zip(dv.path, dv.image)]
    t0 = time.time(); r1, r2 = [], []
    with ProcessPoolExecutor(workers) as ex:
        for i, (a, b) in enumerate(ex.map(_job, jobs, chunksize=2)):
            r1 += a; r2 += b
            if i % 50 == 0:
                print(i, f"{time.time() - t0:.0f}s", flush=True)
    for name, rows in (("v1", r1), ("v2", r2)):
        new = pd.DataFrame(rows)
        f = OUT / PH / f"variant_features_{name}.csv"
        if only and f.exists():                       # ek varyant: mevcut tabloya eklenir (var olan varyantlar korunur)
            old = pd.read_csv(f, encoding="utf-8")
            new = pd.concat([old[~old.variant.isin(only)], new], ignore_index=True)
        new.to_csv(out_path(f"{PH}/variant_features_{name}.csv"), index=False, encoding="utf-8", lineterminator="\n")
    print("bitti", len(r1), len(r2), f"{time.time() - t0:.0f}s")


# ----------------------------------------------------------------------------- yardımcılar
V1_FEATS_CACHE = {}


def load_variant_table(dv, version):
    """Varyant özellikleri + kayıt öznitelikleri (hedefler, okul, katlar). Satır = (image, variant)."""
    vf = pd.read_csv(OUT / PH / f"variant_features_{version}.csv", encoding="utf-8")
    att = ["image", "pid", "school", "family", "is_copy", "group", *T, "fold_r0", "fold_r1", "fold_r2", "extra_content"]
    return vf.merge(dv[att], on="image", how="inner")


def feature_lists(dv, feats_v1):
    """v1 / v2 / ölçeksiz özellik listeleri (özgün görünümden: ≥ %90 dolu, ≥ 6 farklı değer)."""
    out = {}
    out["v1_all"] = list(feats_v1)
    v2 = pd.read_csv(OUT / PH / "variant_features_v2.csv", encoding="utf-8")
    v2o = v2[v2.variant == geom2.ORIGINAL]
    cand = [f for f in feats_v1 if f not in geom2.V1_DROP] + geom2.V2_ADD
    out["v2_all"] = [f for f in cand if f in v2o and v2o[f].notna().mean() > 0.9 and v2o[f].nunique() > 5]
    sf = [f for f in geom2.SCALE_FREE]
    out["v2_sf"] = [f for f in sf if f in out["v2_all"]]
    out["v1_sf"] = [f for f in sf if f in feats_v1]
    return out


# boru hattı = (özellik sürümü, özellik kümesi, artırma, model)
PIPELINES = {"P0": ("v1", "v1_all", False, "fixed"), "P1": ("v1", "v1_all", True, "fixed"), "P2": ("v2", "v2_all", False, "fixed"), "P3": ("v2", "v2_all", True, "fixed"),
             "P4": ("v2", "v2_sf", True, "fixed"), "P5": ("v1", "v1_sf", True, "fixed"), "E1": ("v2", "v2_sf", True, "ensemble")}


def _fit_one(cfgname, tr_sel, tr_fit, t, cols_pool):
    """cfgname: models.CONFIGS adı. Özellik seçimi tr_sel'de (özgün görünüm), eğitim tr_fit'te. Döner predict(df)."""
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import QuantileTransformer
    cfg = {c.name: c for c in M.CONFIGS}[cfgname]
    cols = A.select_features(tr_sel, cols_pool)[t] if cfg.feats == "selected" else list(cols_pool)
    if not cols:
        const = float(tr_fit[t].median()); return lambda df: np.full(len(df), const)
    pre = make_pipeline(SimpleImputer(strategy="median"), QuantileTransformer(n_quantiles=min(200, len(tr_fit)), output_distribution="normal", random_state=0))
    X = lambda d: d[cols + ["is_copy"]].astype(float)
    m = (M.OrdinalLogit(cfg.C) if cfg.model == "ol" else M.RFOrdinal(leaf=cfg.leaf)).fit(pre.fit_transform(X(tr_fit)), tr_fit[t].values)
    return lambda df: m.predict_cont(pre.transform(X(df)))


def run(pipeline, reps=(0, 1, 2)):
    dv, feats_v1, _ = P1.load_inputs()
    ver, fset, aug, model = PIPELINES[pipeline]
    pool = feature_lists(dv, feats_v1)[fset]
    D = load_variant_table(dv, ver)
    for rep in reps:
        f = OUT / PH / f"oof_{pipeline}_rep{rep}.csv"
        if f.exists():
            print("var, atlandı", f.name); continue
        rows, t0 = [], time.time()
        for fold in range(P.OUTER_K):
            te_m = D[f"fold_r{rep}"] == fold
            tr, te = D[~te_m], D[te_m]
            base = tr[tr.variant == geom2.ORIGINAL]
            fit_rows = tr[tr.variant.isin(geom2.TRAIN_AUG)] if aug else base
            for t in T:
                if model == "fixed":
                    pred = _fit_one(P1.A_FIXED[t], base, fit_rows, t, pool)
                else:                                                           # ensemble: OL C0.3 + RF_tum ortalaması
                    p1 = _fit_one("OL_secilen_C0.3", base, fit_rows, t, pool); p2 = _fit_one("RF_tum", base, fit_rows, t, pool)
                    pred = lambda df, p1=p1, p2=p2: (p1(df) + p2(df)) / 2
                rows.append(pd.DataFrame(dict(pipeline=pipeline, hedef=t, rep=rep, fold=fold, image=te.image.values, variant=te.variant.values, pid=te.pid.values,
                                              school=te.school.values, y=te[t].values, cont=pred(te))))
            print(f"{pipeline} rep{rep} kat{fold} {time.time() - t0:.0f}s", flush=True)
        pd.concat(rows).to_csv(out_path(f"{PH}/oof_{pipeline}_rep{rep}.csv"), index=False, encoding="utf-8", lineterminator="\n")


# ----------------------------------------------------------------------------- kararlılık (2a)
def stability(dv, feats_v1):
    from scipy.stats import spearmanr
    fl = feature_lists(dv, feats_v1)
    rows = []
    for ver, cols in (("v1", fl["v1_all"]), ("v2", fl["v2_all"])):
        vf = pd.read_csv(OUT / PH / f"variant_features_{ver}.csv", encoding="utf-8")
        base = vf[vf.variant == geom2.ORIGINAL].set_index("image")
        for v, g in vf.groupby("variant"):
            if v == geom2.ORIGINAL:
                continue
            g = g.set_index("image").reindex(base.index)
            for c in cols:
                m = base[c].notna() & g[c].notna()
                rows.append(dict(surum=ver, ozellik=c, variant=v, spearman=spearmanr(base[c][m], g[c][m])[0] if m.sum() > 10 else np.nan, n=int(m.sum()),
                                 olceksiz=c in geom2.SCALE_FREE))
    S = pd.DataFrame(rows)
    grp = {"standart (gorulen+disa)": geom2.EVAL_SEEN + geom2.EVAL_EXTRAP, "gorulmeyen (foto benzeri, u3 ham)": geom2.UNSEEN, "gorulmeyen (u3b temizlenmis)": geom2.UNSEEN_CLEAN,
           "tum_varyantlar": geom2.EVAL_SEEN + geom2.EVAL_EXTRAP + geom2.UNSEEN + geom2.UNSEEN_EXTRA}
    out = []
    for ver, g in S.groupby("surum"):
        for gname, vs in grp.items():
            # tanımsız (NaN) ρ kararsız sayılır: skipna=False ile en kötü varyanttaki NaN özelliği NaN yapar (karşılaştırma False → kararlı sayılmaz)
            w = g[g.variant.isin(vs)].groupby("ozellik").spearman.apply(lambda s: s.min(skipna=False))
            osz = g.groupby("ozellik").olceksiz.first()
            out.append(dict(surum=ver, grup=gname, n_ozellik=len(w), n_tanimsiz=int(w.isna().sum()), kararli_ge_0_9=int((w >= 0.9).sum()), kararli_ge_0_8=int((w >= 0.8).sum()), medyan_en_kotu_rho=float(w.median()),
                            olceksiz_n=int(osz.reindex(w.index).sum()), olceksiz_kararli_ge_0_9=int((w[osz.reindex(w.index)] >= 0.9).sum())))
    return S, pd.DataFrame(out)


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "extract":
        extract()
    elif cmd == "extract_extra":
        extract(only=set(geom2.UNSEEN_EXTRA))
    elif cmd == "extract_explore":
        extract(only=set(geom2.EXPLORATORY))
    elif cmd == "run" and len(sys.argv) > 2 and sys.argv[2] in PIPELINES:
        run(sys.argv[2])
    elif cmd == "stability":
        dv, feats_v1, _ = P1.load_inputs()
        S, G = stability(dv, feats_v1)
        S.to_csv(out_path(f"{PH}/tablo_kararlilik_ozellik.csv"), index=False, encoding="utf-8", lineterminator="\n")
        G.to_csv(out_path(f"{PH}/tablo_kararlilik_ozet.csv"), index=False, encoding="utf-8", lineterminator="\n")
        print(G.round(3).to_string(index=False))
    else:
        sys.exit(__doc__)
