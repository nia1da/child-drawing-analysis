"""Nihai el yazısı rapor hattı: ön işleme, ölçek kararı, kalite kapıları, rapor şeması ve ifade sınırları (sentetik girdilerle; model dosyası yoksa model testleri atlanır)."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from src.handwriting.diagramo import final_report as R


def synth(path, size=R.RENDER_SIZE, lines=5, noisy=False):
    W, H = size
    im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(0)
    for k in range(lines):
        y = 120 + k * 44
        for x in range(150, W - 200, 30):
            d.line([(x, y), (x + 12, y - 30 - int(rng.integers(0, 6))), (x + 24, y)], fill=0, width=3)
    if noisy:
        a = (np.asarray(im).astype(np.float32) * 0.55 + 70 + np.linspace(0, 40, W)[None, :]).astype(np.int16) + rng.integers(-12, 12, (H, W)); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im.save(path); return path


class TestPre(unittest.TestCase):
    def test_scale_decision(self):
        self.assertEqual(R.scale_decision(R.RENDER_SIZE, None)[::2], (4.0, True))
        self.assertEqual(R.scale_decision((700, 408), None)[0], None)           # ölçek yok → tahmin yok
        self.assertEqual(R.scale_decision((700, 408), 3.0)[0], 3.0)
        self.assertFalse(R.scale_decision((700, 408), 3.0)[2])                    # tablet tuvali değil
        self.assertEqual(R.scale_decision(R.RENDER_SIZE, 3.0)[0], 3.0)           # render boyutunda ama başka ölçek verildi: kullanıcı ölçeği

    def test_ink_mask_render_uses_128(self):
        with tempfile.TemporaryDirectory() as d:
            p = synth(Path(d) / "a.png"); g = R.load_gray(p)
            ink, m = R.ink_mask(g)
            self.assertTrue(np.array_equal(ink, g < 128)); self.assertIn("eşik128", m)

    def test_render_size_but_photo_not_render(self):
        with tempfile.TemporaryDirectory() as d:
            g = R.load_gray(synth(Path(d) / "n.png", noisy=True))
        self.assertFalse(R.is_bilevel(g)); self.assertIsNone(R.scale_decision(R.RENDER_SIZE, None, False)[0])
        self.assertEqual(R.scale_decision(R.RENDER_SIZE, None, True)[0], 4.0)

    def test_ink_mask_photo_path(self):
        with tempfile.TemporaryDirectory() as d:
            p = synth(Path(d) / "b.png", size=(900, 520), noisy=True); g = R.load_gray(p)
            ink, m = R.ink_mask(g)
            self.assertIn("Otsu", m); self.assertTrue(0.001 < ink.mean() < 0.2)

    def test_percentile(self):
        self.assertAlmostEqual(R._pct(5, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]), 45.0)


class TestReport(unittest.TestCase):
    def test_no_scale_no_prediction(self):
        with tempfile.TemporaryDirectory() as d:
            rep = R.build_report(synth(Path(d) / "c.png", size=(700, 408)), "dictation", None)
        self.assertEqual(rep["kalite"]["durum"], "tahmin_yok"); self.assertEqual(rep["olcumler"], []); self.assertEqual(rep["hls_tahminleri"]["maddeler"], [])
        self.assertIn("ölçek", rep["genel_degerlendirme"].lower())
        txt = R.render_text(rep)
        self.assertIn("üretilmedi", txt)

    def test_scheme_and_wording(self):
        try:
            R.load_models()
        except FileNotFoundError:
            self.skipTest("nihai model dosyaları yok (yerel veri)")
        with tempfile.TemporaryDirectory() as d:
            rep = R.build_report(synth(Path(d) / "e.png"), "copy", None, explain=False)
        self.assertEqual(rep["sema"], R.SCHEMA)
        for k in ("girdi", "kalite", "olcumler", "hls_tahminleri", "dikkat_ceken", "genel_degerlendirme", "sinirlamalar"):
            self.assertIn(k, rep)
        if rep["kalite"]["durum"] != "tahmin_yok":
            ms = rep["hls_tahminleri"]["maddeler"]; self.assertEqual([m["madde"] for m in ms], R.TARGETS)
            for m in ms:
                self.assertIn(m["tahmin_sinif"], (1, 2, 3, 4, 5)); self.assertIn("ara_degerler", m["olcek"])
                self.assertNotIn("guven", json.dumps(m, ensure_ascii=False).lower().replace("güven", "guven").replace("guven yüzdesi", ""))
        txt = R.render_text(rep)
        body = txt.split("## 5. Sınırlamalar")[0]
        for bad in ("disgrafi var", "gelişim geriliği var", "risk skoru:", "tanı:", "sağlıklı akran normu:", "%80 aralık"):
            self.assertNotIn(bad, body)
        self.assertIn("uzman değerlendirmesi değildir", txt)
        self.assertIn("yaş normu ya da sağlıklı akran normu **değildir**", txt)
        self.assertTrue(json.dumps(rep, default=float))

    def test_measure_scale_flags(self):
        names = {m[0]: m for m in R.MEAS}
        for k in ("xh_tb", "pitch_tb", "skel_len_tb", "rbbox_area_frac"):
            self.assertTrue(names[k][4])                                          # ölçek gerektirir
        for k in ("xh_over_pitch", "wobble_over_xh", "pitch_cv"):
            self.assertFalse(names[k][4])

    def test_codebook_directions(self):
        from src.handwriting.diagramo import io
        cb = io.RAW / "info" / "Codebook.xlsx"
        try:
            import openpyxl  # noqa: F401
        except ImportError:
            cb = None
        if cb is not None and cb.exists():
            import pandas as pd
            d = pd.read_excel(cb, header=None).astype(str).set_index(0)[2]
            self.assertIn(R.ITEMS["layout"]["bir"].split(" (")[0], d["hls_dictat_c_page_layout"])
            self.assertIn(R.ITEMS["letter"]["bes"].split(" (")[0], d["hls_dictat_d_letter_formation"])
            self.assertIn(R.ITEMS["alter"]["bes"].split(" (")[0], d["hls_dictat_e_alterations"])
        self.assertIn("very good layout", R.ITEMS["layout"]["bir"]); self.assertIn("very poor layout", R.ITEMS["layout"]["bes"])
        self.assertIn("well formed", R.ITEMS["letter"]["bir"]); self.assertIn("poorly formed", R.ITEMS["letter"]["bes"])
        self.assertIn("no additional", R.ITEMS["alter"]["bir"]); self.assertIn("most words", R.ITEMS["alter"]["bes"])


if __name__ == "__main__":
    unittest.main()
