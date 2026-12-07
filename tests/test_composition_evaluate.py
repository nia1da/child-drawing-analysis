"""Kompozisyon değerlendirme metrikleri: sentetik referans ve model çıktısıyla."""
import unittest

from src.composition import evaluate as ev


def ref(nesneler=(), figurler=(), renkler=("kirmizi",), mekan="dis_mekan", cevre=()):
    return {"nesneler": [{"id": i, "metin": "", "bolge": b, "kesinlik": k} for i, b, k in nesneler],
            "figurler": [{"tur": t, "alt": "", "bolge": b, "kesinlik": "kesin"} for t, b in figurler],
            "renkler": list(renkler), "mekan": mekan, "cevre": list(cevre)}


def out(objects=(), figures=(), colors=(), setting="dis_mekan", elements=()):
    return {"objects": [{"id": i, "region": r} for i, r in objects], "figures": [{"type": t, "region": r} for t, r in figures],
            "scene": {"setting": setting, "elements": list(elements)}, "colors": list(colors), "unclear": []}


class TestEvaluate(unittest.TestCase):
    def test_perfect_match(self):
        r = ref([("agac", "merkez", "kesin")])
        a = ev.evaluate_item(out([("agac", "merkez")], colors=["kirmizi"]), r)
        self.assertEqual((a["tp"], a["fp"], a["fn"], a["halluc"]), (1, 0, 0, 0))
        self.assertEqual(a["renk_jaccard"], 1.0)
        self.assertEqual(a["bolge_tam"], 1)

    def test_hallucination_vs_extra_repeat(self):
        r = ref([("agac", "merkez", "kesin")])
        a = ev.evaluate_item(out([("agac", "merkez"), ("agac", "alt_sol"), ("balon", "ust_sag")]), r)
        self.assertEqual((a["tp"], a["halluc"], a["extra"], a["fn"]), (1, 1, 1, 0))
        self.assertEqual(a["fp"], 2)

    def test_uncertain_reference_is_neutral(self):
        r = ref([("yol", "merkez", "belirsiz")])
        a = ev.evaluate_item(out([("yol", "merkez")]), r)
        self.assertEqual((a["tp"], a["fp"], a["fn"], a["neutral"], a["halluc"]), (0, 0, 0, 1, 0))
        a = ev.evaluate_item(out([]), r)
        self.assertEqual(a["fn"], 0)

    def test_missing_and_diger_excluded(self):
        r = ref([("agac", "merkez", "kesin"), ("diger", "merkez", "kesin")])
        a = ev.evaluate_item(out([]), r)
        self.assertEqual((a["fn"], a["ref_kesin"], a["r_diger"]), (1, 1, 1))

    def test_region_neighbor_and_multi(self):
        r = ref([("ev_bina", "ust_sol", "kesin"), ("bulut", "birden_cok_bolge", "kesin")])
        a = ev.evaluate_item(out([("ev_bina", "ust_orta"), ("bulut", "merkez")]), r)
        self.assertEqual((a["bolge_n"], a["bolge_tam"], a["bolge_komsu"], a["bolge_atlanan"]), (1, 0, 1, 1))
        self.assertFalse(ev.region_near("ust_sol", "alt_sag"))

    def test_invalid_ids_strict_vs_lenient(self):
        o = out([("cocuk", "merkez"), ("uzay_gemisi", "merkez")])
        r = ref(figurler=[("insan", "merkez")])
        s, l = ev.evaluate_item(o, r, True), ev.evaluate_item(o, r, False)
        self.assertEqual((s["gecersiz"], s["fig_tp"]), (2, 0))
        self.assertEqual((l["gecersiz"], l["fig_tp"]), (1, 1))

    def test_malformed_output_does_not_crash(self):
        a = ev.evaluate_item({"objects": [None, {"id": "agac"}], "figures": "x", "colors": "kirmizi", "scene": []}, ref([("agac", "merkez", "kesin")]))
        self.assertEqual(a["tp"], 1)
        self.assertEqual(a["bolge_n"], 0)

    def test_scene_unknown_reference_skipped(self):
        a = ev.evaluate_item(out(setting="ic_mekan"), ref(mekan="belirsiz"))
        self.assertIsNone(a["mekan_dogru"])
        self.assertEqual(ev.aggregate([a])["mekan_degerlendirilen"], 0)

    def test_aggregate_and_bootstrap_deterministic(self):
        items = [ev.evaluate_item(out([("agac", "merkez")]), ref([("agac", "merkez", "kesin")])),
                 ev.evaluate_item(out([("balon", "merkez")]), ref([("agac", "merkez", "kesin")]))]
        g = ev.aggregate(items)
        self.assertEqual((g["precision"], g["recall"], g["halusinasyon_orani"]), (0.5, 0.5, 0.5))
        self.assertEqual(ev.bootstrap(items, lambda a: a["precision"]), ev.bootstrap(items, lambda a: a["precision"]))


if __name__ == "__main__":
    unittest.main()
