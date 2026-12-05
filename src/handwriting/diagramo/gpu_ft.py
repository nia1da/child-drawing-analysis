"""DiaGraMo Faz 5, GPU: ResNet18 çok görevli CORN ince ayar (G0 smoke test; G2 pilotu aynı kodu kullanır). Plan: docs/plan_diagramo_faz5_gpu.md.

Yalnız kullanıcı onayıyla çalıştırılır. Eski test kümesi yok; dış test kayıtları hiç yüklenmez (yalnız dış-eğitim kümesi → iç katlar).
Komut: python -m src.handwriting.diagramo.gpu_ft g0     (1 iç kat; süre/bellek/öğrenme eğrisi)
Her çalıştırmadan önce nvidia-smi ile GPU'nun boş olduğu denetlenir (başka işlem varsa çıkar).
"""
import json
import subprocess
import sys
import time

import numpy as np
import pandas as pd

from . import models as M
from . import phase5 as P5
from .io import OUT, out_path, pinned

T = P5.T
SIZE = (374, 640)                    # (H, W): tuval 813x1393'ün ≈0,46'sı
EPOCHS, BATCH, FREEZE_EPOCHS = 20, 16, 3
LR_BODY, LR_HEAD, WD = 1e-4, 1e-3, 1e-2


def gpu_guard(min_free_mib=5000):
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip().split(",")
    used, total = int(out[0]), int(out[1])
    apps = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,process_name", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    py = [l for l in apps.splitlines() if "python" in l.lower()]
    if py or total - used < min_free_mib:
        sys.exit(f"GPU meşgul (kullanılan {used}/{total} MiB; python süreçleri: {py}); çalışma başlatılmadı.")
    return used, total


def load_images(names):
    """Gri tablet render'ları (özgün 4 px/tb), SIZE'a yeniden örneklenmiş uint8 [N,H,W] (RAM'de; DataLoader yok)."""
    from PIL import Image
    arr = np.zeros((len(names), *SIZE), np.uint8)
    for i, n in enumerate(names):
        im = Image.open(pinned("processed/images") / "tablet" / n).convert("L").resize((SIZE[1], SIZE[0]), Image.BOX)
        arr[i] = np.asarray(im)
    return arr


def corn_loss(logits, y):
    """logits [B,3,4]; y [B,3] (1..5). CORN: kural k için yalnız y > k-1 olan örneklerde, hedef y > k."""
    import torch
    import torch.nn.functional as F
    tot, cnt = 0.0, 0
    for k in range(1, 5):
        m = y > k - 1 if k > 1 else torch.ones_like(y, dtype=torch.bool)
        if m.sum() == 0:
            continue
        tot = tot + F.binary_cross_entropy_with_logits(logits[:, :, k - 1][m], (y[m] > k).float(), reduction="sum"); cnt += int(m.sum())
    return tot / max(cnt, 1)


def corn_expect(logits):
    """Beklenen sınıf 1 + Σ_k P(y>k), P(y>k)=Π_{i≤k} σ(logit_i)."""
    import torch
    p = torch.sigmoid(logits).cumprod(-1)
    return 1 + p.sum(-1)


def build_model():
    import torch
    import torchvision
    net = torchvision.models.resnet18(weights=torchvision.models.ResNet18_Weights.DEFAULT)
    body = torch.nn.Sequential(*list(net.children())[:-2])
    head = torch.nn.Linear(1024, 12)                     # avg+max havuz → 3 madde x 4 CORN mantığı
    return body, head


def forward(body, head, x):
    import torch
    fm = body(x)
    h = torch.cat([fm.mean((2, 3)), fm.amax((2, 3))], 1)
    return head(h).view(-1, 3, 4)


def augment(x, rng):
    """±%5 ölçek, ±12 px öteleme (GPU, toplu); çevirme/dönme yok."""
    import torch
    import torch.nn.functional as F
    B = x.shape[0]
    s = 1 + (torch.rand(B, device=x.device) * 2 - 1) * 0.05
    tx = (torch.rand(B, device=x.device) * 2 - 1) * 12 / SIZE[1] * 2
    ty = (torch.rand(B, device=x.device) * 2 - 1) * 12 / SIZE[0] * 2
    th = torch.zeros(B, 2, 3, device=x.device)
    th[:, 0, 0] = 1 / s; th[:, 1, 1] = 1 / s; th[:, 0, 2] = tx; th[:, 1, 2] = ty
    g = F.affine_grid(th, x.shape, align_corners=False)
    return F.grid_sample(x, g, padding_mode="border", align_corners=False)


def fit_predict(imgs_tr, y_tr, imgs_te, epochs=EPOCHS, seed=0, log=None, y_te=None):
    """imgs: uint8 [N,H,W]; y_tr [N,3] (1..5). Döner (te beklenen sınıf [Nte,3], istatistik sözlüğü)."""
    import torch
    torch.manual_seed(seed); np.random.seed(seed)
    dev = "cuda"
    body, head = build_model(); body, head = body.to(dev).to(memory_format=torch.channels_last), head.to(dev)
    mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1)

    def prep(u8, aug=False):
        x = torch.from_numpy(u8).to(dev).float().div(255).unsqueeze(1)
        if aug:
            x = augment(1 - x, None); x = 1 - x                      # kenar dolgusu: beyaz zemin (mürekkep=0 → 1-x = 0 dolgu)
        return ((x.expand(-1, 3, -1, -1) - mean) / std).contiguous(memory_format=torch.channels_last)

    opt = torch.optim.AdamW([{"params": body.parameters(), "lr": LR_BODY}, {"params": head.parameters(), "lr": LR_HEAD}], weight_decay=WD)
    steps_per = int(np.ceil(len(imgs_tr) / BATCH)); total = epochs * steps_per
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[LR_BODY, LR_HEAD], total_steps=total, pct_start=0.1, anneal_strategy="cos")
    scaler = torch.amp.GradScaler()
    ytr = torch.from_numpy(y_tr).long().to(dev)
    torch.cuda.reset_peak_memory_stats()
    curve, t0 = [], time.time()
    for ep in range(epochs):
        for p in body.parameters():
            p.requires_grad_(ep >= FREEZE_EPOCHS)
        body.train(); head.train()
        perm = np.random.permutation(len(imgs_tr)); loss_sum = 0.0
        for b in range(steps_per):
            ix = perm[b * BATCH:(b + 1) * BATCH]
            x = prep(imgs_tr[ix], aug=True)
            with torch.autocast("cuda", dtype=torch.float16):
                lg = forward(body, head, x)
            loss = corn_loss(lg.float(), ytr[ix])
            opt.zero_grad(set_to_none=True); scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); sched.step()
            loss_sum += float(loss) * len(ix)
        rec = dict(epoch=ep + 1, loss=loss_sum / len(imgs_tr), secs=time.time() - t0)
        if y_te is not None and (ep + 1) % 4 == 0:
            pr = _predict(body, head, imgs_te, prep)
            rec["val_qwk3"] = float(np.mean([P5.qwk(y_te[:, k], pr[:, k]) for k in range(3)]))
        curve.append(rec)
        if log:
            log(rec)
    pr = _predict(body, head, imgs_te, prep)
    return pr, dict(curve=curve, secs=time.time() - t0, peak_mib=torch.cuda.max_memory_allocated() / 2 ** 20, peak_reserved_mib=torch.cuda.max_memory_reserved() / 2 ** 20,
                    final_loss=curve[-1]["loss"])


def _predict(body, head, imgs, prep):
    import torch
    body.eval(); head.eval(); out = []
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
        for i in range(0, len(imgs), 32):
            out.append(corn_expect(forward(body, head, prep(imgs[i:i + 32])).float()).cpu().numpy())
    return np.vstack(out)


def g0():
    """G0 smoke test: dış kat 0 (tekrar 0) dış-eğitim kümesi, iç katman tohumu 1000, iç kat 0 → bir fit."""
    used, total = gpu_guard()
    print(f"GPU boş: {used}/{total} MiB kullanımda; başlıyor", flush=True)
    X, _ = P5._ctx()
    otr = X[X.fold_r0 != 0].reset_index(drop=True)
    inner = P5.inner_folds(otr, 1000)
    tr, te = otr[inner != 0], otr[inner == 0]
    t0 = time.time(); itr = load_images(tr.image.values); ite = load_images(te.image.values)
    print(f"görüntü yükleme {time.time() - t0:.0f}s; eğitim {len(tr)} test {len(te)}", flush=True)
    ytr = tr[T].values.astype(int); yte = te[T].values.astype(int)
    pr, st = fit_predict(itr, ytr, ite, y_te=yte, log=lambda r: print(r, flush=True))
    res = dict(n_train=len(tr), n_val=len(te), secs=st["secs"], peak_mib=st["peak_mib"], curve=st["curve"],
               val_qwk_per_item={t: float(P5.qwk(yte[:, k], pr[:, k])) for k, t in enumerate(T)}, val_qwk3=float(np.mean([P5.qwk(yte[:, k], pr[:, k]) for k in range(3)])),
               val_mae3=float(np.mean([np.abs(yte[:, k] - M.to_class(pr[:, k])).mean() for k in range(3)])))
    import os
    os.makedirs(OUT / "phase5" / "gpu", exist_ok=True)
    (OUT / "phase5" / "gpu" / "g0_result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print({k: v for k, v in res.items() if k != "curve"})


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "g0":
        g0()
    else:
        sys.exit(__doc__)
