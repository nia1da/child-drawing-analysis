"""Nihai model modülü testleri (src/grade/final.py): sentetik veri, checkpoint ya da test seti gerekmez."""
import dataclasses
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from src.grade import final as F
from src.grade.calibrate import from_logits


def synthetic_probs(center=3.0, sharp=2.5):
    z = (center - np.arange(1, 8)) * sharp
    return from_logits(z[None])[0]


CFG = F.default_config()


class DescribeTests(unittest.TestCase):
    def test_prediction_has_no_registered_grade_and_no_comparison(self):
        pred = F.describe(synthetic_probs(), CFG)
        names = {f.name for f in dataclasses.fields(pred)}
        self.assertFalse(any("regist" in n or "kayit" in n for n in names))
        self.assertNotIn("kayitli", json.dumps(F.to_json(pred), ensure_ascii=False).lower())
        self.assertNotIn("kayıtlı", F.to_text(pred).replace(F.FIXED_NOTE, "").lower())  # kayıtlı sınıf yalnız sabit notta anılır
        self.assertNotIn("registered", " ".join(F.predict_grade.__code__.co_varnames))

    def test_interval_and_band_logic(self):
        sharp = F.describe(synthetic_probs(sharp=6.0), CFG)
        flat = F.describe(synthetic_probs(sharp=0.6), CFG)
        self.assertLess(sharp.interval80[1] - sharp.interval80[0], flat.interval80[1] - flat.interval80[0])
        self.assertGreaterEqual(sharp.interval_mass, 0.8)
        self.assertEqual(sharp.stability_band, "yuksek")
        self.assertEqual(flat.stability_band, "dusuk")
        self.assertEqual(sharp.threshold_status, "kesifsel")
        self.assertAlmostEqual(sum(sharp.probabilities), 1.0, places=5)

    def test_single_class_interval_text(self):
        text = F.to_text(F.describe(synthetic_probs(sharp=9.0), CFG))
        self.assertNotRegex(text, r"(\d)–(?=\1\.)")  # "1–1. sınıf" biçimi olmamalı
        self.assertIn("%80 aralık: ", text)

    def test_small_drawing_forces_low_band_and_note(self):
        pred = F.describe(synthetic_probs(sharp=6.0), CFG, {"kucuk_cizim": True})
        self.assertEqual(pred.stability_band, "dusuk")
        self.assertIn("güvenilir değil", F.to_text(pred))

    def test_median_unchanged_by_temperature(self):
        p = synthetic_probs(center=4.2)
        raw_median = int(np.argmax(np.cumsum(p) >= 0.5)) + 1
        self.assertEqual(F.describe(p, CFG).median_grade, raw_median)

    def test_no_forbidden_words_in_any_text(self):
        for sharp in (6.0, 2.5, 0.6):
            for q in ({}, {"kucuk_cizim": True}, {"boyut_notu": "görüntü boyutu 800x600; model 512x362 ile eğitildi"}):
                text = F.to_text(F.describe(synthetic_probs(sharp=sharp), CFG, q))
                self.assertEqual(F.forbidden_hits(text), [], text)
        self.assertEqual(F.forbidden_hits(F.FIXED_NOTE), [])
        self.assertEqual(F.forbidden_hits(" ".join(F.LIMITS)), [])
        self.assertTrue(F.forbidden_hits("gelişim yaşı"))  # tarayıcı gerçekten yakalıyor

    def test_unavailable_paths(self):
        self.assertEqual(F.to_json(F.GradeUnavailable("model_yok"))["durum"], "calismadi")
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(F, "CKPT_PATH", Path(d) / "yok.pt"), mock.patch.object(F, "MANIFEST_PATH", Path(d) / "yok.json"):
                F._MODEL_CACHE.clear()
                with self.assertRaises(FileNotFoundError):
                    F.load_model("cpu", Path(d) / "yok.pt", Path(d) / "yok.json")

    def test_hash_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as d:
            ck, mf = Path(d) / "a.pt", Path(d) / "m.json"
            ck.write_bytes(b"abc")
            mf.write_text(json.dumps({"checkpoint_sha256": "0" * 64}), encoding="utf-8")
            F._MODEL_CACHE.clear()
            with self.assertRaises(ValueError):
                F.load_model("cpu", ck, mf)

    def test_pixel_only_prediction_ignores_file_name(self):
        import torch.nn as nn
        from PIL import Image
        rng = np.random.default_rng(0)
        img = Image.fromarray(rng.integers(0, 255, (362, 512, 3), dtype=np.uint8))
        torch_model = nn.Sequential(nn.Flatten(), nn.Linear(3 * 320 * 320, 7)).eval()
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "101-3B-560-F-H.jpg", Path(d) / "x.jpg"
            img.save(a, quality=95)
            img.save(b, quality=95)
            pa = F.predict_probs(torch_model, [Image.open(a)], "cpu")
            pb = F.predict_probs(torch_model, [Image.open(b)], "cpu")
        np.testing.assert_allclose(pa, pb)

    def test_min_fill_matches_report(self):
        from src.report import MIN_FILL
        self.assertEqual(F.MIN_FILL, MIN_FILL)


class SeedSummaryTests(unittest.TestCase):
    def test_seed_sd_read_from_summary_not_hardcoded(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ozet.csv"
            p.write_text("model,mae_ort,mae_sd\nC1,1.1,0.0105\nC2,1.07,0.0123\n", encoding="utf-8")
            self.assertAlmostEqual(F.seed_mae_sd(p), 0.0123)
            self.assertAlmostEqual(F.seed_mae_sd(p, "C1"), 0.0105)
            self.assertIsNone(F.seed_mae_sd(p, "X"))
            self.assertIsNone(F.seed_mae_sd(Path(d) / "yok.csv"))

    def test_train_manifest_uses_reader(self):
        import inspect
        src = inspect.getsource(F.train_final)
        self.assertIn("seed_mae_sd()", src)
        self.assertNotIn("0.008", src)


class VerdictAndLockTests(unittest.TestCase):
    GOOD = {"mae": 1.05, "qwk": 0.70, "pm1": 0.74, "far3": 0.07, "mae_ilk": 1.0, "mae_orta": 1.1}

    def test_verdict_tiers(self):
        self.assertEqual(F.verdict(self.GOOD, CFG)["hukum"], "kaba pipeline hatası saptanmadı")
        border = dict(self.GOOD, mae=1.19)
        self.assertEqual(F.verdict(border, CFG)["hukum"], "sınırda")
        broken = dict(self.GOOD, mae=1.5)
        self.assertEqual(F.verdict(broken, CFG)["hukum"], "pipeline hatası olasılığı")
        for key, bad_value in ("qwk", 0.60), ("pm1", 0.68), ("far3", 0.10), ("mae_ilk", 1.10), ("mae_orta", 1.25):
            v = F.verdict(dict(self.GOOD, **{key: bad_value}), CFG)
            self.assertEqual(v["hukum"], "sınırda", key)
            self.assertIn(key, v["esik_ihlali"])
        self.assertEqual(F.verdict(dict(self.GOOD, qwk=0.5), CFG)["hukum"], "pipeline hatası olasılığı")
        self.assertIn("mae", F.verdict(dict(self.GOOD, mae=1.13), CFG)["dikkat(bilgi, hukme girmez)"])
        self.assertEqual(F.verdict(dict(self.GOOD, mae=1.13), CFG)["hukum"], "kaba pipeline hatası saptanmadı")

    def test_test_locks(self):
        with mock.patch.object(F, "tree_clean", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "temiz"):
                F.check_test_locks()
        with mock.patch.object(F, "tree_clean", return_value=True), mock.patch.object(F, "committed_unchanged", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "commit"):
                F.check_test_locks()
        with tempfile.TemporaryDirectory() as d:
            existing = Path(d) / "pred.csv"
            existing.write_text("x", encoding="utf-8")
            with mock.patch.object(F, "tree_clean", return_value=True), mock.patch.object(F, "committed_unchanged", return_value=True), \
                    mock.patch.object(F, "TEST_PRED_PATH", existing):
                with self.assertRaisesRegex(RuntimeError, "zaten var"):
                    F.check_test_locks()
            kar = Path(d) / "kararlar.md"
            kar.write_text("x " + F.TEST_MARK, encoding="utf-8")
            with mock.patch.object(F, "tree_clean", return_value=True), mock.patch.object(F, "committed_unchanged", return_value=True), \
                    mock.patch.object(F, "TEST_PRED_PATH", Path(d) / "yok.csv"), mock.patch.object(F, "TEST_RESULT_PATH", Path(d) / "yok.json"), \
                    mock.patch.object(F, "KARARLAR_PATH", kar):
                with self.assertRaisesRegex(RuntimeError, "kaydı"):
                    F.check_test_locks()

    def test_training_data_excludes_test_and_has_fixed_size(self):
        self.assertEqual(F.TRAIN_N, 9228)
        import inspect
        src = inspect.getsource(F.train_final)
        self.assertIn("load_pool()", src)
        self.assertNotIn("load_all", src)

    def test_write_config_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "final_config.json"
            p.write_text("{}", encoding="utf-8")
            with mock.patch.object(F, "CONFIG_PATH", p):
                with self.assertRaises(FileExistsError):
                    F.write_config()

    def test_config_pins_temperature_and_thresholds(self):
        self.assertAlmostEqual(CFG["kalibrasyon"]["T"], 1.6282389185579544)
        self.assertEqual(CFG["egitim"]["tohum"], 42)
        self.assertEqual(CFG["egitim"]["epoch"], 6)
        self.assertEqual(CFG["tahmin"]["bant_esikleri"], [0.60, 0.80])


if __name__ == "__main__":
    unittest.main()
