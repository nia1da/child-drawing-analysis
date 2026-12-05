"""Sınıf düzeyi tahmininin metin sunumu (torch/pandas gerektirmez; docs/plan_rapor_entegrasyonu.md §2.3).

Metin, rapordaki JSON bölümünden (`sinif_tahmini`) üretilir: tek kaynak JSON'dur, kaydedilip yeniden yüklenen rapor da aynı metni verir.
Kayıtlı sınıf burada hiç yoktur: bölüm yalnız görüntüden türetilen alanları içerir.
"""
import re

FORBIDDEN = [r"gelişim\w*", r"\byaş\w*", r"gerilik\w*", r"\bgeri\b", r"\bileri\b", r"risk\w*", r"anormal\w*", r"normal dışı",
             r"\btanı\w*", r"belirti\w*", "⚠"]
FIXED_NOTE = ("Bu satır yalnız çizimin görsel örüntü benzerliğini gösterir; başka bir anlam taşımaz. Akran yüzdelikleri kayıtlı sınıfa "
              "göredir; bu bilgi kayıtlı sınıfla karşılaştırılmak için değildir ve onun bağımsız kanıtı sayılmaz. "
              "Model çizim dışı izlerden de etkilenmiş olabilir.")
LIMITS = ["akran yüzdelikleri kayıtlı sınıfa göredir; sınıf düzeyi benzerliği onunla karşılaştırılmak için değildir ve bağımsız kanıt sayılmaz "
          "(model akran çizimlerinden öğrenildi)",
          "model KIDO okul taramalarıyla (512 x 362) eğitildi; başka kaynaklı görüntüler dağılım dışıdır ve bant bunu yakalamaz",
          "bant eşikleri keşifsel; kalibrasyon yaklaşık (en yüksek sınıf olasılığı tam kalibre değil)",
          "model çizim dışı izlerden (kâğıt, kenar, tarama) de etkilenmiş olabilir",
          "çıkarım cihazı CPU ise (fp32) GPU (fp16) sonuçlarından küçük farklar olabilir"]
BAND_NAMES = {"yuksek": "yüksek", "orta": "orta", "dusuk": "düşük"}


def forbidden_hits(text):
    return [pat for pat in FORBIDDEN if re.search(pat, text, flags=re.IGNORECASE)]


def section_text(section, small_drawing=False):
    """`sinif_tahmini` JSON bölümü -> metin satırlarının tek bir dizgesi. `small_drawing`: rapordaki `kalite[kucuk_cizim]` bayrağı."""
    if section.get("durum") != "tamam":
        return f"Sınıf düzeyi benzerliği: çalışmadı ({section.get('neden', 'bilinmiyor')})."
    lo, hi = section["interval80"]
    span = f"{lo}. sınıf" if lo == hi else f"{lo}–{hi}. sınıf"
    band = section["stability_band"]
    lines = [f"Sınıf düzeyi benzerliği (yardımcı bilgi): çizimin görsel örüntüsü {section['median_grade']}. sınıf düzeyindeki çizim "
             f"örüntülerine yakın (%80 aralık: {span}; tahmin kararlılığı: {BAND_NAMES[band]}, ±1 kütlesi %{round(100 * section['within1_mass'])})."]
    if small_drawing:
        lines.append("Çizim küçük; bu tahmin güvenilir değil.")
    elif band == "dusuk":
        lines.append("Aralık geniş; bu çizim için tahmin kararlılığı düşük.")
    q = section.get("quality", {})
    if q.get("boyut_notu"):
        lines.append("Not: " + q["boyut_notu"] + ".")
    if q.get("cihaz") == "cpu":
        lines.append("Not: CPU (fp32) çıkarımı; GPU sonuçlarından küçük farklar olabilir.")
    if q.get("egitim_havuzunda"):
        lines.append("Not: bu çizim modelin eğitiminde kullanılmış olabilir; tahmin iyimser olabilir.")
    lines.append(FIXED_NOTE)
    return "\n".join(lines)
