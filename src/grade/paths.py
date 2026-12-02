"""Yollar: görseller ve metadata ortak (ana) repodan SALT OKUNUR; bütün yeni çıktı bu worktree'de.

Drive'a (`deneyler.csv`, `.pt`, normlar) yazılmaz. Ortak veri klasörü KIDO_SHARED_DATA ile verilebilir;
yoksa git'in ortak dizininden (ana worktree) bulunur, o da yoksa bu repodaki data/.
"""
import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def shared_data():
    env = os.environ.get("KIDO_SHARED_DATA")
    if env:
        return Path(env)
    try:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=REPO,
                                capture_output=True, text=True, check=True).stdout.strip()
        main = Path(common).parent / "data"
        if (main / "kido").is_dir():
            return main
    except (OSError, subprocess.CalledProcessError):
        pass
    return REPO / "data"


SHARED = shared_data()
IMAGES = SHARED / "kido" / "Dataset" / "Images"
METADATA = SHARED / "kido_metadata.csv"
OUT = REPO / "data" / "ciktilar" / "sinif_duzeyi"  # git dışı (.gitignore: data/)


def image_path(row):
    return str(IMAGES / "Emotion" / row.split / row.duygu / row.dosya)


def out_path(*parts):
    p = OUT.joinpath(*parts)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p
