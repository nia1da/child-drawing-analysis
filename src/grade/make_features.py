"""python -m src.grade.make_features : ölçüm + kenar izi tablosunu üretir (CPU, çok işlemli)."""
import time

from . import features
from .data import load_pool

if __name__ == "__main__":
    t0 = time.time()
    pool = load_pool()
    table = features.build(pool)
    print(f"{len(table)} çizim, {table.shape[1]} sütun, {(time.time() - t0) / 60:.1f} dk -> {features.features_path()}")
