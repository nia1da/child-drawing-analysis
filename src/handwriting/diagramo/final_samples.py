"""Nihai rapor sisteminin örnek çıktıları ve özellik çıkarım doğruluğu kontrolü.

Örnekler geliştirme kümesinden (train+val; test kapalı) **özelliklerine göre** deterministik seçilir (etiketlere bakılmaz). Nihai model bu kayıtlar üzerinde eğitildiği için
örnek raporlardaki tahminler **bağımsız test performansı değildir**. Çocuk görüntüleri ve kimlikler commit'e girmez: raporlarda dosya adı `ornek-N` ile değiştirilir.
`python -m src.handwriting.diagramo.final_samples [örnek|dogruluk]`
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from . import final_report as R
from .io import OUT, pinned

REPO = Path(__file__).resolve().parents[3]
DOCS = REPO / "docs" / "el_yazisi_final_ornek_rapor"


def pick(ref):
    """Beş farklı çocuk; özellik uçlarına göre."""
    ref = ref.copy()
    crit = [("tipik (ölçümlerin ortasına en yakın)", None, "ort"), ("en yüksek kalın mürekkep payı (yoğun üzeri çizme olasılığı)", "thick_rel_frac", "max"),
            ("en yüksek taban çizgisi dalgalanması", "wobble_over_xh", "max"), ("en az satır (kopya)", "n_lines", "min_copy"), ("en büyük yazı / satır aralığı oranı", "xh_over_pitch", "max")]
    used, out = set(), []
    z = ref[["wobble_over_xh", "thick_rel_frac", "xh_over_pitch", "pitch_cv", "gap_med_over_xh"]].rank(pct=True)
    mid = (z - 0.5).abs().sum(1)
    for name, col, mode in crit:
        if mode == "ort":
            s = -mid
        elif mode == "max":
            s = ref[col]
        else:
            s = -ref[col].where(ref.family == "copy", np.inf)
        s = s.copy()
        s[ref.pid.isin(used)] = -np.inf
        i = int(s.idxmax())
        used.add(ref.pid[i]); out.append((name, ref.image[i], ref.family[i]))
    return out


def run_samples():
    c = R.load_models(); ref = c["ref"]
    DOCS.mkdir(parents=True, exist_ok=True)
    tab = pinned("processed/images") / "tablet"
    items = [(f"ornek-{k + 1}", name, tab / img, fam) for k, (name, img, fam) in enumerate(pick(ref))]
    # 6: ölçeksiz kol yolu (kırpılmış render + kullanıcı belirtimli ölçek), 7: ölçek bilinmiyor
    k = len(items)
    img6 = items[0][2]
    work = OUT / "final_model" / "work"; work.mkdir(parents=True, exist_ok=True)
    g = np.asarray(Image.open(img6).convert("L")); ys, xs = np.nonzero(g < 128)
    crop = Image.fromarray(g[max(0, ys.min() - 40):ys.max() + 40, max(0, xs.min() - 40):xs.max() + 40]); p6 = work / "kirpik.png"; crop.save(p6)
    p7 = work / "kucuk.png"; Image.open(img6).convert("L").resize((700, 408), Image.BOX).save(p7)
    items += [(f"ornek-{k + 1}", "kırpılmış render + kullanıcı ölçeği (ölçeksiz kol yolu gösterimi)", p6, items[0][3], 4.0),
              (f"ornek-{k + 2}", "ölçek bilinmeyen yeniden boyutlandırılmış görüntü (tahmin üretilmemeli)", p7, items[0][3], None)]
    index = []
    for it in items:
        tag, name, path, fam = it[:4]; ppu = it[4] if len(it) > 4 else None
        rep = R.build_report(path, "copy" if fam == "copy" else "dictation", ppu)
        rep["girdi"]["dosya"] = tag; rep["ornek_notu"] = f"Seçim ölçütü: {name}. Geliştirme kümesinden; model bu kayıt üzerinde eğitildi: bağımsız test performansı değildir."
        txt = R.render_text(rep).replace(path.name, tag)
        txt = txt.replace("# El yazısı analiz raporu", f"# El yazısı analiz raporu ({tag})", 1) + f"\n> {rep['ornek_notu']}\n"
        (DOCS / f"{tag}_rapor.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=float), encoding="utf-8", newline="\n")
        (DOCS / f"{tag}_rapor.md").write_text(txt, encoding="utf-8", newline="\n")
        index.append((tag, name, rep["kalite"]["durum"], [t["tahmin_sinif"] for t in rep["hls_tahminleri"]["maddeler"]], rep["hls_tahminleri"].get("kol")))
    return index


def fidelity(n=100, seed=0):
    """Görüntüden (stored PNG) çıkarılan özellikler ve model tahminleri, eğitim tablosundaki (doğrudan render'dan) değerlerle ne kadar uyuşuyor?
    Eğitim özellikleri bellek içi render'dan hesaplanmıştı; hat PNG'den okur. n rastgele geliştirme kaydı."""
    c = R.load_models(); ref = c["ref"]
    tab = pinned("processed/images") / "tablet"
    rng = np.random.default_rng(seed); idx = rng.choice(len(ref), n, replace=False)
    meas = [m[0] for m in R.MEAS if m[0] in ref.columns]
    exact = 0; rel = {k: [] for k in meas}; dcls = {t: [] for t in R.TARGETS}; dcont = {t: [] for t in R.TARGETS}
    for i in idx:
        r0 = ref.iloc[i]
        gray = R.load_gray(tab / r0.image); ink, _ = R.ink_mask(gray)
        row, _ = R.extract_row(ink, R.RENDER_PPU, True, r0.family == "copy")
        same = True
        for k in meas:
            a, b = float(r0[k]), float(row[k].iloc[0])
            if np.isfinite(a) and np.isfinite(b):
                rel[k].append(abs(a - b) / max(abs(a), 1e-9) if abs(a) > 1e-9 else abs(a - b)); same &= abs(a - b) < 1e-6
        exact += same
        r0df = ref.iloc[[i]].reset_index(drop=True)
        for t in R.TARGETS:
            _, c1, k1 = R.predict_item(c["o"], t, r0df); _, c2, k2 = R.predict_item(c["o"], t, row)
            dcls[t].append(abs(k1 - k2)); dcont[t].append(abs(c1 - c2))
    allrel = np.concatenate([np.array(v) for v in rel.values() if v])
    return dict(n_kayit=int(n), olcum_ozdes_kayit=int(exact),
                goreli_fark_olcumler=dict(medyan=float(np.median(allrel)), p95=float(np.percentile(allrel, 95)), maks=float(allrel.max())),
                olcum_basi_p95={k: round(float(np.percentile(v, 95)), 4) for k, v in rel.items() if v},
                tahmin_sinif_farki=dict({t: dict(ayni=float(np.mean(np.array(v) == 0)), maks=int(max(v)), ort_mutlak_surekli=float(np.mean(dcont[t]))) for t, v in dcls.items()}))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "örnek"
    if cmd == "dogruluk":
        res = fidelity()
        (REPO / "docs" / "faz5_sonuclar" / "final_model_dogruluk.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8", newline="\n")
        print(json.dumps(res, ensure_ascii=False, default=float))
    else:
        for r in run_samples():
            print(r)
