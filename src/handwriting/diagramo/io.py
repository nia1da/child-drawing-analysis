"""DiaGraMo dosya okuma: SVC koordinat kayıtları, görev adı çözümleme, katılımcı tablosu.

SVC biçimi (README ve `convert_SVC_to_JSON.py`): ilk satır örnek sayısı, sonra her satırda
`x y zaman pen_status azimuth altitude(tilt) pressure` (boşlukla ayrık). x, y milimetre, zaman saniye (EDA'da doğrulanır),
pen_status 1 = kalem yüzeyde, 0 = havada. Havadaki noktalar da kaydedilir (kalem yüzeye yakınken).
"""
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd

import os

REPO = Path(__file__).resolve().parents[3]
_REL = Path("data") / "handwriting" / "diagramo"


def _main_repo():
    """Git worktree'sinde `.git` dosyasından ana deponun kökü (`gitdir: <ana>/.git/worktrees/<ad>`); worktree değilse None."""
    g = REPO / ".git"
    if g.is_file():
        line = g.read_text(encoding="utf-8").strip()
        if line.startswith("gitdir:"):
            p = Path(line.split(":", 1)[1].strip())
            if p.parent.name == "worktrees":
                return p.parent.parent.parent
    return None


def _data_root():
    env = os.environ.get("DIAGRAMO_DATA")
    if env:
        return Path(env)
    if (REPO / _REL).exists():
        return REPO / _REL
    main = _main_repo()
    return (main / _REL) if main else REPO / _REL


# DATA: veri kökü (worktree'de ana depodaki veri; SALT OKUNUR). OUT: yazılabilir çıktı kökü. Ana depoda ikisi aynıdır (eski davranış).
DATA = _data_root()
_out_env = os.environ.get("DIAGRAMO_OUT")
OUT = Path(_out_env) if _out_env else (DATA if DATA == REPO / _REL else REPO / "data" / "handwriting" / "diagramo_dev")
ROOT = DATA  # geriye uyumluluk: okuma kökü
RAW = ROOT / "raw"


def out_path(rel, mkdir=True):
    """Yazılacak dosya yolu (`OUT` altında). `OUT` ≠ `DATA` iken `DATA` altına yazmayı reddeder (ortak veri salt okunur)."""
    p = (OUT / rel).resolve()
    if OUT.resolve() != DATA.resolve():
        try:
            p.relative_to(DATA.resolve())
        except ValueError:
            pass
        else:
            raise PermissionError(f"salt okunur veri köküne yazılamaz: {p}")
    if mkdir:
        p.parent.mkdir(parents=True, exist_ok=True)
    return p


SPLITS_SHA256 = "a0d7a267f57478ea6c8b878a07d70b699b5c07c47a9b7446f4a538b0b4014cd8"  # docs/kararlar.md, 2026-11-27


def pinned(rel):
    """Sabit girdi yolu: her zaman `DATA` (salt okunur). OUT'taki eski/yarım/çakışan bir kopya bu girdileri gölgeleyemez (manifests, features, embeddings, processed/images)."""
    return DATA / rel


def splits_path():
    """`DATA/manifests/splits.csv`; sha256 karardaki değerle aynı değilse hata (sabit bölme sessizce değişemez)."""
    import hashlib
    p = DATA / "manifests" / "splits.csv"
    if hashlib.sha256(p.read_bytes()).hexdigest() != SPLITS_SHA256:
        raise RuntimeError("splits.csv hash'i karardakiyle farklı: sabit bölme değişmiş")
    return p


def find(rel):
    """Yalnız OUT'ta üretilmesi beklenen türev çıktılar için (örn. yeniden üretilen metadata tabloları); girdiler için `pinned` kullanılır."""
    """Okuma yolu: önce `OUT` (yeniden üretilmiş/yeni çıktı), yoksa `DATA`."""
    p = OUT / rel
    return p if p.exists() else DATA / rel
SVC_DIR = RAW / "data" / "raw_data" / "handwriting_data" / "data_SVC"
COG_DIR = RAW / "data" / "processed_data" / "cognitive_test_data"
COLUMNS = ["x", "y", "t", "pen", "azimuth", "altitude", "pressure"]

NAME_RE = re.compile(r"^(?P<pid>[A-Za-z0-9]+)_TSK(?P<no>\d+)\(TA\)-(?P<task>.+)_(?P<ver>\d+)\.(?P<ext>svc|json)$")


def parse_name(fname):
    """`BR10301_TSK3(TA)-dictation-3_1.svc` → dict(pid, tsk_no, task, ver, ext). Tanınmayan ad: ValueError."""
    m = NAME_RE.match(Path(fname).name)
    if not m:
        raise ValueError(f"tanınmayan dosya adı: {fname}")
    d = m.groupdict()
    d["no"] = int(d["no"]); d["ver"] = int(d["ver"])
    return d


def task_kind(task):
    """writing (dictation/copy: cümle yazma), element (spiral, döngü, testere vb.), rcft (karmaşık figür)."""
    if task.startswith(("dictation", "copy")):
        return "writing"
    if task.startswith("RCFT"):
        return "rcft"
    return "element"


def read_svc_bytes(data: bytes):
    """SVC içeriğinden (bytes) DataFrame. Başlıktaki örnek sayısı ile satır sayısı uyuşmazsa `attrs['header_n']` karşılaştırılabilir."""
    head, _, body = data.partition(b"\n")
    df = pd.read_csv(io.BytesIO(body), sep=r"\s+", header=None, names=COLUMNS, engine="c")
    df.attrs["header_n"] = int(head.strip())
    return df


def read_svc(path):
    return read_svc_bytes(Path(path).read_bytes())


def read_cognitive(cleaned=True):
    """Bilişsel/etiket tablosu (noktalı virgül ayraçlı, ondalık virgül). `cleaned`: 289 satır + omit bayrakları (satır silinmemiş)."""
    f = COG_DIR / "cognitiveTestCSV2data_cleaned.csv" if cleaned else RAW / "data" / "raw_data" / "cognitive_test_data" / "cognitiveTestCSV2data.csv"
    return pd.read_csv(f, sep=";", decimal=",", encoding="utf-8", low_memory=False)


def svc_files():
    return sorted(SVC_DIR.glob("*/*.svc"))
