"""Rapora sınıf düzeyi tahmini entegrasyonu (docs/plan_rapor_entegrasyonu.md): sentetik, checkpoint/GPU/KIDO gerekmez."""
import ast
import builtins
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from src import report as R
from src.grade import final as F
from src.grade import presentation as P
from src.grade.calibrate import from_logits
from tests import _golden as G

SRC = Path(__file__).resolve().parents[1] / "src"


def probs(center=3.0, sharp=2.5):
    return from_logits(((center - np.arange(1, 8)) * sharp)[None])[0]


def fake_prediction(center=4.0, sharp=2.5, quality=None):
    q = {"boyut_notu": None, "cihaz": "cuda", "kucuk_cizim": False, **(quality or {})}
    return F.describe(probs(center, sharp), F.default_config(), q, {"surum": "sinif-c2-ham-v1"})


def all_norms():
    parts = [G.synthetic_norms(200, seed=1).assign(sinif=g, duygu=e) for g in (3, 5, 7) for e in ("Happiness", "Sadness")]
    return pd.concat(parts, ignore_index=True)


def build(grade=3, **kw):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "golden.png")
        G.make_image(path)
        return R.build_report(path, grade=grade, emotion="Happiness", norms=all_norms(), **kw)


class GoldenTests(unittest.TestCase):
    def test_default_report_equals_pre_change_snapshot(self):
        r = G.build()
        self.assertNotIn("sinif_tahmini", r)
        self.assertEqual(G.canonical(r), (G.FIXTURES / "rapor_altin.json").read_text(encoding="utf-8"))
        self.assertEqual(R.format_text(r), (G.FIXTURES / "rapor_altin.txt").read_text(encoding="utf-8"))

    def test_with_section_old_keys_unchanged_and_position(self):
        old = build()
        with mock.patch.object(F, "predict_grade", return_value=fake_prediction()):
            new = build(sinif_tahmini=True)
        self.assertEqual(list(new)[-2:], ["sinif_tahmini", "not"])
        self.assertEqual([k for k in new if k != "sinif_tahmini"], list(old))
        self.assertEqual({k: v for k, v in new.items() if k != "sinif_tahmini"}, old)
        old_text, new_text = R.format_text(old), R.format_text(new)
        self.assertTrue(new_text.startswith(old_text.rsplit("\n\n", 1)[0]))  # eski gövde aynı, blok `not`'tan önce
        self.assertTrue(new_text.endswith(old["not"]))


class RegisteredGradeIsolationTests(unittest.TestCase):
    def test_section_and_block_independent_of_registered_grade(self):
        seen = []

        def fake(path, **kw):
            seen.append(kw)
            return fake_prediction()
        with mock.patch.object(F, "predict_grade", side_effect=fake):
            a, b = build(grade=3, sinif_tahmini=True), build(grade=7, sinif_tahmini=True)
        self.assertEqual(a["sinif_tahmini"], b["sinif_tahmini"])
        self.assertEqual(set(seen[0]), {"small_drawing"})  # kayıtlı sınıf/görev geçirilmedi

        def block(r):
            return R.format_text(r).split("Sınıf düzeyi benzerliği", 1)[1].split("\n\n")[0]
        self.assertEqual(block(a), block(b))
        self.assertNotEqual(a["karsilastirma_grubu"]["sinif"], b["karsilastirma_grubu"]["sinif"])

    def test_no_difference_keys_words_or_registered_value(self):
        with mock.patch.object(F, "predict_grade", return_value=fake_prediction()):
            r = build(grade=5, sinif_tahmini=True)
        keys = {k.lower() for k in r["sinif_tahmini"]} | {k.lower() for k in r["sinif_tahmini"]["quality"]}
        for bad in ("kayitli", "fark", "aralikta", "registered", "grade_registered"):
            self.assertFalse(any(bad in k for k in keys), (bad, keys))
        values = json.dumps({k: v for k, v in r["sinif_tahmini"].items() if k != "sinirlamalar"}, ensure_ascii=False).lower()
        self.assertNotIn("kayıtlı", values)
        block = R.format_text(r).split("Sınıf düzeyi benzerliği", 1)[1].replace(P.FIXED_NOTE, "")
        self.assertNotIn("kayıtlı", block)
        self.assertNotIn("⚠", block)
        self.assertNotIn("Görüşme", block)
        self.assertEqual(P.forbidden_hits(P.section_text(r["sinif_tahmini"])), [])

    def test_forbidden_scan_all_variants(self):
        for q in ({}, {"kucuk_cizim": True}, {"cihaz": "cpu"}, {"egitim_havuzunda": True}, {"boyut_notu": "görüntü boyutu 1x1"}):
            for sharp in (6.0, 2.5, 0.6):
                sec = F.to_section(fake_prediction(sharp=sharp, quality=q))
                self.assertEqual(P.forbidden_hits(P.section_text(sec)), [])
        self.assertEqual(P.forbidden_hits(" ".join(P.LIMITS) + P.FIXED_NOTE), [])


class ErrorIsolationTests(unittest.TestCase):
    def assert_failed_but_report_ok(self, reason=None):
        base = build()
        r = build(sinif_tahmini=True)
        sec = r["sinif_tahmini"]
        self.assertEqual(sec["durum"], "çalışmadı")
        if reason:
            self.assertEqual(sec["neden"], reason)
        self.assertEqual({k: v for k, v in r.items() if k != "sinif_tahmini"}, base)
        self.assertIn("Sınıf düzeyi benzerliği: çalışmadı", R.format_text(r))
        with tempfile.TemporaryDirectory() as d:
            R.save(r, d)

    def test_module_missing(self):
        with mock.patch.dict(sys.modules, {"src.grade": None}):
            self.assert_failed_but_report_ok("bagimlilik_yok")

    def test_import_side_effect_error(self):
        real = builtins.__import__

        def imp(name, globals=None, locals=None, fromlist=(), level=0):
            if level == 1 and fromlist and "final" in fromlist and (globals or {}).get("__name__") == "src.report":
                raise OSError("git yok")
            return real(name, globals, locals, fromlist, level)
        with mock.patch("builtins.__import__", imp):
            self.assert_failed_but_report_ok("OSError: git yok")

    def test_unavailable_reasons(self):
        for reason in ("model_yok", "hash_uyusmuyor", "yapilandirma_degismis", "bozuk_goruntu"):
            with mock.patch.object(F, "predict_grade", return_value=F.GradeUnavailable(reason)):
                self.assert_failed_but_report_ok(reason)

    def test_predict_raises(self):
        with mock.patch.object(F, "predict_grade", side_effect=RuntimeError("boom")):
            self.assert_failed_but_report_ok("RuntimeError: boom")

    def test_real_predict_without_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            missing = Path(d) / "yok.pt"
            with mock.patch.object(F, "resolve_checkpoint", return_value=missing):
                F._MODEL_CACHE.clear()
                self.assert_failed_but_report_ok("model_yok")

    def test_missing_and_corrupt_image_reasons(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bozuk.png")
            Path(bad).write_bytes(b"yok")
            self.assertEqual(F.predict_grade(os.path.join(d, "x.png")), F.GradeUnavailable("goruntu_yok"))
            self.assertEqual(F.predict_grade(bad), F.GradeUnavailable("bozuk_goruntu"))

    def test_predict_grade_never_raises(self):
        with mock.patch.object(F, "_predict", side_effect=ValueError("x")):
            self.assertIsInstance(F.predict_grade("x.png"), F.GradeUnavailable)

    def test_cuda_failure_falls_back_to_cpu_once(self):
        calls = []

        def probs_fn(model, imgs, device, batch=16):
            calls.append(device)
            if device == "cuda":
                raise RuntimeError("CUDA out of memory")
            return np.array([probs()])
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.png")
            G.make_image(path)
            with mock.patch.object(F, "_load_checked", return_value=(object(), {"checkpoint_sha256": "h"})), \
                    mock.patch.object(F, "predict_probs", side_effect=probs_fn), contextlib.redirect_stdout(io.StringIO()):
                out = F.predict_grade(path, device="cuda", small_drawing=False)
        self.assertEqual(calls, ["cuda", "cpu"])
        self.assertEqual(out.quality["cihaz"], "cpu")


class PoolAndTextFallbackTests(unittest.TestCase):
    def test_pool_flag_from_filename_not_registered_grade(self):
        F._POOL_FILES.clear()
        F._POOL_FILES.append({"golden.png"})  # val dosyası: normda (train) yok ama havuzda
        try:
            with mock.patch.object(F, "predict_grade", return_value=fake_prediction()):
                a, b = build(grade=3, sinif_tahmini=True), build(grade=7, sinif_tahmini=True)
            self.assertTrue(a["sinif_tahmini"]["quality"]["egitim_havuzunda"])
            self.assertEqual(a["sinif_tahmini"], b["sinif_tahmini"])
            self.assertFalse(a["normda_mi"])
        finally:
            F._POOL_FILES.clear()

    def test_pool_unknown_falls_back_to_norm_membership(self):
        with mock.patch.object(F, "in_training_pool", return_value=None), \
                mock.patch.object(F, "predict_grade", return_value=fake_prediction()):
            r = build(sinif_tahmini=True)
        self.assertFalse(r["sinif_tahmini"]["quality"]["egitim_havuzunda"])

    def test_text_path_survives_missing_presentation(self):
        with mock.patch.object(F, "predict_grade", return_value=fake_prediction()):
            r = build(sinif_tahmini=True)
        with mock.patch.dict(sys.modules, {"src.grade": None, "src.grade.presentation": None}):
            text = R.format_text(r)
        self.assertIn("Sınıf düzeyi benzerliği: çalışmadı", text)


class DeviceAndConfigTests(unittest.TestCase):
    def test_cpu_note_in_text_and_cihaz_in_json(self):
        sec = F.to_section(fake_prediction(quality={"cihaz": "cpu"}))
        self.assertEqual(sec["quality"]["cihaz"], "cpu")
        self.assertIn("CPU (fp32)", P.section_text(sec))
        self.assertNotIn("CPU (fp32)", P.section_text(F.to_section(fake_prediction())))

    def test_pool_note(self):
        sec = F.to_section(fake_prediction())
        sec["quality"]["egitim_havuzunda"] = True
        self.assertIn("eğitiminde kullanılmış", P.section_text(sec))

    def test_json_roundtrip_has_no_numpy(self):
        sec = F.to_section(fake_prediction())
        self.assertEqual(json.loads(json.dumps(sec)), sec)

    def test_config_hash_line_ending_independent(self):
        with tempfile.TemporaryDirectory() as d:
            lf, crlf = Path(d) / "lf.json", Path(d) / "crlf.json"
            lf.write_bytes(b'{"a": 1}\n{"b": 2}\n')
            crlf.write_bytes(b'{"a": 1}\r\n{"b": 2}\r\n')
            self.assertEqual(F.config_hash(lf), F.config_hash(crlf))
            self.assertEqual(F.config_hashes(lf), F.config_hashes(crlf))
        manifest = json.loads(F.MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertIn(manifest["config_sha256"], F.config_hashes())  # depodaki manifest depodaki yapılandırmayla uyuşuyor

    def test_changed_config_detected(self):
        with mock.patch.object(F, "config_hashes", return_value={"yanlis"}):
            self.assertEqual(F._load_checked("cpu", Path("x.pt")), F.GradeUnavailable("yapilandirma_degismis"))

    def test_model_cache_loads_once(self):
        F._MODEL_CACHE.clear()
        with tempfile.TemporaryDirectory() as d:
            ck, mf = Path(d) / "m.pt", Path(d) / "m.json"
            ck.write_bytes(b"x")
            mf.write_text(json.dumps({"checkpoint_sha256": F.sha256_file(ck)}), encoding="utf-8")
            with mock.patch.object(F, "empty_model") as em, mock.patch("torch.load", return_value={}):
                F.load_model("cpu", ck, mf)
                F.load_model("cpu", ck, mf)
                self.assertEqual(em.call_count, 1)
        F._MODEL_CACHE.clear()

    def test_resolve_checkpoint_env_first(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.pt"
            p.write_bytes(b"1")
            with mock.patch.dict(os.environ, {F.ENV_CKPT: str(p)}):
                self.assertEqual(F.resolve_checkpoint(), p)


class CliTests(unittest.TestCase):
    def run_cli(self, names, *extra):
        with tempfile.TemporaryDirectory() as d:
            paths = [os.path.join(d, n) for n in names]
            for p in paths:
                G.make_image(p)
            buf = io.StringIO()
            pair = {"modul": "cizim_cift", "kaynak": {"dosyalar": list(names)}, "ayrisma": {"durum": "çalışmadı", "neden": "x"}, "not": "n"}
            with mock.patch.object(R.task_fit, "load_model_norms", side_effect=OSError("yok")), \
                    mock.patch.object(R, "load_norms", return_value=all_norms()), \
                    mock.patch.object(R, "build_pair_report", return_value=pair), contextlib.redirect_stdout(buf):
                R.main([*paths, "--out", d, *extra])
            return buf.getvalue()

    def test_default_cli_has_no_grade_block(self):
        self.assertNotIn("Sınıf düzeyi benzerliği", self.run_cli(["101-3B-1-F-H.png"]))

    def test_flag_adds_block(self):
        with mock.patch.object(F, "predict_grade", return_value=fake_prediction()):
            out = self.run_cli(["101-3B-1-F-H.png"], "--sinif-tahmini")
        self.assertIn("Sınıf düzeyi benzerliği (yardımcı bilgi)", out)

    def test_pair_call_drops_blocks(self):
        with mock.patch.object(F, "predict_grade", return_value=fake_prediction()) as pg:
            out = self.run_cli(["101-3B-1-F-H.png", "101-3B-1-F-S.png"], "--sinif-tahmini")
        pg.assert_not_called()
        self.assertNotIn("Sınıf düzeyi benzerliği (", out)


def imported_modules(path):
    mods = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            mods |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            base = "." * node.level + (node.module or "")
            mods.add(base)
            mods |= {base + a.name if base.endswith(".") else f"{base}.{a.name}" for a in node.names}
    return mods


class IndependenceTests(unittest.TestCase):
    DRAWING = ("report", "grade", "measurements", "data", "config", "task_fit")

    def test_handwriting_does_not_import_drawing_modules(self):
        for f in (SRC / "handwriting").rglob("*.py"):
            for m in imported_modules(f):
                bare = m.lstrip(".")
                if m.startswith("src."):
                    bare = m[4:]
                elif m.startswith(".."):
                    pass
                else:
                    continue  # tek noktalı göreli içe aktarma kendi paketinin içindedir
                self.assertNotIn(bare.split(".")[0], self.DRAWING, f"{f}: {m}")

    def test_drawing_does_not_import_handwriting_or_speech(self):
        for f in list((SRC / "grade").rglob("*.py")) + [SRC / "report.py"]:
            for m in imported_modules(f):
                self.assertNotIn("handwriting", m, f"{f}: {m}")
                self.assertFalse(any(x in m for x in ("speech", "konusma")), f"{f}: {m}")

    def test_report_does_not_import_grade_at_top_level(self):
        tree = ast.parse((SRC / "report.py").read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                mods = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
                self.assertFalse(any(m == "grade" or m.startswith(("grade.", "src.grade")) for m in mods), ast.unparse(node))


if __name__ == "__main__":
    unittest.main()
