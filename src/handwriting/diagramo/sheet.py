"""DiaGraMo Faz 4: foto sondası için basım sayfası (A3 yatay, 1:1).

Sayfa düzeni (mm, sol-üst orijin): dört köşe işareti (sol-üst işaret büyük: yönelim), dört kontrol noktası (rektifikasyonun bağımsız doğrulaması),
100 mm ölçek çubuğu, anonim sayfa kodu ve ortada tablet tuvali (render ile aynı geometri: 348,16 x 203,2 mm, kalem kalınlığı 0,75 mm).
Sayfaya kimlik/okul bilgisi basılmaz; yalnız anonim kod (ör. P07). A4'e küçültme tam 1/sqrt(2) oranıdır (A3 -> A4); işaretler ölçeği geri kazandırır.
"""
import numpy as np
from PIL import Image, ImageDraw

from .render import TABLET_MM

PAGE_MM = (420.0, 297.0)
DPI = 300
PXMM = DPI / 25.4
MARKERS = {"TL": ((15.0, 15.0), 20.0), "TR": ((405.0, 15.0), 14.0), "BR": ((405.0, 282.0), 14.0), "BL": ((15.0, 282.0), 14.0)}   # merkez (mm), kenar (mm)
MARKER_ORDER = ["TL", "TR", "BR", "BL"]
CHECK_DOTS = [(210.0, 10.0), (210.0, 288.0), (10.0, 148.5), (410.0, 148.5)]                                                     # r = 2 mm
CHECK_R = 2.0
BAR = dict(x0=160.0, x1=260.0, y=277.0, thick=3.0)                                                                           # 100 mm
CANVAS_ORIGIN_MM = ((PAGE_MM[0] - TABLET_MM[0]) / 2, (PAGE_MM[1] - TABLET_MM[1]) / 2)
PEN_MM = 0.75                                                                                                                # render: 3 px / 4 px/mm
A4_RATIO = 297.0 / 420.0


def canvas_box_px(ppu):
    """Düzeltilmiş sayfada (ppu piksel/mm) tablet tuvalinin kutusu (x0, y0, w, h); render ile aynı w, h (round)."""
    return (int(round(CANVAS_ORIGIN_MM[0] * ppu)), int(round(CANVAS_ORIGIN_MM[1] * ppu)), int(round(TABLET_MM[0] * ppu)), int(round(TABLET_MM[1] * ppu)))


def build_sheet(canvas_img, code):
    """canvas_img: tuval görüntüsü (L), PXMM piksel/mm ile çizilmiş (render_strokes(px_per_mm=PXMM, canvas='tablet')). Döner: A3 sayfa (L, 300 dpi)."""
    W, H = int(round(PAGE_MM[0] * PXMM)), int(round(PAGE_MM[1] * PXMM))
    page = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(page)
    mm = lambda v: v * PXMM
    for k in MARKER_ORDER:
        (cx, cy), s = MARKERS[k]
        d.rectangle([mm(cx - s / 2), mm(cy - s / 2), mm(cx + s / 2), mm(cy + s / 2)], fill=0)
    for cx, cy in CHECK_DOTS:
        d.ellipse([mm(cx - CHECK_R), mm(cy - CHECK_R), mm(cx + CHECK_R), mm(cy + CHECK_R)], fill=0)
    d.rectangle([mm(BAR["x0"]), mm(BAR["y"] - BAR["thick"] / 2), mm(BAR["x1"]), mm(BAR["y"] + BAR["thick"] / 2)], fill=0)
    d.text((mm(32), mm(8)), f"{code}   A3 1:1 - olcegi degistirme / ya da A4 (%70,7) ise belirt", fill=0)
    x0, y0 = int(round(CANVAS_ORIGIN_MM[0] * PXMM)), int(round(CANVAS_ORIGIN_MM[1] * PXMM))
    page.paste(canvas_img, (x0, y0))
    return page


def save_pdf(page, path, a4=False):
    """PDF: A3 (300 dpi) ya da A4 (aynı piksel, 300*sqrt(2) dpi -> fiziksel boyut 1/sqrt(2))."""
    res = DPI / A4_RATIO if a4 else float(DPI)
    page.save(path, "PDF", resolution=res, quality=95)
