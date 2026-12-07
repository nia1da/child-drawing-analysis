"""Pilot koşusu: yalnız GELİŞTİRME örnekleri (protokol: 35 değerlendirme çizimi bu aşamada açılmaz).
Örnek bazlı çıktılar yerel `data/composition/runs/` altında kalır; yalnız toplu özet `summary.json` belgeye aktarılır.
Anotasyon gerektiren metrikler (halüsinasyon, kapsama, renk/yerleşim doğruluğu) burada HESAPLANMAZ; bkz. evaluate.py.

Çalıştırma (ayrı ortam): .venv-vlm/Scripts/python -m src.composition.pilot --model qwen3vl4b --mode B
"""
import argparse
import json
import statistics
import time

from .paths import LOCAL, image_file, kido_data
from .rule import rule_summary
from .schema import OUTPUT_SCHEMA, check

SEED = 42


def dev_items():
    d = json.load(open(LOCAL / "sample.json", encoding="utf-8"))
    return [(f"c{i + 1:02d}", c) for i, c in enumerate(d["cizimler"]) if c["taraf"] == "dev"]


def _mean_len(records, key):
    lens = [len(r["cikti"][key]) for r in records if r["cikti"] and key in r["cikti"]]
    return statistics.mean(lens) if lens else None


def summarize(records, load_s=None, load_vram=None):
    """Toplu özet; ilk kayıt ısınma sayılır ve süre istatistiğine girmez."""
    timed = [r for r in records if not r.get("warmup") and "sn" in r]
    secs = sorted(r["sn"] for r in timed)
    n = len(records)
    ok = sum(1 for r in records if r["sema_hatasi"] == [])
    out = {
        "n": n, "sema_uyumlu": ok, "sema_uyum_orani": ok / n if n else None,
        "yasak_sozcuklu_cikti": sum(1 for r in records if r["yasak"]),
        "ortalama_nesne": _mean_len(records, "objects"),
        "ortalama_belirsiz": _mean_len(records, "unclear"),
    }
    if secs:
        out |= {"sn_medyan": statistics.median(secs), "sn_min": secs[0], "sn_max": secs[-1]}
    peaks = [r["tepe_vram_gb"] for r in records if "tepe_vram_gb" in r]
    if peaks:
        out["tepe_vram_gb_maks"] = max(peaks)
    if load_s is not None:
        out["yukleme_sn"] = load_s
        out["yukleme_vram_gb"] = load_vram
    return out


def run_vlm(model_name, mode, prompt_version, limit=None, constrained=False):
    from PIL import Image  # noqa: F401
    import torch
    from src.measurements.mask import load_drawing
    from . import vlm
    torch.manual_seed(SEED)
    items = dev_items()[:limit]
    base = vlm.load_prompt(prompt_version)
    t0 = time.perf_counter()
    model, processor = vlm.load_model(model_name)
    load_s, load_vram = time.perf_counter() - t0, torch.cuda.max_memory_allocated() / 1e9
    sha = getattr(model.config, "_commit_hash", None)  # model revizyonu (tekrarlanabilirlik)
    run = LOCAL / "runs" / f"{model_name}_{mode}_{prompt_version}{'_cd' if constrained else ''}"
    run.mkdir(parents=True, exist_ok=True)
    records = []
    for k, (cid, row) in enumerate(items):
        path = image_file(row, kido_data())
        prompt = base if mode == "B" else vlm.hybrid_prompt(base, rule_summary(path))
        text, dt, peak = vlm.generate(model, processor, load_drawing(path), prompt, OUTPUT_SCHEMA if constrained else None)
        obj, errs, banned = check(text)
        rec = {"id": cid, "ham": text, "cikti": obj, "sema_hatasi": errs, "yasak": banned, "sn": dt,
               "tepe_vram_gb": peak / 1e9, "warmup": k == 0}
        records.append(rec)
        (run / f"{cid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        print(cid, f"{dt:.1f}s", "şema OK" if not errs else f"şema HATA {errs[:1]}", flush=True)
    summary = summarize(records, load_s, load_vram)
    summary["model_revizyonu"] = sha
    return summary, run


def run_rule():
    items = dev_items()
    t0 = time.perf_counter()
    for cid, row in items:
        rule_summary(image_file(row, kido_data()))
    return {"n": len(items), "sema_uyum_orani": None, "sn_medyan": (time.perf_counter() - t0) / len(items), "not": "A semantik alan üretmez; GPU yok"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", required=True, choices=["rule", "smolvlm2", "qwen3vl4b"])
    ap.add_argument("--mode", default="B", choices=["B", "C"])
    ap.add_argument("--prompt", default="v2")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--constrained", action="store_true", help="şemaya kısıtlı kod çözme (lm-format-enforcer)")
    a = ap.parse_args(argv)
    if a.model == "rule":
        summary, run = run_rule(), LOCAL / "runs"
    else:
        summary, run = run_vlm(a.model, a.mode, a.prompt, a.limit, a.constrained)
    run.mkdir(parents=True, exist_ok=True)
    name = "A" if a.model == "rule" else f"{a.model}_{a.mode}_{a.prompt}{'_cd' if a.constrained else ''}"
    (LOCAL / "runs" / f"summary_{name}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
