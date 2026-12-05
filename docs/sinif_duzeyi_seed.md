# Sınıf düzeyi tahmini — 3 seed doğrulaması (C1, C2, D1a; ham girdi) ve kural 2.2

Tarih: 2026-12-03. Kod: `src/grade/seeds.py`; `cnn.py` artık `--seed/--seeds/--inputs/--heads` alıyor (seed 42 adlandırması değişmedi).
Eğitim: C1 ham ve C2 ham, tohum 1 ve 2 (20 yeni koşu; tohum 42 mevcut koşular, yeniden eğitilmedi), kat ataması `folds.csv` aynı (yalnız eğitim tohumu değişir),
`--workers 1`, koşu başına ≈ 6–7 dk, 2,76 GB VRAM, hata/kesinti yok. Günlük `cnn_log_seed.txt`. Çıktılar (git dışı): `data/ciktilar/sinif_duzeyi/oof_cnn/*_s1|s2.*`, `sonuc_S_*.csv`.
**Test seti kullanılmadı. İz-nötr girdi için ek tohum koşusu yapılmadı** (nötr sonuçlar yalnız seed 42; D1a nötr bulgusu hâlâ 3 seed ile doğrulanmadı).

## Tohum başına sonuçlar (P-şube OOF; MAE/QWK/±1 medyan tahminle)
| Model | Tohum | MAE | QWK | ±1 | ±2 | Tam | Spearman tüm / ilk / orta | Seviyeli MAE (ayrıcalıklı) |
|---|---|---|---|---|---|---|---|---|
| C1 ham | 42 / 1 / 2 | 1,159 / 1,142 / 1,139 | 0,623 / 0,637 / 0,637 | 0,695 / 0,707 / 0,706 | 0,904 / 0,913 / 0,907 | 0,272 / 0,265 / 0,276 | 0,68 / 0,70 / 0,70 (ilk 0,43; orta 0,30–0,32) | 0,847 / 0,850 / 0,843 |
| C2 ham | 42 / 1 / 2 | 1,068 / 1,063 / 1,079 | 0,690 / 0,690 / 0,685 | 0,733 / 0,732 / 0,732 | 0,926 / 0,927 / 0,923 | 0,291 / 0,297 / 0,286 | 0,72 / 0,72 / 0,72 (ilk 0,44–0,45; orta 0,34–0,35) | 0,803 / 0,807 / 0,813 |
| D1a ham (C1+C2, aynı tohum) | 42 / 1 / 2 | 1,063 / 1,056 / 1,057 | 0,681 / 0,688 / 0,687 | 0,738 / 0,737 / 0,739 | 0,928 / 0,933 / 0,930 | 0,289 / 0,290 / 0,291 | 0,72 / 0,73 / 0,73 (ilk 0,45; orta 0,34–0,35) | 0,801 / 0,807 / 0,792 |

## Ortalama ve standart sapma (3 tohum, ddof = 1; yayılım yalnız eğitim tohumundan, kat/şube örneklemesinden değil)
| Model | MAE | QWK | ±1 | Tam doğruluk | Spearman (tüm) |
|---|---|---|---|---|---|
| C1 ham | 1,147 ± 0,0105 | 0,633 ± 0,008 | 0,703 ± 0,006 | 0,271 ± 0,005 | 0,696 ± 0,010 |
| C2 ham | **1,070 ± 0,0080** | **0,689 ± 0,003** | 0,732 ± 0,001 | 0,292 ± 0,006 | 0,721 ± 0,002 |
| D1a ham | **1,059 ± 0,0038** | 0,685 ± 0,004 | **0,738 ± 0,001** | 0,290 ± 0,001 | 0,726 ± 0,004 |
Keşifsel (ön kayıtlı değil, aday sayısına ve karar kuralına dahil değil, 3× eğitim maliyeti): C2'nin üç tohumunun olasılık ortalaması MAE 1,037, QWK 0,703, ±1 0,750; tekil C2 ortalamasından −0,033 MAE. Bu bir tohum topluluğu etkisidir; tek bir deney, seçim yanlılığı notu geçerli.

## Kural 2.2 uygulaması (ham girdi; **plandan uyarlama:** plandaki "eşleştirilmiş şube-bootstrap ΔMAE GA" maddesi 3 tohumun ortalama ΔMAE'si üzerinden ortak bootstrap ile uygulandı, yani GA yalnız şube örneklemesini, tohum yayılımı ise ayrıca 2×SD koşulunu temsil eder; ΔMAE = aday − referans, 3 tohumun ortalaması; GA: tohumlar arası aynı şube örneğiyle ortak şube-bootstrap B=1000 seed 42)
| Karşılaştırma | ΔMAE tohum 42 / 1 / 2 | Ort. ΔMAE (GA) | Referans MAE SD | (1) GA üst < 0 | (2a) ort ≤ −0,03 | (2b) \|ort\| > 2×SD | (3) her tohum < 0 | (4) ±1 düşmez | Karar |
|---|---|---|---|---|---|---|---|---|---|
| **C2 vs C1** | −0,091 / −0,079 / −0,061 | **−0,077 (−0,091; −0,062)** | 0,0105 (eşik 0,021) | evet | evet | evet | evet | evet (Δ +0,030) | **GEÇER: C2, C1'in yerine geçer** |
| **D1a vs C2** | −0,004 / −0,007 / −0,022 | −0,011 (−0,019; −0,004) | 0,0080 (eşik 0,016) | evet | **hayır** | **hayır** | evet | evet (Δ +0,005) | **GEÇMEZ** |

**Değerlendirme**
- **C2'nin C1'e üstünlüğü her tohumda korunuyor** (−0,061 ile −0,091), ortalama −0,077 tohum SD'sinin (0,0105) yaklaşık 7 katı; ordinal baş (CORAL benzeri) sınıflandırmaya tercih edilir (ham girdide, bu protokolde).
- **D1a (C1+C2 ortalaması) küçük ama tutarlı bir kazanç veriyor** (her tohumda ΔMAE < 0, ortalama −0,011, GA sıfırı içermiyor; QWK C2'ye göre −0,004, ±1 +0,005), fakat önceden sabit pratik eşiği (−0,03) ve 2×SD koşulunu sağlamıyor: **birleşik model en iyi tekilin yerine geçmez**. D1a'nın tohum yayılımı daha düşük (SD 0,0038 vs 0,0080), yani daha kararlı; bu kural dışı bir gözlem.
- **Seviyeli (ayrıcalıklı) avantaj:** C2 ham − seviyeyi bilen medyan, 3 tohum ortalaması: **−0,0170 (GA −0,071; +0,043)** → sıfırdan ayırt edilemiyor; seviye içi başarı sınırlı (Spearman ilk 0,44–0,45, orta 0,34–0,35).
- Okul/şube kaynaklı yanlılık riski sürüyor (kazancın büyük kısmı ilkokul–ortaokul ayrımı; ham–nötr farkı bu ipuçlarına olası bağımlılık göstergesi, kanıt değil). Bu doğrulama yalnız eğitim tohumu yayılımını kapsar; kat ataması tohumu, mimari ve hiperparametre yayılımını kapsamaz.

## A/B/C/D1 karşılaştırma tablosu (tek satırda: ham CNN'ler 3 tohum ortalama ± SD; diğerleri seed 42)
| Model | MAE (seed 42 GA veya 3 tohum ± SD) | QWK | ±1 | ±2 | Seviyeli MAE (ayrıcalıklı) |
|---|---|---|---|---|---|
| A hep-medyan | 1,733 (1,614–1,856) | −0,08 | 0,476 | 0,739 | – |
| A seviyeyi bilen medyan (ayrıcalıklı) | 0,825 (0,758–0,891) | 0,82 | 0,857 | 1,000 | – |
| B HGB regresyon | 1,547 (1,448–1,654) | 0,13 | 0,526 | 0,794 | 1,109 |
| B ordinal HGB | 1,560 (1,464–1,662) | 0,16 | 0,534 | 0,786 | 0,881 |
| C1 ham | 1,147 ± 0,011 | 0,633 | 0,703 | 0,908 | 0,847 |
| C2 ham | 1,070 ± 0,008 | 0,689 | 0,732 | 0,925 | 0,808 |
| D1a ham | 1,059 ± 0,004 | 0,685 | 0,738 | 0,930 | 0,800 |
| C1 nötr (seed 42) | 1,240 (1,196–1,287) | 0,57 | 0,663 | 0,883 | 0,853 |
| C2 nötr (seed 42) | 1,196 (1,159–1,237) | 0,61 | 0,680 | 0,896 | 0,840 |
| D1a nötr (seed 42) | 1,173 (1,131–1,218) | 0,61 | 0,686 | 0,904 | 0,817 |
(D1b ve diğer ayrıntılar `sinif_duzeyi_d1.md`; ham/nötr farkı C belgesinde.) 3 tohum ortalamaları seed 42'den çok az farklı: C2 ham MAE 1,068 → 1,070.

Not: yeni koşular `grade_experiments.csv`'ye eklenmedi; kayıt `cnn_log_seed.txt` ve `oof_cnn/*.json` dosyalarında.

## Sonuç ve sıradaki karar noktaları
- Sınıf düzeyi için en iyi tekil yapılandırma **C2 ham** (CORAL benzeri ordinal baş); D1a birleştirme kural gereği seçilmez (küçük, tutarlı ama eşiğin altında).
- Test seti kontrolü, nihai model seçimi, rapor entegrasyonu, ViT/opsiyonel mimariler henüz onay bekliyor; hiçbiri başlamadı (tarihsel; nihai model ve test kontrolü sonradan yapıldı: `docs/sinif_duzeyi_nihai.md`). Komşu-toleranslı deney sonradan yapıldı: `docs/sinif_duzeyi_komsu.md` (iyileşme kanıtlanmadı).
