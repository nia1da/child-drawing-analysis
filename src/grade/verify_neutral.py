"""python -m src.grade.verify_neutral : nötrleme doğrulaması (CPU).
(a) çizim içeriği korunuyor mu: 26 ölçümün özgün ve nötr görüntüde uyumu (Spearman, ortanca mutlak fark);
(b) iz silindi mi: kenar/kâğıt izi sondası (HGB regresyon, P-şube) özgün ve nötr görüntüde.
Çıktı: nötr ölçüm tablosu ve sonuç CSV'leri. Test görseli yok."""
import numpy as np
import pandas as pd
from multiprocessing import Pool
from PIL import Image
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor

from src.measurements.mask import crop_border
from src.measurements.metrics import measure_image

from . import models as M
from .data import load_pool
from .features import FEATURES, artifact_features
from .make_neutral import neutral_path
from .metrics import K, summarize
from .paths import out_path
from .run_ab import _cv_predict


def _row(dosya):
    img = Image.open(neutral_path(dosya)).convert("RGB")
    return {"dosya": dosya, **measure_image(crop_border(img)), **artifact_features(img)}


def build():
    pool = load_pool()
    with Pool(10) as p:
        rows = p.map(_row, list(pool.dosya), chunksize=50)
    t = pd.DataFrame(rows)
    t.to_csv(out_path("ozellikler_notr.csv"), index=False, encoding="utf-8")
    return t


def analyze(neutral):
    orig = pd.read_csv(out_path("ozellikler.csv"), encoding="utf-8")
    assert (orig.dosya == neutral.dosya).all()
    rows = []
    for c in FEATURES:
        a, b = orig[c].values.astype(float), neutral[c].values.astype(float)
        ok = ~(np.isnan(a) | np.isnan(b))
        rows.append({"olcum": c, "spearman": spearmanr(a[ok], b[ok])[0], "ortanca_mutlak_fark": float(np.median(np.abs(a[ok] - b[ok]))),
                     "ortanca_ozgun": float(np.median(a[ok])), "ortalama_ozgun": float(a[ok].mean()), "ortalama_notr": float(b[ok].mean())})
    conc = pd.DataFrame(rows)
    conc.to_csv(out_path("notr_uyum.csv"), index=False, encoding="utf-8")
    print(conc.round(3).to_string(index=False))
    # izin silindiği: sınıf tahmini sondası, dosya boyutu hariç (PNG ve JPEG boyutu karşılaştırılamaz)
    folds = pd.read_csv(out_path("folds.csv"), encoding="utf-8")
    pool = load_pool()
    y = pool.sinif.values
    art = [c for c in neutral.columns if c.startswith("artifact_") and c not in ("artifact_genislik", "artifact_yukseklik")]
    res = []
    for proto in ("sube", "okul"):
        kat = folds[f"kat_{proto}_s42"].values
        for name, tab in (("ozgun", orig), ("notr", neutral)):
            X = tab[art].values.astype(float)
            pred = np.clip(np.rint(_cv_predict(X, y, kat, lambda: HistGradientBoostingRegressor(random_state=0, **M.HGB))), 1, K).astype(int)
            s = summarize(y, pred)
            res.append({"protokol": proto, "girdi": name, "mae": s["mae"], "qwk": s["qwk"],
                        "mae_hep_medyan": np.abs(y - int(np.median(y))).mean()})
    r = pd.DataFrame(res)
    r.to_csv(out_path("notr_iz_sondasi.csv"), index=False, encoding="utf-8")
    print(r.round(3).to_string(index=False))


if __name__ == "__main__":
    analyze(build())
