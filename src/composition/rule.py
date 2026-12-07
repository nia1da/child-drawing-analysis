"""Yaklaşım A: 26 ölçümden deterministik, sayfa düzeyi kompozisyon özeti (semantik alan yok).
Ortak alanlar (yöntemler arası adil karşılaştırma, protokol eki): `renkler`, `dolu_bolgeler`.
Renk adı: 12 ton bölmesinin ad eşlemesi; kahverengi ve gri/pembe ayrımı ton bölmesinden çıkarılamaz (sınırlama)."""
from src.measurements.mask import drawing_mask, load_drawing, to_hsv
from src.measurements.metrics import REGIONS, counted_bins, hue_bins, measure_image

HUE_NAMES = ["kirmizi", "turuncu", "sari", "yesil", "yesil", "yesil", "mavi", "mavi", "mavi", "mor", "pembe", "kirmizi"]
REGION_MIN_FILL = 0.01  # bir bölge bu orandan fazla çizim pikseli içeriyorsa "dolu"
BLACK_DARK_SHARE = 0.5  # koyu ton oranı bunu geçerse 'siyah' eklenir


def rule_summary(path):
    img = load_drawing(path)
    values = measure_image(img)
    hsv = to_hsv(img)
    counts = hue_bins(hsv, drawing_mask(hsv))
    total = counts.sum()
    kept = counted_bins(counts)
    shares = {}
    for i, c in enumerate(counts):
        if kept[i]:
            shares[HUE_NAMES[i]] = shares.get(HUE_NAMES[i], 0.0) + float(c) / float(total)
    colors = sorted(shares, key=shares.get, reverse=True)[:4]
    if values["koyu_ton_orani"] > BLACK_DARK_SHARE and "siyah" not in colors:
        colors = (colors + ["siyah"])[:4]
    return {
        "surum": 0, "kaynak": {"yaklasim": "A", "model": None, "model_surumu": None},
        "semantik": {}, "olcumler": values,
        "renkler": colors, "renk_paylari": {k: round(v, 3) for k, v in shares.items()},
        "dolu_bolgeler": [r for r in REGIONS if values[f"doluluk_{r}"] > REGION_MIN_FILL],
    }
