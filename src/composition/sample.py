"""50 çizimlik pilot örneklemi (protokol bölüm 3). Yalnız train bölümü; öğrenci başına 1 çizim; seed 42.

Geliştirme (15) ve değerlendirme (35) okul bazında ayrıktır. Her sınıf düzeyinde 6 çizim (2 x karmaşıklık terzili:
çizgi uzunluğu, aynı sınıf adaylarında), görev ve cinsiyet mümkün olduğunca dengeli; 2 ek çizim (sınıf 1 ve 5, değerlendirme).
Kural dosyası git'e girer (`ornekleme_kurali.json`); seçilen dosya kimlikleri yalnız `data/composition/sample.json`'a yazılır.
"""
import argparse
import json
import random

import pandas as pd

from .paths import LOCAL, image_file, kido_data

SEED = 42
CANDIDATES_PER_GRADE = 36
DEV_PER_GRADE = {g: 2 for g in range(1, 8)} | {8: 1}  # toplam 15
PER_GRADE = 6
EXTRA_EVAL_GRADES = (1, 5)
RULE = {
    "surum": 1, "seed": SEED, "havuz": "KIDO train bölümü (bolum == 'train')", "ogrenci_basina": 1,
    "aday_sayisi_sinif_basina": CANDIDATES_PER_GRADE, "karmasiklik": "cizgi_uzunlugu (metrics) terzilleri, sınıf içi aday havuzunda",
    "sinif_basina": PER_GRADE, "ek_degerlendirme_siniflari": list(EXTRA_EVAL_GRADES),
    "gelistirme_sinif_basina": {str(k): v for k, v in DEV_PER_GRADE.items()},
    "okul_ayriligi": "geliştirme ve değerlendirme okulları ayrık; her sınıf düzeyi iki tarafta da temsil edilir",
}


def load_pool(meta_path=None):
    df = pd.read_csv(meta_path or kido_data() / "kido_metadata.csv", encoding="utf-8")
    df = df[df.bolum == "train"].copy()
    df["sinif"] = df.dosya.str.split("-").str[1].str[0].astype(int)
    df["okul"] = df.dosya.str.split("-").str[0]
    return df


def split_schools(pool, seed=SEED, dev_share=0.33):
    """Okulları geliştirme/değerlendirmeye ayırır; her sınıfta geliştirme tarafında yeterli öğrenci olan ilk bölmeyi döner."""
    schools = sorted(pool.okul.unique())
    for attempt in range(1000):
        rng = random.Random(seed * 1000 + attempt)
        shuffled = schools[:]
        rng.shuffle(shuffled)
        dev = set(shuffled[:max(1, round(len(schools) * dev_share))])
        ok = True
        for g in range(1, 9):
            pg = pool[pool.sinif == g]
            n_dev = pg[pg.okul.isin(dev)].ogrenci.nunique()
            n_eval = pg[~pg.okul.isin(dev)].ogrenci.nunique()
            if n_dev < 12 or n_eval < 24:
                ok = False
                break
        if ok:
            return dev, attempt
    raise RuntimeError("Okul ayrımı sağlanamadı")


def terciles(values):
    """Sıralı değerlerden 0/1/2 terzil etiketi (eşit sayıda)."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0] * len(values)
    for rank, i in enumerate(order):
        out[i] = min(2, rank * 3 // len(values))
    return out


def pick_cells(cands, per_cell, rng, used_students, start=0):
    """Terzil hücrelerinden per_cell çizim; görev ve cinsiyeti dengelemeye çalışır."""
    chosen = []
    for t in [(start + k) % 3 for k in range(3)]:  # kesme (n < 3 x per_cell) hep aynı terzili dışlamasın diye başlangıç döner
        cell = [c for c in cands if c["tercil"] == t and c["ogrenci"] not in used_students]
        rng.shuffle(cell)
        picked = []
        for _ in range(per_cell):
            if not cell:
                break
            have_tasks = [p["duygu"] for p in picked] + [c["duygu"] for c in chosen]
            have_sex = [p["cinsiyet"] for p in picked] + [c["cinsiyet"] for c in chosen]
            cell.sort(key=lambda c: (have_tasks.count(c["duygu"]), have_sex.count(c["cinsiyet"])))
            picked.append(cell.pop(0))
        chosen += picked
    return chosen


def build_sample(pool=None, measure=None, seed=SEED):
    from src.measurements.metrics import measure as measure_fn
    measure = measure or (lambda row: measure_fn(image_file(row))["cizgi_uzunlugu"])
    pool = load_pool() if pool is None else pool
    dev_schools, attempt = split_schools(pool, seed)
    rng = random.Random(seed)
    rows = []
    for g in range(1, 9):
        for side in ("dev", "eval"):
            pg = pool[(pool.sinif == g) & (pool.okul.isin(dev_schools) == (side == "dev"))]
            pg = pg.sample(frac=1, random_state=seed + g).drop_duplicates("ogrenci")
            cands = [r.to_dict() for _, r in pg.head(CANDIDATES_PER_GRADE if side == "eval" else CANDIDATES_PER_GRADE // 2).iterrows()]
            lengths = [measure(c) for c in cands]
            for c, v, t in zip(cands, lengths, terciles(lengths)):
                c["cizgi_uzunlugu"], c["tercil"] = float(v), t
            used = set()
            if side == "dev":
                n = DEV_PER_GRADE[g]
                picked = []
                tersiles = [0, 2] if n == 2 else [1]
                for t in tersiles:
                    want = "Happiness" if (g + len(picked)) % 2 == 0 else "Sadness"  # görevi dengele
                    cell = [c for c in cands if c["tercil"] == t]
                    rng.shuffle(cell)
                    cell.sort(key=lambda c: c["duygu"] != want)
                    picked.append(cell[0])
            else:
                n = PER_GRADE - DEV_PER_GRADE[g] + (1 if g in EXTRA_EVAL_GRADES else 0)
                per_cell = -(-n // 3)
                picked = pick_cells(cands, per_cell, rng, used, start=g)[:n]
                if len(picked) < n:  # hücreler yetmediyse kalanlardan tamamla
                    rest = [c for c in cands if c not in picked]
                    rng.shuffle(rest)
                    picked += rest[:n - len(picked)]
            for c in picked:
                c["taraf"] = side
                rows.append(c)
    return rows, sorted(dev_schools), attempt


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)
    rows, dev_schools, attempt = build_sample(seed=a.seed)
    LOCAL.mkdir(parents=True, exist_ok=True)
    out = LOCAL / "sample.json"
    if out.exists():
        raise SystemExit(f"{out} zaten var (sabitlenmiş örneklem); silmeden yeniden üretilmez")
    keep = ["dosya", "split", "duygu", "cinsiyet", "ogrenci", "okul", "sinif", "cizgi_uzunlugu", "tercil", "taraf"]
    json.dump({"kural": RULE, "gelistirme_okullari": dev_schools, "okul_ayrim_denemesi": attempt,
               "cizimler": [{k: r[k] for k in keep} for r in rows]}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n_dev = sum(r["taraf"] == "dev" for r in rows)
    print(f"{len(rows)} çizim ({n_dev} geliştirme, {len(rows) - n_dev} değerlendirme) -> {out}")


if __name__ == "__main__":
    main()
