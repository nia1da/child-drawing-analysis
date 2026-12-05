"""Sınıf düzeyi alt paketi testleri (sentetik veriyle; KIDO gerekmez)."""
import unittest

import numpy as np
import pandas as pd

from src.grade import folds as F
from src.grade import metrics as MT
from src.grade import models as M
from src.grade.data import grade_of, school_of, section_of
from src.grade.features import FEATURES
from src.grade.paths import OUT, REPO


def synthetic_pool(n_sections=60, per_section=8, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for s in range(n_sections):
        grade = 1 + s % 8
        school = 100 + (s % 6)
        for i in range(per_section // 2):
            for task in "HS":
                rows.append({"dosya": f"{school}-{grade}{chr(65 + s)}-{s * 100 + i}-F-{task}.jpg", "sinif": grade,
                             "okul": str(school), "sube": f"{school}-{grade}{chr(65 + s)}", "ogrenci": f"{school}-{grade}{chr(65 + s)}-{s * 100 + i}"})
    return pd.DataFrame(rows)


class LabelTests(unittest.TestCase):
    def test_filename_parsing(self):
        self.assertEqual(grade_of("101-3B-560-F-H.jpg"), 3)
        self.assertEqual(section_of("101-3B-560-F-H.jpg"), "101-3B")
        self.assertEqual(school_of("214-7C-1-M-S.jpg"), "214")


class FoldTests(unittest.TestCase):
    def test_no_group_in_two_folds(self):
        pool = synthetic_pool()
        f = F.build(pool, seeds=(42, 1))
        for seed in (42, 1):
            for proto in F.PROTOCOLS:
                F.check(f, proto, seed)  # sızıntı varsa AssertionError

    def test_leak_is_detected(self):
        pool = synthetic_pool()
        f = F.build(pool, seeds=(42,))
        s = f.sube.iloc[0]
        idx = f.index[f.sube == s]
        f.loc[idx[0], "kat_sube_s42"] = (f.loc[idx[0], "kat_sube_s42"] + 1) % 5
        with self.assertRaises(AssertionError):
            F.check(f, "sube", 42)

    def test_deterministic(self):
        pool = synthetic_pool()
        a, b = F.build(pool, seeds=(42,)), F.build(pool, seeds=(42,))
        pd.testing.assert_frame_equal(a, b)


class MetricTests(unittest.TestCase):
    def test_perfect_and_known_values(self):
        y = np.array([1, 2, 3, 4, 5, 6, 7, 8])
        s = MT.summarize(y, y)
        self.assertEqual(s["mae"], 0)
        self.assertAlmostEqual(s["qwk"], 1.0)
        self.assertEqual(s["pm1"], 1.0)
        s = MT.summarize(y, np.clip(y + 1, 1, 8))
        self.assertAlmostEqual(s["mae"], 7 / 8)
        self.assertEqual(s["pm1"], 1.0)
        self.assertEqual(s["acc"], 1 / 8)

    def test_qwk_penalizes_distance(self):
        y = np.repeat(np.arange(1, 9), 10)
        near, far = np.clip(y + 1, 1, 8), np.clip(y + 3, 1, 8)
        self.assertGreater(MT.summarize(y, near)["qwk"], MT.summarize(y, far)["qwk"])

    def test_median_class(self):
        p = np.zeros((2, 8))
        p[0, [2, 3]] = [0.4, 0.6]  # medyan 4
        p[1, 0] = 1.0
        self.assertEqual(list(MT.median_class(p)), [4, 1])

    def test_level_boundary_error(self):
        y = np.array([4, 5, 3])
        p = np.array([5, 4, 3])
        self.assertAlmostEqual(MT.summarize(y, p)["seviye_hata"], 2 / 3)

    def test_paired_bootstrap_identical_models_have_zero_delta(self):
        rng = np.random.default_rng(1)
        y = rng.integers(1, 9, 400)
        pred = np.clip(y + rng.integers(-1, 2, 400), 1, 8)
        groups = np.repeat(np.arange(40), 10)
        _, delta, _ = MT.paired_bootstrap(y, {"a": (pred, pred), "b": (pred, pred)}, groups, "a", b=50)
        self.assertEqual(delta["b"]["mae"][0], 0)
        self.assertEqual(delta["b"]["mae"][1:], (0, 0))


class ModelTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.y = rng.integers(1, 9, 300)
        self.X = np.column_stack([self.y + rng.normal(0, 1.5, 300) for _ in range(len(FEATURES))])
        self.X = np.abs(self.X)

    def test_probabilities_valid_and_monotone(self):
        for name in ("lojistik", "hgb_sinif", "ordinal_lojistik", "ordinal_hgb"):
            r = M.fit_predict(name, self.X[:200], self.y[:200], self.X[200:], seed=0)
            p = r["proba"]
            self.assertEqual(p.shape, (100, 8), name)
            self.assertTrue(np.allclose(p.sum(1), 1), name)
            self.assertTrue((p >= -1e-9).all(), name)
            self.assertTrue(((r["pred"] >= 1) & (r["pred"] <= 8)).all(), name)

    def test_regressors_learn_signal(self):
        for name in ("ridge_regresyon", "hgb_regresyon"):
            r = M.fit_predict(name, self.X[:200], self.y[:200], self.X[200:], seed=0)
            self.assertLess(np.abs(r["pred"] - self.y[200:]).mean(), np.abs(4 - self.y[200:]).mean())

    def test_missing_class_in_training_fold(self):
        y = np.where(self.y == 8, 7, self.y)  # sınıf 8 yok
        r = M.fit_predict("hgb_sinif", self.X[:200], y[:200], self.X[200:], seed=0)
        self.assertEqual(r["proba"].shape[1], 8)

    def test_forbidden_inputs_rejected(self):
        for bad in ("sinif", "okul", "sube", "duygu", "cinsiyet", "dosya", "artifact_kagit_r"):
            with self.assertRaises(AssertionError):
                M.assert_features(FEATURES + [bad])
        M.assert_features(FEATURES)

    def test_deterministic(self):
        a = M.fit_predict("hgb_sinif", self.X[:200], self.y[:200], self.X[200:], seed=3)["proba"]
        b = M.fit_predict("hgb_sinif", self.X[:200], self.y[:200], self.X[200:], seed=3)["proba"]
        self.assertTrue(np.array_equal(a, b))


class PathTests(unittest.TestCase):
    def test_outputs_stay_in_worktree(self):
        self.assertTrue(str(OUT).startswith(str(REPO)))

    def test_pool_excludes_test(self):
        from src.grade.data import POOL_SPLITS
        self.assertNotIn("test", POOL_SPLITS)


if __name__ == "__main__":
    unittest.main()


class NeutralAndCnnTests(unittest.TestCase):
    def test_neutralize_keeps_drawing_and_whitens_paper(self):
        from PIL import Image as PI
        from src.grade.neutral import neutralize
        rng = np.random.default_rng(0)
        arr = np.full((362, 512, 3), (246, 240, 232), np.uint8)  # sarımsı kâğıt
        arr += rng.integers(0, 4, arr.shape, dtype=np.uint8)
        arr[:3] = 90  # tarama gölgesi
        arr[100:104, 100:300] = (200, 30, 30)  # kırmızı çizgi
        out = np.asarray(neutralize(PI.fromarray(arr)))
        self.assertEqual(out.shape, arr.shape)
        self.assertTrue((out[:4] == 255).all())  # kenar şeridi beyaz
        self.assertTrue((out[200:300, 350:450] == 255).all())  # kâğıt tamamen beyaz
        line = out[101:103, 150:250].reshape(-1, 3).mean(0)
        self.assertGreater(line[0], 150)  # çizgi korunur, kırmızı kalır
        self.assertLess(line[1], 80)

    def test_ordinal_head_probabilities(self):
        import torch
        from src.grade.cnn import loss_for, to_proba
        logits = torch.randn(5, 7)
        p = to_proba("c2", logits)
        self.assertEqual(tuple(p.shape), (5, 8))
        self.assertTrue(torch.allclose(p.sum(1), torch.ones(5), atol=1e-5))
        self.assertTrue((p >= -1e-6).all())
        y = torch.tensor([0, 3, 7, 1, 5])
        self.assertTrue(torch.isfinite(loss_for("c2", logits, y)))
        self.assertTrue(torch.isfinite(loss_for("c1", torch.randn(5, 8), y)))

    def test_ordinal_target_is_cumulative(self):
        import torch
        y = torch.tensor([0, 7])  # sınıf 1 ve 8
        target = (y.unsqueeze(1) > torch.arange(7).unsqueeze(0)).float()
        self.assertEqual(target[0].sum().item(), 0)
        self.assertEqual(target[1].sum().item(), 7)


class EnsembleTests(unittest.TestCase):
    def test_error_distribution_and_probability_checks(self):
        from src.grade.ensemble import error_distribution, proba_checks
        y = np.array([1, 2, 3, 4, 5, 6, 7, 8])
        d = error_distribution(y, np.clip(y + np.array([0, 1, 2, 3, 0, 1, 2, 3]), 1, 8))
        self.assertAlmostEqual(d["tam"] + d["hata_1"] + d["hata_2"] + d["hata_3plus"], 1.0)
        self.assertAlmostEqual(d["pm2"], d["tam"] + d["hata_1"] + d["hata_2"])
        p = np.full((8, 8), 1 / 8)
        c = proba_checks("u", p, y)
        self.assertLess(c["toplam_sapma"], 1e-9)
        self.assertAlmostEqual(c["log_loss"], np.log(8))

    def test_mean_of_valid_distributions_is_valid(self):
        rng = np.random.default_rng(0)
        a, b = rng.dirichlet(np.ones(8), 20), rng.dirichlet(np.ones(8), 20)
        m = np.mean([a, b], axis=0)
        self.assertTrue(np.allclose(m.sum(1), 1))
        self.assertTrue((MT.median_class(m) >= 1).all() and (MT.median_class(m) <= 8).all())


class SeedRuleTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.y = rng.integers(1, 9, 600)
        self.groups = np.repeat(np.arange(60), 10)
        self.bad = {s: np.clip(self.y + np.random.default_rng(s).integers(-3, 4, 600), 1, 8) for s in (42, 1, 2)}

    def test_clear_gain_passes(self):
        from src.grade.seeds import rule
        r = rule(self.y, self.groups, {s: self.y.copy() for s in self.bad}, self.bad, "iyi", "kotu")
        self.assertTrue(r["KARAR_gecer"])
        self.assertLess(r["ort_dMAE"], -0.03)

    def test_small_gain_below_threshold_fails(self):
        from src.grade.seeds import rule
        small = {}
        for s, p in self.bad.items():  # yalnız ~%1 tahmin düzeltilir: ΔMAE eşiğin çok altında
            q = p.copy()
            q[:6] = self.y[:6]
            small[s] = q
        r = rule(self.y, self.groups, small, self.bad, "kucuk", "ref")
        self.assertGreater(r["ort_dMAE"], -0.03)
        self.assertFalse(r["2a_ort_dMAE<=-0.03"])
        self.assertFalse(r["KARAR_gecer"])

    def test_identical_predictions_fail(self):
        from src.grade.seeds import rule
        r = rule(self.y, self.groups, self.bad, self.bad, "a", "b")
        self.assertFalse(r["KARAR_gecer"])
        self.assertEqual(r["ort_dMAE"], 0)


class NeighborLossTests(unittest.TestCase):
    def test_gaussian_targets_and_losses(self):
        import torch
        from src.grade.cnn import gaussian_targets, loss_for, square_cdf_loss, to_proba
        y = torch.tensor([0, 3, 7])
        for sigma in (0.75, 1.0):
            q = gaussian_targets(y, sigma)
            self.assertTrue(torch.allclose(q.sum(1), torch.ones(3), atol=1e-6))
            self.assertTrue((q.argmax(1) == y).all())
            self.assertGreater(q[1, 2].item(), q[1, 0].item())  # komşu sınıf uzak sınıftan daha yüksek hedef
        logits = torch.randn(3, 8)
        for h in ("c1", "e1s075", "e1s100", "e2"):
            self.assertTrue(torch.isfinite(loss_for(h, logits, y)))
            self.assertTrue(torch.allclose(to_proba(h, logits).sum(1), torch.ones(3), atol=1e-5))

    def test_square_cdf_penalizes_distance(self):
        import torch
        from src.grade.cnn import square_cdf_loss
        y = torch.tensor([3])
        near = torch.full((1, 8), -20.0); near[0, 4] = 20.0   # 1 sınıf uzak
        far = torch.full((1, 8), -20.0); far[0, 7] = 20.0     # 4 sınıf uzak
        right = torch.full((1, 8), -20.0); right[0, 3] = 20.0
        self.assertLess(square_cdf_loss(right, y, lam=0).item(), 1e-6)
        self.assertLess(square_cdf_loss(near, y, lam=0).item(), square_cdf_loss(far, y, lam=0).item())


class TemperatureScalingTests(unittest.TestCase):
    """Sıcaklık ölçekleme (src/grade/calibrate.py): ordinal yapı, tahmin korunumu, çapraz-uydurma sızıntısı."""

    @staticmethod
    def synthetic(n=600, seed=0, overconf=2.0):
        """Ordinal olasılıklar: gerçek eşik lojitleri z, model aşırı güvenli (z * overconf)."""
        from src.grade.calibrate import from_logits
        rng = np.random.default_rng(seed)
        mu = rng.uniform(0, 7, n)
        cuts = np.arange(1, 8)
        z_true = (mu[:, None] - cuts[None, :] + rng.normal(0, 0.3, (n, 1))) * 1.0
        pt = from_logits(z_true)
        y = np.array([rng.choice(8, p=r / r.sum()) for r in pt]) + 1
        return from_logits(z_true * overconf), y

    def test_roundtrip_reproduces_probabilities(self):
        from src.grade.calibrate import scale
        p, _ = self.synthetic()
        self.assertLess(np.abs(scale(p, 1.0) - p).max(), 1e-4)

    def test_scaled_probabilities_valid_and_median_unchanged(self):
        from src.grade.calibrate import scale
        p, _ = self.synthetic()
        for t in (0.7, 1.0, 1.6, 3.0):
            q = scale(p, t)
            self.assertTrue(np.allclose(q.sum(1), 1, atol=1e-6) and q.min() >= -1e-9)
            self.assertTrue((MT.median_class(q) == MT.median_class(p)).all())  # MAE, QWK, ±1 değişmez

    def test_temperature_recovers_overconfidence_and_improves_nll(self):
        from src.grade.calibrate import fit_temperature, nll, scale
        p, y = self.synthetic(n=3000, overconf=2.0)
        t = fit_temperature(p, y)
        self.assertGreater(t, 1.5)  # aşırı güvenli model -> T > 1
        self.assertLess(nll(scale(p, t), y), nll(p, y))

    def test_crossfit_does_not_use_held_out_labels(self):
        """Dış katın etiketleri değiştirilirse o katın T'si değişmemeli (T yalnız diğer katlardan öğrenilir)."""
        from src.grade.calibrate import crossfit
        p, y = self.synthetic(n=500)
        kat = np.arange(len(y)) % 5
        _, t1 = crossfit(p, y, kat)
        y2 = y.copy()
        y2[kat == 2] = np.random.default_rng(1).integers(1, 9, (kat == 2).sum())
        _, t2 = crossfit(p, y2, kat)
        self.assertAlmostEqual(t1[2], t2[2], places=9)
        self.assertNotAlmostEqual(t1[0], t2[0], places=6)  # diğer katların T'si ise 2. katın etiketlerinden etkilenir

    def test_central_interval_and_within1_mass(self):
        from src.grade.calibrate import central_interval, within1_mass
        p = np.zeros((2, 8))
        p[0, 3] = 0.9
        p[0, 2] = 0.1
        p[1] = 1 / 8
        lo, hi = central_interval(p, 0.8)
        self.assertEqual((lo[0], hi[0]), (4, 4))
        self.assertEqual(hi[1] - lo[1] + 1, 7)  # düzgün dağılımda %80 için 7 sınıf
        self.assertAlmostEqual(within1_mass(p)[0], 1.0)
