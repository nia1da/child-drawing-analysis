"""Faz 2 raporu: boru hattı x varyant QWK tabloları, önceden kayıtlı çiftli farklar, kararlılık özeti, akran referansı (2d).

İstatistik Faz 1 ile aynı: okul bootstrap'i (aynı 28 okul çekimi, tekrarlar ortalı); varyant grupları için çekim içinde varyant ortalaması / en kötü varyant.
"""
import numpy as np
import pandas as pd

from . import analysis as A
from . import geom2
from . import phase1 as P1
from . import phase1_report as R1
from .io import OUT, out_path

PH = "phase2"
T = A.TARGETS
TN = T + ["ortalama"]
PIPES = ["P0", "P1", "P2", "P3", "P4", "P5", "E1"]
GROUPS = {"orijinal": [geom2.ORIGINAL], "gorulen_ort": geom2.EVAL_SEEN, "disa_uzanim": geom2.EVAL_EXTRAP,
          "gorulmeyen_ham_ort": geom2.UNSEEN, "gorulmeyen_ham_en_kotu": geom2.UNSEEN,                    # u1, u2, u3 (ön-kayıtlı, bozuk maske), u4
          "gorulmeyen_temiz_ort": geom2.UNSEEN_CLEAN, "gorulmeyen_temiz_en_kotu": geom2.UNSEEN_CLEAN}      # u3 yerine u3b (temizlenmiş; ek, sonuçlardan önce)
# ön-kayıtlı çiftli karşılaştırmalar (A - B)
PAIRS = [("P1", "P0"), ("P3", "P2"), ("P3", "P1"), ("P4", "P3"), ("E1", "P4"), ("P4", "P5"), ("P2", "P0"), ("P4", "P0")]


def load_oof(pipes):
    parts = [pd.read_csv(OUT / PH / f"oof_{p}_rep{r}.csv", encoding="utf-8") for p in pipes for r in R1.REPS]
    return pd.concat(parts, ignore_index=True)


def frames(pipes):
    """Varyant başına geniş tablo (hedef, rep, image) x p_<boru hattı>."""
    o = load_oof(pipes)
    out = {}
    key = ["hedef", "rep", "image"]
    for v, g in o.groupby("variant"):
        base = None
        for p in pipes:
            h = g[g.pipeline == p].set_index(key)
            assert h.index.is_unique
            h = h.rename(columns={"cont": f"c_{p}"})
            base = h[[f"c_{p}", "y", "school", "pid"]] if base is None else base.join(h[[f"c_{p}"]], how="inner")
        K = base.reset_index().sort_values(key).reset_index(drop=True)
        K["y"] = K.y.astype(int)
        for p in pipes:
            K[f"p_{p}"] = R1.M.to_class(K[f"c_{p}"].values)
        out[v] = K
    return out


def run_boot(fr, pipes, B=1000):
    """{variant: (point [pipe, 4 hedef, 4 metrik], draws [B, pipe, 4, 4])}"""
    return {v: R1.boot(K, pipes, B) for v, K in fr.items()}


def group_stat(res, variants, how="mean", metric=0):
    pts = np.stack([res[v][0][:, :, metric] for v in variants]); drs = np.stack([res[v][1][:, :, :, metric] for v in variants])
    f = (lambda a, ax: np.nanmean(a, ax)) if how == "mean" else (lambda a, ax: np.nanmin(a, ax))
    return f(pts, 0), f(drs, 0)               # [pipe, hedef], [B, pipe, hedef]


def main():
    import warnings
    warnings.filterwarnings("ignore")
    dv, feats_v1, _ = P1.load_inputs()
    pipes = PIPES
    fr = frames(pipes)
    res = run_boot(fr, pipes)
    save = lambda df, n: df.to_csv(out_path(f"{PH}/{n}"), index=False, encoding="utf-8", lineterminator="\n")
    # 1) varyant x boru hattı x hedef
    rows = []
    for v, (pt, dr) in res.items():
        lo, hi = R1.ci(dr)
        for pi, p in enumerate(pipes):
            for ti, t in enumerate(TN):
                rows.append(dict(varyant=v, boru=p, hedef=t, qwk=pt[pi, ti, 0], ga_lo=lo[pi, ti, 0], ga_hi=hi[pi, ti, 0], mae=pt[pi, ti, 1], within1=pt[pi, ti, 3]))
    V = pd.DataFrame(rows); save(V, "tablo_varyant_qwk.csv")
    # 2) varyant grupları
    G, gres = [], {}
    for gname, vs in GROUPS.items():
        how = "min" if gname.endswith("en_kotu") else "mean"
        pt, dr = group_stat(res, vs, how)
        gres[gname] = (pt, dr)
        lo, hi = np.nanpercentile(dr, 2.5, 0), np.nanpercentile(dr, 97.5, 0)
        for pi, p in enumerate(pipes):
            for ti, t in enumerate(TN):
                G.append(dict(grup=gname, boru=p, hedef=t, qwk=pt[pi, ti], ga_lo=lo[pi, ti], ga_hi=hi[pi, ti]))
    G = pd.DataFrame(G); save(G, "tablo_grup_qwk.csv")
    # 3) önceden kayıtlı farklar
    D = []
    ix = {p: i for i, p in enumerate(pipes)}
    for a, b in PAIRS:
        for gname, (pt, dr) in gres.items():
            dp = pt[ix[a]] - pt[ix[b]]; dd = dr[:, ix[a]] - dr[:, ix[b]]
            lo, hi = np.nanpercentile(dd, 2.5, 0), np.nanpercentile(dd, 97.5, 0)
            for ti, t in enumerate(TN):
                D.append(dict(fark=f"{a} - {b}", grup=gname, hedef=t, dqwk=dp[ti], ga_lo=lo[ti], ga_hi=hi[ti], p_pozitif=float(np.nanmean(dd[:, ti] > 0))))
    D = pd.DataFrame(D); save(D, "tablo_fark.csv")
    # 4) P0 ↔ Faz 1 A_fixed sağlaması
    chk = None
    try:
        a = pd.concat([pd.read_csv(OUT / "phase1" / f"oof_A_fixed_rep{r}.csv") for r in R1.REPS])
        b = load_oof(["P0"]); b = b[b.variant == geom2.ORIGINAL]
        m = a.merge(b, on=["hedef", "rep", "image"], suffixes=("_f1", "_p0"))
        chk = dict(n=len(m), maks_fark=float((m.cont_f1 - m.cont_p0).abs().max()))
    except Exception as e:  # noqa: BLE001
        chk = dict(hata=str(e)[:80])
    # 5) özet md
    pv = lambda df, idx, col, val: df.pivot_table(index=idx, columns=col, values=val, aggfunc="first")
    g = G[G.hedef == "ortalama"].copy(); g["s"] = g.apply(lambda r: f"{r.qwk:.3f} [{r.ga_lo:.3f}; {r.ga_hi:.3f}]", axis=1)
    md = ["# Faz 2 özet (otomatik)\n", f"P0 ↔ Faz 1 A_fixed sağlaması: {chk}\n", "## Grup QWK (3 madde ortalaması; [okul bootstrap %95 GA])\n",
          R1.md_table(pv(g, "boru", "grup", "s")[list(GROUPS)].reset_index())]
    d = D[(D.hedef == "ortalama")].copy(); d["s"] = d.apply(lambda r: f"{r.dqwk:+.3f} [{r.ga_lo:+.3f}; {r.ga_hi:+.3f}] P>0={r.p_pozitif:.2f}", axis=1)
    md += ["\n## Ön-kayıtlı farklar (ΔQWK, 3 madde ortalaması)\n", R1.md_table(pv(d, "fark", "grup", "s")[list(GROUPS)].reset_index())]
    pi_ = V[(V.hedef != "ortalama")].copy(); pi_["s"] = pi_.apply(lambda r: f"{r.qwk:.2f}", axis=1)
    md += ["\n## Varyant x boru hattı QWK (madde bazlı)\n", R1.md_table(V[V.hedef == "ortalama"].pivot_table(index="boru", columns="varyant", values="qwk").round(3).reset_index())]
    for t in T:
        md += [f"\n### {t}\n", R1.md_table(V[V.hedef == t].pivot_table(index="boru", columns="varyant", values="qwk").round(3).reset_index())]
    out_path(f"{PH}/phase2_ozet.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print(chk); print(R1.md_table(pv(g, "boru", "grup", "s")[list(GROUPS)].reset_index()))
    return chk


def reference_tables(dv, feats_v1):
    """2d: DiaGraMo geliştirme örneğinde (train+val; özgün görünüm) ölçeksiz v2 özellikleri için görev ailesine göre yüzdelik tablosu + yaş/sınıf ilişkisi (şeffaflık; norm değil)."""
    from scipy.stats import spearmanr
    from .phase2 import feature_lists
    fl = feature_lists(dv, feats_v1)["v2_sf"]
    v2 = pd.read_csv(OUT / PH / "variant_features_v2.csv", encoding="utf-8")
    o = v2[v2.variant == geom2.ORIGINAL].merge(dv[["image", "family", "age", "class", "sex_female", "group"]], on="image")
    q = []
    for fam, g in o.groupby("family"):
        for f in fl:
            x = g[f].dropna()
            q.append(dict(aile=fam, ozellik=f, n=len(x), **{f"p{p}": float(np.percentile(x, p)) for p in (5, 25, 50, 75, 95)}))
    rel = []
    for f in fl:
        r = dict(ozellik=f)
        for c in ("age", "class", "sex_female"):
            m = o[f].notna() & o[c].notna()
            r[f"rho_{c}"] = float(spearmanr(o[f][m], o[c][m])[0]) if m.sum() > 10 else np.nan
        rel.append(r)
    comp = dict(n_kayit=len(o), n_cocuk=int(o.image.map(dv.drop_duplicates("image").set_index("image").pid).nunique()), hd_pay_kayit=float(o.group.mean()),
                yas_aralik=[float(o.age.min()), float(o.age.max())], sinif_dagilimi={str(k): int(v) for k, v in o["class"].value_counts().items()})
    return pd.DataFrame(q), pd.DataFrame(rel), comp


if __name__ == "__main__":
    main()
