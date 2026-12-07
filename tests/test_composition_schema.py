import unittest

try:
    import jsonschema  # noqa: F401  (yalnız .venv-vlm'de kurulu; ana ortamda test atlanır)
except ImportError:
    raise unittest.SkipTest("jsonschema yok (VLM ortamı)")

from src.composition import pilot, schema  # noqa: E402

OK = '{"figures":[{"type":"human","subtype":"cocuk","region":"merkez","visible_action":null}],"objects":[{"id":"agac","text":null,"region":"ust_sol"}],"scene":{"setting":"dis_mekan","elements":["gokyuzu"]},"colors":["mavi"],"unclear":[]}'


class SchemaTest(unittest.TestCase):
    def test_valid_with_prose_and_fence(self):
        obj, errs, banned = schema.check("Here:\n```json\n" + OK + "\n```")
        self.assertEqual((errs, banned), ([], []))
        self.assertEqual(obj["objects"][0]["id"], "agac")

    def test_invalid_region_and_unknown_object(self):
        bad = OK.replace('"ust_sol"', '"orta"').replace('"agac"', '"ejderha"')
        _, errs, _ = schema.check(bad)
        self.assertEqual(len(errs), 2)

    def test_no_json(self):
        self.assertEqual(schema.check("I cannot tell.")[1], ["json_yok"])

    def test_forbidden_words(self):
        txt = OK.replace('"mavi"', '"mavi"') + " The child looks sad."
        self.assertEqual([w.lower() for w in schema.check(txt)[2]], ["sad"])

    def test_braces_inside_strings(self):
        s = OK.replace('"visible_action":null', '"visible_action":"holds a {thing}"')
        self.assertEqual(schema.check(s)[1], [])

    def test_summary_without_objects_key(self):
        recs = [{"sema_hatasi": ["x"], "yasak": [], "cikti": {"figures": []}, "sn": 1.0}]
        s = pilot.summarize(recs)
        self.assertIsNone(s["ortalama_nesne"])
        self.assertEqual(s["sema_uyum_orani"], 0.0)

    def test_summary_excludes_warmup_time(self):
        recs = [{"sema_hatasi": [], "yasak": [], "cikti": {"objects": [], "unclear": []}, "sn": 99, "warmup": True, "tepe_vram_gb": 3.0},
                {"sema_hatasi": [], "yasak": [], "cikti": {"objects": [1], "unclear": []}, "sn": 5, "tepe_vram_gb": 4.0}]
        s = pilot.summarize(recs)
        self.assertEqual((s["sn_medyan"], s["tepe_vram_gb_maks"], s["sema_uyum_orani"]), (5, 4.0, 1.0))


if __name__ == "__main__":
    unittest.main()
