"""Faz 5 altyapısı: iç katlar, kesim noktaları, metrikler (sentetik veri)."""
import unittest

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from src.handwriting.diagramo import models as M
from src.handwriting.diagramo import phase5 as P5


class Phase5Test(unittest.TestCase):
    def test_conf_metrics_matches_sklearn(self):
        rng = np.random.default_rng(0)
        y = rng.integers(1, 6, 200); p = np.clip(y + rng.integers(-1, 2, 200), 1, 5)
        q, mae = P5.conf_metrics(y, p)
        self.assertAlmostEqual(q, cohen_kappa_score(y, p, labels=[1, 2, 3, 4, 5], weights="quadratic"), places=10)
        self.assertAlmostEqual(mae, np.abs(y - p).mean(), places=10)

    def test_inner_folds_grouped_balanced_reproducible(self):
        rng = np.random.default_rng(1)
        df = pd.DataFrame({"school": rng.choice([f"s{i}" for i in range(22)], 360, p=None)})
        f1, f2 = P5.inner_folds(df, 7), P5.inner_folds(df, 7)
        np.testing.assert_array_equal(f1, f2)
        for s, g in df.groupby("school"):                     # bir okul tek katta
            self.assertEqual(len(set(f1[g.index])), 1)
        sizes = np.bincount(f1, minlength=4)
        self.assertLess(sizes.max() - sizes.min(), 0.25 * len(df))
        self.assertFalse(np.array_equal(P5.inner_folds(df, 7), P5.inner_folds(df, 8)))

    def test_cuts_monotone_improve_and_sparse_fixed(self):
        rng = np.random.default_rng(2)
        y = rng.choice([1, 2, 3, 4, 5], 400, p=[0.03, 0.25, 0.4, 0.2, 0.12])
        c = 3 + 0.5 * (y - 3) + rng.normal(0, 0.45, 400)          # büzülmüş sürekli tahmin
        cuts = P5.fit_cuts(c, y)
        self.assertTrue(np.all(np.diff(cuts) > 0))
        self.assertGreaterEqual(P5.conf_metrics(y, P5.apply_cuts(c, cuts))[0], P5.conf_metrics(y, M.to_class(c))[0] - 1e-9)
        self.assertEqual(cuts[0], P5.DEF_CUTS[0])                 # düzey 1 seyrek (< 15): 1|2 kesimi sabit
        self.assertEqual(set(np.unique(P5.apply_cuts(c, cuts))) - {1, 2, 3, 4, 5}, set())

    def test_spread_keeps_mean_and_not_worse(self):
        rng = np.random.default_rng(3)
        y = rng.integers(1, 6, 300); c = 3 + 0.4 * (y - 3) + rng.normal(0, 0.4, 300)
        m, k = P5.fit_spread(c, y)
        self.assertAlmostEqual(m, c.mean())
        self.assertGreaterEqual(k, 1.0)
        self.assertGreaterEqual(P5.conf_metrics(y, M.to_class(m + k * (c - m)))[0], P5.conf_metrics(y, M.to_class(c))[0] - 1e-9)

    def test_weights(self):
        tr = pd.DataFrame({"pid": ["a", "a", "b"], "layout": [1, 2, 3]})
        w = P5._weights(tr, "child", "layout")
        self.assertAlmostEqual(w[0] + w[1], w[2], places=9)       # çocuk başına toplam eşit
        self.assertAlmostEqual(w.mean(), 1.0, places=9)


if __name__ == "__main__":
    unittest.main()
