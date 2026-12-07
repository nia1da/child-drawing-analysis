import unittest

from src.composition import annotate


def good():
    return {"tamam": True, "mekan": "dis_mekan", "renkler": ["mavi"],
            "figurler": [{"tur": "insan", "bolge": "merkez", "kesinlik": "kesin"}],
            "nesneler": [{"id": "agac", "bolge": "ust_sol", "kesinlik": "belirsiz"}]}


class ValidateTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(annotate.validate(good()), [])

    def test_unknown_object_and_region(self):
        a = good()
        a["nesneler"][0].update(id="ejderha", bolge="orta")
        self.assertEqual(len(annotate.validate(a)), 2)

    def test_other_needs_text(self):
        a = good()
        a["nesneler"][0].update(id="diger")
        self.assertIn("'diger' için metin gerekli", annotate.validate(a))

    def test_not_completed(self):
        a = good()
        a["tamam"] = False
        self.assertTrue(annotate.validate(a))


if __name__ == "__main__":
    unittest.main()
