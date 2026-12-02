"""Faz 5 S1/S2 seçim mantığı ve CORN yardımcıları (sentetik veri)."""
import unittest

import numpy as np

from src.handwriting.diagramo import phase5s as S


class SelectTest(unittest.TestCase):
    def _sc(self, vals):
        """vals: {(cand, post): (qwk, mae)} → 8 özdeş iç skor (küçük gürültü ile)."""
        wiggle = np.array([0.01, -0.01] * 4)
        out = {}
        for (cand, post), (q, m) in vals.items():
            out[(cand, post, "layout")] = np.column_stack([q + wiggle, m + wiggle])
        return out

    def test_one_se_prefers_simplest(self):
        c0, c1 = S.cand_list("S1")[0], S.cand_list("S1")[-1]
        sc = self._sc({(c0, "none"): (0.50, 0.55), (c1, "cuts"): (0.501, 0.55)})   # fark SE içinde → basit seçilir
        ch, jb = S.select(sc, "S1", "layout", 0.0)
        self.assertEqual((ch[0], ch[1]), (c0, "none"))
        self.assertEqual(jb[0], c1)

    def test_lambda_changes_choice(self):
        c = S.cand_list("S1")[0]
        sc = self._sc({(c, "none"): (0.50, 0.55), (c, "spread"): (0.60, 0.70)})
        self.assertEqual(S.select(sc, "S1", "layout", 0.0)[0][1], "spread")        # yalnız QWK: açılım
        self.assertEqual(S.select(sc, "S1", "layout", 2.0)[0][1], "none")          # MAE ağır basar

    def test_s1_subset_of_s2(self):
        self.assertTrue(set(S.cand_list("S1")) <= set(S.cand_list("S2")))
        self.assertTrue(set(S.cand_list("S1s")) <= set(S.cand_list("S2s")))

    def test_post_cont_roundtrip(self):
        c = np.array([1.2, 2.9, 3.4, 4.6])
        par = S._post_fit("spread", c, np.array([1, 3, 3, 5]))
        np.testing.assert_array_equal(S._post_apply("spread", par, c), np.asarray(S.M.to_class(S._post_cont("spread", par, c))))
        pc = S._post_fit("cuts", np.linspace(1, 5, 60), np.repeat([1, 2, 3, 4, 5], 12))
        np.testing.assert_array_equal(S._post_apply("cuts", pc, c), S.M.to_class(S._post_cont("cuts", pc, c)))


class CornTest(unittest.TestCase):
    def test_corn_expect_range_and_loss(self):
        try:
            import torch
        except ImportError:
            self.skipTest("torch yok")
        from src.handwriting.diagramo import gpu_ft as G
        lg = torch.zeros(6, 3, 4)
        e = G.corn_expect(lg)
        self.assertEqual(tuple(e.shape), (6, 3)); self.assertTrue(((e >= 1) & (e <= 5)).all())
        y = torch.tensor([[1, 3, 5]] * 6)
        self.assertGreater(float(G.corn_loss(lg, y)), 0)
        hi = torch.full((6, 3, 4), 8.0)
        self.assertAlmostEqual(float(G.corn_expect(hi).mean()), 5.0, places=2)     # tüm kurallar "evet" → sınıf 5


if __name__ == "__main__":
    unittest.main()
