"""İz-nötr girdi (plan v3, C aşaması ön koşulu): kenar şeridi, kâğıt rengi/dokusu ve tarama gölgesi gibi
çizim dışı izleri siler; çizimin kendisini (piksel değerleri, çizgi, kompozisyon) korur.

Yöntem (kırpılmamış görüntü, 512 x ~362):
1. Çizim maskesi: `src.measurements.mask.drawing_mask` (onaylı maske; CROP = 4 ve kenara yapışık parçaların atılması dahil).
2. Kâğıt beyaz dengesi: kâğıt pikselleri (V > 200, S < 40) kanal ortancası 255 olacak şekilde kanal başına ölçeklenir
   (tarama partisi renk tonunu giderir; çizim renkleri aynı ölçekle düzeltilir).
3. Maskenin KEEP_HALO piksel genişletmesi dışındaki her şey saf beyaz (255). Kâğıt dokusu, gölge, kenar çizgisi, JPEG gürültüsü
   çizim dışında kalmaz.
Bilinen kayıp: maskenin kaçırdığı soluk renkler (train'de ≈ %8 çizimde bayraklı) silinir.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

from src.measurements.mask import CROP, drawing_mask, to_hsv

KEEP_HALO = 3
BORDER = CROP


def paper_gain(rgb):
    """Kâğıt pikselleri ortancasına göre kanal kazançları (255 / ortanca); kâğıt yoksa 1."""
    hsv = to_hsv(Image.fromarray(rgb))
    paper = (hsv[..., 2] > 200) & (hsv[..., 1] < 40)
    paper[:BORDER], paper[-BORDER:], paper[:, :BORDER], paper[:, -BORDER:] = False, False, False, False
    if paper.sum() < 100:
        return np.ones(3)
    med = np.median(rgb[paper], axis=0)
    return 255.0 / np.maximum(med, 1.0)


def neutralize(img):
    """PIL RGB (kırpılmamış) -> PIL RGB, aynı boyut."""
    rgb = np.asarray(img.convert("RGB"))
    h, w = rgb.shape[:2]
    inner = rgb[BORDER:h - BORDER, BORDER:w - BORDER]
    mask = drawing_mask(to_hsv(Image.fromarray(inner)))
    keep = ndimage.binary_dilation(mask, iterations=KEEP_HALO) if mask.any() else mask
    balanced = np.clip(inner.astype(np.float32) * paper_gain(rgb), 0, 255).astype(np.uint8)
    out = np.full_like(rgb, 255)
    region = out[BORDER:h - BORDER, BORDER:w - BORDER]
    region[keep] = balanced[keep]
    return Image.fromarray(out)
