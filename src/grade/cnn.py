"""Aşama C: derin modeller. convnext_tiny, 320px, ImageNet ön eğitimli, beyaz pad kare, `temel` artırma (çevirme + ±5° döndürme).

C1: 8 sınıf çapraz entropi (label smoothing 0,1; duygu modeliyle aynı).
C2: ordinal sınıflandırma, kümülatif ikili baş: 7 lojit, her biri P(sınıf > k), ikili çapraz entropi (CORAL'ın basit hali; olasılıklar
    monoton hale getirilip sınıf dağılımına çevrilir, tahmin dağılımın medyanı).
Girdi: "ham" (özgün JPEG) ya da "notr" (`neutral.py`; çizim dışı iz silinmiş). Diğer her şey aynı (kat, seed, hiperparametre).

Hiperparametreler deneylerden ÖNCE sabit (held-out kata bakılarak seçilmez): 6 epoch, AdamW lr 1e-4, wd 1e-4, cosine, batch 16 x 2.
Nihai tahmin SON epoch'unki; epoch başına held-out metrikleri yalnız tanılama (aşırı uyum eğrisi), seçimde kullanılmaz.
Checkpoint kaydedilmez (plan: yalnız seçilen yapılandırma tüm havuzla yeniden eğitilir).
    python -m src.grade.cnn --fold 0 --input ham --head c1
    python -m src.grade.cnn --all     # 5 kat x {ham, notr} x {c1, c2}; var olan çıktılar atlanır
    python -m src.grade.cnn --all --seeds 1 2 --inputs ham   # 3 seed doğrulaması (kat ataması aynı, yalnız eğitim tohumu)
"""
import argparse
import json
import os
import subprocess
import time
from datetime import datetime
from functools import partial

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

from src.data import MEAN, STD, pad_to_square

from .data import load_pool
from .metrics import K, median_class, summarize
from .paths import image_path, out_path

SIZE, EPOCHS, LR, WD, BATCH, ACCUM, SEED, SMOOTHING = 320, 6, 1e-4, 1e-4, 16, 2, 42, 0.1
INPUTS = ("ham", "notr")
HEADS = ("c1", "c2")  # C aşaması (report_c bunları bekler)
NEIGHBOR_HEADS = ("e1s075", "e1s100", "e2")  # komşu toleranslı ek deney (docs/plan_komsu_tolerans.md bölüm 9)
ALL_HEADS = HEADS + NEIGHBOR_HEADS
GAUSS_SIGMA = {"e1s075": 0.75, "e1s100": 1.0}
E2_LAMBDA = 0.1
FOLD_COLUMN = "kat_sube_s42"
MAX_BUSY_VRAM_MB = 3000  # eğitim başlamadan GPU'da bundan fazla bellek kullanılıyorsa dur (başka bir iş çalışıyor olabilir)


def gpu_busy_mb():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout.strip().splitlines()
    return int(out[0]) if out else 0


def run_name(head, inp, fold, seed=SEED):
    return f"convnext_tiny_{SIZE}_ep{EPOCHS}_{head}_{inp}_f{fold}_s{seed}"


class GradeDataset(Dataset):
    def __init__(self, table, tf, inp):
        self.table, self.tf, self.inp = table.reset_index(drop=True), tf, inp

    def __len__(self):
        return len(self.table)

    def __getitem__(self, i):
        r = self.table.iloc[i]
        if self.inp == "notr":
            from .make_neutral import neutral_path
            img = Image.open(neutral_path(r.dosya)).convert("RGB")
        else:
            img = Image.open(image_path(r)).convert("RGB")
        return self.tf(img), int(r.sinif) - 1


def transforms_for(size=SIZE):
    pad = partial(pad_to_square, size=size)  # lambda değil: Windows'ta worker'lar spawn
    train = transforms.Compose([transforms.Lambda(pad), transforms.RandomHorizontalFlip(), transforms.RandomRotation(5, fill=255),
                                transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
    ev = transforms.Compose([transforms.Lambda(pad), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
    return train, ev


def build_model(head):
    m = models.convnext_tiny(weights="DEFAULT")
    out = K - 1 if head == "c2" else K
    m.classifier[2] = nn.Linear(m.classifier[2].in_features, out)
    return m


def to_proba(head, logits):
    """Lojit (n, K) ya da (n, K-1) -> sınıf olasılıkları (n, K)."""
    if head != "c2":  # c1 ve komşu toleranslı başlar: 8 lojit softmax
        return torch.softmax(logits, 1)
    gt = torch.ones(len(logits), K + 1, device=logits.device)  # gt[:, k] = P(y > k)
    gt[:, K] = 0
    gt[:, 1:K] = torch.sigmoid(logits)
    gt = torch.cummin(gt, dim=1).values  # monotonluk
    return gt[:, :-1] - gt[:, 1:]


def gaussian_targets(y, sigma):
    """Sınıf indeksi y (0..K-1) için Gauss yumuşatılmış hedef dağılımı (yalnız eğitim hedefi; etiket değişmez)."""
    k = torch.arange(K, device=y.device).unsqueeze(0).float()
    q = torch.exp(-((k - y.unsqueeze(1).float()) ** 2) / (2 * sigma ** 2))
    return q / q.sum(1, keepdim=True)


def square_cdf_loss(logits, y, lam=E2_LAMBDA):
    """Kare-CDF (EMD tipi) kaybı + lam * CE(one-hot): sınıf mesafesi ceza olarak kareyle artar."""
    p = torch.softmax(logits, 1)
    cdf_p = torch.cumsum(p, 1)[:, :-1]
    cdf_y = (y.unsqueeze(1) <= torch.arange(K - 1, device=y.device).unsqueeze(0)).float()
    return ((cdf_p - cdf_y) ** 2).sum(1).mean() + lam * nn.functional.cross_entropy(logits, y)


def loss_for(head, logits, y):
    if head == "c1":
        return nn.functional.cross_entropy(logits, y, label_smoothing=SMOOTHING)
    if head in GAUSS_SIGMA:
        q = gaussian_targets(y, GAUSS_SIGMA[head])
        return -(q * torch.log_softmax(logits, 1)).sum(1).mean()
    if head == "e2":
        return square_cdf_loss(logits, y)
    target = (y.unsqueeze(1) > torch.arange(K - 1, device=y.device).unsqueeze(0)).float()  # y(0..7) > k-1 (k = 1..7)
    return nn.functional.binary_cross_entropy_with_logits(logits, target)


def evaluate(model, loader, head, device):
    model.eval()
    probs, ys, losses = [], [], []
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16, enabled=device == "cuda"):
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            logits = model(x).float()
            losses.append(loss_for(head, logits, y).item() * len(y))
            probs.append(to_proba(head, logits).cpu().numpy())
            ys.append(y.cpu().numpy())
    p, y = np.concatenate(probs), np.concatenate(ys) + 1
    return p, y, sum(losses) / len(y)


def run(fold, inp, head, force=False, num_workers=2, seed=SEED):
    name = run_name(head, inp, fold, seed)
    done = out_path("oof_cnn", f"{name}.csv")
    if done.exists() and not force:
        print(f"atlandı (var): {name}")
        return
    busy = gpu_busy_mb()
    if busy > MAX_BUSY_VRAM_MB:
        raise RuntimeError(f"GPU zaten meşgul ({busy} MiB kullanımda); başka bir eğitim çalışıyor olabilir. Durduruldu.")
    pool = load_pool()
    folds = pd.read_csv(out_path("folds.csv"), encoding="utf-8")
    assert (folds.dosya == pool.dosya).all()
    kat = folds[FOLD_COLUMN].values
    train_df, held = pool[kat != fold], pool[kat == fold]
    assert not (set(train_df.sube) & set(held.sube)), "şube sızıntısı"
    assert not (set(train_df.ogrenci) & set(held.ogrenci)), "öğrenci sızıntısı"
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device != "cuda":
        raise RuntimeError("CUDA yok; bu deney GPU için tasarlandı.")
    torch.manual_seed(seed)
    np.random.seed(seed)
    tf_train, tf_eval = transforms_for()
    kw = {"num_workers": num_workers, "persistent_workers": num_workers > 0}
    gen = torch.Generator().manual_seed(seed)
    tr = DataLoader(GradeDataset(train_df, tf_train, inp), batch_size=BATCH, shuffle=True, generator=gen, **kw)
    ho = DataLoader(GradeDataset(held, tf_eval, inp), batch_size=BATCH * 2, **kw)
    model = build_model(head).to(device)
    optim = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WD)
    steps = -(-len(tr) // ACCUM)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(optim, T_max=EPOCHS * steps)
    scaler = torch.amp.GradScaler("cuda")
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    history = []
    for ep in range(EPOCHS):
        model.train()
        te = time.time()
        total, n = 0.0, 0
        optim.zero_grad()
        for i, (x, y) in enumerate(tr):
            x, y = x.to(device), y.to(device)
            g0 = i - i % ACCUM
            group = min(ACCUM, len(tr) - g0)
            with torch.autocast("cuda", dtype=torch.float16):
                logits = model(x)
            loss = loss_for(head, logits.float(), y)
            scaler.scale(loss / group).backward()
            total += loss.item() * len(y)
            n += len(y)
            if i - g0 + 1 == group:
                scaler.step(optim)
                scaler.update()
                optim.zero_grad()
                sched.step()
        train_time = time.time() - te
        p, y, ho_loss = evaluate(model, ho, head, device)
        s = summarize(y, median_class(p), p.argmax(1) + 1)
        history.append({"epoch": ep + 1, "train_loss": total / n, "heldout_loss": ho_loss, "mae": s["mae"], "qwk": s["qwk"],
                        "pm1": s["pm1"], "acc": s["acc"], "epoch_sn": train_time})
        print(f"{name} ep{ep + 1}: train {total / n:.4f} held-out {ho_loss:.4f} MAE {s['mae']:.3f} QWK {s['qwk']:.3f} "
              f"({train_time / 60:.1f} dk)", flush=True)
    minutes = (time.time() - t0) / 60
    vram_gb = torch.cuda.max_memory_reserved() / 1024 ** 3
    df = pd.DataFrame({"dosya": held.dosya.values, "sinif": y, "pred": median_class(p), "pred_argmax": p.argmax(1) + 1})
    for c in range(K):
        df[f"p{c + 1}"] = p[:, c]
    df.to_csv(done, index=False, encoding="utf-8")
    meta = {"deney": name, "kat": fold, "girdi": inp, "bas": head, "seed": seed, "epoch": EPOCHS, "dakika": round(minutes, 2),
            "max_reserved_vram_gb": round(vram_gb, 2), "egitim_n": len(train_df), "heldout_n": len(held),
            "tarih": datetime.now().isoformat(timespec="seconds"), "gecmis": history}
    out_path("oof_cnn", f"{name}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{name} bitti: {minutes:.1f} dk, VRAM {vram_gb:.2f} GB", flush=True)
    del model, optim
    torch.cuda.empty_cache()


def run_all(num_workers=2, seeds=(SEED,), inputs=INPUTS, heads=HEADS):
    for seed in seeds:  # kat ataması (folds.csv) sabit; yalnız eğitim tohumu değişir
        for fold in range(5):  # kat başına tüm koşullar: durdurulursa karşılaştırma dengeli kalır
            for inp in inputs:
                for head in heads:
                    run(fold, inp, head, num_workers=num_workers, seed=seed)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--fold", type=int)
    ap.add_argument("--input", choices=INPUTS)
    ap.add_argument("--head", choices=ALL_HEADS)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--seeds", type=int, nargs="+", help="--all ile: eğitim tohumları (varsayılan 42)")
    ap.add_argument("--inputs", nargs="+", choices=INPUTS, help="--all ile: girdi türleri (varsayılan ikisi)")
    ap.add_argument("--heads", nargs="+", choices=ALL_HEADS, help="--all ile: başlar (varsayılan ikisi)")
    a = ap.parse_args()
    if a.all:
        run_all(a.workers, tuple(a.seeds or (SEED,)), tuple(a.inputs or INPUTS), tuple(a.heads or HEADS))
    else:
        run(a.fold, a.input, a.head, num_workers=a.workers, seed=a.seed)
