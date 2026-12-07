"""DiaGraMo el yazısı: görüntüden bağımsız analiz raporu (deterministik, şablon tabanlı; LLM yok; çizim/konuşma modüllerinden bağımsız).

Hat: görüntü → ön işleme (mürekkep maskesi, ölçek kararı) → özellik çıkarımı (eğitim tablolarıyla aynı kod) → kalite kapıları → model tahmini (HLS 3 madde)
     → ölçümler + geliştirme referansı yüzdelikleri → şablon rapor (JSON `hls-rapor/1` + Türkçe metin).

Ayrım: **ölçümler** görüntüden doğrudan hesaplanır; **HLS tahminleri** DiaGraMo uzman puanlarından öğrenilmiş modelin çıktısıdır (uzman değerlendirmesi değildir).
Ölçek kuralı: yalnız DiaGraMo tablet render'ı (1393x813 px, 4 px/tb) ölçeği bilinir; başka görüntüde `--ppu` verilmedikçe ölçüm ve tahmin üretilmez; ölçekli model (kenar boşluğu
özellikleri tablet tuvali gerektirir) yalnız render'da, diğer durumlarda doğrulanmış ölçeksiz kol (S2sB) kullanılır. Gerçek fotoğraflarda doğrulama yoktur.
Kullanım: python -m src.handwriting.diagramo.final_report <görüntü> --task dictation|copy [--ppu 4] [--out klasör]
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from scipy import ndimage as ndi

from . import geom2, geom3, geom5
from . import models as M
from . import phase5s as S
from .explain import occlusion_contributions
from .io import OUT

SCHEMA = "hls-rapor/1"
FM = OUT / "final_model"
RENDER_SIZE = (1393, 813)                 # DiaGraMo tablet render'ı (genişlik, yükseklik); 4 px/tb
RENDER_PPU = 4.0
TAIL = 5.0
MIN_REF = 100
TARGETS = ["layout", "letter", "alter"]

# Kod kitabı (Codebook.xlsx, hls_*_c/d/e): yalnız uç değerler tanımlıdır; 2–4 tanımsızdır.
ITEMS = {
    "layout": dict(ad="Sayfa düzeni", kod="HLS madde c (page_layout)", bir="very good layout (çok iyi düzen)", bes="very poor layout (çok kötü düzen)"),
    "letter": dict(ad="Harf biçimi", kod="HLS madde d (letter_formation)", bir="well formed letters (iyi biçimli harfler)", bes="poorly formed letters (kötü biçimli harfler)"),
    "alter": dict(ad="Düzeltmeler / ek öğeler", kod="HLS madde e (alterations)", bir="no additional elements (ek öğe yok)", bes="additional elements in most words (çoğu kelimede ek öğe)"),
}

# ölçüm adı, etiket, birim, açıklama, ölçek_gerektirir, tuval_gerektirir, doğrulama (koordinatlarla)
MEAS = [
    ("n_lines", "Satır sayısı", "adet", "Bölütlenen yazı satırı sayısı (kural çizgisi yok; yaklaşık)", False, False, "koordinatlarla karşılaştırıldı (aynı sayı %88, ±1 %94)"),
    ("pitch_tb", "Satır aralığı", "tb", "Ardışık satırların taban çizgileri arası mesafe (ortanca)", True, False, "koordinatlarla karşılaştırıldı (ortalama mutlak fark ≈ 0,4 tb)"),
    ("xh_tb", "Yazı boyutu (x-yüksekliği)", "tb", "Satırların yoğun mürekkep bandının yüksekliği (ortanca)", True, False, "koordinatla doğrulanmadı"),
    ("xh_over_pitch", "Yazı boyutu / satır aralığı", "oran", "Yazının satır aralığına göre büyüklüğü", False, False, "koordinatla doğrulanmadı"),
    ("xh_cv_lines", "Boyut değişkenliği (satırlar arası)", "CV", "Satır başına x-yüksekliğinin değişim katsayısı", False, False, "koordinatla doğrulanmadı"),
    ("comp_h_iqr_ratio", "Bileşen boyutu dağılımı", "IQR/medyan", "Bağlı bileşen yüksekliklerinin yayılımı", False, False, "koordinatla doğrulanmadı"),
    ("slope_abs_med_deg", "Satır eğimi (mutlak)", "derece", "Satır taban çizgisi eğiminin ortanca mutlak değeri", False, False, "koordinatla doğrulanmadı"),
    ("wobble_over_xh", "Taban çizgisi dalgalanması / x-yüksekliği", "oran", "Satır içi taban kenarı sapması, boyuta göre", False, False, "koordinatla doğrulanmadı"),
    ("pitch_cv", "Satır aralığı düzenliliği", "CV", "Ardışık satır tabanları arası mesafenin değişim katsayısı", False, False, "koordinatla doğrulanmadı"),
    ("left_edge_sd_over_xh", "Sol hizalama değişkenliği", "oran", "Satır başlangıçlarının dağılımı, x-yüksekliğine göre", False, False, "koordinatla doğrulanmadı"),
    ("gap_med_over_xh", "Bileşenler arası boşluk (ortanca)", "oran", "Bileşenler arası yatay boşluk (bitişik yazıda kelime/harf ayrımı güvenilir değil)", False, False, "koordinatla doğrulanmadı"),
    ("junction_density", "Kesişim/düğüm yoğunluğu", "oran", "İskelet düğüm pikselleri / iskelet uzunluğu (çizgi kesişimleri, örtüşmeler)", False, False, "koordinatla doğrulanmadı"),
    ("thick_rel_frac", "Kalın (üst üste binmiş) mürekkep payı", "oran", "Kalem kalınlığına göreli kalın mürekkep payı (karalama/üzeri çizme ile ilişkili görsel özellik)", False, False, "koordinatla doğrulanmadı"),
    ("valley_ink_frac", "Satırlar arası bölgedeki mürekkep", "oran", "Komşu satırlara taşan/örtüşen yazı payı", False, False, "koordinatla doğrulanmadı"),
    ("skel_len_tb", "Toplam çizgi uzunluğu (iskelet)", "tb", "Görüntüdeki mürekkep yolunun iskelet uzunluğu", True, False, "koordinat yoluna göre sistematik kısa (medyan oran ≈ 0,67): yalnız göreli kullanın"),
    ("rbbox_area_frac", "Yazı alanı / tablet alanı", "oran", "Yazının kapladığı alanın tablet alanına oranı", True, True, "kutu boyutu koordinatlarla doğrulandı (fark ≈ 0,6 tb)"),
]

LIMITS = [
    "Bu rapor DiaGraMo (Çekçe, tablet, 3.–4. sınıf; geliştirme verisinde 8,2–11,9 yaş) verisi üzerinde geliştirilmiş **deneysel** bir sistemin çıktısıdır; **gerçek el yazısı fotoğraflarında ve başka veri kümelerinde doğrulanmamıştır**.",
    "HLS tahminleri **uzman değerlendirmesi değildir**; insan derecelendirici puanlarını (1–5) taklit etmeye çalışan bir modelin çıktısıdır. Tanı, disgrafi sınıflaması, gelişim değerlendirmesi, okunabilirlik yargısı ya da risk skoru içermez.",
    "Modelin dış-CV başarısı orta düzeydedir (QWK ≈ 0,5–0,6) ve tek bir yazı için hata beklenir; tahmin sınıfı için verilen dağılım yalnız geliştirme verisindeki betimleyici bir göstergedir, güven yüzdesi değildir.",
    "Sonuçlar tablet render'ına aittir (kağıt, kalem, lekeler ve kamera etkileri yok). Fotoğraf ya da tarama girdisinde ölçüm ve tahmin doğruluğu bilinmiyor.",
    "Referans yüzdelikleri DiaGraMo geliştirme örneğinden (≈ 227 çocuk, 28 okul) hesaplanır; **yaş normu ya da sağlıklı akran normu değildir** ve popülasyonu temsil ettiği doğrulanmamıştır.",
    "'tb' (tablet birimi): veri seti README'si birim belirtmiyor (muhtemelen mm; doğrulanmadı). Mutlak boyutlar yalnız ölçek bilindiğinde ve DiaGraMo ile aynı birimde yorumlanabilir.",
    "Katkıda bulunan özellikler modelin o özelliğe duyarlılığını gösterir; nedensel açıklama değildir. İşaretli ölçümler uzmanın bakacağı yerlerdir, hata ya da bozukluk işareti değildir.",
    "Derecelendiricilerin sayısı, kimliği ve güvenirliği veri setinde belirtilmemiştir; etiket gürültüsü bilinmiyor.",
]


# ----------------------------------------------------------------------------- ön işleme
def load_gray(src):
    im = src if isinstance(src, Image.Image) else Image.open(src)
    im = ImageOps.exif_transpose(im).convert("L")
    return np.asarray(im, np.uint8)


def ink_mask(gray):
    """DiaGraMo render boyutunda ve iki seviyeliye yakın görüntülerde `< 128` (eğitimle aynı yol); diğerlerinde arka plan düzeltmeli Otsu. Döner (ink, yöntem)."""
    ext = float(((gray < 40) | (gray > 215)).mean())
    if ext >= 0.95:
        return gray < 128, "eşik128 (iki seviyeli görüntü; eğitim render'ıyla aynı)"
    bg = ndi.gaussian_filter(ndi.maximum_filter(gray.astype(np.float32), size=15), 25)
    norm = np.clip(gray.astype(np.float32) / np.maximum(bg, 1.0), 0, 1)
    from skimage.filters import threshold_otsu
    ink = norm < threshold_otsu(norm)
    ink = ndi.binary_opening(ink, structure=np.ones((2, 2)))
    return ink, "arka plan düzeltmeli Otsu (fotoğraf/tarama yolu; doğrulanmadı)"


def is_bilevel(gray):
    return float(((gray < 40) | (gray > 215)).mean()) >= 0.95            # DiaGraMo render'larında en az 0,96 (her 5. render kontrol edildi)


def scale_decision(size, ppu_arg, bilevel=True):
    """Döner (ppu, kaynak, tablet_tuvali). Render sayılması için boyut 1393x813 VE görüntü iki seviyeli olmalı (aynı boyuta getirilmiş foto/tarama render sayılmaz)."""
    if tuple(size) == RENDER_SIZE and bilevel and ppu_arg in (None, RENDER_PPU):
        return RENDER_PPU, "DiaGraMo tablet render'ı (1393x813 px = 4 px/tb)", True
    if ppu_arg:
        return float(ppu_arg), "kullanıcı belirtti (doğrulanmadı)", False
    return None, "ölçek bilinmiyor", False


# ----------------------------------------------------------------------------- özellikler
def extract_row(ink, ppu, canvas, is_copy):
    f = geom2.features_v2(ink, ppu, canvas)
    if f.get("ok") is False and "xh_tb" not in f:
        return None, "yeterli mürekkep yok"
    row = {k: v for k, v in f.items() if k not in ("ok",)}
    row.update(geom3.extra_features(ink, ppu))
    try:
        row.update(geom5.block_features(ink, ppu))
    except Exception:  # noqa: BLE001
        row.update({k: np.nan for k in geom5.ALL})
    row["comps_per_line"] = row["n_comps"] / row["n_lines"] if row.get("n_lines") else np.nan
    row["is_copy"] = int(is_copy)
    row["n_lines_ok"] = bool(f.get("ok", True))
    df = pd.DataFrame([row])
    miss = [c for c in load_models()["ref"].columns if c not in df.columns]          # kosula bagli özellikler (ör. boşluk, <= 5 boşlukta yok) NaN: modelde imputer
    return pd.concat([df, pd.DataFrame(np.nan, index=df.index, columns=miss)], axis=1), None


def _pct(v, ref):
    ref = np.asarray(ref, float); ref = ref[np.isfinite(ref)]
    return float(100 * (np.sum(ref < v) + 0.5 * np.sum(ref == v)) / len(ref))


# ----------------------------------------------------------------------------- model
_CACHE = {}


def load_models():
    if not _CACHE:
        import cloudpickle
        for arm in ("o", "sf"):
            fn = FM / f"model_{arm}.pkl"
            if not fn.exists():
                raise FileNotFoundError(f"nihai model yok: {fn} (python -m src.handwriting.diagramo.final_model fit)")
            with open(fn, "rb") as f:
                _CACHE[arm] = cloudpickle.load(f)
        _CACHE["ref"] = pd.read_csv(FM / "reference_dev.csv", encoding="utf-8")
        man = Path(__file__).resolve().parents[3] / "docs" / "faz5_sonuclar" / "final_model_manifest.json"
        _CACHE["sha"] = {a: json.loads(man.read_text(encoding="utf-8"))["kollar"][a]["sha256"] for a in ("o", "sf")} if man.exists() else {}
    return _CACHE


def predict_item(art, t, row):
    m = art["targets"][t]
    c = float(m["predict"](row)[0])
    out = float(np.atleast_1d(S._post_cont(m["post"], m["post_par_raw"], np.array([c])))[0])
    return c, out, int(M.to_class(np.array([out]))[0])


# ----------------------------------------------------------------------------- rapor
def build_report(path, task, ppu=None, explain=True):
    path = Path(path)
    gray = load_gray(path)
    H, W = gray.shape
    ppu_v, ppu_src, canvas = scale_decision((W, H), ppu, is_bilevel(gray))
    ink, method = ink_mask(gray)
    rep = dict(sema=SCHEMA, olusturma=datetime.datetime.now().isoformat(timespec="seconds"), modul="el_yazisi_diagramo",
               girdi=dict(dosya=path.name, boyut_px=[W, H], gorev={"dictation": "dikte", "copy": "kopya"}[task], ppu=ppu_v, ppu_kaynagi=ppu_src, tablet_tuvali=canvas,
                          on_isleme=dict(yontem=method, murekkep_pikseli=int(ink.sum()))),
               kalite=dict(durum="tamam", kapilar=[], uyarilar=[]), olcumler=[], hls_tahminleri=dict(durum="üretilmedi", maddeler=[]), dikkat_ceken=[], genel_degerlendirme="",
               sinirlamalar=LIMITS)
    kal = rep["kalite"]
    if "fotoğraf/tarama" in method:
        kal["uyarilar"].append("Görüntü iki seviyeli değil: fotoğraf/tarama ön işlemesi kullanıldı; bu yol DiaGraMo'da ve gerçek fotoğrafta doğrulanmamıştır.")
    if ppu_v is None:
        kal["durum"] = "tahmin_yok"; kal["kapilar"].append("Fiziksel ölçek (px/tb) bilinmiyor: ölçüm ve model tahmini üretilmedi. Görüntü DiaGraMo tablet render'ı (1393x813) değilse `--ppu` verilmelidir.")
        rep["genel_degerlendirme"] = "Ölçek bilgisi olmadığı için bu görüntüde ölçüm ve HLS tahmini üretilmedi."
        return rep
    cache = load_models()
    row, err = extract_row(ink, ppu_v, canvas, task == "copy")
    if row is None:
        kal["durum"] = "tahmin_yok"; kal["kapilar"].append(f"Özellik çıkarılamadı: {err}.")
        rep["genel_degerlendirme"] = "Görüntüden özellik çıkarılamadığı için ölçüm ve HLS tahmini üretilmedi."
        return rep
    r = row.iloc[0]
    ref_all = cache["ref"]
    ref = ref_all[ref_all.family == task]
    if r.n_lines < 2:
        kal["durum"] = "tahmin_yok"; kal["kapilar"].append(f"Yalnız {int(r.n_lines)} satır bölütlendi (en az 2 gerekir): tahmin üretilmedi.")
    if not ref.pitch_tb.min() <= r.pitch_tb <= ref.pitch_tb.max():
        kal["durum"] = "tahmin_yok"; kal["kapilar"].append(f"Satır aralığı ({r.pitch_tb:.1f} tb) geliştirme verisinin aralığı ({ref.pitch_tb.min():.1f}–{ref.pitch_tb.max():.1f} tb) dışında: alan dışı, tahmin üretilmedi.")
    if not (9.0 <= r.pitch_tb <= 13.5) and kal["durum"] != "tahmin_yok":
        kal["uyarilar"].append(f"Satır aralığı ({r.pitch_tb:.1f} tb) tipik aralığın (≈ 11 tb) dışında: satır bölütleme hatalı olabilir.")
    if r.get("stray_ink_frac", 0) > 0.02:
        kal["uyarilar"].append("Satır dışında mürekkep var (ek içerik/leke olabilir).")
    if r.get("thick_rel_frac", 0) > 0.05:
        kal["uyarilar"].append("Belirgin kalın/üst üste binmiş mürekkep bölgeleri var (yoğun karalama olabilir).")
    if r.get("n_lines", 0) < 3:
        kal["uyarilar"].append("3'ten az satır: satır tabanlı ölçümler güvenilir değildir.")
    if kal["uyarilar"] and kal["durum"] == "tamam":
        kal["durum"] = "uyarı"

    # ---- ölçümler (doğrudan)
    for col, label, unit, meaning, needs_scale, needs_canvas, valid in MEAS:
        if needs_canvas and not canvas:
            continue
        v = r.get(col)
        if v is None or not np.isfinite(v):
            continue
        pct = _pct(v, ref[col]) if col in ref and len(ref) >= MIN_REF else None
        if pct is not None and not canvas and (needs_scale or col in ("n_lines", "pitch_tb")):
            pct = None                                                         # kırpık/kullanıcı ölçekli görüntü: tam sayfa referansıyla kıyas anlamsız
        rep["olcumler"].append(dict(ad=col, etiket=label, deger=int(v) if unit == "adet" else round(float(v), 3), birim=unit, aciklama=meaning, tur="doğrudan ölçüm", olcek_gerektirir=needs_scale,
                                    dogrulama=valid, yuzdelik=None if pct is None else round(pct, 1), referans_n=int(len(ref)),
                                    uc=bool(pct is not None and (pct < TAIL or pct > 100 - TAIL))))
    # ---- model tahminleri (HLS) ve modelden bağımsız dış-CV bilgisi
    arm = "o" if canvas else "sf"
    if kal["durum"] != "tahmin_yok":
        art = cache[arm]
        hl = dict(durum="üretildi", tur="model tahmini (uzman değerlendirmesi değildir)", kol=art["procedure"], surum=art["version"], model_sha256=cache["sha"].get(arm),
                  ayrim="Tahminler geometrik ölçümlerden (üstte) ayrıdır: model bu ölçümleri ve başka özellikleri kullanarak HLS puanlarını taklit etmeye çalışır.", maddeler=[])
        for t in TARGETS:
            m = art["targets"][t]
            c, c2, k = predict_item(art, t, row)
            cv = art["cv_summary"][t]
            conf = np.array(cv["pred_vs_true"])[k - 1]
            dist = None if conf.sum() < 20 else {str(i + 1): round(float(conf[i] / conf.sum()), 2) for i in range(5)}
            contrib = []
            if explain:
                trn = ref_all
                contrib = [dict(ozellik=a, katki=round(b, 3), deger=round(x, 3), referans_medyani=round(md, 3)) for a, b, x, md in occlusion_contributions(m["predict"], row, trn, m["cols"])]
            hl["maddeler"].append(dict(madde=t, ad=ITEMS[t]["ad"], kod_kitabi=ITEMS[t]["kod"], olcek=dict(bir=ITEMS[t]["bir"], bes=ITEMS[t]["bes"], ara_degerler="kod kitabında tanımsız"),
                                       tahmin_sinif=k, tahmin_surekli=round(c2, 2), ham_model_ciktisi=round(c, 2), secilen=f"{m['model']}@{m['pool']} + {m['post']}",
                                       dis_cv=dict(qwk=round(cv["qwk"], 3), mae=round(cv["mae"], 3), dogru_tam=round(cv["acc_exact"], 3), dogru_pm1=round(cv["acc_pm1"], 3), n=cv["n"], kaynak=cv["pipeline"]),
                                       tahmin_sinifi_icin_dis_cv_gercek_dagilimi=dist, katkilar=contrib))
        rep["hls_tahminleri"] = hl
        if arm == "sf":
            kal["uyarilar"].append("Ölçeksiz kol (S2sB) kullanıldı: görüntü tablet tuvali değil; kenar boşluğu/mutlak boyut özellikleri modelde yok.")
    # ---- dikkat çeken
    names = {m[0]: m for m in MEAS}
    for o in rep["olcumler"]:
        if o["uc"]:
            yon = "düşük" if o["yuzdelik"] < 50 else "yüksek"
            rep["dikkat_ceken"].append(dict(tur="ölçüm", ad=o["ad"], not_=f"{o['etiket']} geliştirme referansında {yon} uçta ({round(o['yuzdelik'])}. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin."))
    for t in rep["hls_tahminleri"]["maddeler"]:
        if t["tahmin_sinif"] >= 4:
            rep["dikkat_ceken"].append(dict(tur="model tahmini", ad=t["madde"], not_=f"{t['ad']} için tahmin {t['tahmin_sinif']} (ölçek: 1 = {ITEMS[t['madde']]['bir']}; 5 = {ITEMS[t['madde']]['bes']}); modelin dış-CV başarısı orta düzeydedir."))
    # ---- betimleyici genel değerlendirme (şablon)
    rep["genel_degerlendirme"] = _overview(rep, task)
    return rep


def _overview(rep, task):
    g = rep["girdi"]; k = rep["kalite"]
    s = [f"Görüntü, {g['gorev']} görevi olarak işlendi ({g['boyut_px'][0]}x{g['boyut_px'][1]} px; ölçek: {g['ppu_kaynagi']})."]
    ol = {o["ad"]: o for o in rep["olcumler"]}
    if "n_lines" in ol:
        s.append(f"{int(ol['n_lines']['deger'])} satır bölütlendi" + (f"; satır aralığı {ol['pitch_tb']['deger']} tb" if "pitch_tb" in ol else "") + ".")
    if rep["hls_tahminleri"]["maddeler"]:
        p = "; ".join(f"{t['ad']}: {t['tahmin_sinif']}" for t in rep["hls_tahminleri"]["maddeler"])
        s.append(f"Model, HLS puanlarını (1–5; yüksek puan ölçeğin 'kötü' ucuna denk gelir, ara değerler tanımsızdır) şöyle tahmin etti: {p}. Bunlar uzman değerlendirmesi değildir.")
    ucs = [d for d in rep["dikkat_ceken"] if d["tur"] == "ölçüm"]
    s.append(f"Referansta uç bölgeye düşen {len(ucs)} ölçüm var." if ucs else "Ölçümlerin hiçbiri referansta uç bölgede (≤ %5 / ≥ %95) değil.")
    if k["durum"] == "uyarı":
        s.append("Kalite uyarıları var; ölçümler dikkatle yorumlanmalı.")
    s.append("Bu çıktı betimleyicidir; yorum ve değerlendirme uzmana aittir.")
    return " ".join(s)


def render_text(rep):
    g = rep["girdi"]; k = rep["kalite"]
    L = ["# El yazısı analiz raporu (DiaGraMo üzerinde geliştirilmiş deneysel sistem)", "",
         f"Görüntü: `{g['dosya']}` · görev: {g['gorev']} · boyut: {g['boyut_px'][0]}x{g['boyut_px'][1]} px · ölçek: {g['ppu_kaynagi']} · ön işleme: {g['on_isleme']['yontem']}",
         f"Kalite durumu: **{k['durum']}**", ""]
    L += [f"- ⛔ {x}" for x in k["kapilar"]] + [f"- ⚠ {x}" for x in k["uyarilar"]]
    L += ["", "## 1. Genel değerlendirme (betimleyici)", "", rep["genel_degerlendirme"], ""]
    if rep["olcumler"]:
        L += ["## 2. Doğrudan ölçümler (görüntüden hesaplanan)", "",
              "Bu bölümdeki değerler modelden bağımsız, görüntüden hesaplanır. Yüzdelik: DiaGraMo geliştirme örneğinde aynı görevdeki yazılara göre konum (yaş normu ya da sağlıklı akran normu **değildir**).", "",
              "| Ölçüm | Değer | Referans yüzdeliği | Doğrulama | Not |", "|---|---|---|---|---|"]
        for o in rep["olcumler"]:
            pc = "-" if o["yuzdelik"] is None else f"{round(o['yuzdelik'])}."
            L.append(f"| {o['etiket']} | {o['deger']} {o['birim']} | {pc} | {o['dogrulama']} | {'uç bölge: ölçümü ve görüntüyü kontrol edin' if o['uc'] else ''} |")
        L += ["", "Ölçümlerin anlamı: " + "; ".join(f"**{o['etiket']}**: {o['aciklama']}" for o in rep["olcumler"]) + ".", ""]
    h = rep["hls_tahminleri"]
    L += ["## 3. HLS model tahminleri (**uzman değerlendirmesi değildir**)", ""]
    if h["maddeler"]:
        L += [f"Model: {h['kol']} ({h['surum']}). {h['ayrim']}", "",
              "HLS (Handwriting Legibility Scale) puanları veri setinde insan derecelendiricilerin 1–5 yargısıdır; kod kitabı yalnız uç değerleri tanımlar (ara değerler tanımsızdır). Okunabilirlik ve çaba maddeleri bu sistemde tahmin edilmez.", "",
              "| HLS maddesi | Tahmin (1–5) | Ölçek: 1 = … / 5 = … | Dış-CV (QWK / MAE / ±1 doğru) |", "|---|---|---|---|"]
        for t in h["maddeler"]:
            c = t["dis_cv"]
            L.append(f"| {t['ad']} ({t['kod_kitabi']}) | **{t['tahmin_sinif']}** | 1 = {t['olcek']['bir']} / 5 = {t['olcek']['bes']} | {c['qwk']} / {c['mae']} / {c['dogru_pm1']} (n = {c['n']}) |")
        L += ["", "Tahmin sınıfı için dış-CV'de gerçek puanların dağılımı (betimleyici; güven yüzdesi **değildir**; yalnız tablet render'ında geliştirme verisi):", ""]
        for t in h["maddeler"]:
            d = t["tahmin_sinifi_icin_dis_cv_gercek_dagilimi"]
            L.append(f"- {t['ad']}, tahmin {t['tahmin_sinif']}: " + (", ".join(f"puan {a}: %{round(100 * b)}" for a, b in d.items()) if d else "bu sınıf için yeterli kayıt yok (n < 20)"))
        L += ["", "Tahmine katkıda bulunan özellikler (model duyarlılığı; nedensel değil):", ""]
        for t in h["maddeler"]:
            L.append(f"- **{t['ad']}**: " + ("; ".join(f"`{c['ozellik']}` {c['deger']} (referans medyanı {c['referans_medyani']}; tahmini {'yükseltiyor' if c['katki'] > 0 else 'düşürüyor'}, {abs(c['katki']):.2f})" for c in t["katkilar"]) or "-"))
    else:
        L.append("Bu görüntü için tahmin üretilmedi (bkz. kalite kapıları).")
    L += ["", "## 4. Dikkat çeken özellikler ve uzmanın inceleyebileceği noktalar", ""]
    L += [f"- ({d['tur']}) {d['not_']}" for d in rep["dikkat_ceken"]] or ["- Dikkat çeken ölçüm ya da tahmin yok."]
    L += ["", "## 5. Sınırlamalar", ""] + [f"- {x}" for x in rep["sinirlamalar"]]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("image"); ap.add_argument("--task", required=True, choices=["dictation", "copy"]); ap.add_argument("--ppu", type=float, default=None)
    ap.add_argument("--out", default=None); ap.add_argument("--no-explain", action="store_true")
    a = ap.parse_args(argv)
    rep = build_report(a.image, a.task, a.ppu, explain=not a.no_explain)
    out = Path(a.out) if a.out else (FM / "reports"); out.mkdir(parents=True, exist_ok=True)
    stem = Path(a.image).stem
    (out / f"{stem}_rapor.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=float), encoding="utf-8", newline="\n")
    (out / f"{stem}_rapor.md").write_text(render_text(rep), encoding="utf-8", newline="\n")
    print(out / f"{stem}_rapor.md")
    return rep


if __name__ == "__main__":
    main()
