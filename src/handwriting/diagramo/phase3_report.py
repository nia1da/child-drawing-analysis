"""Faz 3 raporu: adaylar x varyant grupları (QWK, MAE, okul bootstrap GA), ön-kayıtlı farklar, dönme düzeltmesi tanıları, metin sürümü karıştırıcısı, düzeltmeler tanıları, dinamik tavan.

İstatistik Faz 1/2 ile aynı: okul bootstrap'i (aynı 28 okul çekimi, tekrarlar ortalanır); varyant gruplarında çekim içinde varyant ortalaması.
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from . import analysis as A
from . import geom2, geom3
from . import phase1 as P1
from . import phase1_report as R1
from . import phase3 as P3
from .io import OUT, out_path

PH = "phase3"
T = A.TARGETS
TN = T + ["ortalama"]
NEW = list(P3.SPEC)
OLD = ["P0", "P3"]                                   # Faz 2'den (yalnız Faz 2 varyantlarında)
PIPES = ["P0", "P3", "B1"] + NEW                    # B1 = Faz 1 B_fixed (yalnız özgün)
B = 1000

BIG = [-5.0, -2.5, 2.5, 5.0]
SMALL = [-1.0, 1.0]
rv = lambda angles, s: [f"rot{a:+g}_{s}" for a in angles]
GROUPS = {"orijinal": [geom2.ORIGINAL], "gorulen_ort": geom2.EVAL_SEEN, "disa_uzanim": geom2.EVAL_EXTRAP, "gorulmeyen_temiz_ort": geom2.UNSEEN_CLEAN,
          "gorulmeyen_temiz_en_kotu": geom2.UNSEEN_CLEAN, "gorulmeyen_ham_ort": geom2.UNSEEN,
          "donme_buyuk_ham": rv(BIG, "raw"), "donme_buyuk_m1": rv(BIG, "m1"), "donme_buyuk_m2": rv(BIG, "m2"),
          "donme_kucuk_ham": rv(SMALL, "raw"), "donme_kucuk_m1": rv(SMALL, "m1"), "donme_kucuk_m2": rv(SMALL, "m2"),
          "zarar_orijinal_m1": ["orig_m1"], "zarar_orijinal_m2": ["orig_m2"], "zarar_u1": ["u1_soft_blur"], "zarar_u1_m1": ["u1_m1"], "zarar_u4": ["u4_lowres"], "zarar_u4_m1": ["u4_m1"],
          "u2_perspektif": ["u2_perspective"], "u2_m1": ["u2d_perspective_deskewed"], "u2_oracle": ["u2o_oracle"]}
# aynı boru hattı, iki grup farkı (A - B): dönme düzeltmesi tanıları
GROUP_PAIRS = [("D1 zarar (orijinal+M1 - orijinal)", "zarar_orijinal_m1", "orijinal"), ("D1 zarar (orijinal+M2 - orijinal)", "zarar_orijinal_m2", "orijinal"),
               ("D1 zarar (u1+M1 - u1)", "zarar_u1_m1", "zarar_u1"), ("D1 zarar (u4+M1 - u4)", "zarar_u4_m1", "zarar_u4"),
               ("D2 kurtarma (büyük dönme M1 - ham)", "donme_buyuk_m1", "donme_buyuk_ham"), ("D2 kurtarma (büyük dönme M2 - ham)", "donme_buyuk_m2", "donme_buyuk_ham"),
               ("D2 kalan boşluk (büyük dönme M1 - orijinal)", "donme_buyuk_m1", "orijinal"), ("D2 kalan boşluk (büyük dönme M2 - orijinal)", "donme_buyuk_m2", "orijinal"),
               ("küçük dönme M1 - ham", "donme_kucuk_m1", "donme_kucuk_ham"), ("küçük dönme ham - orijinal", "donme_kucuk_ham", "orijinal"),
               ("u2 perspektif M1 - ham", "u2_m1", "u2_perspektif"), ("u2 oracle - M1", "u2_oracle", "u2_m1")]
GP_PIPES = ["P2", "P4", "P2c"]
PAIRS = [("F2L", "P2"), ("F4L", "P4"), ("F2E", "P2OL"), ("F4E", "P4OL"), ("P2n", "P2"), ("P4n", "P4"), ("P2a", "P2"), ("P4a", "P4"), ("P2D", "P2"), ("DynOnly", "P2"),
         ("Bt", "P2"), ("Bt", "P4"), ("F2L", "Bt"), ("F4L", "Bt"), ("P2c", "P2"), ("P4", "P2"), ("P2", "P0"), ("P4", "P0"),
         ("F4E", "P4"), ("F2E", "P2"), ("F4E", "P2"), ("P4a", "P2")]      # son dört: post-hoc (ön-kayıtsız)


def load_oof(pipe):
    d = OUT / PH if pipe in NEW else OUT / "phase2"
    if pipe == "B1":
        parts = []
        for r in R1.REPS:
            o = pd.read_csv(OUT / "phase1" / f"oof_B_fixed_rep{r}.csv", encoding="utf-8")
            o["pipeline"] = "B1"; o["variant"] = geom2.ORIGINAL
            parts.append(o[["pipeline", "hedef", "rep", "fold", "image", "variant", "pid", "school", "y", "cont"]])
        return pd.concat(parts, ignore_index=True)
    return pd.concat([pd.read_csv(d / f"oof_{pipe}_rep{r}.csv", encoding="utf-8") for r in R1.REPS], ignore_index=True)


def variant_frames(pipes):
    o = pd.concat([load_oof(p) for p in pipes], ignore_index=True)
    key = ["hedef", "rep", "image"]
    out = {}
    for v, g in o.groupby("variant"):
        have = [p for p in pipes if (g.pipeline == p).any()]
        base = None
        for p in have:
            h = g[g.pipeline == p].set_index(key)
            assert h.index.is_unique, (v, p)
            h = h.rename(columns={"cont": f"c_{p}"})
            base = h[[f"c_{p}", "y", "school", "pid"]] if base is None else base.join(h[[f"c_{p}"]], how="outer")
        K = base.reset_index().sort_values(key).reset_index(drop=True)
        assert K[[f"c_{p}" for p in have]].notna().all().all(), f"{v}: boru hatlarının satır kümeleri farklı (eşleşik bootstrap bozulur)"
        K["y"] = K.y.astype(int)
        out[v] = (K, have)
    return out


def boot_variant(K, have, pipes):
    """Pipe boyutu sabit (pipes); olmayan boru hatları ve boş hücreler NaN. Ortak satırlar: boru hattı başına kendi satırları (outer join); ortak kıyas için `common` ayrıca."""
    pt = np.full((len(pipes), 4, 4), np.nan); dr = np.full((R1.B_DRAWS if B == R1.B_DRAWS else B, len(pipes), 4, 4), np.nan)
    for p in have:
        Kp = K[K[f"c_{p}"].notna()].reset_index(drop=True).copy()
        Kp[f"p_{p}"] = R1.M.to_class(Kp[f"c_{p}"].values)
        a, b = R1.boot(Kp, [p], B)
        pt[pipes.index(p)] = a[0]; dr[:, pipes.index(p)] = b[:, 0]
    return pt, dr


def group_stat(res, variants, how="mean", metric=0):
    vs = [v for v in variants if v in res]
    pts = np.stack([res[v][0][:, :, metric] for v in vs]); drs = np.stack([res[v][1][:, :, :, metric] for v in vs])
    f = (lambda a, ax: np.nanmean(a, ax)) if how == "mean" else (lambda a, ax: np.nanmin(a, ax))
    with np.errstate(all="ignore"):
        return f(pts, 0), f(drs, 0), len(vs)


def ci(d):
    with np.errstate(all="ignore"):
        return np.nanpercentile(d, 2.5, 0), np.nanpercentile(d, 97.5, 0)


def main():
    import warnings
    warnings.filterwarnings("ignore")
    dv, feats_v1, _ = P1.load_inputs()
    pipes = PIPES
    fr = variant_frames(pipes)
    res = {v: boot_variant(K, have, pipes) for v, (K, have) in fr.items()}
    save = lambda df, n: df.to_csv(out_path(f"{PH}/{n}"), index=False, encoding="utf-8", lineterminator="\n")
    ix = {p: i for i, p in enumerate(pipes)}
    # 1) grup tabloları (QWK ve MAE)
    G, gres = [], {}
    for gname, vs in GROUPS.items():
        how = "min" if gname.endswith("en_kotu") else "mean"
        for mi, mname in ((0, "qwk"), (1, "mae")):
            pt, dr, nv = group_stat(res, vs, how, mi)
            if mi == 0:
                gres[gname] = (pt, dr)
            lo, hi = ci(dr)
            for p in pipes:
                for ti, t in enumerate(TN):
                    if np.isfinite(pt[ix[p], ti]):
                        G.append(dict(grup=gname, n_varyant=nv, metrik=mname, boru=p, hedef=t, deger=pt[ix[p], ti], ga_lo=lo[ix[p], ti], ga_hi=hi[ix[p], ti]))
    G = pd.DataFrame(G); save(G, "tablo_grup.csv")
    # 2) farklar
    D = []
    for a, b in PAIRS:
        for gname, (pt, dr) in gres.items():
            dp = pt[ix[a]] - pt[ix[b]]; dd = dr[:, ix[a]] - dr[:, ix[b]]
            lo, hi = ci(dd)
            for ti, t in enumerate(TN):
                if np.isfinite(dp[ti]):
                    D.append(dict(fark=f"{a} - {b}", grup=gname, hedef=t, dqwk=dp[ti], ga_lo=lo[ti], ga_hi=hi[ti], p_pozitif=float(np.nanmean(dd[:, ti] > 0))))
    D = pd.DataFrame(D); save(D, "tablo_fark.csv")
    GD = []
    for name, ga, gb in GROUP_PAIRS:
        for p in GP_PIPES:
            dp = gres[ga][0][ix[p]] - gres[gb][0][ix[p]]; dd = gres[ga][1][:, ix[p]] - gres[gb][1][:, ix[p]]
            lo, hi = ci(dd)
            for ti, t in enumerate(TN):
                if np.isfinite(dp[ti]):
                    GD.append(dict(karsilastirma=name, boru=p, hedef=t, dqwk=dp[ti], ga_lo=lo[ti], ga_hi=hi[ti]))
    GD = pd.DataFrame(GD); save(GD, "tablo_grup_fark.csv")
    # 3) H0 denetimi: P2/P4 yeniden koşusu ↔ Faz 2
    chk = {}
    for p in ("P2", "P4"):
        a = load_oof(p)
        old = pd.concat([pd.read_csv(OUT / "phase2" / f"oof_{p}_rep{r}.csv") for r in R1.REPS])
        m = a.merge(old, on=["hedef", "rep", "image", "variant"], suffixes=("_f3", "_f2"))
        chk[p] = dict(n=len(m), maks_fark=float((m.cont_f3 - m.cont_f2).abs().max()))
    # 4) tanılar
    diag = diagnostics(dv, feats_v1, fr)
    save(diag["angle"], "tablo_aci.csv"); save(diag["text"], "tablo_metin_karistirici.csv"); save(diag["alter_assoc"], "tablo_duzeltme_iliski.csv"); save(diag["dyn_assoc"], "tablo_dinamik_iliski.csv")
    save(diag["class_qwk"], "tablo_sinif_ici_qwk.csv"); save(diag["alter_conf"], "tablo_duzeltme_karisiklik.csv"); save(diag["alter_misc"], "tablo_duzeltme_dagilim.csv")
    # 5) özet md
    pv = lambda df, idx, col, val: df.pivot_table(index=idx, columns=col, values=val, aggfunc="first")
    md = ["# Faz 3 özet (otomatik)\n", f"P2/P4 ↔ Faz 2 sağlaması: {chk}\n"]
    g = G[(G.hedef == "ortalama") & (G.metrik == "qwk")].copy(); g["s"] = g.apply(lambda r: f"{r.deger:.3f} [{r.ga_lo:.3f}; {r.ga_hi:.3f}]", axis=1)
    md += ["## Grup QWK (3 madde ort.; [okul bootstrap %95 GA])\n", R1.md_table(pv(g, "boru", "grup", "s").reindex(columns=list(GROUPS)).reset_index())]
    gm = G[(G.hedef == "ortalama") & (G.metrik == "mae")]
    md += ["\n## Özgün MAE (3 madde ort.)\n", R1.md_table(gm[gm.grup == "orijinal"][["boru", "deger", "ga_lo", "ga_hi"]].round(3))]
    for t in T:
        gt = G[(G.hedef == t) & (G.metrik == "qwk")].copy(); gt["s"] = gt.apply(lambda r: f"{r.deger:.3f}", axis=1)
        md += [f"\n## {t}: grup QWK\n", R1.md_table(pv(gt, "boru", "grup", "s").reindex(columns=["orijinal", "gorulen_ort", "disa_uzanim", "gorulmeyen_temiz_ort", "donme_buyuk_ham", "donme_buyuk_m1"]).reset_index())]
    d = D[(D.hedef == "ortalama")].copy(); d["s"] = d.apply(lambda r: f"{r.dqwk:+.3f} [{r.ga_lo:+.3f}; {r.ga_hi:+.3f}]", axis=1)
    md += ["\n## Ön-kayıtlı farklar (ΔQWK, 3 madde ort.)\n", R1.md_table(pv(d, "fark", "grup", "s").reindex(columns=["orijinal", "gorulen_ort", "gorulmeyen_temiz_ort", "donme_buyuk_ham", "donme_buyuk_m1"]).reset_index())]
    da = D[(D.hedef == "alter") & (D.grup == "orijinal")].copy(); da["s"] = da.apply(lambda r: f"{r.dqwk:+.3f} [{r.ga_lo:+.3f}; {r.ga_hi:+.3f}]", axis=1)
    md += ["\n## Düzeltmeler maddesi: farklar (özgün)\n", R1.md_table(da[["fark", "s"]])]
    gd = GD[GD.hedef == "ortalama"].copy(); gd["s"] = gd.apply(lambda r: f"{r.dqwk:+.3f} [{r.ga_lo:+.3f}; {r.ga_hi:+.3f}]", axis=1)
    md += ["\n## Dönme düzeltmesi tanıları (aynı boru hattı, grup farkı; 3 madde ort.)\n", R1.md_table(pv(gd, "karsilastirma", "boru", "s").reset_index())]
    md += ["\n## Açı tahmini\n", R1.md_table(diag["angle"].round(3))]
    out_path(f"{PH}/phase3_ozet.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    out_path(f"{PH}/kontrol.json").write_text(json.dumps(chk, indent=1), encoding="utf-8", newline="\n")
    print(chk); print("\n".join(md[:4]))
    return res


def diagnostics(dv, feats_v1, fr):
    X, _ = P3.load_all(dv, feats_v1)
    PL = P3.pools(dv, feats_v1)
    out = {}
    # açı tahmini
    a = X[X.angle_est.notna()].copy()
    a["uygulanan"] = a.variant.str.extract(r"^rot([+-][0-9.]+)_")[0].astype(float)
    a["hata"] = (a.angle_est - a.uygulanan).abs()
    rows = []
    for v, g in a.groupby("variant"):
        r = dict(varyant=v, n=len(g), medyan_mutlak_aci=float(g.angle_est.abs().median()), sifirdan_farkli_pay=float((g.angle_est.abs() > 1e-9).mean()))
        if g.uygulanan.notna().any():
            r.update(medyan_mutlak_hata=float(g.hata.median()), p90_hata=float(g.hata.quantile(0.9)))
        rows.append(r)
    out["angle"] = pd.DataFrame(rows)
    # metin sürümü karıştırıcısı: özgün görünümde özellik ↔ etiket (sınıf = metin sürümü içi) ve özellik ↔ sınıf
    o = X[X.variant == geom2.ORIGINAL].reset_index(drop=True)
    cols = list(dict.fromkeys(PL["v2_sf"] + ["skel_per_line_tb", "comps_per_line"]))
    rows = []
    for f in cols:
        r = dict(ozellik=f, rho_sinif=spearmanr(o[f], o["class"], nan_policy="omit")[0])
        for t in T:
            pooled = np.mean([spearmanr(g[f], g[t], nan_policy="omit")[0] for _, g in o.groupby("family")])
            strat = np.average([spearmanr(g[f], g[t], nan_policy="omit")[0] for _, g in o.groupby(["family", "class"])], weights=[len(g) for _, g in o.groupby(["family", "class"])])
            r[f"rho_{t}"] = pooled; r[f"rho_{t}_sinif_ici"] = strat
        rows.append(r)
    tx = pd.DataFrame(rows)
    tx["sayim_ozelligi"] = tx.ozellik.isin(["n_lines", "n_comps", "junction_density", "comps_per_line"])
    tx["karistirici_bayrak"] = [bool(any(abs(r[f"rho_{t}"]) >= 0.15 and abs(r[f"rho_{t}_sinif_ici"]) <= 0.5 * abs(r[f"rho_{t}"]) for t in T)) for _, r in tx.iterrows()]
    out["text"] = tx
    # sınıf içi QWK (özgün; P2, P4, P4n, F4L) ve etiket-sınıf ilişkisi
    rows = []
    for p in ["P2", "P4", "P2n", "P4n", "Bt", "F2L", "F4L"]:
        oo = pd.concat([pd.read_csv(OUT / PH / f"oof_{p}_rep{r}.csv") for r in R1.REPS]); oo = oo[oo.variant == geom2.ORIGINAL].merge(dv[["image", "class"]], on="image")
        for c, g in oo.groupby("class"):
            for t, h in g.groupby("hedef"):
                q = np.mean([R1.conf_metrics(hh.y.values.astype(int), R1.M.to_class(hh.cont.values))[0] for _, hh in h.groupby("rep")])
                rows.append(dict(boru=p, sinif=int(c), hedef=t, qwk=float(q), n=int(h.image.nunique())))
    out["class_qwk"] = pd.DataFrame(rows)
    # düzeltmeler tanıları
    dd = dv.drop_duplicates("image")
    rows = []
    for t in T:
        for (c, fam), g in dd.groupby(["class", "family"]):
            vc = g[t].value_counts(normalize=True).reindex([1, 2, 3, 4, 5]).fillna(0)
            rows.append(dict(hedef=t, sinif=int(c), aile=fam, n=len(g), **{f"pay_{k}": float(v) for k, v in vc.items()}, mod_payi=float(vc.max())))
    mis = pd.DataFrame(rows)
    pair = dd.pivot_table(index="pid", columns="family", values=T)
    sib = {f"cocuk_ici_rho_{t}": float(spearmanr(pair[(t, "dictation")], pair[(t, "copy")], nan_policy="omit")[0]) for t in T}
    lab = dd[T].corr(method="spearman")
    extra = dict(extra_content_payi=float(dd.extra_content.mean()), alter_ort_extra=float(dd[dd.extra_content][["alter"]].mean().iloc[0]) if dd.extra_content.any() else np.nan,
                 alter_ort_diger=float(dd[~dd.extra_content][["alter"]].mean().iloc[0]), alter_layout_rho=float(lab.loc["alter", "layout"]), alter_letter_rho=float(lab.loc["alter", "letter"]),
                 layout_letter_rho=float(lab.loc["layout", "letter"]), **sib)
    mis = pd.concat([mis, pd.DataFrame([dict(hedef="ozet", **extra)])], ignore_index=True)
    out["alter_misc"] = mis
    # karışıklık matrisleri (düzeltmeler; özgün; rep 0)
    rows = []
    for p in ["P2", "P4", "Bt", "P4a"]:
        oo = pd.read_csv(OUT / PH / f"oof_{p}_rep0.csv"); oo = oo[(oo.variant == geom2.ORIGINAL) & (oo.hedef == "alter")]
        cm = pd.crosstab(oo.y.astype(int), R1.M.to_class(oo.cont.values)).reindex(index=range(1, 6), columns=range(1, 6), fill_value=0)
        for yv in range(1, 6):
            rows.append(dict(boru=p, gercek=yv, n=int(cm.loc[yv].sum()), **{f"tahmin_{k}": int(cm.loc[yv, k]) for k in range(1, 6)}))
    out["alter_conf"] = pd.DataFrame(rows)
    # düzeltmeler ↔ özellik ilişkisi (özgün; aile içinde ort.), statik ve dinamik
    def assoc(feats):
        rows = []
        for f in feats:
            r = dict(ozellik=f)
            for t in T:
                r[f"rho_{t}"] = np.mean([spearmanr(g[f], g[t], nan_policy="omit")[0] for _, g in o.groupby("family")])
            rows.append(r)
        return pd.DataFrame(rows)
    sa = assoc(list(dict.fromkeys(PL["v2_all"] + geom3.EXTRA_FEATS)))
    sa["abs_alter"] = sa.rho_alter.abs()
    out["alter_assoc"] = sa.sort_values("abs_alter", ascending=False).head(15).drop(columns="abs_alter")
    da = assoc(geom3.DYN_FEATS); da["abs_alter"] = da.rho_alter.abs()
    out["dyn_assoc"] = da.sort_values("abs_alter", ascending=False).drop(columns="abs_alter")
    return out


if __name__ == "__main__":
    main()
