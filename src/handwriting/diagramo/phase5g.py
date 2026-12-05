"""DiaGraMo Faz 5, G1 (donuk gömmeler) ve G2 (ResNet18 ince ayar) pilotları ve iç içe dış-CV (S3 = S2 + G1 adayları, S4 = S2 + G2 adayları).
Ön-kayıt: docs/faz5_sonuclar/g12_onkayit.md (dış sonuçlardan ÖNCE sabitlendi). Eski test kümesi yok; dış katlarda yalnız tekrar 0 (fold_r0).

Komutlar (GPU: .venv; CPU: .venv-hw):
  emb [bb|all]   GPU  donuk gömmeleri çıkarır (447 kayıt) → {OUT}/phase5/gpu/emb/<bb>.npz
  g1_inner       CPU  G1 adayları için iç OOF (emb, early; sonra late) → cache/g1_in_r0_f*_<ad>.csv (S2 iç OOF ile aynı biçim ve aynı iç katlar)
  ft_inner       GPU  ResNet18 çok görevli CORN: 5 dış-eğitim x 2 tohum x 4 iç kat = 40 fit → gpu/ft_in_f*_s*.csv, gpu/ft_stats.csv
  ft_files       CPU  ft_inner çıktısından aday dosyaları (FT-ft, FT-late) → cache/g2_in_r0_f*_<ad>.csv
  ft_outer       GPU  5 dış-eğitim kümesi için tam uydurma, dış test tahmini (puanlanmaz) → gpu/ft_out_f*.csv
  inner_report   CPU  G1/G2 iç-CV tablosu ve kapılar (dış test kullanılmaz)
  final          CPU  S3 ve S4 dış tahminleri (tekrar 0) → oof_g_rep0.csv
  report         CPU  S3/S4 ile S2 ve S0n karşılaştırması (okul bootstrap)
"""
import json
import os
import subprocess
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import models as M
from . import phase3 as P3
from . import phase5 as P5
from . import phase5s as S
from .io import OUT, out_path, pinned

PH, T, CACHE = P5.PH, P5.T, P5.CACHE
GPU = OUT / PH / "gpu"
EMB = GPU / "emb"
BACKBONES = ("effb0", "convnext_t", "dinov2_s", "dinov2_b")
RES = {"r640": ((374, 640), (378, 644)), "r1024": ((598, 1024), (602, 1022))}      # (CNN, DINOv2: 14'ün katı)
VARS = ("g", "b3")                    # g: global (ort + maks; DINOv2'de + CLS), b3: 3 yatay bant ortalaması (satır/bölge)
MODES = ("emb", "late", "early")
PCA_EMB, C_EMB = 32, 0.1              # yalnız gömme (Faz 3 Bt ile aynı)
PCA_EARLY, C_EARLY = 16, 0.03         # erken füzyon: a havuzu + PCA16, OL C=0,03 (OL_tum_C0.03@a ile eşleşik)
PARTNER = ("OL_tum_C0.03", "a")       # geç füzyon ortağı
REP = 0
FT_CANDS = ("FT-ft", "FT-late")
LAMS = S.LAMBDAS


def g1_cands():
    return [f"{bb}-{r}-{v}-{m}" for bb in BACKBONES for r in RES for v in VARS for m in MODES]


def g1_split(name):
    bb, r, v, m = name.split("-")
    return bb, r, v, m


def g1_file(f, name):
    return CACHE / f"g1_in_r0_f{f}_{name}.csv"


def g2_file(f, name):
    return CACHE / f"g2_in_r0_f{f}_{name}.csv"


# ----------------------------------------------------------------------------- GPU: gömme çıkarımı
def _free_mib():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip().split(",")
    return int(out[1]) - int(out[0])


def gpu_light_check(min_free=2500):
    """Süreç içi hafif denetim (kendi sürecimizi başka süreç saymaz): boş bellek yetersizse dur."""
    fr = _free_mib()
    if fr < min_free:
        sys.exit(f"GPU belleği yetersiz (boş {fr} MiB); başka süreç olabilir, durduruldu.")
    return fr


def _load_gray(names, hw):
    from PIL import Image
    arr = np.zeros((len(names), *hw), np.uint8)
    for i, n in enumerate(names):
        arr[i] = np.asarray(Image.open(pinned("processed/images") / "tablet" / n).convert("L").resize((hw[1], hw[0]), Image.BOX))
    return arr


def _build_backbone(bb):
    import torch
    import torchvision
    if bb == "effb0":
        return torchvision.models.efficientnet_b0(weights=torchvision.models.EfficientNet_B0_Weights.DEFAULT).features, "cnn"
    if bb == "convnext_t":
        return torchvision.models.convnext_tiny(weights=torchvision.models.ConvNeXt_Tiny_Weights.DEFAULT).features, "cnn"
    name = {"dinov2_s": "dinov2_vits14", "dinov2_b": "dinov2_vitb14"}[bb]
    return torch.hub.load("facebookresearch/dinov2", name), "vit"


def _variants(fm, cls=None):
    import torch
    import torch.nn.functional as F
    g = [fm.mean((2, 3)), fm.amax((2, 3))]
    if cls is not None:
        g = [cls] + g
    b3 = F.adaptive_avg_pool2d(fm, (3, 1)).flatten(1)
    return {"g": torch.cat(g, 1), "b3": b3}


def extract(bb):
    import torch
    gpu_light_check(4000)
    X, _ = P5._ctx()
    names = X.image.values
    net, kind = _build_backbone(bb)
    net = net.cuda().eval()
    mean = torch.tensor([0.485, 0.456, 0.406], device="cuda").view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225], device="cuda").view(1, 3, 1, 1)
    out, info = {}, {}
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    for r, (hw_cnn, hw_vit) in RES.items():
        hw = hw_cnn if kind == "cnn" else hw_vit
        imgs = _load_gray(names, hw)
        acc = {v: [] for v in VARS}
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
            for i in range(0, len(imgs), 8):
                x = torch.from_numpy(imgs[i:i + 8]).cuda().float().div(255).unsqueeze(1).expand(-1, 3, -1, -1)
                x = (x - mean) / std
                if kind == "cnn":
                    vs = _variants(net(x).float())
                else:
                    d = net.forward_features(x)
                    pt = d["x_norm_patchtokens"].float(); B, N, C = pt.shape
                    fm = pt.transpose(1, 2).reshape(B, C, hw[0] // 14, hw[1] // 14)
                    vs = _variants(fm, d["x_norm_clstoken"].float())
                for v in VARS:
                    acc[v].append(vs[v].cpu().numpy())
        for v in VARS:
            out[f"{r}_{v}"] = np.vstack(acc[v]).astype(np.float32)
        gpu_light_check(2000)
    os.makedirs(EMB, exist_ok=True)
    np.savez_compressed(EMB / f"{bb}.npz", names=names, **out)
    info = dict(bb=bb, secs=time.time() - t0, peak_alloc_mib=torch.cuda.max_memory_allocated() / 2 ** 20, peak_reserved_mib=torch.cuda.max_memory_reserved() / 2 ** 20,
                dims={k: int(v.shape[1]) for k, v in out.items()})
    print(info, flush=True)
    log = GPU / "emb_stats.jsonl"
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(info) + "\n")
    del net
    torch.cuda.empty_cache()


def run_emb(which):
    from .gpu_ft import gpu_guard
    used, total = gpu_guard()
    print(f"GPU boş: {used}/{total} MiB kullanımda; başlıyor", flush=True)
    for bb in (BACKBONES if which == "all" else [which]):
        if (EMB / f"{bb}.npz").exists():
            print("var:", bb); continue
        extract(bb)


# ----------------------------------------------------------------------------- CPU: G1 iç OOF
_EM = {}


def _emb(bb, r, v, names):
    if bb not in _EM:
        z = np.load(EMB / f"{bb}.npz", allow_pickle=True)
        _EM[bb] = ({k: z[k] for k in z.files if k != "names"}, pd.Index(z["names"]))
    d, idx = _EM[bb]
    return d[f"{r}_{v}"][idx.get_indexer(names)]


def g1_fit_predict(mode, E_tr, E_te, tr, te, t, cols):
    """mode 'emb' ya da 'early'; döner te için sürekli tahmin."""
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    k = PCA_EMB if mode == "emb" else PCA_EARLY
    sc = StandardScaler().fit(E_tr)
    pca = PCA(k, random_state=0).fit(sc.transform(E_tr))
    Ztr = pca.transform(sc.transform(E_tr)); sd = Ztr.std(0) + 1e-9
    Ztr = Ztr / sd; Zte = pca.transform(sc.transform(E_te)) / sd
    if mode == "emb":
        return M.OrdinalLogit(C_EMB).fit(Ztr, tr[t].values).predict_cont(Zte)
    pre = P3._prep()(len(tr)); Xg = lambda d: d[cols + ["is_copy"]].astype(float)
    m = M.OrdinalLogit(C_EARLY).fit(np.c_[pre.fit_transform(Xg(tr)), Ztr], tr[t].values)
    return m.predict_cont(np.c_[pre.transform(Xg(te)), Zte])


def _init():
    os.environ["LOKY_MAX_CPU_COUNT"] = "1"
    warnings.filterwarnings("ignore")


def g1_job(args):
    f, name = args
    fn = g1_file(f, name)
    if fn.exists():
        return str(fn), 0.0
    bb, r, v, mode = g1_split(name)
    X, pl = P5._ctx()
    cols = P5.pool_cols(pl, "a", X)
    otr = X[X.fold_r0 != f].reset_index(drop=True)
    t0 = time.time(); rows = []
    if mode == "late":
        a = pd.read_csv(S.in_file("o", REP, f, *PARTNER), encoding="utf-8")
        e = pd.read_csv(g1_file(f, f"{bb}-{r}-{v}-emb"), encoding="utf-8")
        m = e.merge(a[["hedef", "seed", "image", "cont"]], on=["hedef", "seed", "image"], suffixes=("", "_a"))
        assert len(m) == len(e) == len(a)
        m["cont"] = (m.cont + m.cont_a) / 2; m["secs"] = 0.0
        out = m[["hedef", "seed", "image", "inner", "cont", "secs"]]
    else:
        E = _emb(bb, r, v, otr.image.values)
        for s in (0, 1):
            inner = P5.inner_folds(otr, 5000 + 100 * REP + 10 * f + s)
            for t in T:
                c = np.zeros(len(otr))
                for j in range(4):
                    L, Tm = inner != j, inner == j
                    c[Tm] = g1_fit_predict(mode, E[L], E[Tm], otr[L], otr[Tm], t, cols)
                rows.append(pd.DataFrame(dict(hedef=t, seed=s, image=otr.image.values, inner=inner, cont=c)))
        out = pd.concat(rows, ignore_index=True); out["secs"] = time.time() - t0
    os.makedirs(CACHE, exist_ok=True)
    out.to_csv(out_path(f"{PH}/cache/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")
    return str(fn), time.time() - t0


def run_g1_inner():
    t0 = time.time()
    for stage in (("emb", "early"), ("late",)):
        jobs = [(f, n) for f in range(5) for n in g1_cands() if g1_split(n)[3] in stage]
        with ProcessPoolExecutor(P5.WORKERS, initializer=_init) as ex:
            for i, (fn, secs) in enumerate(ex.map(g1_job, jobs, chunksize=1)):
                if secs and i % 20 == 0:
                    print(f"{stage} {i + 1}/{len(jobs)} {os.path.basename(fn)} {secs:.0f}s toplam {time.time() - t0:.0f}s", flush=True)
    print("G1 iç OOF bitti", f"{time.time() - t0:.0f}s")


# ----------------------------------------------------------------------------- GPU: G2 ince ayar
def _ft_data():
    from . import gpu_ft
    X, _ = P5._ctx()
    imgs = gpu_ft.load_images(X.image.values)
    return X, imgs, pd.Series(np.arange(len(X)), index=X.image.values)


def run_ft_inner():
    from . import gpu_ft
    gpu_ft.gpu_guard()
    X, imgs, ix = _ft_data()
    os.makedirs(GPU, exist_ok=True)
    statf = GPU / "ft_stats.jsonl"
    for f in range(5):
        otr = X[X.fold_r0 != f].reset_index(drop=True)
        for s in (0, 1):
            fn = GPU / f"ft_in_f{f}_s{s}.csv"
            if fn.exists():
                continue
            inner = P5.inner_folds(otr, 5000 + 100 * REP + 10 * f + s)
            pred = np.zeros((len(otr), 3))
            for j in range(4):
                fr = gpu_light_check()
                L, Tm = inner != j, inner == j
                tr, te = otr[L], otr[Tm]
                pr, st = gpu_ft.fit_predict(imgs[ix[tr.image].values], tr[T].values.astype(int), imgs[ix[te.image].values], y_te=te[T].values.astype(int))
                pred[Tm] = pr
                rec = dict(f=f, s=s, j=j, n_train=len(tr), n_val=len(te), secs=st["secs"], peak_alloc_mib=st["peak_mib"], peak_reserved_mib=st["peak_reserved_mib"], free_before_mib=fr,
                           final_loss=st["final_loss"], curve=st["curve"])
                with open(statf, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")
                print(f"f{f} s{s} j{j}: {st['secs']:.0f}s, tepe ayrılan {st['peak_reserved_mib']:.0f} MiB, kayıp {st['final_loss']:.3f}", flush=True)
            out = pd.DataFrame(dict(image=otr.image.values, inner=inner, **{f"c_{t}": pred[:, k] for k, t in enumerate(T)}))
            out.to_csv(out_path(f"{PH}/gpu/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")


def run_ft_outer():
    from . import gpu_ft
    gpu_ft.gpu_guard()
    X, imgs, ix = _ft_data()
    for f in range(5):
        fn = GPU / f"ft_out_f{f}.csv"
        if fn.exists():
            continue
        gpu_light_check()
        otr = X[X.fold_r0 != f].reset_index(drop=True); ote = X[X.fold_r0 == f].reset_index(drop=True)
        pr, st = gpu_ft.fit_predict(imgs[ix[otr.image].values], otr[T].values.astype(int), imgs[ix[ote.image].values], y_te=None)
        pd.DataFrame(dict(image=ote.image.values, **{f"c_{t}": pr[:, k] for k, t in enumerate(T)})).to_csv(out_path(f"{PH}/gpu/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")
        with open(GPU / "ft_stats_outer.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(f=f, secs=st["secs"], peak_alloc_mib=st["peak_mib"], peak_reserved_mib=st["peak_reserved_mib"], final_loss=st["final_loss"], curve=st["curve"])) + "\n")
        print(f"dış-eğitim f{f}: {st['secs']:.0f}s kayıp {st['final_loss']:.3f}", flush=True)


def make_ft_files():
    """ft_in_f*_s*.csv → S2 iç OOF biçiminde FT-ft ve FT-late (a ile ortalama)."""
    for f in range(5):
        parts = []
        for s in (0, 1):
            d = pd.read_csv(GPU / f"ft_in_f{f}_s{s}.csv", encoding="utf-8")
            for t in T:
                parts.append(pd.DataFrame(dict(hedef=t, seed=s, image=d.image, inner=d.inner, cont=d[f"c_{t}"], secs=0.0)))
        ft = pd.concat(parts, ignore_index=True)
        a = pd.read_csv(S.in_file("o", REP, f, *PARTNER), encoding="utf-8")
        m = ft.merge(a[["hedef", "seed", "image", "cont"]], on=["hedef", "seed", "image"], suffixes=("", "_a"))
        assert len(m) == len(ft) == len(a)
        ft.to_csv(out_path(f"{PH}/cache/{g2_file(f, 'FT-ft').name}"), index=False, encoding="utf-8", lineterminator="\n")
        m["cont"] = (m.cont + m.cont_a) / 2
        m[ft.columns].to_csv(out_path(f"{PH}/cache/{g2_file(f, 'FT-late').name}"), index=False, encoding="utf-8", lineterminator="\n")


# ----------------------------------------------------------------------------- seçim (S.select ile aynı kural; aday sırası: S2 adayları, sonra G adayları)
def proc_cands(proc):
    base = S.cand_list("S2")
    if proc == "S3":
        extra = [(n, "emb") for n in g1_cands()]
    elif proc == "S4":
        extra = [(n, "ft") for n in FT_CANDS]
    else:
        extra = []
    return base + extra


def cand_path(f, cand):
    n, pool = cand
    if pool == "emb":
        return g1_file(f, n)
    if pool == "ft":
        return g2_file(f, n)
    return S.in_file("o", REP, f, n, pool)


def score_options(f, cands, otr):
    """S._score_options ile aynı hesap; yollar cand_path'ten."""
    yv = {t: otr.set_index("image")[t] for t in T}
    sc, oof = {}, {}
    for cand in cands:
        d = pd.read_csv(cand_path(f, cand), encoding="utf-8")
        for t in T:
            g = d[d.hedef == t]; oof[(cand, t)] = g
            for post in S.POSTS:
                vals = []
                for s in (0, 1):
                    gs = g[g.seed == s]; c = gs.cont.values; inn = gs.inner.values; y = yv[t].loc[gs.image.values].values.astype(int)
                    for j in range(4):
                        L, Tm = inn != j, inn == j
                        par = S._post_fit(post, c[L], y[L]) if post != "none" else None
                        vals.append(P5.conf_metrics(y[Tm], S._post_apply(post, par, c[Tm])))
                sc[(cand, post, t)] = np.array(vals)
    return sc, oof


def select(sc, cands, t, lam):
    rk = {c: i for i, c in enumerate(cands)}; rows = []
    for (cand, post, tt), v in sc.items():
        if tt != t or cand not in rk:
            continue
        J = v[:, 0] - lam * v[:, 1]
        rows.append((cand, post, J.mean(), J.std(ddof=1) / np.sqrt(len(J)), rk[cand] * 3 + S.POSTS.index(post)))
    jb = max(rows, key=lambda r: r[2]); thr = jb[2] - jb[3]
    ch = min([r for r in rows if r[2] >= thr], key=lambda r: r[4])
    return ch, jb


def _fold_scores(f, strict=True):
    X, _ = P5._ctx()
    otr = X[X.fold_r0 != f].reset_index(drop=True)
    allc = proc_cands("S3") + [c for c in proc_cands("S4") if c[1] == "ft"]
    if not strict:
        allc = [c for c in allc if cand_path(f, c).exists()]
    return score_options(f, allc, otr), otr


def inner_report():
    """Dış test kullanmadan: aday x son-işlem iç skorları (f, hedef üzerinden ortalama) ve kapılar."""
    rows = []
    for f in range(5):
        (sc, _), _otr = _fold_scores(f, strict=False)
        for (cand, post, t), v in sc.items():
            rows.append(dict(f=f, hedef=t, cand=cand[0], pool=cand[1], post=post, qwk=v[:, 0].mean(), mae=v[:, 1].mean()))
    d = pd.DataFrame(rows)
    d.to_csv(out_path(f"{PH}/tablo_g_ic_ham.csv"), index=False, encoding="utf-8", lineterminator="\n")
    base = d[(d.cand == PARTNER[0]) & (d.pool == PARTNER[1])].set_index(["f", "hedef", "post"])
    summ = []
    for (cand, pool, post), g in d.groupby(["cand", "pool", "post"]):
        b = base.loc[list(zip(g.f, g.hedef, g.post))]
        dq = g.qwk.values - b.qwk.values; dm = g.mae.values - b.mae.values
        fold_pos = int((pd.Series(dq).groupby(g.f.values).mean() > 0).sum())
        summ.append(dict(cand=cand, pool=pool, post=post, qwk=g.qwk.mean(), mae=g.mae.mean(), d_qwk_vs_OLa=dq.mean(), d_mae_vs_OLa=dm.mean(), pos_pairs=int((dq > 0).sum()), n_pairs=len(dq), pos_folds=fold_pos))
    s = pd.DataFrame(summ)
    s.to_csv(out_path(f"{PH}/tablo_g_ic.csv"), index=False, encoding="utf-8", lineterminator="\n")
    return d, s


# ----------------------------------------------------------------------------- dış CV (tekrar 0): S3, S4
def final_pred(cand, otr, ote, t, X, pl, ftout):
    n, pool = cand
    if pool == "ft":
        c = ftout.set_index("image").loc[ote.image.values, f"c_{t}"].values
        if n == "FT-late":
            c = (c + S._fit_pred("o", PARTNER[0], otr, t, S._cols(pl, PARTNER[1], X), None)(ote)) / 2
        return c
    if pool == "emb":
        bb, r, v, mode = g1_split(n)
        cols = P5.pool_cols(pl, "a", X)
        Etr, Ete = _emb(bb, r, v, otr.image.values), _emb(bb, r, v, ote.image.values)
        if mode == "late":
            return (g1_fit_predict("emb", Etr, Ete, otr, ote, t, cols) + S._fit_pred("o", PARTNER[0], otr, t, S._cols(pl, PARTNER[1], X), None)(ote)) / 2
        return g1_fit_predict(mode, Etr, Ete, otr, ote, t, cols)
    return S._fit_pred("o", n, otr, t, S._cols(pl, pool, X), None)(ote)


def final_job(f):
    fn = CACHE / f"g_out_r0_f{f}.csv"
    if fn.exists():
        return str(fn), 0.0
    t0 = time.time()
    X, pl = P5._ctx()
    otr = X[X.fold_r0 != f].reset_index(drop=True); ote = X[X.fold_r0 == f].reset_index(drop=True)
    (sc, oof), _ = _fold_scores(f)
    ftout = pd.read_csv(GPU / f"ft_out_f{f}.csv", encoding="utf-8")
    yv = {t: otr.set_index("image")[t] for t in T}
    cache, rows = {}, []
    for proc in ("S3", "S4"):
        cands = proc_cands(proc)
        for tag, lam in LAMS.items():
            for t in T:
                ch, jb = select(sc, cands, t, lam)
                cand, post = ch[0], ch[1]
                if (cand, t) not in cache:
                    cache[(cand, t)] = final_pred(cand, otr, ote, t, X, pl, ftout)
                g = oof[(cand, t)]
                c = np.concatenate([g[g.seed == s].cont.values for s in (0, 1)])
                y = np.concatenate([yv[t].loc[g[g.seed == s].image.values].values.astype(int) for s in (0, 1)])
                par = S._post_fit(post, c, y) if post != "none" else None
                out = S._post_cont(post, par, cache[(cand, t)])
                for i in range(len(ote)):
                    rows.append(dict(pipeline=f"{proc}{tag}", proc=proc, tag=tag, lam=lam, hedef=t, rep=REP, fold=f, image=ote.image[i], pid=ote.pid[i], school=ote.school[i], y=ote[t][i],
                                     cont=out[i], secim=f"{cand[0]}@{cand[1]}+{post}", ic_J_secilen=ch[2], ic_J_en_iyi=jb[2]))
    pd.DataFrame(rows).to_csv(out_path(f"{PH}/cache/{fn.name}"), index=False, encoding="utf-8", lineterminator="\n")
    return str(fn), time.time() - t0


def run_final():
    t0 = time.time()
    with ProcessPoolExecutor(P5.WORKERS, initializer=_init) as ex:
        for fn, secs in ex.map(final_job, range(5)):
            print(os.path.basename(fn), f"{secs:.0f}s", flush=True)
    d = pd.concat([pd.read_csv(CACHE / f"g_out_r0_f{f}.csv", encoding="utf-8") for f in range(5)])
    d.to_csv(out_path(f"{PH}/oof_g_rep0.csv"), index=False, encoding="utf-8", lineterminator="\n")
    print("dış CV bitti", f"{time.time() - t0:.0f}s")


# ----------------------------------------------------------------------------- rapor (tekrar 0, okul bootstrap)
def _stat(K, schools):
    out = np.zeros((4, 2))
    for ti, t in enumerate(T):
        g = K[K.hedef == t]
        idx = np.concatenate([K_IX[(id(K), t, s)] for s in schools if (id(K), t, s) in K_IX])
        gg = g.iloc[idx]
        out[ti] = P5.conf_metrics(gg.y.values.astype(int), M.to_class(gg.cont.values))
    out[3] = out[:3].mean(0)
    return out


K_IX = {}


def _index(K):
    for t in T:
        g = K[K.hedef == t].reset_index(drop=True)
        for s, ix in g.groupby("school").indices.items():
            K_IX[(id(K), t, s)] = ix


def report(B=1000):
    G = pd.read_csv(OUT / PH / "oof_g_rep0.csv", encoding="utf-8")
    S2 = pd.read_csv(OUT / PH / "oof_s12_o_rep0.csv", encoding="utf-8")
    S0n = pd.read_csv(OUT / PH / "oof_S0n_rep0.csv", encoding="utf-8")
    procs = {"S0n": S0n}
    for name in ("S2P", "S2B", "S2l0.5", "S2l2"):
        procs[name] = S2[S2.pipeline == name]
    for name, g in G.groupby("pipeline"):
        procs[name] = g
    for k in list(procs):
        procs[k] = procs[k].reset_index(drop=True); _index(procs[k])
    schools = np.array(sorted(procs["S0n"].school.unique()))
    rng = np.random.default_rng(0)
    draws = [rng.choice(schools, len(schools)) for _ in range(B)]
    point = {n: _stat(K, list(schools)) for n, K in procs.items()}
    boot = {n: np.stack([_stat(K, d) for d in draws]) for n, K in procs.items()}
    rows = []
    for n in procs:
        for ref in ("S0n", "S2" + n[2:] if n.startswith("S3") or n.startswith("S4") else None):
            if ref is None or ref not in procs or ref == n:
                continue
            for ti, t in enumerate(T + ["ortalama"]):
                dq = boot[n][:, ti, 0] - boot[ref][:, ti, 0]; dm = boot[n][:, ti, 1] - boot[ref][:, ti, 1]
                rows.append(dict(yontem=n, ref=ref, hedef=t, qwk=point[n][ti, 0], mae=point[n][ti, 1], d_qwk=point[n][ti, 0] - point[ref][ti, 0], d_qwk_lo=np.percentile(dq, 2.5), d_qwk_hi=np.percentile(dq, 97.5),
                                 d_mae=point[n][ti, 1] - point[ref][ti, 1], d_mae_lo=np.percentile(dm, 2.5), d_mae_hi=np.percentile(dm, 97.5), p_leq0=float((dq <= 0).mean())))
    tab = pd.DataFrame(rows)
    tab.to_csv(out_path(f"{PH}/tablo_g_dis.csv"), index=False, encoding="utf-8", lineterminator="\n")
    base = pd.DataFrame([dict(yontem=n, hedef=t, qwk=point[n][ti, 0], mae=point[n][ti, 1]) for n in procs for ti, t in enumerate(T + ["ortalama"])])
    base.to_csv(out_path(f"{PH}/tablo_g_dis_ham.csv"), index=False, encoding="utf-8", lineterminator="\n")
    sel = G.groupby(["pipeline", "hedef", "secim"]).size().rename("n").reset_index()
    sel.to_csv(out_path(f"{PH}/tablo_g_secim.csv"), index=False, encoding="utf-8", lineterminator="\n")
    return base, tab, sel


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 500)
    if cmd == "emb":
        run_emb(sys.argv[2] if len(sys.argv) > 2 else "all")
    elif cmd == "g1_inner":
        run_g1_inner()
    elif cmd == "ft_inner":
        run_ft_inner()
    elif cmd == "ft_files":
        make_ft_files()
    elif cmd == "ft_outer":
        run_ft_outer()
    elif cmd == "inner_report":
        d, s = inner_report()
        print(s[s.post == "none"].sort_values("d_qwk_vs_OLa", ascending=False).round(3).to_string(index=False))
    elif cmd == "final":
        run_final()
    elif cmd == "report":
        base, tab, sel = report()
        print(base[base.hedef == "ortalama"].round(3).to_string(index=False)); print(tab[tab.hedef == "ortalama"].round(3).to_string(index=False))
    else:
        sys.exit(__doc__)
