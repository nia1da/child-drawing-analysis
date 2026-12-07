import unittest

import pandas as pd

from src.composition import sample


def synthetic_pool():
    rows = []
    for school in range(12):
        for g in range(1, 9):
            for k in range(14):
                sid = f"{100 + school}-{g}A-{k}"
                for task, letter in (("Happiness", "H"), ("Sadness", "S")):
                    rows.append({"dosya": f"{sid}-{'MF'[k % 2]}-{letter}.jpg", "split": "train", "duygu": task,
                                 "cinsiyet": ["Male", "Female"][k % 2], "ogrenci": sid, "bolum": "train"})
    df = pd.DataFrame(rows)
    df["sinif"] = df.dosya.str.split("-").str[1].str[0].astype(int)
    df["okul"] = df.dosya.str.split("-").str[0]
    return df


def fake_measure(row):
    return float(sum(map(ord, row["dosya"])) % 997)


class SampleTest(unittest.TestCase):
    def setUp(self):
        self.rows, self.dev_schools, _ = sample.build_sample(synthetic_pool(), fake_measure, seed=42)

    def test_sizes(self):
        self.assertEqual(len(self.rows), 50)
        self.assertEqual(sum(r["taraf"] == "dev" for r in self.rows), 15)

    def test_students_unique_and_schools_disjoint(self):
        self.assertEqual(len({r["ogrenci"] for r in self.rows}), 50)
        dev = {r["okul"] for r in self.rows if r["taraf"] == "dev"}
        ev = {r["okul"] for r in self.rows if r["taraf"] == "eval"}
        self.assertFalse(dev & ev)

    def test_every_grade_in_both_sides(self):
        for side in ("dev", "eval"):
            self.assertEqual({r["sinif"] for r in self.rows if r["taraf"] == side}, set(range(1, 9)))

    def test_deterministic(self):
        again, _, _ = sample.build_sample(synthetic_pool(), fake_measure, seed=42)
        self.assertEqual([r["dosya"] for r in self.rows], [r["dosya"] for r in again])

    def test_terciles(self):
        self.assertEqual(sample.terciles([5, 1, 3, 2, 4, 6]), [2, 0, 1, 0, 1, 2])


if __name__ == "__main__":
    unittest.main()
