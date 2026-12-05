"""phase5g: seçim kuralı (1-SE, S2 adayları önce), G1 uydurma ve aday listesi (sentetik veri; veri kökü gerekmez)."""
import unittest

import numpy as np
import pandas as pd

try:
    from src.handwriting.diagramo import phase5g as G
except Exception:                                        # veri kökü yoksa atla
    G = None


@unittest.skipIf(G is None, "phase5g içe aktarılamadı")
class TestPhase5g(unittest.TestCase):
    def test_candidate_list(self):
        c = G.g1_cands()
        self.assertEqual(len(c), 48)
        self.assertEqual(len(set(c)), 48)
        self.assertEqual(G.g1_split("dinov2_b-r1024-b3-early"), ("dinov2_b", "r1024", "b3", "early"))
        self.assertEqual(len(G.proc_cands("S3")), 60 + 48)
        self.assertEqual(len(G.proc_cands("S4")), 60 + 2)

    def test_select_prefers_simple_within_one_se(self):
        c0, c1 = ("A", "a"), ("B", "emb")
        v_good = np.array([[0.50, 0.6]] * 7 + [[0.52, 0.6]])
        sc = {(c0, "none", "t"): v_good - [0.001, 0], (c1, "none", "t"): v_good}
        ch, _ = G.select(sc, [c0, c1], "t", 0.0)
        self.assertEqual(ch[0], c0)                                       # fark 1 SE içinde → basit olan (S2 adayı)
        sc2 = {(c0, "none", "t"): v_good - [0.2, 0], (c1, "none", "t"): v_good}
        self.assertEqual(G.select(sc2, [c0, c1], "t", 0.0)[0][0], c1)     # açık üstünlük → G adayı

    def test_g1_fit_predict_shapes(self):
        rng = np.random.default_rng(0)
        n = 80
        E = rng.normal(size=(n, 40)); y = np.clip(np.rint(3 + E[:, 0]), 1, 5).astype(int)
        tr = pd.DataFrame({"t": y[:60], "f1": rng.normal(size=60), "is_copy": 0})
        te = pd.DataFrame({"t": y[60:], "f1": rng.normal(size=20), "is_copy": 0})
        for mode in ("emb", "early"):
            c = G.g1_fit_predict(mode, E[:60], E[60:], tr, te, "t", ["f1"])
            self.assertEqual(c.shape, (20,))
            self.assertTrue(np.all((c >= 1) & (c <= 5)))


if __name__ == "__main__":
    unittest.main()
