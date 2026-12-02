"""DiaGraMo Faz 1: metrik/bootstrap yardımcıları (sentetik)."""
import unittest

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from src.handwriting.diagramo import phase1_report as R


class Phase1HelpersTest(unittest.TestCase):
    def test_conf_metrics_matches_sklearn(self):
        rng = np.random.default_rng(0)
        for _ in range(5):
            y = rng.integers(1, 6, 80); p = np.clip(y + rng.integers(-1, 2, 80), 1, 5)
            q, mae, ex, w1 = R.conf_metrics(y, p)
            self.assertAlmostEqual(q, cohen_kappa_score(y, p, labels=[1, 2, 3, 4, 5], weights="quadratic"), places=10)
            self.assertAlmostEqual(mae, np.abs(y - p).mean()); self.assertAlmostEqual(ex, (y == p).mean()); self.assertEqual(w1, 1.0)

    def test_undefined_qwk_is_nan_not_zero(self):
        y = np.full(10, 3); p = np.full(10, 3)
        self.assertTrue(np.isnan(R.conf_metrics(y, p)[0]))

    def test_bootstrap_resamples_schools_and_is_deterministic(self):
        rng = np.random.default_rng(1); rows = []
        for t in R.T:
            for r in R.REPS:
                for s in range(8):
                    for i in range(6):
                        y = int(rng.integers(1, 6)); rows.append(dict(hedef=t, rep=r, image=f"s{s}_{i}", school=f"s{s}", y=y, p_m=y, c_m=float(y), p_b=3, c_b=3.0))
        K = pd.DataFrame(rows)
        p1, d1 = R.boot(K, ["m", "b"], B=30); p2, d2 = R.boot(K, ["m", "b"], B=30)
        np.testing.assert_array_equal(d1, d2)
        self.assertAlmostEqual(p1[0, 0, 0], 1.0)                      # kusursuz tahmin
        self.assertTrue(np.isnan(p1[1, 0, 0]) or abs(p1[1, 0, 0]) < 1e-9)  # sabit tahmin: tanımsız ya da 0


if __name__ == "__main__":
    unittest.main()
