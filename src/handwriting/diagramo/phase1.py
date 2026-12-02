"""DiaGraMo Faz 1: baseline'ların (medyan, Model A, Model B) iç içe, okul gruplu CV'de yeniden değerlendirilmesi (plan: `docs/plan_diagramo_gelistirme.md`).

- Yalnız geliştirme kümesi (train+val: 227 çocuk, 28 okul). **Eski test kümesi kullanılmaz** (K1).
- Dış katlar: `manifests/cv_outer_folds.csv` (5 kat x 3 tekrar, sha256 sabit). Her model aynı katları kullanır.
- Yapılandırma seçimi (nested modeller) yalnız dış katın eğitim kısmındaki iç 4 katlı okul gruplu CV'de (birleşik OOF QWK).
- Ölçekleme, imputasyon, özellik seçimi, kuantil dönüşümü, PCA: hepsi eğitim satırlarında öğrenilir (models.fit_model / cnn.fit_predict_emb).
- Çıktılar `{OUT}/phase1/`: oof_<model>.csv (kat/tekrar bazlı out-of-fold tahminler), tablolar, environment.json.
Komutlar: `python -m src.handwriting.diagramo.phase1 <check|leakage|run MODEL|report>`;
MODEL: baseline, A_nested, A_fixed, B_nested, B_fixed, control_city, control_group, control_city_group, A_fixed_noextra, B_fixed_noextra.
"""
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from . import analysis as A
from . import cnn as C
from . import models as M
from . import protocol as P
from .io import DATA, OUT, out_path, pinned, splits_path

TARGETS = A.TARGETS
FOLDS_SHA256 = "f88c9e5f6cd4114ea750b6a861f5d4965245498fba227a5a48dbc15f25b54fba"
A_FIXED = {"layout": "RF_secilen", "letter": "OL_secilen_C0.3", "alter": "RF_tum"}                    # geliştirme tablosundan (val dahil) seçilmiş: nested sonuçtan iyimser olabilir
B_FIXED = {"layout": ("tablet", 16, 0.1), "letter": ("tablet", 64, 0.1), "alter": ("crop", 32, 0.1)}
A_CANDIDATES = [c for c in M.CONFIGS if c.model != "baseline"]                                         # 5 aday (baseline seçimde değil)
B_CANDIDATES = list(C.EMB_CONFIGS)                                                                     # 12 aday (mevcut ızgara korunur; yeni aileler için ≤ 6 kuralı plan §3)
CONTROLS = {"control_city": ["city1"], "control_group": ["group"], "control_city_group": ["city1", "group"]}
MODELS = ["baseline", "A_nested", "A_fixed", "B_nested", "B_fixed", *CONTROLS, "A_fixed_noextra", "B_fixed_noextra"]
INNER_K = 4
PH = "phase1"


# ----------------------------------------------------------------------------- girdiler
def pin_inputs():
    """pinned() DATA'dan okur; OUT'taki eski/çakışan bir dosyayı seçmesin: girdi dosyalarının çözümlenen yolu DATA olmalı ve sha256'sı baseline kaydıyla aynı olmalı."""
    reg = json.loads((OUT / "baseline_registry.json").read_text(encoding="utf-8"))["dosyalar"]
    bad = []
    for rel in ("manifests/splits.csv", "manifests/images.csv", "manifests/features_tablet.csv", "manifests/features_crop.csv", "processed/embeddings_tablet.npz", "processed/embeddings_crop.npz"):
        p = pinned(rel)
        if p.resolve() != (DATA / rel).resolve() or P.sha256(p) != reg[rel]:
            bad.append(rel)
    if bad:
        raise RuntimeError(f"girdi sabitleme başarısız (OUT'ta gölgeleyen/farklı dosya): {bad}")
    if P.sha256(splits_path()) != P.SPLITS_SHA256:
        raise RuntimeError("splits.csv hash'i karardakiyle farklı")
    fp = OUT / "manifests" / "cv_outer_folds.csv"
    if P.sha256(fp) != FOLDS_SHA256:
        raise RuntimeError("cv_outer_folds.csv hash'i sabitlenenden farklı")
    return reg


def load_inputs():
    """Döner: dv (yalnız train+val kayıtları; sütunlar: ix = tam tablodaki konum, fold_r0..2, city1, group), feats, embs (tam tablo sırası; önbellekten, yeniden hesaplanmaz)."""
    pin_inputs()
    d = A.load_table(); d["ix"] = np.arange(len(d))
    feats = A.feature_columns(d)
    embs = {}
    for v in ("tablet", "crop"):
        z = np.load(pinned(f"processed/embeddings_{v}.npz"), allow_pickle=True)
        if list(z["names"]) != d.image.tolist():
            raise RuntimeError(f"gömme adları manifestle aynı değil: {v}")
        embs[v] = z["emb"]
    dv = d[d.bolum.isin(["train", "val"])].copy()
    assert not (dv.bolum == "test").any()
    folds = pd.read_csv(OUT / "manifests" / "cv_outer_folds.csv", encoding="utf-8")
    for rep, g in folds.groupby("rep"):
        dv[f"fold_r{rep}"] = dv.pid.map(g.set_index("pid").fold)
        assert dv[f"fold_r{rep}"].notna().all()
    dv["city1"] = (dv.id_city == "city1").astype(float)
    dv["group"] = dv.group.astype(float)
    assert dv.pid.nunique() == 227 and dv.school.nunique() == 28
    return dv.reset_index(drop=True), feats, embs


# ----------------------------------------------------------------------------- tahmin edicileri
def _inner_select(cands, fit_fn, tr, target):
    """İç okul gruplu CV (yalnız `tr` içinde): her aday için birleşik OOF QWK; en yüksek olan seçilir (eşitlikte ilk)."""
    best, best_s = None, -np.inf
    for cfg in cands:
        oof = np.full(len(tr), np.nan)
        for a, b in GroupKFold(INNER_K).split(tr, groups=tr.school):
            oof[b] = fit_fn(cfg, tr.iloc[a], tr.iloc[b])
        s = M.metrics(tr[target].values, oof)["qwk"]
        if s > best_s:
            best, best_s = cfg, s
    return best, best_s


def predict_task(model, tr, te, t, feats, embs):
    """Tek dış kat, tek hedef. Döner: (sürekli tahmin, seçilen yapılandırma adı, iç skor)."""
    cfgs = {c.name: c for c in M.CONFIGS}
    base = model.replace("_noextra", "")
    if base == "baseline":
        return M.fit_predict(cfgs["baseline_medyan"], tr, te, t, feats)[0], "baseline_medyan", np.nan
    if base == "A_fixed":
        return M.fit_predict(cfgs[A_FIXED[t]], tr, te, t, feats)[0], A_FIXED[t], np.nan
    if base == "A_nested":
        cfg, s = _inner_select(A_CANDIDATES, lambda c, a, b: M.fit_predict(c, a, b, t, feats)[0], tr, t)
        return M.fit_predict(cfg, tr, te, t, feats)[0], cfg.name, s

    def emb_fit(cfg, a, b):
        v, n, Cc = cfg
        return C.fit_predict_emb(n, Cc, embs[v][a.ix.values], a[t].values, a.is_copy.values, embs[v][b.ix.values], b.is_copy.values)

    if base == "B_fixed":
        cfg = B_FIXED[t]; return emb_fit(cfg, tr, te), f"B_{cfg[0]}_pca{cfg[1]}_C{cfg[2]}", np.nan
    if base == "B_nested":
        cfg, s = _inner_select(B_CANDIDATES, emb_fit, tr, t)
        return emb_fit(cfg, tr, te), f"B_{cfg[0]}_pca{cfg[1]}_C{cfg[2]}", s
    if base in CONTROLS:                                           # metodolojik kontrol: yalnız görev türü + şehir/group (model adayı değil)
        cols = ["is_copy", *CONTROLS[base]]
        m = M.OrdinalLogit(0.3).fit(tr[cols].astype(float).values, tr[t].values)
        return m.predict_cont(te[cols].astype(float).values), "OL_C0.3(" + "+".join(cols) + ")", np.nan
    raise ValueError(model)


def run(model, reps=(0, 1, 2)):
    dv, feats, embs = load_inputs()
    if model.endswith("_noextra"):
        dv = dv[~dv.extra_content].reset_index(drop=True)
    out_path(f"{PH}/x", mkdir=True)
    for rep in reps:
        f = OUT / PH / f"oof_{model}_rep{rep}.csv"
        if f.exists():
            print("var, atlandı:", f.name); continue
        rows, t0 = [], time.time()
        for fold in range(P.OUTER_K):
            te_m = dv[f"fold_r{rep}"] == fold
            tr, te = dv[~te_m], dv[te_m]
            for t in TARGETS:
                c, name, s = predict_task(model, tr, te, t, feats, embs)
                rows.append(pd.DataFrame(dict(model=model, hedef=t, rep=rep, fold=fold, image=te.image.values, pid=te.pid.values, school=te.school.values, y=te[t].values, cont=c, secilen=name, ic_skor=s)))
            print(f"{model} rep{rep} kat{fold} {time.time() - t0:.0f}s", flush=True)
        pd.concat(rows).to_csv(out_path(f"{PH}/oof_{model}_rep{rep}.csv"), index=False, encoding="utf-8", lineterminator="\n")


# ----------------------------------------------------------------------------- sızıntı denetimleri
def leakage_checks():
    """(1) Donuk ResNet18 gömmeleri: ağırlık dosyası, tek-görüntü/toplu iş eşdeğerliği, önbellekle aynılık (CPU). (2) Dönüşüm sızıntısı: test satırlarını bozmak
    öbür test satırlarının tahminini değiştirmemeli (ölçekleme/PCA/imputasyon yalnız eğitimde öğrenilir)."""
    import torch
    import torchvision
    dv, feats, embs = load_inputs()
    res = {}
    w = Path(torch.hub.get_dir()) / "checkpoints" / "resnet18-f37072fd.pth"
    res["resnet18_agirlik_dosyasi"] = dict(var=w.exists(), sha256_ilk8=P.sha256(w)[:8] if w.exists() else None, beklenen_onek="f37072fd (torchvision resmi)")
    net = torchvision.models.resnet18(weights=torchvision.models.ResNet18_Weights.DEFAULT)
    body = torch.nn.Sequential(*list(net.children())[:-2]).eval()
    res["batchnorm_eval_modu"] = not any(m.training for m in body.modules())
    from PIL import Image
    rng = np.random.default_rng(0)
    names = rng.choice(dv.image.values, 6, replace=False)
    xs = []
    for n in names:
        a = np.asarray(Image.open(pinned("processed/images") / "tablet" / n).convert("L"), np.float32) / 255.0
        xs.append((np.stack([a] * 3, 0) - C.MEAN[:, None, None]) / C.STD[:, None, None])
    ix = [int(dv[dv.image == n].ix.iloc[0]) for n in names]
    with torch.no_grad():
        single = [torch.cat([fm.mean((2, 3)), fm.amax((2, 3))], 1).numpy()[0] for fm in (body(torch.from_numpy(x)[None]) for x in xs)]
        same = [(x.shape == xs[0].shape) for x in xs]
        if all(same):
            fm = body(torch.from_numpy(np.stack(xs)))
            batch = torch.cat([fm.mean((2, 3)), fm.amax((2, 3))], 1).numpy()
            res["tek_goruntu_vs_toplu_is_maks_fark"] = float(np.abs(np.stack(single) - batch).max())
        else:
            res["tek_goruntu_vs_toplu_is_maks_fark"] = "görüntü boyutları farklı: toplu iş denenmedi (embed zaten tek tek çalışır)"
    res["onbellek_vs_yeniden_hesap_maks_fark"] = float(np.abs(np.stack(single) - embs["tablet"][ix]).max())
    res["embed_goruntu_basina_tek_ileri_gecis"] = True   # cnn.embed: for n in names: body(x[None]) — örnekler arası bilgi yok
    # (2) dönüşüm sızıntısı testi (dış kat 0, tekrar 0)
    te_m = dv.fold_r0 == 0; tr, te = dv[~te_m], dv[te_m]
    half = np.arange(len(te)) % 2 == 0
    t = "layout"
    E = embs["tablet"]
    base = C.fit_predict_emb(32, 0.1, E[tr.ix.values], tr[t].values, tr.is_copy.values, E[te.ix.values], te.is_copy.values)
    E2 = E.copy(); E2[te.ix.values[half]] += 50.0 * rng.standard_normal((half.sum(), E.shape[1]))     # test satırlarının yarısını ağır bozar
    pert = C.fit_predict_emb(32, 0.1, E2[tr.ix.values], tr[t].values, tr.is_copy.values, E2[te.ix.values], te.is_copy.values)
    res["B_donusum_sizintisi_maks_fark_bozulmayan_test_satirlari"] = float(np.abs(base[~half] - pert[~half]).max())
    cfg = {c.name: c for c in M.CONFIGS}["RF_secilen"]
    c0 = M.fit_predict(cfg, tr, te, t, feats)[0]
    te2 = te.copy(); te2.loc[te2.index[half], feats] = te2.loc[te2.index[half], feats].values * 1000.0
    c1 = M.fit_predict(cfg, tr, te2, t, feats)[0]
    res["A_donusum_sizintisi_maks_fark_bozulmayan_test_satirlari"] = float(np.abs(c0[~half] - c1[~half]).max())
    cfg2 = {c.name: c for c in M.CONFIGS}["OL_secilen_C0.3"]
    c0 = M.fit_predict(cfg2, tr, te, t, feats)[0]; c1 = M.fit_predict(cfg2, tr, te2, t, feats)[0]
    res["A_OL_donusum_sizintisi_maks_fark"] = float(np.abs(c0[~half] - c1[~half]).max())
    res["test_cocugu_sayisi_dis_kat_tablosunda"] = int(pd.read_csv(OUT / "manifests" / "cv_outer_folds.csv").pid.isin(pd.read_csv(splits_path()).query("bolum=='test'").pid).sum())
    out_path(f"{PH}/leakage_checks.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return res


def environment():
    import importlib
    pk = {}
    for n in ("numpy", "pandas", "scipy", "sklearn", "skimage", "torch", "torchvision", "PIL", "matplotlib"):
        try:
            pk[n] = importlib.import_module(n).__version__
        except Exception:  # noqa: BLE001
            pk[n] = None
    reg = pin_inputs()
    code = {f: P.sha256(Path(__file__).parent / f) for f in ("phase1.py", "models.py", "analysis.py", "cnn.py", "protocol.py", "io.py", "geom.py")}
    env = dict(python=sys.version, platform=platform.platform(), paketler=pk, cuda_kullanildi=False, git_commit=P._git("rev-parse", "HEAD"), girdi_hash=reg,
               cv_outer_folds_sha256=FOLDS_SHA256, kod_sha256=code, seedler=dict(dis_cv=list(P.OUTER_SEEDS), bootstrap=0, rf_seed=0, ic_cv="GroupKFold(4), belirlenimci"),
               venv="ortak ana depo .venv (paket yüklenmedi/güncellenmedi)")
    out_path(f"{PH}/environment.json").write_text(json.dumps(env, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return env


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "check":
        pin_inputs(); print("girdiler sabit ve doğrulandı"); print(json.dumps(environment()["paketler"]))
    elif cmd == "leakage":
        print(json.dumps(leakage_checks(), ensure_ascii=False, indent=1))
    elif cmd == "run" and len(sys.argv) > 2 and sys.argv[2] in MODELS:
        run(sys.argv[2])
    elif cmd == "report":
        from .phase1_report import main
        main()
    else:
        sys.exit(__doc__)
