import tempfile
import unittest
from pathlib import Path

import numpy as np

from src.handwriting.diagramo import geom2, geom3


def _lines(h=300, w=500, n=6, slope_deg=0.0):
    ink = np.zeros((h, w), bool)
    for k in range(n):
        y0 = 30 + k * 40
        for x in range(20, w - 20):
            y = int(round(y0 + np.tan(np.radians(slope_deg)) * (x - w / 2)))
            if 0 <= y < h - 2:
                ink[y:y + 3, x] = True
    return ink


class TestDeskew(unittest.TestCase):
    def test_m1_matches_geom2(self):
        ink = _lines(slope_deg=2.0)
        a, _ = geom3.deskew(ink, "m1")
        self.assertTrue((a == geom2.deskew(ink)).all())

    def test_both_methods_recover_rotation_and_leave_straight_alone(self):
        for m in ("m1", "m2"):
            est = geom3.estimate_angle(_lines(slope_deg=3.0), m)
            self.assertAlmostEqual(abs(est), 3.0, delta=0.75)
            self.assertEqual(geom3.estimate_angle(_lines(slope_deg=0.0), m), 0.0)


class TestExtraFeatures(unittest.TestCase):
    def test_dense_scribble_scores_higher_than_clean_lines(self):
        clean = _lines()
        scr = clean.copy(); scr[60:100, 100:300] = True
        a, b = geom3.extra_features(clean, 4.0), geom3.extra_features(scr, 4.0)
        self.assertEqual(set(a), set(geom3.EXTRA_FEATS))
        self.assertGreater(b["dens_hi_frac"], a["dens_hi_frac"])
        self.assertGreaterEqual(b["dens_hi_regions"], 1)


class TestDynamic(unittest.TestCase):
    def test_features_on_synthetic_record(self):
        rng = np.random.default_rng(0)
        rows, t = [], 0.0
        for s in range(12):
            for i in range(60):
                rows.append((10 + s * 3 + i * 0.3, 50 + 5 * np.sin(i / 5), t, 1, 0.0, 60.0, 400 + rng.normal(0, 20)))
                t += 0.01
            for i in range(10):                                                    # havada
                rows.append((10 + s * 3 + 18, 50, t, 0, 0.0, 60.0, 0.0)); t += 0.01
            t += 0.6                                                                # duraklama
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.svc"
            p.write_text(f"{len(rows)}\n" + "\n".join(" ".join(str(v) for v in r) for r in rows), encoding="utf-8")
            f = geom3.dynamic_features(p)
        self.assertEqual(set(f), set(geom3.DYN_FEATS))
        self.assertEqual(f["dyn_n_strokes"], 12)
        self.assertGreaterEqual(f["dyn_n_pauses"], 10)
        self.assertAlmostEqual(f["dyn_press_mean"], 400, delta=15)
        self.assertTrue(np.isfinite(f["dyn_log_njerk"]))


if __name__ == "__main__":
    unittest.main()
