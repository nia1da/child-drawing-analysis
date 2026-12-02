"""DiaGraMo Faz 3 yardımcıları: dönme düzeltmesi (M1/M2), dönme varyantları, düzeltmeler için yerel yoğunluk özellikleri, dinamik (SVC) özellikler.

Dinamik özellikler yalnız **öğretmen tavanı** ölçümü içindir (plan 7a); statik görüntü modelinin girdisi yapılmaz.
"""
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import skeletonize

from . import geom2
from .io import read_svc

# ----------------------------------------------------------------------------- dönme düzeltmesi
DS_MAX = {"m1": 6.0, "m2": 8.0}


def _score(small, ang, method):
    r = ndi.rotate(small, ang, reshape=False, order=1).sum(1)
    return float(np.var(r)) if method == "m1" else float(np.sum(np.diff(r) ** 2))


def estimate_angle(ink, method="m1", step=0.25):
    """Satır profili ölçütünü en çoklayan döndürme açısı (derece; ndi.rotate işaretiyle). m1 = profil varyansı (geom2.deskew ile aynı), m2 = profil gradyan enerjisi."""
    small = ink[::4, ::4].astype(float)
    mx = DS_MAX[method]
    best, best_s = 0.0, -1.0
    for ang in np.arange(-mx, mx + 1e-9, step):
        s = _score(small, ang, method)
        if s > best_s:
            best, best_s = float(ang), s
    return best


def apply_rotation(ink, ang):
    return ndi.rotate(ink.astype(float), ang, reshape=False, order=1) > 0.5


def deskew(ink, method="m1"):
    a = estimate_angle(ink, method)
    return apply_rotation(ink, a), a


# ----------------------------------------------------------------------------- dönme varyantları (u2r ile aynı bozulma, yalnız açı değişir)
ANGLES = [-5.0, -2.5, -1.0, 1.0, 2.5, 5.0]
RAW_BIG = [f"rot{a:+g}_raw" for a in (-5.0, -2.5, 2.5, 5.0)]
RAW_SMALL = [f"rot{a:+g}_raw" for a in (-1.0, 1.0)]


def rotate_degrade(img_L, angle_deg, seed):
    from skimage import transform as T
    from skimage.filters import gaussian
    rng = np.random.default_rng(seed)
    a = np.asarray(img_L, float) / 255.0
    H, W = a.shape
    aff = T.AffineTransform(rotation=np.radians(angle_deg), translation=(8, -4)).params
    a = T.warp(a, T.ProjectiveTransform(matrix=aff).inverse, order=1, cval=1.0, output_shape=(H, W))
    a = gaussian(a, 0.8) + rng.normal(0, 0.04, a.shape)
    return geom2._otsu(a)


def oracle_perspective(ink):
    """u2'nin bilinen homografisinin tersi (üst sınır; gerçek hatta köşe işaretlerinden kestirilir)."""
    from skimage import transform as T
    H, W = ink.shape
    aff = T.AffineTransform(rotation=np.radians(-2.5), translation=(8, -4)).params
    proj = np.eye(3); proj[2, 0] = 4e-5; proj[2, 1] = 2e-5
    out = T.warp(ink.astype(float), T.ProjectiveTransform(matrix=proj @ aff), order=1, cval=0.0, output_shape=(H, W))
    return out > 0.5


def new_variants(base_img):
    """Faz 3 yeni varyantları: {ad: (ink, ppu, açı | nan)}. base_img: özgün render (L)."""
    out = {}
    ppu = 4.0
    base_ink = np.asarray(base_img) < 128
    for k, a in enumerate(ANGLES):
        ink = rotate_degrade(base_img, a, seed=3000 + k)
        name = f"rot{a:+g}"
        out[f"{name}_raw"] = (ink, ppu, np.nan)
        for m in ("m1", "m2"):
            d, ang = deskew(ink, m)
            out[f"{name}_{m}"] = (d, ppu, ang)
    for m in ("m1", "m2"):
        d, ang = deskew(base_ink, m)
        out[f"orig_{m}"] = (d, ppu, ang)
    # zarar testi: dönmemiş ama bozulmuş görüntülere düzeltme
    for kind, seed in (("u1_soft_blur", 1000), ("u4_lowres", 1003)):
        ink, p = geom2.degrade(base_img, kind, seed=seed)
        d, ang = deskew(ink, "m1")
        out[f"{kind[:2]}_m1"] = (d, p, ang)
    ink2, _ = geom2.degrade(base_img, "u2_perspective", seed=1001)
    out["u2o_oracle"] = (oracle_perspective(ink2), ppu, np.nan)
    return out


NEW_NAMES = [f"rot{a:+g}_{s}" for a in ANGLES for s in ("raw", "m1", "m2")] + ["orig_m1", "orig_m2", "u1_m1", "u4_m1", "u2o_oracle"]
NEW_RAW_ONLY_OK = True

# ----------------------------------------------------------------------------- düzeltmeler: yerel yoğunluk özellikleri (kalem kalınlığına göreli pencere)
EXTRA_FEATS = ["dens_p99", "dens_hi_frac", "dens_hi_regions", "dens_max_region_rel", "ink_overlap_proxy"]


def extra_features(ink, ppu=4.0):
    ink = geom2._resample(ink, ppu)
    if int(ink.sum()) < 50:
        return {k: np.nan for k in EXTRA_FEATS}
    sk = skeletonize(ink)
    edt = ndi.distance_transform_edt(ink)
    r = float(np.median(edt[sk])) if sk.any() else 1.0
    w = max(8, int(round(8 * r)))
    dens = ndi.uniform_filter(ink.astype(np.float32), size=w)
    dv = dens[ink]
    hi = (dens > 0.5) & ink
    lab, n = ndi.label(hi, structure=np.ones((3, 3)))
    sizes = np.bincount(lab.ravel())[1:] if n else np.array([])
    big = sizes[sizes >= w * w] if n else sizes
    return dict(dens_p99=float(np.percentile(dv, 99)), dens_hi_frac=float((dv > 0.5).mean()), dens_hi_regions=float(len(big)),
                dens_max_region_rel=float(sizes.max() / (w * w)) if len(sizes) else 0.0, ink_overlap_proxy=float(ink.sum() / max(1.0, sk.sum() * 2 * r)))


# ----------------------------------------------------------------------------- dinamik özellikler (öğretmen tavanı)
DYN_FEATS = ["dyn_duration_s", "dyn_air_frac", "dyn_n_strokes", "dyn_n_pauses", "dyn_speed_med", "dyn_speed_cv", "dyn_niv_per_stroke", "dyn_log_njerk", "dyn_press_mean",
             "dyn_press_sd", "dyn_press_cv", "dyn_alt_mean", "dyn_alt_sd", "dyn_path_per_s", "dyn_stroke_dur_med", "dyn_short_stroke_share", "dyn_retrace_share", "dyn_zigzag_share"]


def _strokes_idx(df, max_gap_s=0.05, max_jump_mm=10.0):
    """render.split_strokes ile aynı bölme kuralı; döner: yüzey noktalarının vuruş numaraları ve maske."""
    on = df["pen"].values == 1
    t, x, y = df["t"].values, df["x"].values, df["y"].values
    prev_on = np.r_[False, on[:-1]]
    dt = np.r_[0.0, np.diff(t)]
    jump = np.r_[0.0, np.hypot(np.diff(x), np.diff(y))]
    new = on & (~prev_on | (dt > max_gap_s) | (jump > max_jump_mm))
    return np.cumsum(new)[on], on


def dynamic_features(path):
    df = read_svc(path)
    ids, on = _strokes_idx(df)
    out = {k: np.nan for k in DYN_FEATS}
    if on.sum() < 20:
        return out
    t, x, y = df.t.values, df.x.values, df.y.values
    tt, xx, yy = t[on], x[on], y[on]
    pr, al = df.pressure.values[on], df.altitude.values[on]
    dur = float(t[-1] - t[0])
    first = np.r_[0, np.flatnonzero(np.diff(ids)) + 1]; last = np.r_[first[1:] - 1, len(ids) - 1]
    ns = len(first)
    dtm = np.diff(t); dt_on = dtm[on[:-1] & on[1:]] if len(dtm) else np.array([])
    on_time = float(dt_on[dt_on < 0.05].sum()) if len(dt_on) else 0.0
    gaps = tt[first[1:]] - tt[last[:-1]] if ns > 1 else np.array([])
    seg = np.hypot(np.diff(xx), np.diff(yy)); sdt = np.diff(tt)
    same = np.diff(ids) == 0
    ok = same & (sdt > 0)
    sp = seg[ok] / sdt[ok]
    total_path = float(seg[same].sum())
    nivs, njs, durs, zig = [], [], [], 0
    for a, b in zip(first, last):
        n = b - a + 1
        durs.append(float(tt[b] - tt[a]))
        if n < 10:
            continue
        px, py, pt = xx[a:b + 1], yy[a:b + 1], tt[a:b + 1]
        k = np.ones(5) / 5
        sx, sy = np.convolve(px, k, "valid"), np.convolve(py, k, "valid")
        st = pt[2:-2]
        if len(st) < 6 or st[-1] - st[0] <= 0:
            continue
        v = np.hypot(np.diff(sx), np.diff(sy)) / np.maximum(np.diff(st), 1e-3)
        nivs.append(int(((np.diff(v)[1:] * np.diff(v)[:-1]) < 0).sum()))
        T_ = float(st[-1] - st[0]); L = float(np.hypot(np.diff(sx), np.diff(sy)).sum())
        if L > 0.5:
            vx = np.diff(sx) / np.maximum(np.diff(st), 1e-3); vy = np.diff(sy) / np.maximum(np.diff(st), 1e-3)
            jx = np.diff(vx, 2) if len(vx) > 3 else np.array([0.0]); jy = np.diff(vy, 2) if len(vy) > 3 else np.array([0.0])
            dtt = max(float(np.mean(np.diff(st))), 1e-3)
            jerk2 = float(np.sum(((jx / dtt ** 2) ** 2 + (jy / dtt ** 2) ** 2)) * dtt)
            njs.append(np.log10(max(jerk2 * T_ ** 5 / L ** 2, 1e-9)))
        d = np.c_[np.diff(sx), np.diff(sy)]; nrm = np.linalg.norm(d, axis=1); m = nrm > 1e-6
        d = d[m] / nrm[m, None]
        if len(d) > 8:
            c = (d[3:] * d[:-3]).sum(1)
            if (c < -0.5).sum() >= 3:
                zig += 1
    # geri-izleme: nokta, ≥ 2 vuruş önce ziyaret edilmiş 0,6 mm hücrede
    visited, retrace = {}, 0
    cx, cy = np.floor(xx / 0.6).astype(int), np.floor(yy / 0.6).astype(int)
    for i in range(len(xx)):
        key = (cx[i], cy[i]); s = ids[i]
        v = visited.get(key)
        if v is not None and v <= s - 2:
            retrace += 1
        visited[key] = s if v is None else max(v, s)
    out.update(dyn_duration_s=dur, dyn_air_frac=float(1 - on_time / dur) if dur > 0 else np.nan, dyn_n_strokes=float(ns), dyn_n_pauses=float((gaps > 0.5).sum()),
               dyn_speed_med=float(np.median(sp)) if len(sp) else np.nan, dyn_speed_cv=float(sp.std() / sp.mean()) if len(sp) and sp.mean() > 0 else np.nan,
               dyn_niv_per_stroke=float(np.median(nivs)) if nivs else np.nan, dyn_log_njerk=float(np.median(njs)) if njs else np.nan,
               dyn_press_mean=float(pr.mean()), dyn_press_sd=float(pr.std()), dyn_press_cv=float(pr.std() / pr.mean()) if pr.mean() > 0 else np.nan,
               dyn_alt_mean=float(al.mean()), dyn_alt_sd=float(al.std()), dyn_path_per_s=total_path / dur if dur > 0 else np.nan,
               dyn_stroke_dur_med=float(np.median(durs)), dyn_short_stroke_share=float(np.mean((last - first + 1) < 20)),
               dyn_retrace_share=retrace / len(xx), dyn_zigzag_share=zig / ns)
    return out
