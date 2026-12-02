# Sınıf düzeyi tahmini — Aşama D1 (soft voting), A/B/C/D1 karşılaştırması

Tarih: 2026-12-02. Plan: `docs/plan_sinif_duzeyi.md` bölüm 9 (adaylar sonuçlardan önce sabitlendi). Kod: `src/grade/ensemble.py`, `neutral_grid.py`.
Çıktılar (git dışı): `data/ciktilar/sinif_duzeyi/sonuc_D1_*.csv`, `notr_ornekler.jpg`. **Yeni eğitim yapılmadı** (mevcut OOF olasılıkları), **test seti kullanılmadı**.
Önkoşul: Aşama C doğrulayıcıdan GEÇTİ (`docs/dogrulama/2026-12-02-sinif-duzeyi-c.md`, yeniden doğrulama bölümü).

## Tasarım
- Adaylar (4; ham ve iz-nötr ayrı ayrı): **D1a = ortalama(C1, C2)**, **D1b = ortalama(C1, C2, B ordinal HGB)**; eşit ağırlık, ağırlık seçimi yok. Tahmin = ortalama dağılımın medyanı.
- Olasılığı olmayan B modelleri (`hgb_regresyon`, `ridge_regresyon`) birleştirilmedi; regresyon çıktısı sınıf olasılığına çevrilmedi.
- Karşılaştırma: aday vs kendi girdi türündeki en iyi tekil (C2) ve vs C1; eşleştirilmiş şube-bootstrap (B=1000, seed 42).
- Seed: yalnız seed 42 var; kural 2.2'nin (2) ve (3) maddeleri değerlendirilemez, sonuç **ön sonuçtur**.

## Olasılık uyumu (birleştirmeden önce kontrol)
Tüm olasılık matrisleri geçerli (satır toplamı 1, ≥ 0; en büyük sapma < 1e-5). Modeller aynı sınıf dağılımını (1–8) ve aynı OOF satırlarını kullanıyor.

| Model | Ort. max olasılık | Ort. entropi | Log-loss | Brier | Sınıf dağılımı L1 sapması |
|---|---|---|---|---|---|
| B ordinal HGB | 0,285 | 1,820 | 2,621 | 0,885 | 0,024 |
| C1 ham | 0,463 | 1,444 | 1,927 | 0,877 | 0,027 |
| C2 ham | 0,508 | 1,201 | 2,111 | 0,862 | 0,099 |
| D1a ham | 0,440 | 1,429 | **1,785** | 0,829 | 0,050 |
| D1b ham | 0,355 | 1,701 | 1,772 | **0,808** | 0,037 |
| C1 nötr / C2 nötr | 0,448 / 0,484 | 1,481 / 1,263 | 2,001 / 2,271 | 0,891 / 0,885 | 0,029 / 0,106 |
| D1a nötr / D1b nötr | 0,421 / 0,344 | 1,476 / 1,719 | 1,891 / 1,844 | 0,850 / 0,826 | 0,053 / 0,039 |

Yorum: C2 daha keskin (entropi düşük) ve log-loss'u C1'den kötü, yani aşırı güvenli; C1 etiket yumuşatma nedeniyle daha yumuşak; B ordinal HGB çok yumuşak (güven 0,29). Olasılıklar aynı ölçekte değil: eşit ağırlıklı ortalama kalibrasyonu iyileştiriyor (log-loss/Brier düşüyor), ama B'nin eklenmesi dağılımı fazla yumuşatıyor (D1b ham QWK 0,644 < C2 0,690). C1 ve C2 beklenen sınıfları Spearman 0,90 (ham) / 0,89 (nötr); medyan tahminleri %51 / %53 örnekte ayrışıyor (çoğu 1 sınıf). B ile C2 beklenen sınıf Spearman 0,33 / 0,35: B C'lerden farklı bilgi taşıyor ama çok zayıf ve yumuşak; bu çeşitlilik MAE/QWK kazancına dönüşmedi (D1b). C2'nin sınıf dağılımı sapması (0,099–0,106; diğerlerinde 0,02–0,05) C2'nin ortalama olarak sınıf sıklıklarından daha çok saptığını, yani orta sınıflara/uç sınıflara kayma eğilimini gösterir; nedeni bu analizde incelenmedi.

## A/B/C/D1 karşılaştırma tablosu (P-şube OOF, seed 42, MAE için şube-bootstrap %95 GA)
Acc argmax'a göre dosyalarda, burada tam sınıf doğruluğu medyan tahminle. Spearman = beklenen sınıf ile gerçek sınıf (B ordinal için de beklenen sınıf; B regresyon için tahmin).
| Model | MAE (GA) | QWK | ±1 | ±2 | Tam | Spearman tüm / ilk / orta | MAE ilk / orta | Seviyeli MAE (ayrıcalıklı) |
|---|---|---|---|---|---|---|---|---|
| A hep-medyan | 1,733 (1,614–1,856) | −0,08 | 0,476 | 0,739 | 0,142 | – | 1,603 / 1,863 | – |
| A seviyeyi bilen medyan **(ayrıcalıklı)** | 0,825 (0,758–0,891) | 0,82 | 0,857 | 1,000 | 0,318 | – | 0,771 / 0,879 | – |
| B HGB regresyon | 1,547 (1,448–1,654) | 0,13 | 0,526 | 0,794 | 0,190 | 0,22 / 0,11 / 0,08 | 1,540 / 1,554 | 1,109 |
| B ordinal HGB | 1,560 (1,464–1,662) | 0,16 | 0,534 | 0,786 | 0,192 | 0,25 / 0,13 / 0,09 | 1,499 / 1,621 | 0,881 |
| C1 ham | 1,159 (1,114–1,204) | 0,62 | 0,695 | 0,904 | 0,272 | 0,68 / 0,43 / 0,30 | 1,090 / 1,228 | 0,847 |
| **C2 ham** | 1,068 (1,031–1,107) | **0,69** | 0,733 | 0,926 | 0,291 | 0,72 / 0,45 / 0,35 | 1,030 / 1,105 | 0,803 |
| D1a ham (C1+C2) | **1,063 (1,024–1,105)** | 0,68 | **0,738** | 0,928 | 0,289 | 0,72 / 0,46 / 0,34 | 1,006 / 1,121 | 0,801 |
| D1b ham (C1+C2+B) | 1,077 (1,027–1,129) | 0,64 | 0,728 | 0,929 | 0,279 | 0,71 / 0,44 / 0,33 | 1,018 / 1,136 | 0,794 |
| C1 nötr | 1,240 (1,196–1,287) | 0,57 | 0,663 | 0,883 | 0,258 | 0,63 / 0,40 / 0,29 | 1,186 / 1,293 | 0,853 |
| C2 nötr | 1,196 (1,159–1,237) | 0,61 | 0,680 | 0,896 | 0,260 | 0,64 / 0,41 / 0,31 | 1,165 / 1,228 | 0,840 |
| D1a nötr | **1,173 (1,131–1,218)** | 0,61 | 0,686 | 0,904 | 0,264 | 0,65 / 0,41 / 0,32 | 1,142 / 1,205 | 0,817 |
| D1b nötr | 1,173 (1,119–1,229) | 0,58 | 0,681 | 0,907 | 0,259 | 0,64 / 0,40 / 0,31 | 1,135 / 1,212 | 0,806 |

Mutlak hata dağılımı (`sonuc_D1_hata_dagilimi.csv`): C2 ham hatanın %29,1'i 0, %44,2'si 1, %19,3'ü 2, %7,4'ü ≥ 3 sınıf (ortanca 1, %90'ı ≤ 2). C1 ham: %27,2 / 42,3 / 20,8 / 9,6. B ordinal: %19,2 / 34,2 / 25,2 / 21,4 (%90'ı ≤ 3). Yani CNN hataları çoğunlukla komşu sınıfta; ±2 doğruluğu 0,93.

## Birleşik model ile en iyi tekilin eşleştirilmiş karşılaştırması
| Aday | Referans | ΔMAE (GA) | ΔQWK | Δ±1 | Kural (1) GA üst < 0 | Kural ΔMAE ≤ −0,03 | Kural (4) ±1 düşmez |
|---|---|---|---|---|---|---|---|
| D1a ham | C2 ham | −0,004 (−0,015; +0,007) | −0,009 | +0,004 | hayır | hayır | evet |
| D1b ham | C2 ham | +0,009 (−0,016; +0,036) | −0,045 | −0,005 | hayır | hayır | evet (sınırda) |
| D1a nötr | C2 nötr | −0,023 (−0,035; −0,011) | 0,000 | +0,006 | **evet** | hayır | evet |
| D1b nötr | C2 nötr | −0,023 (−0,046; 0,000) | −0,034 | +0,001 | hayır (sınırda) | hayır | evet |
| D1a ham | C1 ham | −0,096 (−0,111; −0,080) | +0,058 | +0,042 | evet | evet | evet |
| D1a nötr | C1 nötr | −0,066 (−0,081; −0,052) | +0,048 | +0,023 | evet | evet | evet |

(D1b'nin C1'e karşı farkları `sonuc_D1_farklar.csv`'de; C1 zaten en iyi tekil değil.)

**Değerlendirme: birleşik model anlamlı bir üstünlük sağlamıyor.**
- Ham girdide D1a ile C2 arasında fark yok (ΔMAE −0,004, GA 0'ı içeriyor); D1b MAE'de ve QWK'de daha kötü.
- İz-nötr girdide D1a, C2'den −0,023 MAE daha iyi ve GA 0'ı içermiyor, ama farkın büyüklüğü önceden sabit −0,03 eşiğinin altında ve QWK değişmiyor; ayrıca 3 seed ile görülmedi. Kural 2.2'ye göre C2'nin yerine geçmez; en fazla "nötr girdide küçük, tutarsızlığı henüz sınanmamış fayda".
- Birleşik model yalnız C1'in yerini alıyor (C1 zaten C2'den zayıf): D1a ≈ C2 + küçük kalibrasyon kazancı (log-loss 2,11 → 1,79).
- B'nin eklenmesi (D1b) ölçülebilir bir kazanç getirmiyor; olasılık yumuşaklığı yüzünden sıralama kalitesini (QWK) düşürüyor.
- Seçim yanlılığı: 4 aday ve 1 tohum; bu sonuçlar "birleştirme yararsız" yönünde ön kanıt, kesin hüküm 3 seed ile.
- Öneri: D2/D3/D4 gibi daha karmaşık birleştirme kapısı açılmıyor (D1 bulgusu anlamlı fayda göstermedi; plan "veri belirlerse atlarız" der).

## C2 ham'ın seviyeyi bilen medyana karşı avantajı (ayrıcalıklı baseline, eşleştirilmiş şube-bootstrap)
Seviyeli MAE farkı C2 ham − seviyeyi bilen medyan = **−0,0215 (GA −0,076; +0,038)**; QWK farkı −0,004 (−0,021; +0,012).
C1 ham: +0,022 (−0,023; +0,065); C2 nötr: +0,015 (−0,039; +0,071). **GA 0'ı içeriyor:** seviye bilgisi verildiğinde CNN'nin seviye içi sınıf ayrımında seviyeyi bilen medyandan istatistiksel olarak ayırt edilebilir bir üstünlüğü kanıtlanmadı. `sinif_duzeyi_c.md`'deki "yalnız C2 ham biraz iyi" ifadesi bu GA ile birlikte okunmalı (fark gürültüden ayırt edilemiyor).

## Nötrleme görsel çıktısı
`data/ciktilar/sinif_duzeyi/notr_ornekler.jpg` (+ `notr_ornekler_liste.csv`): havuzdan tohum 42 ile her sınıf düzeyinden 2 çizim, özgün | nötr yan yana (`python -m src.grade.neutral_grid`, yeniden üretilebilir). Gözlem: çizgiler, renkler, açık mavi/sarı boyama ve silik kurşun kalem izleri korunmuş; kâğıt tonu, kenar gölgesi ve tarama çizgileri silinmiş. Çok soluk pastel alanların bir kısmı maske dışı kalıp beyaza dönebilir.

## Sınırlar (yorumda korunacak)
- **Okul kaynaklı yanlılık riski sürüyor:** P-şube protokolü okul/şube sızıntısını kesiyor ama okul düzeyindeki görsel/kültürel ipuçlarını (ilkokul–ortaokul okullarının ayrı olması) kontrol etmiyor; kazancın büyük kısmı ilkokul/ortaokul ayrımından geliyor ve ham–nötr farkı bu ipuçlarına olası bağımlılığın göstergesi, kanıtı değil.
- **Seviye içi başarı sınırlı:** Spearman 0,30–0,46; seviye bilgisi verildiğinde bile CNN seviyeyi bilen medyandan ayırt edilebilir biçimde iyi değil (yukarıdaki GA).
- Tek seed, test seti yok, seçim yanlılığı notu geçerli. Sınıf düzeyi tahmini gelişim yaşı ya da gerilik göstergesi değildir.

## 3 seed doğrulaması için kaynak planı (BAŞLATILMADI)
Gerekçe: kural 2.2 (2) ve (3) ve plandaki "C1/C2 kazananı 3 seed" şartı. `cnn.py`'de `SEED` sabit; tohumu CLI argümanı yapmak ve tohumu çıktı adına zaten giren `run_name`'e bağlamak küçük bir kod değişikliği (kat ataması `kat_sube_s42` aynı kalır; yalnız eğitim tohumu değişir).
| Seçenek | Koşu | Süre (7,3 dk/koşu) | VRAM | Not |
|---|---|---|---|---|
| Asgari: C1 ham + C2 ham, seed 1 ve 2 | 20 | ≈ 2,4 saat | 2,8 GB | C2'nin C1'e üstünlüğü ve C2 ham'ın seed SD'si (kural 2) için yeter; D1a ham (C1+C2) ortalaması da bu koşulardan hesaplanır |
| + nötr (C1, C2), seed 1 ve 2 | +20 | +≈ 2,4 saat | 2,8 GB | D1a nötr bulgusunu (−0,023) doğrulamak için; yalnız istenirse |
Toplam asgari ≈ 2,4 saat, tam ≈ 4,8 saat; GPU diğer worktree ile eşzamanlı çalıştırılmaz (`gpu_busy_mb` koruması), önceki bellek kesintisi nedeniyle `--workers 1` ve diğer bellek yoğun uygulamalar kapalı. Disk: OOF CSV başına ≈ 0,5 MB, ihmal edilebilir. Öneri: asgari seçenek; D1a ham seed 42'de zaten C2'den ayırt edilemediği için D1'in 3 seed'e taşınması öncelikli değil, asıl kazanç C2'nin seed yayılımını görmek.
