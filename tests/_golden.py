"""Altın rapor fixture'ı için deterministik girdi (sentetik PNG + sentetik norm). Fixture'lar `sinif_tahmini` eklenmeden ÖNCE üretildi
(docs/plan_rapor_entegrasyonu.md §5); yeniden üretmek için: python -m tests._golden --write (yalnız bilinçli bir rapor biçimi değişikliğinde)."""
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from src.measurements.metrics import MEASURES, MEASUREMENT_VERSION

W, H = 512, 362
FIXTURES = Path(__file__).parent / "fixtures"


def synthetic_norms(n=200, seed=0):
    rng = np.random.default_rng(seed)
    norms = pd.DataFrame({k: rng.uniform(0, 1, n) for k in MEASURES})
    norms["doluluk_orani"] = rng.uniform(0.2, 0.4, n)
    norms["renk_sayisi"] = rng.integers(3, 7, n)
    norms["koyu_ton_orani"] = rng.uniform(0.0, 0.1, n)
    norms["renklilik"] = rng.uniform(20, 60, n)
    norms["renklilik_cizim"] = rng.uniform(40, 120, n)
    norms["kenar_yogunlugu_cizim"] = rng.uniform(0.05, 0.4, n)
    norms["cizgi_uzunlugu"] = rng.integers(2000, 6000, n)
    return norms.assign(dosya=[f"x-{i}.jpg" for i in range(n)], sinif=3, duygu="Happiness", surum=MEASUREMENT_VERSION)


def make_image(path, small=False):
    arr = np.full((H, W, 3), 255, np.uint8)
    if small:
        arr[100:110, 100:110] = 0
    else:
        arr[:, : W // 2] = 0
    Image.fromarray(arr).save(path)  # PNG: kayıpsız, platformdan bağımsız


def build(**kwargs):
    """Sabit girdiyle mevcut `build_report`; kwargs yeni parametreleri geçirmek içindir."""
    from src.report import build_report
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "golden.png")
        make_image(path)
        return build_report(path, grade=3, emotion="Happiness", norms=synthetic_norms(), **kwargs)


def canonical(report):
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=False)


if __name__ == "__main__":
    if "--write" not in sys.argv:
        sys.exit("yalnız --write ile fixture yazılır")
    from src.report import format_text
    FIXTURES.mkdir(exist_ok=True)
    r = build()
    (FIXTURES / "rapor_altin.json").write_text(canonical(r), encoding="utf-8", newline="\n")
    (FIXTURES / "rapor_altin.txt").write_text(format_text(r), encoding="utf-8", newline="\n")
    print("yazıldı:", FIXTURES)
