"""Anotasyona bağlı değerlendirme (protokol 04 bölüm 5). Referans: insan anotasyonu (data/composition/annotations/<anotator>/).

Eşleşme kuralları (anotasyon görüldükten SONRA yazıldı değil, protokol bölüm 5'in uygulamasıdır; yorumlama ayrıntıları aşağıda
açıkça belirtilir ve sonuç belgesinde sınırlama olarak yer alır):
- Nesne eşleşmesi kategori düzeyindedir (bölge aranmaz). Aynı kategoriden çok öğe varsa çoklu-küme eşleşmesi: önce aynı bölgeli,
  sonra kalan öğeler eşlenir. Referansta `belirsiz` öğeler nötrdür (ne TP ne FP/FN).
- `diger` (serbest metin) öğeler kapalı sözlükle eşlenemez: ne modelde ne referansta P/R'a girer; ayrı sayılır.
- Halüsinasyon = modelin, kategorisi referansta HİÇ olmayan (kesin ya da belirsiz) nesneleri / model nesneleri.
  Kategorisi referansta var ama sayısı aşan öğeler "fazla tekrar"dır: precision'a FP olarak girer, halüsinasyona girmez.
- Sözlük dışı model kimlikleri (örn. "cocuk" nesne kimliği olarak): katı modda geçersiz öğe sayılır (halüsinasyon payda/paydaya girmez,
  ayrı raporlanır); gevşek modda figür adaylarıysa figür sayılır.
- Bölge: yalnız eşleşen öğelerde ve her iki tarafta `birden_cok_bolge` değilse; tam eşleşme ve komşu (3x3 Chebyshev <= 1).
- Renk: anotatör renk kümesi ile Jaccard. Mekân: referans `belirsiz` ise atlanır.
- Eylem (serbest metin) otomatik değerlendirilmez.
Bu 15 çizimli geliştirme kümesi ön bulgudur (tek anotatör, güven aralıkları geniş); 35'lik değerlendirme kümesi kapalı kalır."""
import json
import random
import statistics
from pathlib import Path
from collections import Counter, defaultdict

from .paths import LOCAL
from .paths import image_file, kido_data
from .rule import rule_summary

OBJECT_IDS = [n["id"] for n in json.load(open(Path(__file__).with_name("lexicon.json"), encoding="utf-8"))["nesneler"]]


def dev_items():
    d = json.load(open(LOCAL / "sample.json", encoding="utf-8"))
    return [(f"c{i + 1:02d}", c) for i, c in enumerate(d["cizimler"]) if c["taraf"] == "dev"]

GRID = {"ust_sol": (0, 0), "ust_orta": (0, 1), "ust_sag": (0, 2), "orta_sol": (1, 0), "merkez": (1, 1), "orta_sag": (1, 2),
        "alt_sol": (2, 0), "alt_orta": (2, 1), "alt_sag": (2, 2)}
MULTI = "birden_cok_bolge"
FIGURE_LIKE = {"cocuk", "insan", "yetiskin", "kisi", "person", "child"}
FIG_MAP = {"human": "insan", "animal": "hayvan", "unclear_figure": "belirsiz_figur"}


def load_reference(annotator="a1", ids=None):
    out = {}
    for cid, _ in dev_items():
        if ids and cid not in ids:
            continue
        f = LOCAL / "annotations" / annotator / f"{cid}.json"
        d = json.load(open(f, encoding="utf-8"))
        if not d.get("tamam"):
            raise ValueError(f"{cid}: anotasyon tamamlanmamış")
        out[cid] = d
    return out


def region_near(a, b):
    if a == b:
        return True
    return max(abs(GRID[a][0] - GRID[b][0]), abs(GRID[a][1] - GRID[b][1])) <= 1


def _objects_of_model(out, strict):
    """(geçerli nesneler[(kategori, bölge)], sözlük dışı sayısı, diger sayısı, gevşekte figüre dönenler[(tür, bölge)])."""
    objs, invalid, diger, as_fig = [], 0, 0, []
    for o in out.get("objects", []) if isinstance(out.get("objects"), list) else []:
        if not isinstance(o, dict):
            invalid += 1
            continue
        oid, reg = o.get("id"), o.get("region")
        if oid == "diger":
            diger += 1
        elif oid in OBJECT_IDS:
            objs.append((oid, reg))
        elif not strict and oid in FIGURE_LIKE:
            as_fig.append(("insan", reg))
        else:
            invalid += 1
    return objs, invalid, diger, as_fig


def _figures_of_model(out):
    figs = []
    for f in out.get("figures", []) if isinstance(out.get("figures"), list) else []:
        if isinstance(f, dict):
            figs.append((FIG_MAP.get(f.get("type"), f.get("type")), f.get("region")))
    return figs


def match_multiset(model, ref):
    """model/ref: [(kategori, bölge)]. Kategori eşleşmesi; aynı bölgeliler önce. Dönüş: (eşleşmeler[(m, r)], model_arta, ref_arta)."""
    m_left, r_left, pairs = list(model), list(ref), []
    for pass_same in (True, False):
        for m in list(m_left):
            for r in r_left:
                if m[0] == r[0] and (not pass_same or m[1] == r[1]):
                    pairs.append((m, r))
                    m_left.remove(m)
                    r_left.remove(r)
                    break
    return pairs, m_left, r_left


def evaluate_item(out, ref, strict=True):
    """Tek çizim: ham sayımlar (toplanıp mikro metrik hesaplanır)."""
    mobjs, invalid, m_diger, as_fig = _objects_of_model(out, strict)
    r_sure = [(o["id"], o["bolge"]) for o in ref["nesneler"] if o["kesinlik"] == "kesin" and o["id"] != "diger"]
    r_unsure = [(o["id"], o["bolge"]) for o in ref["nesneler"] if o["kesinlik"] != "kesin" and o["id"] != "diger"]
    r_diger = sum(1 for o in ref["nesneler"] if o["id"] == "diger")
    pairs, m_left, r_left = match_multiset(mobjs, r_sure)
    neutral = halluc = extra = 0
    unsure_cats = {c for c, _ in r_unsure}
    sure_cats = {c for c, _ in r_sure}
    pairs_u, m_left2, _ = match_multiset(m_left, r_unsure)
    neutral = len(pairs_u)
    for m in m_left2:
        if m[0] in sure_cats:
            extra += 1          # kategori referansta var, sayı aşıldı
        elif m[0] not in unsure_cats:
            halluc += 1         # kategori referansta hiç yok
    region_pairs = [(m[1], r[1]) for m, r in pairs if m[1] in GRID and r[1] in GRID]
    res = {
        "tp": len(pairs), "fp": halluc + extra, "fn": len(r_left), "halluc": halluc, "extra": extra, "neutral": neutral,
        "model_nesne": len(mobjs), "ref_kesin": len(r_sure), "gecersiz": invalid, "m_diger": m_diger, "r_diger": r_diger,
        "bolge_n": len(region_pairs), "bolge_tam": sum(1 for a, b in region_pairs if a == b),
        "bolge_komsu": sum(1 for a, b in region_pairs if region_near(a, b)),
        "bolge_atlanan": len(pairs) - len(region_pairs),
        "belirsiz_model": len(out.get("unclear", [])) if isinstance(out.get("unclear"), list) else 0,
    }
    # figürler: tür düzeyi (insan/hayvan/belirsiz_figur)
    mf = _figures_of_model(out) + ([] if strict else as_fig)
    rf = [(("hayvan" if f["tur"] == "hayvan" else f["tur"]), f["bolge"]) for f in ref["figurler"]]
    fp_, fm_left, fr_left = match_multiset(mf, rf)
    res |= {"fig_model": len(mf), "fig_ref": len(rf), "fig_tp": len(fp_), "fig_mutlak_hata": abs(len(mf) - len(rf))}
    fr = [(m[1], r[1]) for m, r in fp_ if m[1] in GRID and r[1] in GRID]
    res |= {"fig_bolge_n": len(fr), "fig_bolge_tam": sum(1 for a, b in fr if a == b), "fig_bolge_komsu": sum(1 for a, b in fr if region_near(a, b))}
    # renk
    mc, rc = set(out.get("colors", []) if isinstance(out.get("colors"), list) else []), set(ref["renkler"])
    res["renk_jaccard"] = len(mc & rc) / len(mc | rc) if mc | rc else 1.0
    # mekân
    sc = out.get("scene") if isinstance(out.get("scene"), dict) else {}
    res["mekan_ref_belirsiz"] = ref["mekan"] == "belirsiz"
    res["mekan_dogru"] = (sc.get("setting") == ref["mekan"]) if ref["mekan"] != "belirsiz" else None
    me, re_ = set(sc.get("elements", []) if isinstance(sc.get("elements"), list) else []), set(ref.get("cevre", [])) - {"yok"}
    res["cevre_jaccard"] = len(me & re_) / len(me | re_) if me | re_ else 1.0
    return res


def _ratio(a, b):
    return a / b if b else None


def aggregate(items):
    s = Counter()
    for it in items:
        for k, v in it.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                s[k] += v
    p, r = _ratio(s["tp"], s["tp"] + s["fp"]), _ratio(s["tp"], s["tp"] + s["fn"])
    out = {
        "n_cizim": len(items), "tp": s["tp"], "fp": s["fp"], "fn": s["fn"],
        "precision": p, "recall": r, "f1": (2 * p * r / (p + r)) if p and r else (0.0 if p is not None and r is not None else None),
        "halusinasyon_orani": _ratio(s["halluc"], s["model_nesne"]), "halusinasyon_sayisi": s["halluc"], "fazla_tekrar": s["extra"],
        "belirsiz_ref_ile_notr": s["neutral"], "atlama_orani": _ratio(s["fn"], s["ref_kesin"]),
        "model_nesne": s["model_nesne"], "ref_kesin_nesne": s["ref_kesin"], "sozluk_disi_gecersiz_model_ogesi": s["gecersiz"],
        "model_diger": s["m_diger"], "ref_diger": s["r_diger"],
        "bolge_tam": _ratio(s["bolge_tam"], s["bolge_n"]), "bolge_komsu": _ratio(s["bolge_komsu"], s["bolge_n"]), "bolge_n": s["bolge_n"],
        "bolge_atlanan_cok_bolge": s["bolge_atlanan"],
        "figur_model": s["fig_model"], "figur_ref": s["fig_ref"], "figur_tp": s["fig_tp"], "figur_sayi_mae": _ratio(s["fig_mutlak_hata"], len(items)),
        "figur_bolge_tam": _ratio(s["fig_bolge_tam"], s["fig_bolge_n"]), "figur_bolge_komsu": _ratio(s["fig_bolge_komsu"], s["fig_bolge_n"]),
        "figur_bolge_n": s["fig_bolge_n"],
        "renk_jaccard_ort": statistics.mean(i["renk_jaccard"] for i in items) if items else None,
        "cevre_jaccard_ort": statistics.mean(i["cevre_jaccard"] for i in items) if items else None,
        "mekan_dogru": _ratio(sum(1 for i in items if i["mekan_dogru"]), sum(1 for i in items if i["mekan_dogru"] is not None)),
        "mekan_degerlendirilen": sum(1 for i in items if i["mekan_dogru"] is not None),
        "model_belirsiz_ort": s["belirsiz_model"] / len(items) if items else None,
    }
    return out


def bootstrap(items, key_fn, n_boot=2000, seed=42):
    """Çizim yeniden örnekleme ile %95 GA (yüzdelik). key_fn(aggregate) -> sayı|None."""
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        samp = [items[rng.randrange(len(items))] for _ in items]
        v = key_fn(aggregate(samp))
        if v is not None:
            vals.append(v)
    if len(vals) < n_boot * 0.5:
        return None
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 3), round(vals[int(0.975 * len(vals)) - 1], 3)]


CI_KEYS = {"precision": lambda a: a["precision"], "recall": lambda a: a["recall"], "halusinasyon_orani": lambda a: a["halusinasyon_orani"],
           "renk_jaccard_ort": lambda a: a["renk_jaccard_ort"]}


def evaluate_run(run_name, ref, strict=True, only_valid=False):
    items = []
    for cid, r in ref.items():
        rec = json.load(open(LOCAL / "runs" / run_name / f"{cid}.json", encoding="utf-8"))
        if rec["cikti"] is None or (only_valid and rec["sema_hatasi"]):
            continue
        items.append(evaluate_item(rec["cikti"], r, strict))
    agg = aggregate(items)
    agg["ga95"] = {k: bootstrap(items, fn) for k, fn in CI_KEYS.items()} if items else {}
    return agg


def evaluate_rule(ref):
    """Yaklaşım A: yalnız ortak alan (renkler)."""
    items = dict(dev_items())
    jac = []
    for cid, r in ref.items():
        mc = set(rule_summary(image_file(items[cid], kido_data()))["renkler"])
        rc = set(r["renkler"])
        jac.append(len(mc & rc) / len(mc | rc) if mc | rc else 1.0)
    return {"n_cizim": len(jac), "renk_jaccard_ort": statistics.mean(jac)}


def reference_stats(ref):
    c = Counter(o["id"] for r in ref.values() for o in r["nesneler"])
    return {"cizim": len(ref), "nesne_kesin": sum(1 for r in ref.values() for o in r["nesneler"] if o["kesinlik"] == "kesin"),
            "nesne_belirsiz": sum(1 for r in ref.values() for o in r["nesneler"] if o["kesinlik"] != "kesin"),
            "figur": sum(len(r["figurler"]) for r in ref.values()), "kategori_sayilari": dict(c.most_common()),
            "mekan": dict(Counter(r["mekan"] for r in ref.values()))}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--annotator", default="a1")
    ap.add_argument("--runs", nargs="+", default=["smolvlm2_B_v2", "qwen3vl4b_B_v2", "qwen3vl4b_C_v2"])
    ap.add_argument("--out", default=str(LOCAL / "degerlendirme_dev15.json"))
    a = ap.parse_args(argv)
    ref = load_reference(a.annotator)
    res = {"anotator": a.annotator, "referans": reference_stats(ref), "A_kural": evaluate_rule(ref), "yaklasimlar": {}}
    for run in a.runs:
        res["yaklasimlar"][run] = {
            "katı_tum_ayristirilan": evaluate_run(run, ref, strict=True),
            "gevsek_tum_ayristirilan": evaluate_run(run, ref, strict=False),
            "katı_yalniz_sema_uyumlu": evaluate_run(run, ref, strict=True, only_valid=True),
        }
    json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
