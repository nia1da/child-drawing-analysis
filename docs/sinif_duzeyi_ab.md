# Sınıf düzeyi tahmini: Aşama A (veri ve sızıntı denetimi) ve B (klasik taban çizgisi) sonuçları

Tarih: 2026-11-30. Plan: `docs/plan_sinif_duzeyi.md` (v3). Yalnız CPU; GPU eğitimi yapılmadı; test seti hiç yüklenmedi.
Kod: `src/grade/`, testler `tests/test_grade_level.py` (16 test geçti). Çıktılar (git dışı): `data/ciktilar/sinif_duzeyi/`
(`ozellikler.csv`, `folds.csv`, `oof/`, `sonuc_*.csv`, `probe_*.csv`, `grade_experiments.csv`, günlükler).
Yeniden üretme: `python -m src.grade.make_features`, sonra `python -m src.grade.run_ab audit | probes | artifact | models | report`.
Veri ortak repodan salt okunur (`src/grade/paths.py`); Drive'a ve mevcut `.pt` dosyalarına yazılmadı.

**Özet (5 madde)**
1. Şube sızıntısı gerçek bir risk olarak ölçüldü ve katlar şube bazlı kuruldu (sızıntı kontrolü geçti).
2. Kenar şeridi/kâğıt rengi/dosya boyutu özellikleri **yalnız ilkokul–ortaokul ayrımını** taşıyor; seviye içinde sınıf bilgisi yok (kazanç ≤ 0). Bu, CNN için en önemli sızıntı uyarısı.
3. Klasik ölçümlerle sınıf tahmini **zayıf**: en iyi MAE 1,547 (GA 1,448–1,654), hep-medyan 1,733; QWK 0,13; tahminler neredeyse yalnız 4–5. Seviye içi Spearman ≈ 0,1.
4. Eğitim seviyesi biliniyorsa "seviye medyanı" MAE 0,825, QWK 0,816 verir: ölçümlerin eklediği bilgi bundan çok uzak. Sınıf tahmini değeri, sınıf içi (seviye içi) ayrımda sınanmalı.
5. Özellik katkısı üç grupta da benzer; en güçlü tek özellik toplam çizgi uzunluğu.

## A1 Etiket ve dağılım (geçti)
Test kodda doğrulandı: öğrenci ve şube tek sınıfta; 1–4 = Primary, 5–8 = Secondary; öğrenci başına tam 2 çizim. Havuz 9 228 çizim,
4 614 öğrenci (train 7 842 + val 1 386); sınıf dağılımı plan §1 tablosunda. Hep-3 doğruluk tabanı ≈ %15–17; MAE tabanı için hep-medyan kullanıldı.

## A2 Görüntü ve kenar izi denetimi
- Boyut: 9 220 görüntü 512×362; 8 görüntü 364–367 yüksekliğinde (ihmal edilebilir).
- Kâğıt rengi (median RGB) sınıfla Spearman ≈ +0,20; kenar şeridi/ dosya boyutu ≤ 0,13. Gömülü yazı için köşe taraması
  **ayırt edici değil**: çizimler köşelere de uzandığı için köşe koyu-piksel payı ölçütü 5 534 çizimde eşiği geçti (köşe şüphesi
  sınıfa göre 0,06–0,09, sınıfla ilişkisi zayıf). Sonuç: otomatik tarama "yazı yok" kanıtı değil; rastgele 8 görüntüde yazı görülmedi.
  Tam görsel kontrol yapılmadı (sınırlama).

## A3 Sızıntı olumsuz kontrolleri (kenar/kâğıt izi *sınıfı* öngörebiliyor mu?)
HistGradientBoosting regresyon, aynı katlar; hep-medyan MAE ≈ 1,643 (tek tahmin).
| Özellik | P-şube MAE / QWK | P-öğrenci MAE / QWK | D-okul MAE / QWK |
|---|---|---|---|
| Ölçümler (model girdisi) | 1,547 / 0,13 | 1,532 / 0,15 | 1,616 / 0,08 |
| Yalnız kenar+kâğıt izi (`artifact_*`) | **1,454 / 0,28** | 1,407 / 0,32 | 1,526 / 0,20 |
| Ölçümler + iz | 1,453 / 0,28 | 1,409 / 0,32 | 1,513 / 0,22 |

**Bulgu:** çizimin içeriğini hiç görmeyen iz özellikleri, ölçümlerden daha iyi sınıf tahmini yapıyor; okul bazlı dışarıda bırakmada bile (D-okul) sürüyor.
Ayrıntı (`probe_artifact_detay.csv`, P-şube): kazanç tamamı **tüm sınıflarda** (kenar şeritleri +0,16, kâğıt rengi +0,09 MAE);
**ilkokul içinde ve ortaokul içinde kazanç ≤ 0** (−0,02…+0,004). Yani iz, ilkokul/ortaokul ayrımını (tarama/kâğıt partisi) taşıyor, seviye içi
sınıfı değil. Sonuç: (a) bu çalışmada bütün modeller için **seviye içi metrikler zorunlu** ve birincil okuma; (b) C aşamasında CNN'in bu izi
öğrenmemesi için önlem planlanmalı (aşağıda); (c) klasik modeller `artifact_*` almıyor (`assert_features`), yani B sonuçları bu izle kirlenmemiş.
Okul kimliği sondası (sınıf sabit, öğrenci bazlı 5 kat): 3. sınıfta 13 okul, çoğunluk tabanı %15,7, şans %7,7: ölçümlerle %18,3 (≈ taban),
iz özellikleriyle %31,0, ikisiyle %32,9; 5. sınıfta taban %25,3, ölçümlerle %25,6, iz ile %33,9. **Ölçümler okulu ayırt etmiyor,
kenar/kâğıt izi ediyor** (okul/tarama izi gerçek).

## A4 Katlar (dondurulmuş)
`folds.csv` sha256 `aa71e2aa2f3bd99b8bda0ef7b6ff58129c74aa17e824dcd0c76e03fe0add832f`. 5 katlı `StratifiedGroupKFold` (grup şube / öğrenci / okul; seed 42;
ek tohumlar 1 ve 2). Her protokol ve tohumda grup tek katta (`folds.check`, test: kasıtlı sızıntı yakalanıyor). P-şube kat başına ~1 600–2 160 çizim,
95–98 şube, 23–28 okul; sınıf 1 kat başına 38–194 çizim, 1–8 şube (kat 4'te yalnız 1 şube: sınıf 1 kat başı yayılımı yüksek). Not: kat 4'te sınıf 1 tek şubeden.

## B Klasik taban çizgisi (P-şube, kat tohumu 42, şube-bootstrap %95 GA, B = 1000)
Model girdisi yalnız 26 ölçüm (`MEASURES`), hiperparametreler sabit, ayarsız. Tahmin = dağılım medyanı (regresyonda yuvarlama).
| Model | MAE (GA) | QWK | ±1 | Acc | Macro-F1 | Uzak hata (≥3) | İlk↔orta sınır hatası |
|---|---|---|---|---|---|---|---|
| hep-medyan (4) | 1,733 (1,614–1,856) | −0,08 | 0,476 | 0,142 | 0,052 | 0,261 | 0,590 |
| hep-mod (3) | 1,899 | −0,11 | 0,453 | 0,126 | 0,061 | 0,299 | 0,567 |
| lojistik (8 sınıf) | 1,586 (1,482–1,695) | 0,098 | 0,517 | 0,173 | 0,118 | 0,217 | 0,432 |
| HGB sınıflandırma | 1,573 | 0,152 | 0,526 | 0,172 | 0,142 | 0,217 | 0,414 |
| **HGB regresyon** | **1,547 (1,448–1,654)** | 0,133 | 0,526 | 0,190 | 0,091 | 0,206 | 0,407 |
| ridge regresyon | 1,572 | 0,096 | 0,515 | 0,183 | 0,077 | 0,213 | 0,426 |
| ordinal lojistik | 1,588 | 0,095 | 0,516 | 0,176 | 0,118 | 0,216 | 0,433 |
| ordinal HGB | 1,560 | **0,155** | **0,534** | 0,178 | 0,145 | 0,214 | 0,411 |
Hep-medyana göre ΔMAE (eşleştirilmiş): tüm modeller −0,15…−0,19, GA'lar 0'ın altında (örn. HGB regresyon −0,186, −0,237…−0,136).
En iyi klasik model (MAE ölçütü, önceden sabit kural): **HGB regresyon**; ordinal HGB'ye farkı ΔMAE 0,013 (GA −0,003…0,028: ayırt edilemez), QWK'de ordinal HGB biraz iyi.
Seçim yanlılığı notu: 6 aday arasından en iyisi seçildi; nihai MAE hafif iyimser.

**Kat atama tohumu duyarlılığı (modeller deterministik; MAE tohumlar arası SD):** HGB regresyon 1,542 ± 0,006; hep-medyan 1,699 ± 0,035
(hep-medyanın MAE'si kat atamasına göre 1,66–1,73 oynuyor; çünkü katın eğitim medyanı 4/5 arasında kayıyor). Bu SD, plan kuralı (2) için "tekil modelin tohum SD'si" referansıdır: 2 × 0,006 = 0,012; mutlak eşik 0,03 baskın.

**Protokol karşılaştırması (sızıntı tahmini), MAE:**
| Model | P-şube | P-öğrenci | D-okul |
|---|---|---|---|
| HGB regresyon | 1,547 | 1,532 | 1,616 |
| HGB sınıf. | 1,573 | 1,533 | 1,680 |
| hep-medyan | 1,733 | 1,644 | 1,843 |
P-öğrenci − P-şube ≈ −0,015 (şube sızıntısı klasik ölçümlerde küçük: ölçümler şube izi taşımıyor). D-okul +0,07…0,11 daha kötü (okul ≈ seviye karışıklığı + az okul). Resmi train→val (P-öğrenci-val): HGB regresyon 1,532, ordinal HGB 1,512 (QWK 0,20); hep-medyan 1,649.

**Seviye içi ve karışıklık.** Tahminlerin %90'ı 4 ve 5 (4 116 + 4 202 / 9 228); 1., 2. sınıfların %60'ı 4 tahmin ediliyor; 8. sınıf çizimleri 5 olarak.
Seviye içi Spearman (tahmin–gerçek, OOF): ilkokul 0,11 / ortaokul 0,08 (HGB regresyon), tümü 0,22. Seviye içi MAE ilkokul 1,54, ortaokul 1,55;
bunlar "seviyeyi bilmeden" tahmin olduğu için yanıltıcı olabilir; referans **seviyeyi bilen medyan**: MAE 0,825, QWK 0,816, ±1 %85,7 (ilkokul 0,771, ortaokul 0,879).
Yorum: ölçümler sınıf bilgisini çok zayıf taşıyor; aralarındaki yakın sınıflar (3/4, 5/6) ayırt edilemiyor.

**B3 özellik grubu katkısı (HGB regresyon, P-şube):** tümü 1,547; yalnız Kompozisyon 1,595 (+0,048), yalnız Renk 1,596 (+0,049),
yalnız Çizgi ve yapı 1,605 (+0,057); üç grup da tek başına tümünden anlamlı kötü (GA 0'ın üstü); bir grubu çıkarmak: Kompozisyon −0,009 (GA −0,003…0,022, anlamsız),
Renk +0,022, Çizgi +0,018 (anlamlı). Yani bilgi gruplar arasında örtüşüyor, çizgi ve renk en az yedeklenebilir. Permütasyon önemi (held-out kat): en yüksek
`cizgi_uzunlugu` (ΔMAE +0,092 ± 0,018), sonra bölge doluluğu/kenar yoğunluğu/çizgi kalınlığı (≈ 0,01). Not: çizgi uzunluğu mutlak piksel ölçümü, çizim hacmiyle ilişkili.

## Teknik değerlendirme
- **Sınıf tahmininin bu ölçümlerle değeri sınırlı.** Anlamlı ama küçük kazanç (hep-medyana −0,19 MAE) neredeyse tamamen ilkokul↔ortaokul eğilimi; sınıf içi ayrım yok denecek kadar. CNN'in öğrenebileceği
  içerik (figür sayısı, ayrıntı, perspektif) bunu iyileştirebilir, ama aynı zamanda tarama/kâğıt izini öğrenme riski var.
- **C aşaması için ön koşullar (A3 bulgusundan):** (1) CNN'e giriş kenar şeritlerini ve kâğıt rengini nötrlemeli: çizim maskesi dışını beyaza çek / kâğıt renk normalizasyonu / dış %3 kırpma (ablasyon olarak karşılaştır);
  (2) başarı ölçütü tek başına MAE değil, seviye içi QWK/Spearman ve "seviyeyi bilen medyan" tabanıyla karşılaştırma; (3) iz-nötr girişle ve ham girişle iki koşul, farkı sızıntı tahmini olarak raporla; (4) eğitimde görev ve cinsiyet kullanılmaz.
- **Sınırlamalar:** hiperparametreler ayarlanmadı (kasıtlı); köşe yazı taraması ayırt edici değil; şube bazlı katlar okul izine karşı korumaz (ölçüldü: iz var, ama ölçüm modellerine girmiyor); kat 4'te sınıf 1 tek şubeden, sınıf 1 tahminleri geniş belirsizlikli.
- **Başarısız/nötr sonuçlar:** D-okul'da tüm modeller P-şube'den kötü; sınıf özelliği olarak ordinal modeller (lojistik) klasik sınıflandırmadan iyi değil; hep-mod bazlı baseline kötü. Hepsi `grade_experiments.csv`'de.
