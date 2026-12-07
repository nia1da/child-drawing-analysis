"""Yollar. KIDO görselleri ana checkout'tadır (worktree'de data/kido yok); KIDO_DATA ile verilebilir."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LOCAL = REPO / "data" / "composition"  # git'e girmez (.gitignore: data/)


def kido_data():
    env = os.environ.get("KIDO_DATA")
    if env:
        return Path(env)
    for cand in (REPO / "data", REPO.parent / "child-drawing-analysis" / "data"):
        if (cand / "kido_metadata.csv").exists():
            return cand
    raise FileNotFoundError("KIDO verisi bulunamadı; KIDO_DATA=<.../data> verin")


def image_file(row, data=None):
    data = data or kido_data()
    return data / "kido" / "Dataset" / "Images" / "Emotion" / row["split"] / row["duygu"] / row["dosya"]
