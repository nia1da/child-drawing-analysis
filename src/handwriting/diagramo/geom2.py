"""Faz 2a: kalınlık ve çözünürlükten bağımsızlaştırılmış özellikler (v2) ve foto benzeri bozulma varyantları.

Yöntem (plan §5 Faz 2a): giriş mürekkep maskesi → hedef çözünürlüğe (4 px/tb) yeniden örnekle → iskelet → sabit kalınlıkta (3 px) yeniden çiz ("kanonik" görüntü) →
v1 özellikleri (geom.features_from_ink) kanonik görüntü üzerinde. Kalınlığa bağlı karalama/leke özellikleri (`thick_frac`, `blob_frac`, `largest_blob_tb2`) yerine
**kalem kalınlığına göreli** karşılıkları (özgün maskeden; eşikler medyan iskelet-kenar mesafesinin katı) kullanılır; mutlak mürekkep alanı özellikleri atılır.
Ölçeksiz alt küme (`SCALE_FREE`): fiziksel ölçek (tb) bilinmeden de tanımlı oranlar/açılar/sayımlar; fotoğrafa aktarılabilir yol için birincil küme.
Tuzak: iskelet, birbirine çok yakın çizgileri/küçük halkaları birleştirir (kalın kalemde); bu özellikleri yine de kalınlığa göre kararlı kılmak yerine ölçüp raporlarız.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import disk, skeletonize

from .geom import features_from_ink

TARGET_PPU = 4.0
CANON_RADIUS = 1          # 3 px kalınlık (disk(1) ile genişletme)
REL_THICK = 1.75          # v1: kenar mesafesi ≥ 3,5 (3 px kalemde medyan ≈ 2) → 1,75 x medyan
REL_BLOB = 2.0            # v1: disk(4) → 2 x medyan

V1_DROP = {"thick_frac", "blob_frac", "largest_blob_tb2", "ink_area_tb2", "ink_per_line_tb2"}   # kalınlığa bağlı: v2'de göreli karşılıkları var
V2_ADD = ["thick_rel_frac", "blob_rel_frac", "largest_blob_rel_xh2", "skel_per_line_tb"]

# Ölçeksiz (fiziksel ölçek ve tuval konumu gerektirmeyen) özellikler: oranlar, açılar, sayımlar, paylar
SCALE_FREE = ["xh_over_pitch", "xh_cv_lines", "comp_h_iqr_ratio", "comp_h_over_xh", "slope_med_deg", "slope_abs_med_deg", "slope_sd_deg", "wobble_over_xh", "pitch_cv",
              "left_edge_sd_over_xh", "right_edge_sd_over_width", "line_len_cv", "gap_med_over_xh", "gap_cv", "wide_gap_share", "tall_comp_frac", "stray_ink_frac",
              "valley_ink_frac", "junction_density", "n_lines", "n_comps", "thick_rel_frac", "blob_rel_frac", "largest_blob_rel_xh2"]


def _resample(ink, ppu):
    if abs(ppu - TARGET_PPU) < 1e-6:
        return ink
    s = TARGET_PPU / ppu
    im = Image.fromarray((ink * 255).astype(np.uint8))
    im = im.resize((max(1, int(round(ink.shape[1] * s))), max(1, int(round(ink.shape[0] * s)))), Image.BOX if s < 1 else Image.BILINEAR)
    return np.asarray(im) > (255 * 0.35)


def features_v2(ink, ppu=TARGET_PPU, canvas=True):
    """Döner: v2 özellik sözlüğü (+ tanı alanları `pen_px`, `pen_tb`: kalem kalınlığı tahmini)."""
    ink = _resample(ink, ppu)
    if int(ink.sum()) < 50:
        return dict(ok=False)
    sk = skeletonize(ink)
    edt = ndi.distance_transform_edt(ink)
    r_med = float(np.median(edt[sk])) if sk.any() else 1.0
    canon = ndi.binary_dilation(sk, structure=disk(CANON_RADIUS))
    f = features_from_ink(canon, TARGET_PPU, canvas)
    if not f.get("ok", True) and "xh_tb" not in f:
        return f
    f = {k: v for k, v in f.items() if k not in V1_DROP}
    # kalem kalınlığına göreli karalama/leke özellikleri (özgün maske)
    total = ink.sum()
    f["thick_rel_frac"] = float((edt[ink] >= REL_THICK * r_med).mean())
    rad = max(2, int(round(REL_BLOB * r_med)))
    op = ndi.binary_opening(ink, structure=disk(rad))
    f["blob_rel_frac"] = float(op.sum() / total)
    labo, no = ndi.label(op, structure=np.ones((3, 3)))
    big = float(np.bincount(labo.ravel())[1:].max() / TARGET_PPU ** 2) if no else 0.0
    xh = f.get("xh_tb", np.nan)
    f["largest_blob_rel_xh2"] = big / xh ** 2 if xh == xh and xh > 0 else np.nan
    f["skel_per_line_tb"] = f.get("skel_len_tb", np.nan) / max(f.get("n_lines", 1), 1)
    f["pen_px"] = 2 * r_med; f["pen_tb"] = 2 * r_med / TARGET_PPU
    return f


# ----------------------------------------------------------------------------- render varyantları
# (ad, ppu, line_px): eğitim artırma ailesi = ince/orijinal/orta/kalın + düşük ve orta-yüksek çözünürlük; (6, 4) çözünürlükte *dışa* uzanım
STD_VARIANTS = {"s_p4_l2": (4.0, 2), "s_p4_l3": (4.0, 3), "s_p4_l4": (4.0, 4), "s_p4_l5": (4.0, 5), "s_p3_l2": (3.0, 2), "s_p5_l3": (5.0, 3), "s_p6_l4": (6.0, 4)}
TRAIN_AUG = ["s_p4_l2", "s_p4_l3", "s_p4_l4", "s_p4_l5", "s_p3_l2", "s_p5_l3"]
ORIGINAL = "s_p4_l3"
EVAL_SEEN = ["s_p4_l2", "s_p4_l5", "s_p3_l2"]
EVAL_EXTRAP = ["s_p6_l4"]
UNSEEN = ["u1_soft_blur", "u2_perspective", "u3_uneven_light", "u4_lowres"]      # eğitimde HİÇ görülmeyen bozulma aileleri (foto benzeri); gerçek foto yerine geçmez
# Ek (2026-11-30, model sonuçlarına bakmadan): u3 yerel eşikleme sonrası temizlik yapılmayınca maske gürültü lekeleriyle doluyor (iskelet uzunluğu ρ = -0,89); gerçek bir foto hattı lekeleri temizler.
UNSEEN_EXTRA = ["u3b_uneven_light_clean"]
# Keşifsel (ön-kayıtlı değil; foto hattında dönme düzeltmesi ne kadar kurtarıyor): yalnız dönme, ve u2 + dönme düzeltmesi
EXPLORATORY = ["u2r_rotation_only", "u2d_perspective_deskewed"]
UNSEEN_CLEAN = ["u1_soft_blur", "u2_perspective", "u3b_uneven_light_clean", "u4_lowres"]


def _otsu(a):
    from skimage.filters import threshold_otsu
    return a < threshold_otsu(a)


def deskew(ink, max_deg=6.0, step=0.25):
    """Satır eğimini düzelt: yatay mürekkep profilinin varyansını en çoklayan açı (küçük ölçekte aranır), sonra tam çözünürlükte döndürülür. Perspektif (keystone) düzelmez."""
    small = ink[::4, ::4].astype(float)
    best, best_s = 0.0, -1.0
    for ang in np.arange(-max_deg, max_deg + 1e-9, step):
        r = ndi.rotate(small, ang, reshape=False, order=1)
        sc = float(np.var(r.sum(1)))
        if sc > best_s:
            best, best_s = float(ang), sc
    return ndi.rotate(ink.astype(float), best, reshape=False, order=1) > 0.5


def degrade(img_L, kind, seed=0):
    """Gri (L) render → (ink, ppu_etkin). Foto benzeri bozulmalar: yumuşak kenar + gürültü, perspektif/dönme, düzensiz aydınlatma, düşük çözünürlük. Kâğıt dokusu/çizgisi YOK."""
    from skimage import transform as T
    from skimage.filters import gaussian, threshold_local
    rng = np.random.default_rng(seed)
    a = np.asarray(img_L, float) / 255.0
    ppu = 4.0
    if kind == "u1_soft_blur":
        a = gaussian(a, 1.4) + rng.normal(0, 0.03, a.shape)
        return _otsu(a), ppu
    if kind == "u2r_rotation_only":
        H, W = a.shape
        aff = T.AffineTransform(rotation=np.radians(-2.5), translation=(8, -4)).params
        a = T.warp(a, T.ProjectiveTransform(matrix=aff).inverse, order=1, cval=1.0, output_shape=(H, W))
        a = gaussian(a, 0.8) + rng.normal(0, 0.04, a.shape)
        return _otsu(a), ppu
    if kind == "u2d_perspective_deskewed":
        ink, ppu2 = degrade(img_L, "u2_perspective", seed)
        return deskew(ink), ppu2
    if kind == "u2_perspective":
        H, W = a.shape
        aff = T.AffineTransform(rotation=np.radians(-2.5), translation=(8, -4)).params
        proj = np.eye(3); proj[2, 0] = 4e-5; proj[2, 1] = 2e-5            # hafif keystone
        a = T.warp(a, T.ProjectiveTransform(matrix=proj @ aff).inverse, order=1, cval=1.0, output_shape=(H, W))
        a = gaussian(a, 0.8) + rng.normal(0, 0.04, a.shape)
        return _otsu(a), ppu
    if kind in ("u3_uneven_light", "u3b_uneven_light_clean"):
        H, W = a.shape
        yy, xx = np.mgrid[0:H, 0:W]
        light = 0.62 + 0.38 * (xx / W) * 0.8 + 0.2 * (1 - yy / H)
        a = gaussian(a * light, 0.7) + rng.normal(0, 0.05, a.shape)
        ink = a < threshold_local(a, 61, offset=0.04)
        if kind == "u3b_uneven_light_clean":
            from skimage.morphology import remove_small_objects
            ink = remove_small_objects(ndi.median_filter(ink, size=3), min_size=25)
        return ink, ppu
    if kind == "u4_lowres":
        s = 0.6
        im = Image.fromarray((a * 255).astype(np.uint8)).resize((int(a.shape[1] * s), int(a.shape[0] * s)), Image.BOX)
        b = gaussian(np.asarray(im, float) / 255.0, 0.6) + rng.normal(0, 0.03, (im.size[1], im.size[0]))
        return _otsu(b), ppu * s
    raise ValueError(kind)


def record_variants(path, only=None):
    """Bir SVC kaydı için bütün varyantların mürekkep maskeleri: {ad: (ink, ppu)}. `canvas='tablet'` (tablet etkin alanının tamamı)."""
    from .io import read_svc
    from .render import render_strokes, split_strokes
    st = split_strokes(read_svc(path))
    out = {}
    for name, (ppu, lp) in STD_VARIANTS.items():
        if only and name not in only:
            continue
        img = render_strokes(st, px_per_mm=ppu, line_px=lp, canvas="tablet").image
        out[name] = (np.asarray(img) < 128, ppu)
    base_img = render_strokes(st, px_per_mm=4.0, line_px=3, canvas="tablet").image
    for k, u in enumerate(UNSEEN + UNSEEN_EXTRA + EXPLORATORY):
        if only and u not in only:
            continue
        out[u] = degrade(base_img, u, seed=1000 + k)
    return out
