"""python -m src.grade.final_check : nihai modelde CPU (fp32) ve GPU (fp16 autocast) çıkarımı arasındaki sayısal farklar (havuz örneği, test DEĞİL).

Amaç: rapor entegrasyonunda GPU yokken CPU'ya düşüldüğünde ne kadar farklı çıktı beklendiğini belgelemek (`docs/plan_rapor_entegrasyonu.md`).
Çıktı: data/ciktilar/sinif_duzeyi/final/cpu_gpu_uyum.json (git dışı; özet belgede).
"""
import json
import time

import numpy as np
from PIL import Image

from . import final as F
from .calibrate import central_interval, scale, within1_mass
from .data import load_pool
from .metrics import median_class
from .paths import image_path

N = 500
SEED = 7  # eşdeğerlik denetimindeki örnekten (42) farklı


def run(n=N):
    import torch
    pool = load_pool().sample(n, random_state=SEED).reset_index(drop=True)
    imgs = [Image.open(image_path(r)).convert("RGB") for r in pool.itertuples()]
    cfg = F.load_config()
    T, mass = cfg["kalibrasyon"]["T"], cfg["tahmin"]["aralik_kutlesi"]
    gpu = "cuda" if torch.cuda.is_available() else None
    t0 = time.time()
    p_cpu = F.predict_probs(F.load_model("cpu"), imgs, "cpu")
    cpu_sec = (time.time() - t0) / n
    out = {"n": n, "ornek_tohumu": SEED, "cpu_saniye_per_cizim": round(cpu_sec, 3)}
    if gpu:
        t0 = time.time()
        p_gpu = F.predict_probs(F.load_model("cuda"), imgs, "cuda")
        out["gpu_saniye_per_cizim"] = round((time.time() - t0) / n, 3)
        c_cpu, c_gpu = scale(p_cpu, T), scale(p_gpu, T)
        lo_c, hi_c = central_interval(c_cpu, mass)
        lo_g, hi_g = central_interval(c_gpu, mass)
        w_c, w_g = within1_mass(c_cpu), within1_mass(c_gpu)
        band = lambda w: np.digitize(w, [0.6, 0.8])
        med_c, med_g = median_class(c_cpu), median_class(c_gpu)
        out.update({
            "ham_olasilik_en_buyuk_fark": float(np.abs(p_cpu - p_gpu).max()),
            "ham_olasilik_ortalama_fark": float(np.abs(p_cpu - p_gpu).mean()),
            "medyan_ayni_oran": float((med_c == med_g).mean()),
            "medyan_farki_en_fazla_sinif": int(np.abs(med_c - med_g).max()),
            "aralik80_ayni_oran": float(((lo_c == lo_g) & (hi_c == hi_g)).mean()),
            "pm1_kutlesi_en_buyuk_fark": float(np.abs(w_c - w_g).max()),
            "pm1_kutlesi_ortalama_fark": float(np.abs(w_c - w_g).mean()),
            "bant_ayni_oran": float((band(w_c) == band(w_g)).mean())})
    path = F.OUT / "final" / "cpu_gpu_uyum.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out


if __name__ == "__main__":
    run()
