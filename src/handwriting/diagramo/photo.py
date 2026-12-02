"""DiaGraMo Faz 4: fotoğraftan mürekkep maskesi (köşe işaretli basım sayfası için) ve sentetik fotoğraf simülatörü.

Hat: gri -> köşe işaretleri (dört katı kare; sol-üst büyük) -> homografi ile sayfayı mm ölçeğinde düzelt (4 px/mm) -> tuval kırp -> aydınlatma düzeltmeli eşikleme -> temizlik.
Üç **geometri modu** (aynı sonraki adımlarla karşılaştırılır):
  A  "marker"      işaret homografisi (dönme + perspektif + ölçek kâğıt çerçevesinden); profil tabanlı dönme düzeltmesi UYGULANMAZ
  B  "marker_m1"   A + profil varyansı dönme düzeltmesi (geom3.deskew m1)
  C  "bbox_m1"     işaretlerin yalnız sınır kutusuna ölçekleme (dönme/perspektif düzeltilmez) + m1 (kâğıt çerçevesi bilinmeyen yola yakın)
Doğal yazı eğimi: A kâğıt çerçevesini referans alır, satır eğimi korunur; B/C profil ölçütünün doğal eğimle kamera dönmesini ayıramadığı durumda eğimi siler (ölçülür).
Gerçek fotoğrafla doğrulanmadı; simülatör yalnız hattın çalıştığını sınar.
"""
import io

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from . import geom3, sheet

PPU = 4.0
MODES = ("marker", "marker_m1", "bbox_m1")


def load_gray(src, max_side=None):
    """Dosya yolu / PIL / dizi -> float32 gri [0,1] (EXIF yönü uygulanır). max_side: uzun kenarı sınırla (BOX)."""
    from PIL import ImageOps
    im = src if isinstance(src, Image.Image) else Image.open(src)
    im = ImageOps.exif_transpose(im).convert("L")
    if max_side and max(im.size) > max_side:
        s = max_side / max(im.size)
        im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.BOX)
    return np.asarray(im, np.float32) / 255.0


# ----------------------------------------------------------------------------- homografi
def homography(src, dst):
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    H = np.linalg.svd(np.asarray(A, float))[2][-1].reshape(3, 3)
    return H / H[2, 2]


def apply_h(H, pts):
    p = np.c_[np.asarray(pts, float), np.ones(len(pts))] @ H.T
    return p[:, :2] / p[:, 2:3]


# ----------------------------------------------------------------------------- işaret bulma
def find_markers(gray, det_side=1600):
    """Dört köşe işaretini bul. Döner: dict(ok, pts (TL,TR,BR,BL; fotoğraf pikseli), tl_ok, areas, neden)."""
    from skimage.filters import threshold_local
    from skimage.measure import label, regionprops
    h0, w0 = gray.shape
    f = min(1.0, det_side / max(h0, w0))
    g = np.asarray(Image.fromarray((gray * 255).astype(np.uint8)).resize((max(1, int(w0 * f)), max(1, int(h0 * f))), Image.BOX), np.float32) / 255.0
    H, W = g.shape
    p90 = float(np.percentile(g, 90))
    dark = (g < threshold_local(g, 151, offset=0.06)) & (g < 0.55 * max(p90, 0.2))
    lab = label(dark, connectivity=2)
    area = np.bincount(lab.ravel())
    cand = []
    for r in regionprops(lab):
        a = r.area
        if not (0.00012 * H * W <= a <= 0.02 * H * W):
            continue
        hh, ww = r.bbox[2] - r.bbox[0], r.bbox[3] - r.bbox[1]
        if not (0.5 <= hh / ww <= 2.0) or a / (hh * ww) < 0.6 or r.solidity < 0.9:
            continue
        cy, cx = r.centroid
        cand.append((cx, cy, a))
    out = dict(ok=False, pts=None, tl_ok=False, areas=None, neden="")
    if len(cand) < 4:
        out["neden"] = f"aday kare {len(cand)} < 4"; return out
    chosen = []
    for qx in (0, 1):
        for qy in (0, 1):
            cx0, cy0 = qx * W, qy * H
            c = [c for c in cand if (c[0] > W / 2) == bool(qx) and (c[1] > H / 2) == bool(qy)]
            if not c:
                out["neden"] = "bir köşede aday yok"; return out
            chosen.append(min(c, key=lambda c: np.hypot(c[0] - cx0, c[1] - cy0)))
    P = np.array([[c[0], c[1]] for c in chosen]) / f
    A = np.array([c[2] for c in chosen])
    ctr = P.mean(0)
    ang = np.arctan2(P[:, 1] - ctr[1], P[:, 0] - ctr[0])
    tl = int(np.argmax(A))
    others = np.sort(A)[:-1]
    tl_ok = bool(A[tl] / np.median(others) > 1.25)
    if not tl_ok:                                           # büyüklük ayırt edilemedi: görüntüde sol-üstteki
        tl = int(np.argmin(P[:, 0] + P[:, 1]))
    order = np.argsort((ang - ang[tl]) % (2 * np.pi))       # TL'den saat yönü: TR, BR, BL
    P = P[order]
    quad = 0.5 * abs(np.dot(P[:, 0], np.roll(P[:, 1], -1)) - np.dot(P[:, 1], np.roll(P[:, 0], -1)))
    if quad < 0.05 * h0 * w0:
        out["neden"] = "işaret dörtgeni çok küçük"; return out
    out.update(ok=True, pts=P, tl_ok=tl_ok, areas=A[order] / f ** 2, neden="")
    return out


def marker_homography(pts):
    mm = [sheet.MARKERS[k][0] for k in sheet.MARKER_ORDER]
    return homography(mm, pts)                               # mm -> foto pikseli


def bbox_homography(pts):
    """C modu: dönme/perspektif düzeltilmez; yalnız işaret merkezlerinin eksen hizalı sınır kutusu ölçeklenir."""
    x0, y0 = pts.min(0); x1, y1 = pts.max(0)
    box = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    mm = [sheet.MARKERS[k][0] for k in sheet.MARKER_ORDER]
    return homography(mm, box)


# ----------------------------------------------------------------------------- düzeltme
def rectify(gray, H_mm2px, pts, ppu=PPU):
    """Sayfayı ppu px/mm'de düzeltilmiş gri görüntü olarak üret. Döner (gri, foto px/mm)."""
    pxmm = float(np.hypot(*(pts[1] - pts[0]))) / (sheet.MARKERS["TR"][0][0] - sheet.MARKERS["TL"][0][0])
    r = pxmm / ppu
    g = ndi.gaussian_filter(gray, 0.5 * r) if r > 1.2 else gray                      # indirgemeden önce yumuşat
    Wp, Hp = int(round(sheet.PAGE_MM[0] * ppu)), int(round(sheet.PAGE_MM[1] * ppu))
    yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float64)
    P = np.stack([xx / ppu, yy / ppu, np.ones_like(xx)], -1) @ H_mm2px.T
    X, Y = P[..., 0] / P[..., 2], P[..., 1] / P[..., 2]
    out = ndi.map_coordinates(g, [Y, X], order=1, mode="constant", cval=1.0)
    return out.astype(np.float32), pxmm


def crop_canvas(page, ppu=PPU):
    x0, y0, w, h = sheet.canvas_box_px(ppu)
    return page[y0:y0 + h, x0:x0 + w]


def binarize(g):
    """Aydınlatma düzeltmeli eşikleme + temizlik. g: düzeltilmiş tuval grisi. Döner (ink bool, eşik)."""
    from skimage.filters import threshold_otsu
    from skimage.morphology import remove_small_objects
    bg = ndi.gaussian_filter(ndi.grey_closing(g, size=(11, 11)), 8)
    n = np.clip(g / np.maximum(bg, 1e-3), 0, 1.2)
    thr = float(np.clip(threshold_otsu(n), 0.55, 0.9)) if n.min() < 0.8 else 0.7
    ink = ndi.median_filter(n < thr, size=3)
    return remove_small_objects(ink, min_size=6), thr


# ----------------------------------------------------------------------------- tanılar (rektifikasyonun bağımsız doğrulaması)
def check_dot_errors(page, ppu=PPU):
    """Düzeltilmiş sayfada kontrol noktalarının mm sapması (bu noktalar homografiye girmedi)."""
    errs = []
    for cx, cy in sheet.CHECK_DOTS:
        r = 6.0
        x0, x1, y0, y1 = [int(round(v * ppu)) for v in (cx - r, cx + r, cy - r, cy + r)]
        w = page[max(0, y0):y1, max(0, x0):x1]
        m = w < 0.5 * np.percentile(page, 90)
        if m.sum() < 5:
            errs.append(np.nan); continue
        yy, xx = np.nonzero(m)
        errs.append(float(np.hypot((xx.mean() + max(0, x0)) / ppu - cx, (yy.mean() + max(0, y0)) / ppu - cy)))
    return errs


def scale_bar_error(page, ppu=PPU):
    """Ölçek çubuğunun ölçülen uzunluğu (mm) ve bağıl hatası (%)."""
    b = sheet.BAR
    y0, y1 = int(round((b["y"] - 5) * ppu)), int(round((b["y"] + 5) * ppu))
    x0, x1 = int(round((b["x0"] - 15) * ppu)), int(round((b["x1"] + 15) * ppu))
    w = page[y0:y1, x0:x1]
    m = w < 0.5 * np.percentile(page, 90)
    cols = np.flatnonzero(m.sum(0) >= 0.5 * b["thick"] * ppu)
    if len(cols) < 10:
        return np.nan, np.nan
    length = (cols.max() - cols.min() + 1) / ppu
    return float(length), float(100 * (length / (b["x1"] - b["x0"]) - 1))


def process_photo(src, mode="marker", markers=None, gray=None):
    """Fotoğraf -> dict(ink (canvas, bool) | None, ok, tanılar). `markers`/`gray` önbelleği ile üç mod aynı işaretleri kullanır."""
    g = gray if gray is not None else load_gray(src)
    mk = markers if markers is not None else find_markers(g)
    info = dict(mode=mode, ok=False, marker_ok=bool(mk["ok"]), tl_ok=mk.get("tl_ok", False), neden=mk.get("neden", ""), ink=None, angle=np.nan, photo_px_per_mm=np.nan)
    if not mk["ok"]:
        return info
    H = bbox_homography(mk["pts"]) if mode == "bbox_m1" else marker_homography(mk["pts"])
    page, pxmm = rectify(g, H, mk["pts"])
    can = crop_canvas(page)
    ink, thr = binarize(can)
    ang = np.nan
    if mode in ("marker_m1", "bbox_m1"):
        ink, ang = geom3.deskew(ink, "m1")
    dots = check_dot_errors(page); bar_len, bar_err = scale_bar_error(page)
    info.update(ok=True, ink=ink, angle=ang, photo_px_per_mm=pxmm, thr=thr, dot_err_mean_mm=float(np.nanmean(dots)) if np.isfinite(dots).any() else np.nan,
                dot_err_max_mm=float(np.nanmax(dots)) if np.isfinite(dots).any() else np.nan, bar_len_mm=bar_len, bar_err_pct=bar_err, ink_frac=float(ink.mean()))
    return info


def ink_agreement(ink_a, ink_b, tol=2):
    """İki maske arası F1 (tol piksel toleranslı; yalnız mürekkep pikselleri)."""
    a, b = np.asarray(ink_a, bool), np.asarray(ink_b, bool)
    if a.shape != b.shape:
        return np.nan
    st = np.ones((2 * tol + 1, 2 * tol + 1), bool)
    pa = (a & ndi.binary_dilation(b, st)).sum() / max(1, a.sum())
    pb = (b & ndi.binary_dilation(a, st)).sum() / max(1, b.sum())
    return float(2 * pa * pb / max(pa + pb, 1e-9))


# ----------------------------------------------------------------------------- sentetik fotoğraf simülatörü (hattı sınamak için; gerçek foto yerine geçmez)
COND = {"c1": "dik_iyi_isik", "c2": "egik_10_20", "c3": "zayif_isik", "c4": "dusuk_cozunurluk"}


def simulate_photo(page_img, cond, seed=0, out_wh=(3000, 2200)):
    """Basım sayfası (PIL L, A3) -> sentetik fotoğraf (PIL L). cond: c1 dik / c2 eğik (keystone + dönme) / c3 zayıf ışık / c4 düşük çözünürlük."""
    rng = np.random.default_rng(seed)
    Wo, Ho = out_wh
    ws = 2400
    sheet_w = np.asarray(page_img.resize((ws, int(round(ws * page_img.size[1] / page_img.size[0]))), Image.BOX), np.float32) / 255.0
    hs = sheet_w.shape[0]
    theta = np.radians(rng.uniform(-1.0, 1.0) if cond != "c2" else rng.choice([-1, 1]) * rng.uniform(1.5, 3.5))
    key = 0.0 if cond != "c2" else rng.uniform(0.05, 0.09)
    c = np.array([ws / 2, hs / 2]); R = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
    corners = np.array([[0, 0], [ws, 0], [ws, hs], [0, hs]], float)
    dst = (corners - c) @ R.T
    dst[0, 0] += key * ws; dst[1, 0] -= key * ws; dst[0, 1] += key * hs * 0.3; dst[1, 1] += key * hs * 0.3     # üst kenar daralır (eğik çekim)
    dst += np.array([Wo / 2 + rng.uniform(-60, 60), Ho / 2 + rng.uniform(-40, 40)])
    Hs = homography(corners, dst)
    Hinv = np.linalg.inv(Hs)
    yy, xx = np.mgrid[0:Ho, 0:Wo].astype(np.float64)
    P = np.stack([xx, yy, np.ones_like(xx)], -1) @ Hinv.T
    sx, sy = P[..., 0] / P[..., 2], P[..., 1] / P[..., 2]
    inside = (sx >= 0) & (sx <= ws - 1) & (sy >= 0) & (sy <= hs - 1)
    img = ndi.map_coordinates(sheet_w, [sy, sx], order=1, mode="nearest")
    _lf = lambda s_: (lambda z: z / (z.std() + 1e-9))(ndi.gaussian_filter(rng.normal(size=img.shape), s_))
    paper = 0.93 + 0.02 * _lf(40)                                    # kâğıt tonu (hafif düzensiz)
    desk = 0.30 + 0.05 * _lf(30)
    img = np.where(inside, img * paper, desk)
    if cond == "c3":
        light = 0.45 + 0.55 * (xx / Wo) ** 0.8 + 0.08 * np.sin(yy / Ho * 3)
        band = 1 - 0.25 * np.exp(-((yy - Ho * rng.uniform(0.3, 0.7)) / 180) ** 2)
        img = img * np.clip(light * band, 0.2, 1.1)
    else:
        img = img * (0.92 + 0.08 * (1 - ((xx - Wo / 2) / Wo) ** 2))
    img = ndi.gaussian_filter(img, rng.uniform(0.8, 1.3)) + rng.normal(0, 0.02, img.shape)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    if cond == "c4":
        im = im.resize((int(Wo * 0.6), int(Ho * 0.6)), Image.BOX)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=80); buf.seek(0)
    return Image.open(buf).convert("L")
