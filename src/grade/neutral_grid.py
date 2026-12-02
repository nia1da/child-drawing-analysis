"""python -m src.grade.neutral_grid : iz-nötr girdinin görsel karşılaştırması (CPU, kalıcı deney çıktısı).

Havuzdan (train+val; test yok) tohum 42 ile her sınıf düzeyinden 2 çizim seçilir; her biri "özgün | nötr" yan yana.
Çıktı: data/ciktilar/sinif_duzeyi/notr_ornekler.jpg + notr_ornekler_liste.csv (seçilen dosyalar; yeniden üretilebilir).
Nötr görüntüler `make_neutral` önbelleğinden okunur (yoksa üretilir).
"""
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from .data import load_pool
from .make_neutral import neutral_path
from .neutral import neutralize
from .paths import image_path, out_path

PER_GRADE, SEED, COLS, W = 2, 42, 4, 256


def pick(pool):
    rng = np.random.default_rng(SEED)
    rows = []
    for g in range(1, 9):
        sub = pool[pool.sinif == g]
        rows.extend(sub.iloc[rng.choice(len(sub), PER_GRADE, replace=False)].index)
    return pool.loc[rows]


def tile(r):
    a = Image.open(image_path(r)).convert("RGB")
    p = neutral_path(r.dosya)
    b = Image.open(p).convert("RGB") if p.exists() else neutralize(a)
    h = round(a.height * W / a.width)
    pair = Image.new("RGB", (2 * W + 2, h + 14), "white")
    pair.paste(a.resize((W, h)), (0, 14))
    pair.paste(b.resize((W, h)), (W + 2, 14))
    ImageDraw.Draw(pair).text((2, 1), f"sinif {r.sinif} | {r.dosya} | ozgun - notr", fill="black")
    return pair


def run():
    pool = load_pool()
    sel = pick(pool)
    tiles = [tile(r) for r in sel.itertuples()]
    tw, th = tiles[0].size
    rows = -(-len(tiles) // COLS)
    canvas = Image.new("RGB", (COLS * (tw + 6), rows * (th + 6)), (200, 200, 200))
    for i, t in enumerate(tiles):
        canvas.paste(t, ((i % COLS) * (tw + 6), (i // COLS) * (th + 6)))
    canvas.save(out_path("notr_ornekler.jpg"), quality=92)
    sel[["dosya", "sinif", "okul", "sube"]].to_csv(out_path("notr_ornekler_liste.csv"), index=False, encoding="utf-8")
    print(f"{len(tiles)} örnek -> {out_path('notr_ornekler.jpg')}")


if __name__ == "__main__":
    run()
