import os
import tempfile
import unittest

import numpy as np
from PIL import Image

try:
    import jsonschema  # noqa: F401
    HAS_JSONSCHEMA = True
except ImportError:  # yalnız .venv-vlm'de kurulu
    HAS_JSONSCHEMA = False

from src.composition import rule, vlm


def page(draw):
    img = np.full((362, 512, 3), 255, np.uint8)
    draw(img)
    f = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    f.close()
    Image.fromarray(img).save(f.name)
    return f.name


class RuleTest(unittest.TestCase):
    def test_red_square_top_left(self):
        path = page(lambda im: im[60:140, 60:200].__setitem__(slice(None), (220, 20, 20)))
        try:
            r = rule.rule_summary(path)
        finally:
            os.unlink(path)
        self.assertEqual(r["renkler"][0], "kirmizi")
        self.assertIn("ust_sol", r["dolu_bolgeler"])
        self.assertNotIn("alt_sag", r["dolu_bolgeler"])
        self.assertEqual(r["semantik"], {})
        self.assertEqual(r["kaynak"]["yaklasim"], "A")

    def test_black_ink_adds_black(self):
        path = page(lambda im: im[150:210, 200:320].__setitem__(slice(None), (0, 0, 0)))
        try:
            r = rule.rule_summary(path)
        finally:
            os.unlink(path)
        self.assertIn("siyah", r["renkler"])

    def test_hybrid_prompt_appends_facts_only(self):
        out = vlm.hybrid_prompt("BASE", {"renkler": ["mavi"], "dolu_bolgeler": ["merkez", "alt_orta"]})
        self.assertTrue(out.startswith("BASE"))
        self.assertIn("hues present: mavi", out)
        self.assertIn("merkez, alt_orta", out)

    @unittest.skipUnless(HAS_JSONSCHEMA, "jsonschema yok (VLM ortamı)")
    def test_prompts_have_no_emotion_words(self):
        from src.composition import schema
        for v in ("v2",):
            self.assertEqual(schema.FORBIDDEN.findall(vlm.load_prompt(v)), [], v)
            self.assertNotIn("child", vlm.load_prompt(v).lower())


if __name__ == "__main__":
    unittest.main()


class ConsistencyTest(unittest.TestCase):
    @unittest.skipUnless(HAS_JSONSCHEMA, "jsonschema yok (VLM ortamı)")
    def test_claim_check(self):
        from src.composition.consistency import claim_check
        rule_ = {"dolu_bolgeler": ["merkez"], "renkler": ["mavi", "siyah"]}
        out = {"figures": [{"region": "merkez"}], "objects": [{"region": "ust_sol"}, {"region": "birden_cok_bolge"}],
               "colors": ["mavi", "kirmizi", "gri"]}
        r = claim_check(out, rule_)
        self.assertEqual((r["bolge_beyani"], r["bos_bolge"], r["renk_beyani"], r["renk_destek_yok"]), (2, 1, 2, 1))
