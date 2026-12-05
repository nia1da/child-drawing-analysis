"""Nihai araştırma modeli: C2 ham ordinal CNN (docs/plan_nihai_model.md). Rapor modülünden bağımsız.

    python -m src.grade.final --write-config      # final_config.json (eğitimden ÖNCE; commit edilir)
    python -m src.grade.final --train             # havuzun tamamıyla (9228) tek eğitim; checkpoint + manifest
    python -m src.grade.final --equivalence       # eğitim yolu = rapor yolu denetimi (test dışı)
    python -m src.grade.final --test-once         # tek seferlik çöküş kontrolü (kilitli; bağımsız genelleme testi DEĞİL)

Test görüntüsü yalnız `test_once` içinde yüklenir. `predict_grade` kayıtlı sınıfı bilmez ve almaz; yalnız piksellere bakar.
"""
import argparse
import hashlib
import json
import re
import subprocess
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from . import cnn
from .calibrate import central_interval, ece, scale, within1_mass
from .data import load_all, load_pool
from .metrics import K, confusion, median_class, qwk_from_confusion
from .paths import IMAGES, OUT, REPO, image_path
from .presentation import FIXED_NOTE, FORBIDDEN, LIMITS, forbidden_hits, section_text  # noqa: F401  (yeniden dışa aktarım)

FINAL_DOC = REPO / "docs" / "final_model"
CONFIG_PATH = FINAL_DOC / "final_config.json"
MANIFEST_PATH = FINAL_DOC / "final_manifest.json"
TEST_RESULT_PATH = FINAL_DOC / "test_once_result.json"
PLAN_PATH = REPO / "docs" / "plan_nihai_model.md"
KARARLAR_PATH = REPO / "docs" / "kararlar.md"
CKPT_PATH = OUT / "final" / "sinif_c2_ham_s42_full.pt"
TEST_PRED_PATH = OUT / "final" / "test_once_predictions.csv"
TEST_MARK = "[SINIF-TEST-KULLANILDI]"  # docs/kararlar.md'de varsa --test-once çalışmaz
MIN_FILL = 0.03  # src.report.MIN_FILL ile aynı (testle denetlenir)
TRAIN_N = 9228
SENSITIVITY_SAMPLE = 200
SEED_SUMMARY = OUT / "sonuc_S_ozet.csv"  # 3 tohum doğrulaması özeti (src.grade.seeds; C2 ham, tohum 42/1/2)


def seed_mae_sd(path=None, model="C2"):
    """Tohumlar arası MAE standart sapması (ddof=1), deney özetinden okunur; dosya/satır yoksa None (sabit sayı yazılmaz)."""
    path = Path(path or SEED_SUMMARY)
    if not path.exists():
        return None
    df = pd.read_csv(path, encoding="utf-8")
    row = df[df.model == model]
    return float(row.mae_sd.iloc[0]) if len(row) else None


def default_config():
    return {
        "surum": "sinif-c2-ham-v1",
        "tarih": datetime.now().isoformat(timespec="seconds"),
        "kod_commit": _git("rev-parse", "HEAD"),
        "plan": "docs/plan_nihai_model.md",
        "model": {"bas": "c2", "girdi": "ham", "govde": "torchvision convnext_tiny weights=DEFAULT (ImageNet)", "boyut": cnn.SIZE,
                  "torch": "2.11.0", "torchvision": "0.26.0"},
        "egitim": {"veri": "train+val (9228 cizim), held-out yok, epoch seçimi yok", "epoch": cnn.EPOCHS, "son_epoch_kullanilir": True,
                   "lr": cnn.LR, "wd": cnn.WD, "batch": cnn.BATCH, "accum": cnn.ACCUM, "optimizer": "AdamW", "zamanlama": "cosine (T_max = epoch x adim)",
                   "amp_fp16": True, "tohum": cnn.SEED, "workers": 1, "artirma": "temel (yatay cevirme + 5 derece dondurme)"},
        "on_isleme": "beyaz pad ile kare, 320 px, ImageNet ortalama/std; degerlendirmede artirma yok; model yalniz piksel gorur",
        "kalibrasyon": {"yontem": "ordinal_sicaklik", "T": 1.6282389185579544, "T_kaynak": "OOF tohum 42, n=9228 (sicaklik_c2.json)",
                        "T_duyarlilik": {"1.5": {"nll": 1.9532, "ece_pm1": 0.0477}, "1.6": {"nll": 1.9493, "ece_pm1": 0.0309},
                                         "1.628": {"nll": 1.9491, "ece_pm1": 0.0274}, "1.7": {"nll": 1.9502, "ece_pm1": 0.0188},
                                         "1.8": {"nll": 1.9548, "ece_pm1": 0.0251}}},
        "tahmin": {"kural": "medyan sinif", "aralik_kutlesi": 0.80, "bant_esikleri": [0.60, 0.80], "esik_durumu": "kesifsel"},
        "cokus_kontrolu": {
            "etiket": "bagimsiz genelleme testi DEGIL (test subelerinin %98,7'si train'de de var); yalniz kaba pipeline hatasi arar",
            "en_kotu_gelistirme_kati": {"mae": 1.164, "qwk": 0.625, "pm1": 0.696, "far3": 0.092, "mae_ilk": 1.080, "mae_orta": 1.220},
            "tolerans": {"mae": 0.05, "qwk": 0.05, "pm1": 0.02, "far3": 0.015},
            "gelistirme_ortalamasi": {"mae": 1.072, "qwk": 0.680, "pm1": 0.731, "far3": 0.075},
            "dikkat_marji": {"mae": 0.05, "qwk": 0.05, "pm1": 0.02},
            "kalibrasyon_bosluk_esigi": 0.08},
    }


# ---------- git / dosya yardımcıları ----------
def _git(*args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def committed_unchanged(*paths):
    """Dosyalar HEAD'de var ve çalışma ağacında değişmemiş mi."""
    for p in paths:
        rel = str(Path(p).resolve().relative_to(REPO.resolve())).replace("\\", "/")
        if subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=REPO, capture_output=True).returncode != 0:
            return False
        if subprocess.run(["git", "diff", "--quiet", "HEAD", "--", rel], cwd=REPO).returncode != 0:
            return False
    return True


def tree_clean():
    return _git("status", "--porcelain") == ""


def load_config():
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def write_config():
    if CONFIG_PATH.exists():
        raise FileExistsError(f"{CONFIG_PATH} zaten var; sabitlenen yapılandırma ezilmez")
    FINAL_DOC.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(default_config(), ensure_ascii=False, indent=1), encoding="utf-8")
    print("yazıldı:", CONFIG_PATH)


# ---------- model ----------
def empty_model():
    import torch.nn as nn
    from torchvision import models
    m = models.convnext_tiny(weights=None)
    m.classifier[2] = nn.Linear(m.classifier[2].in_features, K - 1)
    return m


_MODEL_CACHE = {}


def load_model(device, ckpt=CKPT_PATH, manifest=MANIFEST_PATH):
    """Checkpoint'i manifest'teki SHA-256 ile doğrulayarak yükler; uyuşmazlıkta ValueError."""
    import torch
    key = (str(ckpt), device)
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]
    if not Path(ckpt).exists() or not Path(manifest).exists():
        raise FileNotFoundError("checkpoint ya da manifest yok")
    expected = json.loads(Path(manifest).read_text(encoding="utf-8"))["checkpoint_sha256"]
    if sha256_file(ckpt) != expected:
        raise ValueError("checkpoint SHA-256 manifest ile uyuşmuyor")
    m = empty_model()
    m.load_state_dict(torch.load(ckpt, map_location=device, weights_only=True))
    m.to(device).eval()
    _MODEL_CACHE[key] = m
    return m


def eval_transform():
    return cnn.transforms_for()[1]


def predict_probs(model, images, device, batch=16):
    """PIL görüntü listesi -> (n, 8) kalibre EDİLMEMİŞ sınıf olasılıkları (eğitimdeki `to_proba` ile; yalnız piksel)."""
    import torch
    tf = eval_transform()
    out = []
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16, enabled=device == "cuda"):
        for i in range(0, len(images), batch):
            x = torch.stack([tf(im.convert("RGB")) for im in images[i:i + batch]]).to(device)
            out.append(cnn.to_proba("c2", model(x).float()).cpu().numpy())
    return np.concatenate(out)


# ---------- tahmin nesneleri ----------
@dataclass(frozen=True)
class GradePrediction:
    median_grade: int
    interval80: tuple
    interval_mass: float
    within1_mass: float
    stability_band: str          # "yuksek" | "orta" | "dusuk"
    band_thresholds: tuple
    threshold_status: str
    probabilities: tuple         # yalnız JSON
    calibration: dict
    quality: dict
    model: dict


@dataclass(frozen=True)
class GradeUnavailable:
    reason: str


def band_of(w, thresholds, small_drawing=False):
    if small_drawing or w < thresholds[0]:
        return "dusuk"
    return "yuksek" if w >= thresholds[1] else "orta"


def describe(p_raw, cfg, quality=None, model_info=None):
    """Kalibre edilmemiş olasılık vektörü -> GradePrediction. Saf fonksiyon: kayıtlı sınıf yok, yalnız olasılık."""
    quality = dict(quality or {})
    T = cfg["kalibrasyon"]["T"]
    pc = scale(np.asarray(p_raw, float)[None], T)
    lo, hi = central_interval(pc, cfg["tahmin"]["aralik_kutlesi"])
    thr = tuple(cfg["tahmin"]["bant_esikleri"])
    w = float(within1_mass(pc)[0])
    return GradePrediction(
        median_grade=int(median_class(pc)[0]), interval80=(int(lo[0]), int(hi[0])), interval_mass=float(pc[0, lo[0] - 1:hi[0]].sum()),
        within1_mass=w, stability_band=band_of(w, thr, quality.get("kucuk_cizim", False)), band_thresholds=thr,
        threshold_status=cfg["tahmin"]["esik_durumu"], probabilities=tuple(float(x) for x in pc[0]),
        calibration={"yontem": cfg["kalibrasyon"]["yontem"], "T": T, "T_kaynak": cfg["kalibrasyon"]["T_kaynak"],
                     "T_duyarlilik": cfg["kalibrasyon"]["T_duyarlilik"]},
        quality=quality, model=model_info or {})


ENV_CKPT = "CIZIM_SINIF_MODEL"
CKPT_NAME = "sinif_c2_ham_s42_full.pt"


def resolve_checkpoint():
    """Checkpoint yolu: ortam değişkeni -> Drive/Colab kökü (PATHS['root']) -> yerel çıktı. Bulunamazsa yerel yol (yok hatası verir)."""
    import os
    cands = []
    if os.environ.get(ENV_CKPT):
        cands.append(Path(os.environ[ENV_CKPT]))
    try:
        from src.config import PATHS
        cands.append(Path(PATHS["root"]) / CKPT_NAME)
    except Exception:
        pass
    cands.append(CKPT_PATH)
    for c in cands:
        if c.exists():
            return c
    return CKPT_PATH


def config_hashes(path=None):
    """Yapılandırma dosyasının kabul edilen SHA-256 değerleri: LF ve CRLF satır sonlu hali (manifest Windows'ta CRLF'li dosyadan, git LF'li
    dosyadan üretilir; ikisi de aynı içeriktir)."""
    data = _lf(Path(path or CONFIG_PATH).read_bytes())
    return {hashlib.sha256(data).hexdigest(), hashlib.sha256(data.replace(b"\n", b"\r\n")).hexdigest()}


def _lf(data):
    return data.replace(b"\r\n", b"\n")


def config_hash(path=None):
    return hashlib.sha256(_lf(Path(path or CONFIG_PATH).read_bytes())).hexdigest()


_POOL_FILES = []


def in_training_pool(filename):
    """Dosya adı nihai modelin eğitim havuzunda (train+val) mı; kayıtlı sınıfa/göreve bakmaz. Metadata yoksa None."""
    try:
        if not _POOL_FILES:
            _POOL_FILES.append(set(load_pool().dosya))
        return filename in _POOL_FILES[0]
    except Exception:
        return None


def _load_checked(device, ckpt):
    """-> (model, manifest) ya da GradeUnavailable. Hata nedenleri ayrı kodlar."""
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return GradeUnavailable("model_yok")
    if manifest.get("config_sha256") and manifest["config_sha256"] not in config_hashes():
        return GradeUnavailable("yapilandirma_degismis")
    try:
        return load_model(device, ckpt), manifest
    except FileNotFoundError:
        return GradeUnavailable("model_yok")
    except ValueError:
        return GradeUnavailable("hash_uyusmuyor")


def predict_grade(image_path, *, device="auto", small_drawing=None, ckpt=None):
    """Tek çizim -> GradePrediction | GradeUnavailable. Kayıtlı sınıfı BİLMEZ; dosya adından bir şey okumaz.
    device="auto": CUDA varsa GPU (değerlendirmeler fp16 GPU yolunda yapıldı; CPU fp32 farkları docs/sinif_duzeyi_nihai.md).
    small_drawing: çağıran (rapor) doluluk ölçümünü zaten yaptıysa verir; None ise burada ölçülür. Hiçbir koşulda istisna fırlatmaz."""
    try:
        return _predict(image_path, device, small_drawing, ckpt)
    except Exception as e:
        return GradeUnavailable(f"{type(e).__name__}: {e}")


def _predict(image_path, device, small_drawing, ckpt):
    from PIL import Image
    import torch
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    ckpt = ckpt or resolve_checkpoint()
    try:
        img = Image.open(image_path)
        img.load()
    except FileNotFoundError:
        return GradeUnavailable("goruntu_yok")
    except Exception:
        return GradeUnavailable("bozuk_goruntu")
    cfg = load_config()
    loaded = _load_checked(device, ckpt)
    if isinstance(loaded, GradeUnavailable):
        return loaded
    model, manifest = loaded
    quality = {"boyut_notu": None, "cihaz": device}
    if img.size != (512, 362):
        quality["boyut_notu"] = f"görüntü boyutu {img.size[0]}x{img.size[1]}; model 512x362 ile eğitildi"
    if small_drawing is None:
        try:
            from src.measurements.metrics import measure
            small_drawing = bool(measure(image_path)["doluluk_orani"] < MIN_FILL)
        except Exception:
            small_drawing = False
            quality["olcum_notu"] = "doluluk ölçülemedi"
    quality["kucuk_cizim"] = bool(small_drawing)
    try:
        p = predict_probs(loaded[0], [img], device)[0]
    except RuntimeError as e:
        if device != "cuda":
            raise
        print(f"Uyarı: GPU çıkarımı başarısız ({e}); CPU'ya düşülüyor")
        device = "cpu"
        quality["cihaz"] = "cpu"
        loaded = _load_checked("cpu", ckpt)
        if isinstance(loaded, GradeUnavailable):
            return loaded
        p = predict_probs(loaded[0], [img], "cpu")[0]
    info = {"surum": cfg["surum"], "checkpoint_sha256": manifest["checkpoint_sha256"], "config_sha256": config_hash()}
    return describe(p, cfg, quality, info)


def to_json(result):
    if isinstance(result, GradeUnavailable):
        return {"durum": "calismadi", "neden": result.reason}
    d = asdict(result)
    d["interval80"] = list(d["interval80"])
    d["band_thresholds"] = list(d["band_thresholds"])
    d["probabilities"] = list(d["probabilities"])
    return {"durum": "ok", **d, "sinirlamalar": LIMITS}


def to_section(result):
    """Rapor JSON bölümü (`sinif_tahmini`): durum adları rapor kuralına uyar ("tamam" | "çalışmadı"; task_fit.failed_section gibi)."""
    j = to_json(result)
    if j["durum"] != "ok":
        return {"durum": "çalışmadı", "neden": j["neden"], "model": "sinif-c2-ham-v1", "notlar": [], "sinirlamalar": []}
    return {**j, "durum": "tamam"}


def to_text(result, small_drawing=None):
    sec = to_section(result)
    return section_text(sec, small_drawing=bool(sec.get("quality", {}).get("kucuk_cizim")) if small_drawing is None else small_drawing)


# ---------- eğitim ----------
def train_final(workers=1):
    import torch
    from torch.utils.data import DataLoader
    cfg = load_config()
    if not committed_unchanged(CONFIG_PATH, PLAN_PATH):
        raise RuntimeError("final_config.json ve plan commit'li ve değişmemiş olmalı")
    kod = cfg["kod_commit"]
    if subprocess.run(["git", "diff", "--quiet", kod, "HEAD", "--", "src/grade"], cwd=REPO).returncode != 0:
        raise RuntimeError("src/grade, config'teki kod_commit'ten sonra değişmiş; config'i yeniden yazın")
    if CKPT_PATH.exists() or MANIFEST_PATH.exists():
        raise FileExistsError("checkpoint/manifest zaten var; ezilmez")
    busy = cnn.gpu_busy_mb()
    if busy > cnn.MAX_BUSY_VRAM_MB:
        raise RuntimeError(f"GPU meşgul ({busy} MiB)")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA yok")
    pool = load_pool()
    assert len(pool) == TRAIN_N and "test" not in set(pool.bolum)
    device, seed = "cuda", cnn.SEED
    torch.manual_seed(seed)
    np.random.seed(seed)
    tf_train, _ = cnn.transforms_for()
    kw = {"num_workers": workers, "persistent_workers": workers > 0}
    tr = DataLoader(cnn.GradeDataset(pool, tf_train, "ham"), batch_size=cnn.BATCH, shuffle=True,
                    generator=torch.Generator().manual_seed(seed), **kw)
    model = cnn.build_model("c2").to(device)
    optim = torch.optim.AdamW(model.parameters(), lr=cnn.LR, weight_decay=cnn.WD)
    steps = -(-len(tr) // cnn.ACCUM)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(optim, T_max=cnn.EPOCHS * steps)
    scaler = torch.amp.GradScaler("cuda")
    torch.cuda.reset_peak_memory_stats()
    t0, history = time.time(), []
    for ep in range(cnn.EPOCHS):  # cnn.run ile aynı döngü (gradyan biriktirme, yarım grup dahil)
        model.train()
        te, total, n = time.time(), 0.0, 0
        optim.zero_grad()
        for i, (x, y) in enumerate(tr):
            x, y = x.to(device), y.to(device)
            g0 = i - i % cnn.ACCUM
            group = min(cnn.ACCUM, len(tr) - g0)
            with torch.autocast("cuda", dtype=torch.float16):
                logits = model(x)
            loss = cnn.loss_for("c2", logits.float(), y)
            scaler.scale(loss / group).backward()
            total += loss.item() * len(y)
            n += len(y)
            if i - g0 + 1 == group:
                scaler.step(optim)
                scaler.update()
                optim.zero_grad()
                sched.step()
        history.append({"epoch": ep + 1, "train_loss": total / n, "epoch_sn": time.time() - te})
        print(f"final ep{ep + 1}: train {total / n:.4f} ({(time.time() - te) / 60:.1f} dk)", flush=True)
    minutes = (time.time() - t0) / 60
    CKPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), CKPT_PATH)
    last = history[-1]["train_loss"]
    manifest = {"checkpoint": CKPT_PATH.name, "checkpoint_sha256": sha256_file(CKPT_PATH), "config_sha256": sha256_file(CONFIG_PATH),
                "tarih": datetime.now().isoformat(timespec="seconds"), "dakika": round(minutes, 2),
                "max_reserved_vram_gb": round(torch.cuda.max_memory_reserved() / 1024 ** 3, 2), "egitim_n": len(pool),
                "gecmis": history, "saglik_nan_yok": bool(np.isfinite([h["train_loss"] for h in history]).all()),
                "saglik_son_epoch_kayip_aralikta": bool(0.10 <= last <= 0.18),
                "tohumlar_arasi_mae_sd": seed_mae_sd(), "T_duyarlilik": load_config()["kalibrasyon"]["T_duyarlilik"],
                "not": "bu checkpoint icin bagimsiz performans/kalibrasyon olcumu yoktur; OOF sonuclari tarife aittir"}
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"bitti: {minutes:.1f} dk; sha256 {manifest['checkpoint_sha256']}")
    return manifest


def equivalence_check():
    """Eğitim yolu (cnn.evaluate) ile rapor yolu (predict_probs) aynı checkpoint'ten aynı olasılıkları vermeli. Test dışı."""
    import torch
    from PIL import Image
    from torch.utils.data import DataLoader
    pool = load_pool()
    sample = pool.sample(SENSITIVITY_SAMPLE, random_state=42).reset_index(drop=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_model(device)
    ho = DataLoader(cnn.GradeDataset(sample, eval_transform(), "ham"), batch_size=cnn.BATCH * 2, num_workers=0)
    p_train, _, _ = cnn.evaluate(model, ho, "c2", device)
    imgs = [Image.open(image_path(r)) for r in sample.itertuples()]
    p_report = predict_probs(model, imgs, device)
    res = {"cihaz": device, "en_buyuk_fark": float(np.abs(p_train - p_report).max()),
           "medyan_ayni": float((median_class(p_train) == median_class(p_report)).mean())}
    cpu = load_model("cpu")
    p_cpu = predict_probs(cpu, imgs, "cpu")
    res["cpu_en_buyuk_fark(bilgi)"] = float(np.abs(p_cpu - p_report).max())
    res["cpu_medyan_ayni(bilgi)"] = float((median_class(p_cpu) == median_class(p_report)).mean())
    res["gecti"] = bool(res["en_buyuk_fark"] <= 1e-3 and res["medyan_ayni"] == 1.0)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest["esdegerlik"] = res
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return res


# ---------- tek seferlik test kontrolü ----------
def verdict(m, cfg):
    """m: mae, qwk, pm1, far3, mae_ilk, mae_orta (test nokta tahminleri). Eşikler config'ten; sonuca bakıp değiştirilmez."""
    c = cfg["cokus_kontrolu"]
    w, tol = c["en_kotu_gelistirme_kati"], c["tolerans"]
    bad = {"mae": m["mae"] > w["mae"], "qwk": m["qwk"] < w["qwk"], "pm1": m["pm1"] < w["pm1"], "far3": m["far3"] > w["far3"],
           "mae_ilk": m["mae_ilk"] > w["mae_ilk"], "mae_orta": m["mae_orta"] > w["mae_orta"]}
    beyond = {"mae": m["mae"] > w["mae"] + tol["mae"], "qwk": m["qwk"] < w["qwk"] - tol["qwk"], "pm1": m["pm1"] < w["pm1"] - tol["pm1"],
              "far3": m["far3"] > w["far3"] + tol["far3"], "mae_ilk": m["mae_ilk"] > w["mae_ilk"] + tol["mae"],
              "mae_orta": m["mae_orta"] > w["mae_orta"] + tol["mae"]}
    if not any(bad.values()):
        label = "kaba pipeline hatası saptanmadı"
    elif not any(beyond.values()):
        label = "sınırda"
    else:
        label = "pipeline hatası olasılığı"
    avg, mar = c["gelistirme_ortalamasi"], c["dikkat_marji"]
    attention = {"mae": m["mae"] > avg["mae"] + mar["mae"], "qwk": m["qwk"] < avg["qwk"] - mar["qwk"], "pm1": m["pm1"] < avg["pm1"] - mar["pm1"]}
    return {"hukum": label, "esik_ihlali": [k for k, v in bad.items() if v], "tolerans_disi": [k for k, v in beyond.items() if v],
            "dikkat(bilgi, hukme girmez)": [k for k, v in attention.items() if v]}


def grade_metrics(y, p_raw, p_cal):
    def one(p):
        pred = median_class(p)
        e = np.abs(y - pred)
        return {"mae": float(e.mean()), "qwk": float(qwk_from_confusion(confusion(y, pred))), "pm1": float((e <= 1).mean()),
                "pm2": float((e <= 2).mean()), "far3": float((e >= 3).mean()), "tam": float((e == 0).mean()),
                "mae_ilk": float(e[y <= 4].mean()), "mae_orta": float(e[y > 4].mean())}
    from .calibrate import brier, nll
    out = one(p_cal)
    out["sinif_mae"] = {int(c): float(np.abs(y - median_class(p_cal))[y == c].mean()) for c in range(1, 9)}
    for tag, p in (("once", p_raw), ("sonra", p_cal)):
        w = within1_mass(p)
        hit = np.abs(y - median_class(p)) <= 1
        lo, hi = central_interval(p, 0.8)
        out[f"kalibrasyon_{tag}"] = {"ece10": ece(p, y), "nll": nll(p, y), "brier": brier(p, y), "ort_pm1_kutlesi": float(w.mean()),
                                    "gozlenen_pm1": float(hit.mean()), "bosluk": float(w.mean() - hit.mean()),
                                    "aralik80_kapsama": float(((y >= lo) & (y <= hi)).mean()), "aralik80_genislik": float((hi - lo + 1).mean())}
    w = within1_mass(p_cal)
    hit = np.abs(y - median_class(p_cal)) <= 1
    out["bantlar"] = {}
    for name, m in (("dusuk", w < 0.6), ("orta", (w >= 0.6) & (w < 0.8)), ("yuksek", w >= 0.8)):
        if m.any():
            out["bantlar"][name] = {"n": int(m.sum()), "pay": float(m.mean()), "gozlenen_pm1": float(hit[m].mean())}
    return out


def bootstrap_ci(y, p, groups, b=1000, seed=42):
    uniq, inv = np.unique(groups, return_inverse=True)
    idx_by = [np.flatnonzero(inv == i) for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    draws = {k: [] for k in ("mae", "qwk", "pm1", "far3")}
    pred = median_class(p)
    for _ in range(b):
        idx = np.concatenate([idx_by[i] for i in rng.integers(0, len(uniq), len(uniq))])
        e = np.abs(y[idx] - pred[idx])
        draws["mae"].append(e.mean())
        draws["qwk"].append(qwk_from_confusion(confusion(y[idx], pred[idx])))
        draws["pm1"].append((e <= 1).mean())
        draws["far3"].append((e >= 3).mean())
    return {k: [float(x) for x in np.percentile(v, [2.5, 97.5])] for k, v in draws.items()}


def check_test_locks():
    """Tek seferlik test kontrolü için kilitler; ihlalde RuntimeError."""
    if not tree_clean():
        raise RuntimeError("çalışma ağacı temiz değil")
    if not committed_unchanged(CONFIG_PATH, MANIFEST_PATH, PLAN_PATH):
        raise RuntimeError("plan, final_config.json ve final_manifest.json commit'li olmalı")
    if TEST_PRED_PATH.exists() or TEST_RESULT_PATH.exists():
        raise RuntimeError("test çıktısı zaten var; test bir kez kullanılır")
    if TEST_MARK in KARARLAR_PATH.read_text(encoding="utf-8"):
        raise RuntimeError("docs/kararlar.md'de test kullanım kaydı var; test bir kez kullanılır")
    if not json.loads(MANIFEST_PATH.read_text(encoding="utf-8")).get("esdegerlik", {}).get("gecti"):
        raise RuntimeError("eşdeğerlik denetimi geçmedi ya da yapılmadı")


def test_once():
    import torch
    from PIL import Image
    check_test_locks()
    cfg = load_config()
    df = load_all()
    test = df[df.bolum == "test"].reset_index(drop=True)
    assert len(test) == 1632, len(test)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_model(device)
    probs = []
    for i in range(0, len(test), 64):
        imgs = [Image.open(image_path(r)) for r in test.iloc[i:i + 64].itertuples()]
        probs.append(predict_probs(model, imgs, device))
    p_raw = np.concatenate(probs)
    TEST_PRED_PATH.parent.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame({"dosya": test.dosya, "sinif": test.sinif})
    for c in range(K):
        out[f"p{c + 1}"] = p_raw[:, c]
    out.to_csv(TEST_PRED_PATH, index=False, encoding="utf-8")
    y = test.sinif.values
    p_cal = scale(p_raw, cfg["kalibrasyon"]["T"])
    m = grade_metrics(y, p_raw, p_cal)
    result = {"tarih": datetime.now().isoformat(timespec="seconds"), "n": len(test), "tahmin_csv_sha256": sha256_file(TEST_PRED_PATH),
              "etiket": "bagimsiz genelleme testi degil; iyimser (subelerin %98,7'si train'de de var)", "metrikler": m,
              "ga_sube_bootstrap": bootstrap_ci(y, p_cal, test.sube.values), "hukum": verdict(m, cfg)}
    gap = abs(m["kalibrasyon_sonra"]["bosluk"])
    result["kalibrasyon_aktarimi(betimsel)"] = {"bosluk": m["kalibrasyon_sonra"]["bosluk"],
                                               "makul": bool(gap <= cfg["cokus_kontrolu"]["kalibrasyon_bosluk_esigi"])}
    TEST_RESULT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write-config", action="store_true")
    g.add_argument("--train", action="store_true")
    g.add_argument("--equivalence", action="store_true")
    g.add_argument("--test-once", action="store_true")
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    if a.write_config:
        write_config()
    elif a.train:
        train_final(a.workers)
    elif a.equivalence:
        equivalence_check()
    else:
        test_once()
