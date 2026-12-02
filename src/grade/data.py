"""Geliştirme havuzu (train + val). Resmi test hiç yüklenmez (kilitli, plan §2.4)."""
import pandas as pd

from .paths import METADATA

GRADES = list(range(1, 9))
POOL_SPLITS = ("train", "val")  # `bolum` değerleri; test dışarıda


def grade_of(dosya):
    return int(dosya.split("-")[1][0])  # 101-3B-560-F-H.jpg -> 3


def section_of(dosya):
    p = dosya.split("-")
    return f"{p[0]}-{p[1]}"  # okul-sınıf+şube


def school_of(dosya):
    return dosya.split("-")[0]


def load_all():
    df = pd.read_csv(METADATA, encoding="utf-8")
    df["sinif"] = df.dosya.map(grade_of)
    df["sube"] = df.dosya.map(section_of)
    df["okul"] = df.dosya.map(school_of)
    return df


def load_pool():
    """Test satırları burada elenir; aşağı akış kod test görselini hiç görmez."""
    df = load_all()
    pool = df[df.bolum.isin(POOL_SPLITS)].reset_index(drop=True)
    assert "test" not in set(pool.bolum)
    return pool
