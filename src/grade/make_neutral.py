"""python -m src.grade.make_neutral : havuzdaki (train + val) görüntülerin iz-nötr kopyalarını üretir (CPU).
Test görselleri işlenmez. Çıktı: data/ciktilar/sinif_duzeyi/notr/<dosya>.png (kayıpsız)."""
import time
from multiprocessing import Pool

from PIL import Image

from .data import load_pool
from .neutral import neutralize
from .paths import image_path, out_path


def neutral_path(dosya):
    return out_path("notr", dosya.replace(".jpg", ".png"))


def _one(item):
    dosya, src = item
    dst = neutral_path(dosya)
    if not dst.exists():
        neutralize(Image.open(src).convert("RGB")).save(dst, compress_level=1)
    return dosya


if __name__ == "__main__":
    t0 = time.time()
    pool = load_pool()
    items = [(r.dosya, image_path(r)) for r in pool.itertuples()]
    with Pool(10) as p:
        n = sum(1 for _ in p.imap_unordered(_one, items, chunksize=50))
    print(f"{n} nötr görüntü, {(time.time() - t0) / 60:.1f} dk")
