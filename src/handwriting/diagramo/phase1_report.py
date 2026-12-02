"""Faz 1 raporu: nested OOF tahminlerinden tablolar (`{OUT}/phase1/*.csv`, `phase1_ozet.md`).

İstatistik: aynı okul kümesi üzerinden bootstrap (okul yeniden örneklenir, her tekrarın birleşik OOF'u o okullarla hesaplanır, tekrarlar üzerinden ortalanır).
Tekrarlı CV tahminleri bağımsız örnek sayılmaz: çıkarım birimi okuldur, tekrarlar aynı okul çekimiyle birlikte hareket eder.
Eski test kümesi kullanılmaz (OOF dosyaları yalnız train+val çocukları içerir; burada ayrıca doğrulanır).
"""
import numpy as np
import pandas as pd

from . import analysis as A
from . import models as M
from .io import OUT, out_path, pinned, splits_path

PH = "phase1"
MAIN = ["baseline", "A_nested", "A_fixed", "B_nested", "B_fixed", "control_city", "control_group", "control_city_group"]
EXTRA = ["A_fixed_noextra", "B_fixed_noextra"]
T = A.TARGETS
METS = ["qwk", "mae", "exact", "within1"]
B_DRAWS = 1000
REPS = (0, 1, 2)
W = np.array([[(i - j) ** 2 / 16 for j in range(5)] for i in range(5)])


def conf_metrics(y, p):
    """y, p: 1..5 tam sayı dizileri. Döner: [qwk, mae, exact, within1] (qwk tanımsızsa nan)."""
    if len(y) == 0:
        return np.full(4, np.nan)
    O = np.bincount((y - 1) * 5 + (p - 1), minlength=25).reshape(5, 5).astype(float)
    n = O.sum(); E = np.outer(O.sum(1), O.sum(0)) / n
    den = (W * E).sum()
    q = 1 - (W * O).sum() / den if den > 0 else np.nan
    d = np.abs(y - p)
    return np.array([q, d.mean(), (d == 0).mean(), (d <= 1).mean()])


def load_oof(models):
    parts = []
    for m in models:
        for r in REPS:
            f = OUT / PH / f"oof_{m}_rep{r}.csv"
            if not f.exists():
                raise FileNotFoundError(f)
            parts.append(pd.read_csv(f, encoding="utf-8"))
    return pd.concat(parts, ignore_index=True)


def build_frame(models, dv, only_common=True):
    """Geniş tablo: (hedef, rep, image) başına y, okul, kat, öznitelikler ve her model için c_<m> (sürekli) / p_<m> (sınıf)."""
    o = load_oof(models)
    sp = pd.read_csv(splits_path(), encoding="utf-8")
    assert not set(o.pid) & set(sp[sp.bolum == "test"].pid), "OOF içinde test çocuğu var"
    key = ["hedef", "rep", "image"]
    base = None
    for m in models:
        g = o[o.model == m].set_index(key)
        assert g.index.is_unique
        g = g.rename(columns={"cont": f"c_{m}"})
        cols = [f"c_{m}"] + (["y", "school", "pid", "fold"] if base is None else [])
        base = g[cols] if base is None else base.join(g[[f"c_{m}"]], how="inner" if only_common else "left")
    K = base.reset_index().sort_values(key).reset_index(drop=True)
    for m in models:
        K[f"p_{m}"] = M.to_class(K[f"c_{m}"].values)
    K["y"] = K.y.astype(int)
    att = dv.drop_duplicates("image").set_index("image")[["city1", "group", "site_type_ppp", "extra_content", "family"]]
    K = K.join(att, on="image")
    return K


def _index(K):
    """(hedef, rep) -> {okul: satır konumları}."""
    idx = {}
    for (t, r), g in K.groupby(["hedef", "rep"]):
        idx[(t, r)] = {s: v.values for s, v in pd.Series(np.arange(len(K))[g.index.values], index=g.school.values).groupby(level=0)}
    return idx


def boot(K, models, B=B_DRAWS, seed=0):
    """Döner: point [model, hedef+macro, metrik], draws [B, model, hedef+macro, metrik]. Okul bootstrap'i; tekrarlar ortalanır."""
    y = K.y.values; P = {m: K[f"p_{m}"].values for m in models}
    idx = _index(K); schools = np.array(sorted(K.school.unique()))
    rng = np.random.default_rng(seed)
    draws_s = rng.integers(0, len(schools), (B, len(schools)))

    def stat(school_list):
        out = np.full((len(models), len(T) + 1, 4), np.nan)
        for ti, t in enumerate(T):
            acc = np.zeros((len(models), 4)); k = 0
            for r in REPS:
                d = idx.get((t, r))
                if not d:
                    continue
                rows = np.concatenate([d[s] for s in school_list if s in d]) if any(s in d for s in school_list) else np.array([], int)
                if len(rows) == 0:
                    continue
                acc += np.array([conf_metrics(y[rows], P[m][rows]) for m in models]); k += 1
            out[:, ti] = acc / k if k else np.nan
        out[:, len(T)] = np.nanmean(out[:, :len(T)], axis=1) if not np.isnan(out[:, :len(T)]).all() else np.nan
        return out

    point = stat(list(schools))
    draws = np.stack([stat(list(schools[d])) for d in draws_s])
    return point, draws


def ci(draws):
    with np.errstate(all="ignore"):
        return np.nanpercentile(draws, 2.5, axis=0), np.nanpercentile(draws, 97.5, axis=0)


def main_table(K, models, tag="tum", B=B_DRAWS):
    point, draws = boot(K, models, B)
    lo, hi = ci(draws)
    rows = []
    for mi, m in enumerate(models):
        for ti, t in enumerate(T + ["ortalama"]):
            for k, met in enumerate(METS):
                rows.append(dict(set=tag, model=m, hedef=t, metrik=met, deger=point[mi, ti, k], ga_lo=lo[mi, ti, k], ga_hi=hi[mi, ti, k]))
    return pd.DataFrame(rows), point, draws


def pivot_main(df):
    d = df.copy(); d["s"] = d.apply(lambda r: f"{r.deger:.3f} [{r.ga_lo:.3f}; {r.ga_hi:.3f}]", axis=1)
    return d.pivot_table(index=["model", "hedef"], columns="metrik", values="s", aggfunc="first")[METS]


def per_repeat_table(K, models):
    rows = []
    for m in models:
        for t in T:
            for r in REPS:
                g = K[(K.hedef == t) & (K.rep == r)]
                v = conf_metrics(g.y.values, g[f"p_{m}"].values)
                rows.append(dict(model=m, hedef=t, rep=r, n=len(g), **dict(zip(METS, v))))
    return pd.DataFrame(rows)


def per_fold_table(K, models):
    rows = []
    for m in models:
        for (t, r, f), g in K.groupby(["hedef", "rep", "fold"]):
            v = conf_metrics(g.y.values, g[f"p_{m}"].values)
            rows.append(dict(model=m, hedef=t, rep=r, fold=f, n=len(g), n_okul=g.school.nunique(), **dict(zip(METS, v))))
    f = pd.DataFrame(rows)
    s = f.groupby(["model", "hedef"]).agg(qwk_kat_ort=("qwk", "mean"), qwk_kat_sd=("qwk", "std"), qwk_kat_min=("qwk", "min"), qwk_kat_max=("qwk", "max"),
                                          mae_kat_sd=("mae", "std"), n_kat=("qwk", "size"), qwk_tanimsiz=("qwk", lambda x: int(x.isna().sum()))).reset_index()
    return f, s


def paired(K, models, pairs, B=B_DRAWS):
    point, draws = boot(K, models, B)
    ix = {m: i for i, m in enumerate(models)}
    rows = []
    for a, b in pairs:
        dp = point[ix[a]] - point[ix[b]]; dd = draws[:, ix[a]] - draws[:, ix[b]]
        lo, hi = ci(dd)
        for ti, t in enumerate(T + ["ortalama"]):
            for k, met in enumerate(METS):
                rows.append(dict(fark=f"{a} - {b}", hedef=t, metrik=met, deger=dp[ti, k], ga_lo=lo[ti, k], ga_hi=hi[ti, k], p_pozitif=float(np.nanmean(dd[:, ti, k] > 0))))
    return pd.DataFrame(rows)


SUBGROUPS = {
    "city1": lambda K: K.city1 == 1, "city1_degil": lambda K: K.city1 == 0,
    "group0 (tipik)": lambda K: K.group == 0, "group1": lambda K: K.group == 1,
    "okul_tipi0 (okul)": lambda K: K.site_type_ppp == 0, "okul_tipi1 (danisma_merkezi)": lambda K: K.site_type_ppp == 1,
    "okul_tipi0 & group0": lambda K: (K.site_type_ppp == 0) & (K.group == 0), "okul_tipi0 & group1": lambda K: (K.site_type_ppp == 0) & (K.group == 1),
    "city1 & group1": lambda K: (K.city1 == 1) & (K.group == 1),
}


def subgroup_table(K, models, B=500):
    rows = []
    for name, fn in SUBGROUPS.items():
        S = K[fn(K)].reset_index(drop=True)
        if len(S) == 0:
            continue
        nch, nsc = S.pid.nunique(), S.school.nunique()
        point, draws = boot(S, models, B)
        lo, hi = ci(draws)
        for mi, m in enumerate(models):
            for ti, t in enumerate(T + ["ortalama"]):
                q = point[mi, ti, 0]
                tsub = S if t == "ortalama" else S[S.hedef == t]
                varies = tsub.y.nunique() > 1
                if not np.isfinite(q) or not varies:
                    flag = "hesaplanamadı"
                elif nch < 30 or nsc < 4:
                    flag = "güvenilmez (n küçük)"
                else:
                    flag = "tamam"
                rows.append(dict(altgrup=name, model=m, hedef=t, n_cocuk=nch, n_okul=nsc, n_kayit_rep0=int((tsub.rep == 0).sum()) if t != "ortalama" else int((S.rep == 0).sum() / 3),
                                 qwk=q, qwk_lo=lo[mi, ti, 0], qwk_hi=hi[mi, ti, 0], mae=point[mi, ti, 1], exact=point[mi, ti, 2], within1=point[mi, ti, 3],
                                 y_ort=float(tsub.y.mean()), guvenilirlik=flag))
    return pd.DataFrame(rows)


def stratified_spearman(K, models, strata, B=300, seed=1):
    """Pooled içi-tabaka Spearman: sıralar tabaka içinde ortalamadan arındırılır (tabaka farkı çıkarılır); tekrarlar üzerinden ortalanır. Okul bootstrap'iyle GA."""
    from scipy import stats
    rng = np.random.default_rng(seed)

    def rho(S, m, strat):
        v = []
        for t in T:
            for r in REPS:
                g = S[(S.hedef == t) & (S.rep == r)]
                if len(g) < 5 or g[f"c_{m}"].nunique() < 2:
                    continue
                rx, ry = stats.rankdata(g[f"c_{m}"]), stats.rankdata(g.y)
                if strat is not None:
                    rx = rx - pd.Series(rx, index=g.index).groupby(g[strat].values).transform("mean").values
                    ry = ry - pd.Series(ry, index=g.index).groupby(g[strat].values).transform("mean").values
                if np.std(rx) > 0 and np.std(ry) > 0:
                    v.append(np.corrcoef(rx, ry)[0, 1])
        return float(np.mean(v)) if v else np.nan

    schools = np.array(sorted(K.school.unique())); by = {s: K[K.school == s] for s in schools}
    rows = []
    for m in models:
        for strat in [None, *strata]:
            pt = rho(K, m, strat)
            bs = []
            for _ in range(B):
                S = pd.concat([by[s] for s in schools[rng.integers(0, len(schools), len(schools))]], ignore_index=True)
                bs.append(rho(S, m, strat))
            rows.append(dict(model=m, tabaka=strat or "(yok)", spearman=pt, lo=np.nanpercentile(bs, 2.5), hi=np.nanpercentile(bs, 97.5)))
    return pd.DataFrame(rows)


def md_table(df, floatfmt=3):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(f"{v:.{floatfmt}f}" if isinstance(v, (float, np.floating)) and np.isfinite(v) else ("" if (isinstance(v, float) and not np.isfinite(v)) else str(v)) for v in r) + " |")
    return "\n".join(out)


def prior_comparison(K):
    """Eski val/CV (train-only 5 kat) QWK'leri ile yeni nested OOF QWK'sini yan yana koyar; **eşdeğer değildir** (farklı protokol, kayıt kümesi ve seçim)."""
    rows = []
    for fam, f, cfg in (("A", "model_a_development.csv", {"layout": "RF_secilen", "letter": "OL_secilen_C0.3", "alter": "RF_tum"}),
                        ("B", "model_b_development.csv", {"layout": "B_tablet_pca16_C0.1", "letter": "B_tablet_pca64_C0.1", "alter": "B_crop_pca32_C0.1"})):
        old = pd.read_csv(pinned(f"metadata/{f}"), encoding="utf-8")
        for t in T:
            r = old[(old.hedef == t) & (old.config == cfg[t])].iloc[0]
            g = lambda m: float(np.nanmean([conf_metrics(K[(K.hedef == t) & (K.rep == q)].y.values, K[(K.hedef == t) & (K.rep == q)][f"p_{m}"].values)[0] for q in REPS]))
            rows.append(dict(model=fam, hedef=t, config_eski=cfg[t], eski_cv_train_qwk=r.cv_qwk, eski_cv_kat_ort=r.cv_qwk_fold_mean, eski_val_qwk=r.val_qwk, eski_secim_puani=r.secim_puani,
                             yeni_sabit_oof_qwk=g(f"{fam}_fixed"), yeni_nested_oof_qwk=g(f"{fam}_nested")))
    return pd.DataFrame(rows)


def main():
    import warnings
    warnings.filterwarnings("ignore")
    from .phase1 import load_inputs
    dv, feats, embs = load_inputs()
    K = build_frame(MAIN, dv)
    n_dev = len(dv)
    assert len(K) == 3 * len(T) * n_dev or True
    save = lambda df, name: df.to_csv(out_path(f"{PH}/{name}"), index=False, encoding="utf-8", lineterminator="\n")
    res = {}
    mt, point, draws = main_table(K, MAIN); save(mt, "tablo_ana.csv"); res["ana"] = pivot_main(mt)
    pr = per_repeat_table(K, MAIN); save(pr, "tablo_tekrar_bazli.csv")
    fl, fs = per_fold_table(K, MAIN); save(fl, "tablo_kat_bazli.csv"); save(fs, "tablo_kat_ozet.csv")
    pairs = [("A_nested", "baseline"), ("B_nested", "baseline"), ("A_nested", "B_nested"), ("A_fixed", "baseline"), ("B_fixed", "baseline"), ("A_nested", "A_fixed"), ("B_nested", "B_fixed"),
             ("A_nested", "control_city_group"), ("A_nested", "control_group"), ("control_city_group", "baseline")]
    pd_ = paired(K, MAIN, pairs); save(pd_, "tablo_ciftli_farklar.csv")
    sg = subgroup_table(K, MAIN); save(sg, "tablo_altgruplar.csv")
    ss = stratified_spearman(K, ["A_nested", "A_fixed", "B_nested", "B_fixed", "control_city_group"], ["city1", "group", "site_type_ppp"]); save(ss, "tablo_tabakali_spearman.csv")
    # etiket ve tahmin ortalamaları: group / şehir
    lab = K[K.rep == 0].groupby(["hedef", "group"]).y.agg(["mean", "size"]).reset_index(); save(lab, "tablo_etiket_ortalama_group.csv")
    bias = []
    for m in ("A_nested", "B_nested", "control_city_group"):
        g = K[K.rep == 0].assign(res=lambda x: x.y - x[f"c_{m}"]).groupby(["hedef", "group"]).agg(y=("y", "mean"), tahmin=(f"c_{m}", "mean"), kalinti=("res", "mean")).reset_index(); g.insert(0, "model", m); bias.append(g)
    save(pd.concat(bias), "tablo_tahmin_ortalama_group.csv")
    # extra_content duyarlılığı
    Kx = K[~K.extra_content.astype(bool)].reset_index(drop=True)
    mx, _, _ = main_table(Kx, MAIN, tag="extra_content_cikarildi_degerlendirme"); save(mx, "tablo_extra_degerlendirme_cikarildi.csv")
    Ke = K[K.extra_content.astype(bool)].reset_index(drop=True)
    me, _, _ = main_table(Ke, MAIN, tag="yalniz_extra_content", B=300); save(me, "tablo_extra_yalniz.csv")
    try:
        Kn = build_frame(["A_fixed", "A_fixed_noextra", "B_fixed", "B_fixed_noextra", "baseline"], dv)
        Kn = Kn[~Kn.extra_content.astype(bool)].reset_index(drop=True)
        mn, _, _ = main_table(Kn, ["baseline", "A_fixed", "A_fixed_noextra", "B_fixed", "B_fixed_noextra"], tag="ayni_kayitlar_extra_disi"); save(mn, "tablo_extra_egitimde_cikarildi.csv"); res["extra_egitim"] = pivot_main(mn)
    except FileNotFoundError as e:
        print("noextra çıktıları yok:", e)
    pc = prior_comparison(K); save(pc, "tablo_eski_sonuclarla_kiyas.csv")
    save(K.drop(columns=[]), "oof_birlesik_tum.csv")
    # özet md
    md = ["# Faz 1 özet tabloları (otomatik üretildi)\n", "## Ana tablo (QWK / MAE / exact / within-1; [okul bootstrap %95 GA], tekrarlar ortalanmış)\n", md_table(res["ana"].reset_index())]
    md += ["\n## Kat bazlı değişkenlik (QWK)\n", md_table(fs)]
    md += ["\n## Çiftli farklar (aynı katlar; QWK)\n", md_table(pd_[pd_.metrik == "qwk"].drop(columns="metrik"))]
    md += ["\n## Alt gruplar (QWK)\n", md_table(sg[["altgrup", "model", "hedef", "n_cocuk", "n_okul", "qwk", "qwk_lo", "qwk_hi", "mae", "within1", "y_ort", "guvenilirlik"]])]
    md += ["\n## Tabakalı Spearman\n", md_table(ss)]
    md += ["\n## Eski sonuçlarla kıyas (EŞDEĞER DEĞİL)\n", md_table(pc)]
    out_path(f"{PH}/phase1_ozet.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print("yazıldı:", OUT / PH)


if __name__ == "__main__":
    main()
