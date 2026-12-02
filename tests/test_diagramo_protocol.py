"""DiaGraMo protokolü: yol ayrımı (salt okunur veri), CV katları (okul bütünlüğü, test çocuğu yok), deney kaydı. Sentetik; gerçek veri gerekmez."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from src.handwriting.diagramo import io as dio
from src.handwriting.diagramo import protocol as P


class OutPathTest(unittest.TestCase):
    def test_refuses_writing_into_read_only_data_root(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            with mock.patch.object(dio, "DATA", Path(a)), mock.patch.object(dio, "OUT", Path(b)):
                p = dio.out_path("metadata/x.csv"); self.assertTrue(str(p).startswith(str(Path(b).resolve())))
                with mock.patch.object(dio, "OUT", Path(a) / "alt"):                       # OUT, DATA'nın içinde → reddedilir
                    with self.assertRaises(PermissionError):
                        dio.out_path("x.csv")

    def test_find_prefers_out_then_data(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            (Path(a) / "f.csv").write_text("d"); (Path(a) / "g.csv").write_text("d"); (Path(b) / "g.csv").write_text("o")
            with mock.patch.object(dio, "DATA", Path(a)), mock.patch.object(dio, "OUT", Path(b)):
                self.assertEqual(dio.find("f.csv"), Path(a) / "f.csv"); self.assertEqual(dio.find("g.csv"), Path(b) / "g.csv")


class FoldsTest(unittest.TestCase):
    def children(self):
        rng = np.random.default_rng(0)
        rows = []
        for s in range(20):
            for i in range(int(rng.integers(3, 12))):
                rows.append(dict(pid=f"p{s}_{i}", school=f"s{s}", group=int(s % 3 == 0), **{"class": 3 + s % 2}, id_city="city1" if s % 3 else "city2", site_type_ppp="x"))
        ch = pd.DataFrame(rows); ch["city1"] = (ch.id_city == "city1").astype(int); return ch

    def test_folds_keep_schools_whole_and_cover_all(self):
        ch = self.children()
        with mock.patch.object(P, "dev_children", return_value=ch):
            folds, bal = P.make_outer_folds(k=5, seeds=(1, 2), n_candidates=500)
        for rep, g in folds.groupby("rep"):
            self.assertEqual(g.groupby("school").fold.nunique().max(), 1)              # okul tek katta
            self.assertEqual(len(g), len(ch)); self.assertTrue(g.pid.is_unique)
            self.assertEqual(set(g.fold), set(range(5)))
        again, _ = None, None
        with mock.patch.object(P, "dev_children", return_value=ch):
            f2, _ = P.make_outer_folds(k=5, seeds=(1, 2), n_candidates=500)
        pd.testing.assert_frame_equal(folds, f2)                                       # aynı seed → aynı katlar

    def test_log_rejects_unknown_fields(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(dio, "DATA", Path(td) / "d"), mock.patch.object(dio, "OUT", Path(td) / "o"), mock.patch.object(P, "out_path", lambda r: (Path(td) / r)):
            with self.assertRaises(ValueError):
                P.log_experiment(bilinmeyen=1)
            P.log_experiment(deney_id="t1", hipotez="h", metrik="qwk", deger=0.4)
            self.assertEqual(len(pd.read_csv(Path(td) / "experiments_log.csv")), 1)


if __name__ == "__main__":
    unittest.main()
