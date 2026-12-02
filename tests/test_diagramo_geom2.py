"""DiaGraMo geom2 (Faz 2): kalınlık-kanonikleştirme, göreli kalınlık özellikleri, dönme düzeltmesi, bozulma varyantları (sentetik)."""
import unittest

import numpy as np
from scipy import ndimage as ndi

from src.handwriting.diagramo import geom, geom2
from src.handwriting.diagramo.render import render_strokes
from tests.test_diagramo_models import text_like


def ink_of(strokes, ppu=4.0, px=3):
    return np.asarray(render_strokes(strokes, px_per_mm=ppu, line_px=px, canvas="tablet").image) < 128


class Geom2Test(unittest.TestCase):
    def setUp(self):
        self.st = text_like(lines=5, xh=3.5, pitch=11.0, width=250.0, seed=1)

    def test_pen_width_estimate_tracks_line_px(self):
        w = [geom2.features_v2(ink_of(self.st, 4.0, px))["pen_px"] for px in (2, 3, 5)]
        self.assertLess(w[0], w[1]); self.assertLess(w[1], w[2])
        self.assertAlmostEqual(w[1], 3.0, delta=1.0)

    def test_v2_size_features_stable_across_thickness_and_resolution(self):
        base = geom2.features_v2(ink_of(self.st, 4.0, 3))
        for ppu, px in ((4.0, 2), (4.0, 5), (3.0, 2), (6.0, 4)):
            f = geom2.features_v2(ink_of(self.st, ppu, px), ppu)
            self.assertAlmostEqual(f["xh_tb"], base["xh_tb"], delta=0.2 * base["xh_tb"])
            self.assertAlmostEqual(f["pitch_tb"], base["pitch_tb"], delta=0.15 * base["pitch_tb"])

    def test_relative_thick_features_drop_absolute_ones(self):
        f = geom2.features_v2(ink_of(self.st))
        for k in geom2.V1_DROP:
            self.assertNotIn(k, f)
        for k in geom2.V2_ADD:
            self.assertIn(k, f)
        # kalın pen ile aynı yazı: göreli kalın pay "pen kalınlığına göre" olduğundan mutlak v1 `thick_frac`'tan daha az değişir
        thin, thick = ink_of(self.st, 4.0, 2), ink_of(self.st, 4.0, 5)
        d1 = abs(geom.features_from_ink(thick)["thick_frac"] - geom.features_from_ink(thin)["thick_frac"])
        d2 = abs(geom2.features_v2(thick)["thick_rel_frac"] - geom2.features_v2(thin)["thick_rel_frac"])
        self.assertLess(d2, d1 + 1e-9)

    def test_deskew_recovers_rotation(self):
        ink = ink_of(self.st)
        rot = ndi.rotate(ink.astype(float), -3.0, reshape=False, order=1) > 0.5
        fix = geom2.deskew(rot)
        v = lambda m: float(np.var(m.sum(1)))                      # satırlar yataya döndükçe satır profili keskinleşir (varyans artar)
        self.assertLess(v(rot), 0.8 * v(ink)); self.assertGreater(v(fix), 0.9 * v(ink))

    def test_degradations_produce_plausible_masks(self):
        img = render_strokes(self.st, px_per_mm=4.0, line_px=3, canvas="tablet").image
        base = float((np.asarray(img) < 128).mean())
        for k in geom2.UNSEEN + geom2.UNSEEN_EXTRA + geom2.EXPLORATORY:
            ink, ppu = geom2.degrade(img, k, seed=1)
            self.assertEqual(ink.dtype, bool); self.assertGreater(ppu, 2.0)
            frac = float(ink.mean())
            if k != "u3_uneven_light":                      # ham u3 bilerek bozuk (gürültü lekeleri); diğerleri gerçek mürekkep payına yakın olmalı
                self.assertLess(frac, 4 * base + 0.01, k)
        raw, _ = geom2.degrade(img, "u3_uneven_light", seed=1); clean, _ = geom2.degrade(img, "u3b_uneven_light_clean", seed=1)
        self.assertLess(clean.mean(), raw.mean())

    def test_scale_free_list_has_no_absolute_tb_features(self):
        for f in geom2.SCALE_FREE:
            self.assertFalse(f.endswith("_tb") or f.endswith("_tb2"), f)


if __name__ == "__main__":
    unittest.main()
