# KIDO makale taslağı (İngilizce araştırma raporu)

Mevcut deneylerden derlenmiş makale taslağı; **yeni deney yok**, kapalı test seti ve 35 kompozisyon değerlendirme çizimi açılmadı.

| Dosya | İçerik |
|---|---|
| `paper.md` | Makale taslağı (özet, giriş ve ilgili çalışmalar, veri, yöntem, protokol, bulgular, ablasyonlar, tartışma ve sınırlamalar, sonuç, kaynaklar) |
| `paper_facts.md` | Makaledeki sayısal sonuçların kaynak dosyalarla eşlemesi (`build_facts.py` ile kaynak dosyalardan okunarak üretilir; `recomputed` / `documented` durumu) |
| `build_facts.py` | `paper_facts.md` üreticisi (yerel `data/ciktilar/sinif_duzeyi/`, `data/composition/` gerekir) |
| `make_figures.py`, `figures/*.svg` | 8 şekil (2 mimari diyagram, 6 sonuç grafiği); yalnız toplu sayılar, çocuk görüntüsü yok. SVG, çünkü commit denetimi PNG'yi reddeder |
| `denetim.md` | Denetleyici bulguları ve bunlara yapılan düzeltmeler |

Kurallar: OOF ve test sonuçları ayrı; kompozisyon bölümü 15 örnekli, istemi ayarlanmış keşifsel pilot; halüsinasyon eşiği (≤ 0,20) karşılanmadı ve makalede böyle yazıldı. Tamamlanmamış işler (Florence-2, ikinci anotatör, 35 örnek, nedensel iz testi) sonuç olarak sunulmaz.
