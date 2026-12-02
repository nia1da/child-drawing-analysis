"""Faz 4 (askıda) foto sondası yardımcıları: basım sayfası, işaret bulma, rektifikasyon, sentetik fotoğraf. Sentetik veri; gerçek kayıt yok."""
import unittest

import numpy as np
from PIL import Image, ImageDraw

from src.handwriting.diagramo import photo, sheet


def _canvas():
    """Tablet tuvali boyutunda (PXMM) sentetik 'el yazısı': yatay dalgalı çizgiler."""
    w, h = int(round(sheet.TABLET_MM[0] * sheet.PXMM)), int(round(sheet.TABLET_MM[1] * sheet.PXMM))
    im = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(0)
    for k in range(6):
        y0 = 150 + k * 520
        xs = np.linspace(100, w - 100, 80)
        ys = y0 + 40 * np.sin(xs / 90.0 + rng.uniform(0, 3))
        d.line(list(zip(xs, ys)), fill=0, width=9)
    return im


class PhotoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.canvas = _canvas()
        cls.page = sheet.build_sheet(cls.canvas, "T01")
        ppu = 4.0
        w, h = sheet.canvas_box_px(ppu)[2:]
        small = cls.canvas.resize((w, h), Image.BOX)
        cls.ref = np.asarray(small) < 128

    def test_sheet_geometry(self):
        self.assertEqual(self.page.size, (int(round(420 * sheet.PXMM)), int(round(297 * sheet.PXMM))))
        self.assertEqual(sheet.canvas_box_px(4.0)[2:], (1393, 813))

    def test_upright_and_tilted_recover_ink(self):
        for cond in ("c1", "c2"):
            ph = photo.simulate_photo(self.page, cond, seed=3)
            g = photo.load_gray(ph)
            mk = photo.find_markers(g)
            self.assertTrue(mk["ok"], mk["neden"])
            o = photo.process_photo(None, "marker", markers=mk, gray=g)
            self.assertTrue(o["ok"])
            self.assertLess(o["dot_err_max_mm"], 1.5)
            self.assertLess(abs(o["bar_err_pct"]), 1.5)
            self.assertGreater(photo.ink_agreement(o["ink"], self.ref), 0.85)

    def test_homography_roundtrip(self):
        src = np.array([[0, 0], [10, 0], [10, 5], [0, 5]], float)
        dst = np.array([[1, 2], [12, 1], [11, 8], [0, 6]], float)
        H = photo.homography(src, dst)
        np.testing.assert_allclose(photo.apply_h(H, src), dst, atol=1e-6)

    def test_missing_markers_rejected(self):
        blank = Image.new("L", (800, 600), 220)
        mk = photo.find_markers(photo.load_gray(blank))
        self.assertFalse(mk["ok"])


if __name__ == "__main__":
    unittest.main()
