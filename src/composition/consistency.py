"""Ölçüm tutarlılığı: VLM beyanlarının deterministik ölçümlerle (A) çelişkisi. İNSAN REFERANSI DEĞİL, doğruluk metriği değil.
- boş_bölge: öğenin bölgesi `dolu_bolgeler` dışında (çizim pikseli yok) -> beyan ölçümle çelişir (birden_cok_bolge hariç).
- renk_destek_yok: model rengi A'nın ton bölmesinden çıkan renklerde yok. Yalnız ton bölmesinin ayırt edebildiği renkler
  karşılaştırılır (kahverengi, gri, pembe hariç; bkz. rule.py sınırlaması). Siyah, koyu ton kuralıyla eşleşir.
Çelişki "yanlış" demek değildir (ölçüm soluk rengi kaçırabilir); post-hoc işaret sayısıdır."""
import json

from .paths import LOCAL, image_file, kido_data
from .pilot import dev_items
from .rule import rule_summary

COMPARABLE_COLORS = {"kirmizi", "turuncu", "sari", "yesil", "mavi", "mor", "siyah"}


def claim_check(output, rule):
    regions = [x["region"] for x in output.get("figures", []) + output.get("objects", []) if "region" in x]
    checked = [r for r in regions if r != "birden_cok_bolge"]
    empty = sum(1 for r in checked if r not in rule["dolu_bolgeler"])
    colors = [c for c in output.get("colors", []) if c in COMPARABLE_COLORS]
    unsupported = [c for c in colors if c not in rule["renkler"]]
    return {"bolge_beyani": len(checked), "bos_bolge": empty, "renk_beyani": len(colors), "renk_destek_yok": len(unsupported)}


def run_summary(run_name):
    items = {cid: row for cid, row in dev_items()}
    tot = {"cikti_sayisi": 0, "bolge_beyani": 0, "bos_bolge": 0, "renk_beyani": 0, "renk_destek_yok": 0}
    for cid, row in items.items():
        f = LOCAL / "runs" / run_name / f"{cid}.json"
        rec = json.load(open(f, encoding="utf-8"))
        if not rec["cikti"]:
            continue
        # şema hatalı çıktılar da alan düzeyinde sayılır (alan yoksa atlanır)
        out = {k: [x for x in v if isinstance(x, dict)] if k in ("figures", "objects") and isinstance(v, list) else v
               for k, v in rec["cikti"].items()}
        if not isinstance(out.get("colors", []), list):
            out["colors"] = []
        chk = claim_check(out, rule_summary(image_file(row, kido_data())))
        tot["cikti_sayisi"] += 1
        for k, v in chk.items():
            tot[k] += v
    return tot


if __name__ == "__main__":
    import sys
    for name in sys.argv[1:]:
        t = run_summary(name)
        t["bos_bolge_orani"] = t["bos_bolge"] / t["bolge_beyani"] if t["bolge_beyani"] else None
        t["renk_destek_yok_orani"] = t["renk_destek_yok"] / t["renk_beyani"] if t["renk_beyani"] else None
        print(name, json.dumps(t, ensure_ascii=False))
