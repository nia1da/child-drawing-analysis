"""B1: tüm geliştirme havuzu için ölçüm tablosu (+ A2/A3 için tarama ve kenar izi özellikleri).

Ölçümler `src.measurements.metrics` (sürüm 3, maske değişmez). Model girdisi yalnız FEATURES (= MEASURES);
`artifact_*` sütunları (kenar şeridi, kâğıt rengi, dosya boyutu) yalnızca sızıntı sondası içindir, modele girmez.
"""
import os
from multiprocessing import Pool

import numpy as np
import pandas as pd
from PIL import Image

from src.measurements.mask import CROP, crop_border, to_hsv
from src.measurements.metrics import MEASUREMENT_VERSION, MEASURES, measure_image

from .paths import image_path, out_path

FEATURES = list(MEASURES)  # model girdisi: yalnız bunlar
CORNER = 40


def artifact_features(img):
    """img: kırpılmamış PIL RGB. Kenar şeridi, köşe, kâğıt rengi: tarama/parti izi göstergeleri."""
    g = np.asarray(img.convert("L"), dtype=np.float32)
    h, w = g.shape
    c = CROP
    out = {"artifact_genislik": w, "artifact_yukseklik": h}
    strips = {"ust": g[:c], "alt": g[h - c:], "sol": g[:, :c], "sag": g[:, w - c:]}
    inner = {"ust": g[c:c + 10], "alt": g[h - c - 10:h - c], "sol": g[:, c:c + 10], "sag": g[:, w - c - 10:w - c]}
    for k, s in strips.items():
        out[f"artifact_kenar_{k}"] = float(s.mean())
        out[f"artifact_kenar_koyu_{k}"] = float((s < 200).mean())
        out[f"artifact_ic_{k}"] = float(inner[k].mean())
    inside = g[c:h - c, c:w - c]
    corners = {"ust_sol": (slice(0, CORNER), slice(0, CORNER)), "ust_sag": (slice(0, CORNER), slice(-CORNER, None)),
               "alt_sol": (slice(-CORNER, None), slice(0, CORNER)), "alt_sag": (slice(-CORNER, None), slice(-CORNER, None))}
    for name, (ys, xs) in corners.items():
        out[f"artifact_kose_koyu_{name}"] = float((inside[ys, xs] < 150).mean())
    hsv = to_hsv(img)[c:h - c, c:w - c]
    paper = (hsv[..., 2] > 200) & (hsv[..., 1] < 40)
    rgb = np.asarray(img)[c:h - c, c:w - c]
    out["artifact_kagit_oran"] = float(paper.mean())
    if paper.any():
        med = np.median(rgb[paper], axis=0)
        out.update(artifact_kagit_r=float(med[0]), artifact_kagit_g=float(med[1]), artifact_kagit_b=float(med[2]),
                   artifact_kagit_std=float(inside[paper].std()))
    else:
        out.update(artifact_kagit_r=np.nan, artifact_kagit_g=np.nan, artifact_kagit_b=np.nan, artifact_kagit_std=np.nan)
    return out


def _row(item):
    dosya, path = item
    img = Image.open(path).convert("RGB")
    m = measure_image(crop_border(img))
    return {"dosya": dosya, **m, **artifact_features(img), "artifact_dosya_boyutu": os.path.getsize(path)}


def features_path():
    return out_path("ozellikler.csv")


def build(pool, processes=10, path=None):
    items = [(r.dosya, image_path(r)) for r in pool.itertuples()]
    with Pool(processes) as p:
        rows = p.map(_row, items, chunksize=50)
    table = pd.DataFrame(rows)
    table["olcum_surumu"] = MEASUREMENT_VERSION
    table.to_csv(path or features_path(), index=False, encoding="utf-8")
    return table


def load(path=None):
    t = pd.read_csv(path or features_path(), encoding="utf-8")
    if set(t.olcum_surumu.unique()) != {MEASUREMENT_VERSION}:
        raise RuntimeError("Ölçüm sürümü uyuşmuyor: özellik tablosunu yeniden üret.")
    return t
