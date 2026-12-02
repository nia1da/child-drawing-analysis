"""DiaGraMo Faz 5: yeni geometrik özellik blokları (pilot; statik görüntüden, 4 px/mm özgün render). Ön-kayıt: docs/plan_diagramo_faz5.md §C.

Bloklar (hepsi ölçeksiz: x-yüksekliği, satır aralığı ya da kalem yarıçapına göreli; kalınlığa dayanıklı olacak şekilde iskelet/EDT tabanlı):
  B1 harf biçimi    : halka (kapalı delik) sayısı/boyutu, uç noktası yoğunluğu, bileşen sıkılığı (solidity), kıvrımlılık, yarıçap CV, harf eğimi dağılımı
  B2 düzeltmeler    : kalın çakışma payı, mikro delikler (çapraz tarama), çok kavşaklı bileşen payı, çok ölçekli leke payı, uzun yatay çizgi (üstü çizme)
  B3 sayfa düzeni   : satır başı/sonu eğilimi, satır uzunluğu eğilimi, boşluk dağılımı yüksek momentleri, mürekkep ağırlık merkezi
  B4 satır özetleri : satır başına ölçülerin en kötü/p90/ilk-son özetleri
"""
import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from scipy import stats as sps
from skimage.measure import regionprops
from skimage.morphology import disk, skeletonize

from . import geom

B1 = ["b1_loops_per_comp", "b1_hole_area_med", "b1_endpoint_density", "b1_solidity_med", "b1_solidity_iqr", "b1_tortuosity_med", "b1_tortuosity_iqr", "b1_rad_cv", "b1_slant_med", "b1_slant_sd",
      "b1_vert_share"]
B2 = ["b2_thick_skel_frac", "b2_micro_holes", "b2_multi_junction_comp_frac", "b2_blob_s1", "b2_blob_s2", "b2_max_hrun_over_xh", "b2_n_long_hruns"]
B3 = ["b3_x0_trend", "b3_x1_trend", "b3_len_trend", "b3_gap_p90", "b3_gap_skew", "b3_gap_kurt", "b3_cx_frac", "b3_cy_frac"]
B4 = ["b4_slope_abs_max", "b4_wobble_p90_over_xh", "b4_xh_max_over_med", "b4_inkdens_cv", "b4_inkdens_max_over_med", "b4_first_xh_ratio", "b4_last_xh_ratio", "b4_last_len_ratio"]
BLOCKS = {"B1": B1, "B2": B2, "B3": B3, "B4": B4}
ALL = B1 + B2 + B3 + B4


def _trend(y):
    y = np.asarray(y, float)
    if len(y) < 3 or not np.isfinite(y).all():
        return np.nan
    return float(sps.linregress(np.arange(len(y)), y).slope)


def block_features(ink, ppu=4.0):
    out = {k: np.nan for k in ALL}
    H, W = ink.shape
    if int(ink.sum()) < 200:
        return out
    prof = ink.sum(1).astype(float)
    pitch = geom.estimate_pitch(prof, ppu)
    peaks, bounds = geom.find_lines(prof, pitch)
    lm = geom.line_measures(ink, peaks, bounds, pitch, ppu)
    if len(lm) < 2:
        return out
    xh = float(lm.xh.median())                                             # px
    sk = skeletonize(ink)
    edt = ndi.distance_transform_edt(ink)
    r_med = float(np.median(edt[sk])) if sk.any() else 1.0
    sk_n = max(int(sk.sum()), 1)
    nb = ndi.convolve(sk.astype(np.uint8), np.ones((3, 3), np.uint8), mode="constant") - 1
    lab, n = ndi.label(ink, structure=np.ones((3, 3)))
    props = [p for p in regionprops(lab) if p.area >= geom.MIN_COMP_PX]
    n_c = max(len(props), 1)
    # ---- B1
    bg_lab, nbg = ndi.label(~ink)
    sizes = np.bincount(bg_lab.ravel())
    border = set(np.unique(np.r_[bg_lab[0], bg_lab[-1], bg_lab[:, 0], bg_lab[:, -1]]))
    holes = [sizes[i] for i in range(1, nbg + 1) if i not in border and sizes[i] >= 4]
    out["b1_loops_per_comp"] = len(holes) / n_c
    out["b1_hole_area_med"] = float(np.median(holes)) / xh ** 2 if holes else 0.0
    out["b1_endpoint_density"] = float(((nb == 1) & sk).sum() / sk_n)
    sol = np.array([p.solidity for p in props if p.area >= 30])
    if len(sol) > 4:
        out["b1_solidity_med"] = float(np.median(sol)); out["b1_solidity_iqr"] = float(np.percentile(sol, 75) - np.percentile(sol, 25))
    sk_lab = lab * sk
    tort = []
    for p in props:
        if p.area < 60:
            continue
        sl_ = p.slice
        s_len = int(sk[sl_].__and__(lab[sl_] == p.label).sum())
        ext = max(p.bbox[2] - p.bbox[0], p.bbox[3] - p.bbox[1])
        if ext > 0:
            tort.append(s_len / ext)
    if len(tort) > 4:
        out["b1_tortuosity_med"] = float(np.median(tort)); out["b1_tortuosity_iqr"] = float(np.percentile(tort, 75) - np.percentile(tort, 25))
    rr = edt[sk]
    out["b1_rad_cv"] = float(rr.std() / rr.mean()) if rr.mean() > 0 else np.nan
    g = ndi.gaussian_filter(ink.astype(float), 1.0)
    gy, gx = np.gradient(g)
    jxx, jyy, jxy = [ndi.gaussian_filter(v, 3) for v in (gx * gx, gy * gy, gx * gy)]
    th = 0.5 * np.arctan2(2 * jxy, jxx - jyy)                              # gradyan yönü; vuruş yönü = +90°
    stroke = np.degrees(th) + 90.0
    stroke = (stroke + 90.0) % 180.0 - 90.0                                 # (-90, 90]
    w = np.hypot(gx, gy)[sk]
    a = stroke[sk]
    near_v = np.abs(np.abs(a) - 90) < 35
    if near_v.sum() > 30:
        d = (np.abs(a[near_v]) - 90) * np.sign(a[near_v])                   # dikeyden sapma (işaretli)
        out["b1_slant_med"] = float(np.median(d)); out["b1_slant_sd"] = float(d.std())
    out["b1_vert_share"] = float((w[near_v].sum() / max(w.sum(), 1e-9))) if len(w) else np.nan
    # ---- B2
    out["b2_thick_skel_frac"] = float((rr > 1.5 * r_med).mean())
    micro = [s for s in holes if s < 3 * r_med ** 2 * np.pi]
    out["b2_micro_holes"] = len(micro) / (sk_n / ppu / 10.0)               # 10 tb iskelet başına
    junc = ((nb >= 3) & sk)
    cj = ndi.sum(junc, lab, range(1, n + 1)) if n else np.array([])
    out["b2_multi_junction_comp_frac"] = float((np.asarray(cj) >= 6).mean()) if len(cj) else 0.0
    total = ink.sum()
    for key, mult in (("b2_blob_s1", 1.5), ("b2_blob_s2", 2.5)):
        out[key] = float(ndi.binary_opening(ink, structure=disk(max(2, int(round(mult * r_med))))).sum() / total)
    runs = []
    for row in ink:
        if row.any():
            d = np.diff(np.r_[0, row.astype(np.int8), 0]); s_, e_ = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
            if len(s_):
                runs.append((e_ - s_).max())
    runs = np.array(runs)
    out["b2_max_hrun_over_xh"] = float(runs.max() / xh) if len(runs) else np.nan
    out["b2_n_long_hruns"] = float((runs > 3 * xh).sum() / max(len(lm), 1))
    # ---- B3
    out["b3_x0_trend"] = _trend(lm.x0.values) / xh
    out["b3_x1_trend"] = _trend(lm.x1.values) / xh
    ln = (lm.x1 - lm.x0).values.astype(float)
    out["b3_len_trend"] = _trend(ln) / max(np.median(ln), 1)
    cy = np.array([(p.bbox[0] + p.bbox[2]) / 2 for p in props]); bbx = np.array([[p.bbox[1], p.bbox[3]] for p in props])
    order = np.argsort(bbx[:, 0])
    gaps = []
    for k in range(len(lm)):
        top, bot = bounds[int(lm.line.iloc[k])], bounds[int(lm.line.iloc[k]) + 1]
        idx = [i for i in order if top <= cy[i] < bot]
        reach = None
        for i in idx:
            if reach is not None and bbx[i, 0] - reach > 0:
                gaps.append((bbx[i, 0] - reach) / xh)
            reach = bbx[i, 1] if reach is None else max(reach, bbx[i, 1])
    gaps = np.array(gaps)
    if len(gaps) > 8:
        out["b3_gap_p90"] = float(np.percentile(gaps, 90)); out["b3_gap_skew"] = float(sps.skew(gaps)); out["b3_gap_kurt"] = float(sps.kurtosis(gaps))
    yy, xx = np.nonzero(ink)
    out["b3_cx_frac"] = float(xx.mean() / W); out["b3_cy_frac"] = float(yy.mean() / H)
    # ---- B4
    if "slope_deg" in lm and lm.slope_deg.notna().sum() >= 2:
        out["b4_slope_abs_max"] = float(lm.slope_deg.abs().max())
        out["b4_wobble_p90_over_xh"] = float(np.nanpercentile(lm.wobble, 90) / xh) if lm.wobble.notna().sum() >= 2 else np.nan
    out["b4_xh_max_over_med"] = float(lm.xh.max() / xh)
    dens = lm.ink.values / np.maximum(ln, 1)
    out["b4_inkdens_cv"] = float(dens.std() / dens.mean()); out["b4_inkdens_max_over_med"] = float(dens.max() / np.median(dens))
    out["b4_first_xh_ratio"] = float(lm.xh.iloc[0] / xh); out["b4_last_xh_ratio"] = float(lm.xh.iloc[-1] / xh)
    out["b4_last_len_ratio"] = float(ln[-1] / max(np.median(ln), 1))
    return out


def _job(args):
    path, image = args
    from . import geom2
    from .io import SVC_DIR
    ink, ppu = geom2.record_variants(SVC_DIR / path, only={geom2.ORIGINAL})[geom2.ORIGINAL]
    try:
        f = block_features(ink, ppu)
    except Exception as e:  # noqa: BLE001
        f = {k: np.nan for k in ALL}; f["error"] = str(e)[:60]
    f["image"] = image
    return f


def extract(workers=4):
    import time
    from concurrent.futures import ProcessPoolExecutor

    from . import phase1 as P1
    from .io import OUT, out_path
    dv, _, _ = P1.load_inputs()
    assert not (dv.bolum == "test").any()
    t0 = time.time(); rows = []
    with ProcessPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(_job, list(zip(dv.path, dv.image)), chunksize=4)):
            rows.append(r)
            if i % 50 == 0:
                print(i, f"{time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out_path("phase5/block_features.csv"), index=False, encoding="utf-8", lineterminator="\n")
    print("bitti", df.shape, f"{time.time() - t0:.0f}s", "boş oranı:", df[ALL].isna().mean().round(3).max())




# ----------------------------------------------------------------------------- B5: yüksek çözünürlük (8 px/tb) ve satır/bölge özetleri
B5_HR = ["b5hr_" + k[3:] for k in B1]
B5_LINE = [f"b5l_{m}_{s}" for m in ("loops", "endpt", "solid", "tort") for s in ("mean", "max", "min", "sd")]
B5 = B5_HR + B5_LINE
BLOCKS["B5"] = B5
HR_PPU, HR_LINE_PX = 8.0, 6


def block_b5(ink, ppu=HR_PPU):
    """8 px/tb render (kalem kalınlığı 4 px/tb'dekiyle aynı mm): (a) B1 özellikleri yüksek çözünürlükte, (b) B1'in dört ölçüsünün satır bazında dağılımı (ortalama/en büyük/en küçük/sd)."""
    out = {k: np.nan for k in B5}
    if int(ink.sum()) < 800:
        return out
    b1 = block_features(ink, ppu)
    for k in B1:
        out["b5hr_" + k[3:]] = b1[k]
    prof = ink.sum(1).astype(float)
    pitch = geom.estimate_pitch(prof, ppu)
    peaks, bounds = geom.find_lines(prof, pitch)
    lab, n = ndi.label(ink, structure=np.ones((3, 3)))
    props = [p for p in regionprops(lab) if p.area >= 4 * geom.MIN_COMP_PX]
    if len(props) < 8 or len(peaks) < 2:
        return out
    sk = skeletonize(ink)
    nb = ndi.convolve(sk.astype(np.uint8), np.ones((3, 3), np.uint8), mode="constant") - 1
    ends = (nb == 1) & sk
    bg_lab, nbg = ndi.label(~ink)
    border = set(np.unique(np.r_[bg_lab[0], bg_lab[-1], bg_lab[:, 0], bg_lab[:, -1]]))
    cy = np.array([(p.bbox[0] + p.bbox[2]) / 2 for p in props])
    per = {"loops": [], "endpt": [], "solid": [], "tort": []}
    for k in range(len(bounds) - 1):
        top, bot = bounds[k], bounds[k + 1]
        idx = [i for i in range(len(props)) if top <= cy[i] < bot]
        if len(idx) < 4:
            continue
        loops, sols, tort, sk_n, e_n = 0, [], [], 0, 0
        for i in idx:
            p = props[i]; sl = p.slice; m = lab[sl] == p.label
            sub = bg_lab[sl]; hs = np.unique(sub[(~m)]) if (~m).any() else []
            loops += sum(1 for h in hs if h not in border and h > 0 and (sub == h).sum() >= 4 and not (np.any(sub[0] == h) or np.any(sub[-1] == h) or np.any(sub[:, 0] == h) or np.any(sub[:, -1] == h)))
            sols.append(p.solidity)
            s_len = int((sk[sl] & m).sum()); sk_n += s_len; e_n += int((ends[sl] & m).sum())
            ext = max(p.bbox[2] - p.bbox[0], p.bbox[3] - p.bbox[1])
            if ext > 0:
                tort.append(s_len / ext)
        per["loops"].append(loops / len(idx)); per["endpt"].append(e_n / max(sk_n, 1)); per["solid"].append(float(np.median(sols))); per["tort"].append(float(np.median(tort)) if tort else np.nan)
    if len(per["loops"]) >= 2:
        for m, v in per.items():
            v = np.asarray(v, float)
            out[f"b5l_{m}_mean"] = float(np.nanmean(v)); out[f"b5l_{m}_max"] = float(np.nanmax(v)); out[f"b5l_{m}_min"] = float(np.nanmin(v)); out[f"b5l_{m}_sd"] = float(np.nanstd(v))
    return out


def _job5(args):
    path, image = args
    from .io import SVC_DIR
    from .render import render_strokes, split_strokes
    from .io import read_svc
    st = split_strokes(read_svc(SVC_DIR / path))
    ink = np.asarray(render_strokes(st, px_per_mm=HR_PPU, line_px=HR_LINE_PX, canvas="tablet").image) < 128
    try:
        f = block_b5(ink, HR_PPU)
    except Exception as e:  # noqa: BLE001
        f = {k: np.nan for k in B5}; f["error"] = str(e)[:60]
    f["image"] = image
    return f


def extract_b5(workers=4):
    import time
    from concurrent.futures import ProcessPoolExecutor

    from . import phase1 as P1
    from .io import out_path
    dv, _, _ = P1.load_inputs()
    assert not (dv.bolum == "test").any()
    t0 = time.time(); rows = []
    with ProcessPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(_job5, list(zip(dv.path, dv.image)), chunksize=4)):
            rows.append(r)
            if i % 50 == 0:
                print(i, f"{time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out_path("phase5/block_features_b5.csv"), index=False, encoding="utf-8", lineterminator="\n")
    print("bitti", df.shape, f"{time.time() - t0:.0f}s", "boş oranı:", df[B5].isna().mean().round(3).max())


def _job_aug(args):
    path, image = args
    from . import geom2
    from .io import SVC_DIR
    vs = [v for v in geom2.TRAIN_AUG if v != geom2.ORIGINAL]
    rows = []
    for v, (ink, ppu) in geom2.record_variants(SVC_DIR / path, only=set(vs)).items():
        try:
            f = block_features(ink, ppu)
        except Exception as e:  # noqa: BLE001
            f = {k: np.nan for k in ALL}; f["error"] = str(e)[:60]
        f["image"] = image; f["variant"] = v; rows.append(f)
    return rows


def extract_aug(workers=4):
    """Ölçeksiz kol (S2s) için B1–B4'ü eğitim artırma render'larında da çıkarır (özgün render block_features.csv'de)."""
    import time
    from concurrent.futures import ProcessPoolExecutor

    from . import phase1 as P1
    from .io import out_path
    dv, _, _ = P1.load_inputs()
    assert not (dv.bolum == "test").any()
    t0 = time.time(); rows = []
    with ProcessPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(_job_aug, list(zip(dv.path, dv.image)), chunksize=4)):
            rows.extend(r)
            if i % 50 == 0:
                print(i, f"{time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out_path("phase5/block_features_aug.csv"), index=False, encoding="utf-8", lineterminator="\n")
    print("bitti", df.shape, f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    import sys
    import warnings
    warnings.filterwarnings("ignore")
    {"b5": extract_b5, "aug": extract_aug}.get(sys.argv[1] if len(sys.argv) > 1 else "", extract)()
