# El yazısı analiz raporu (ornek-2) (DiaGraMo üzerinde geliştirilmiş deneysel sistem)

Görüntü: `ornek-2` · görev: kopya · boyut: 1393x813 px · ölçek: DiaGraMo tablet render'ı (1393x813 px = 4 px/tb) · ön işleme: eşik128 (iki seviyeli görüntü; eğitim render'ıyla aynı)
Kalite durumu: **uyarı**

- ⚠ Satır aralığı (7.0 tb) tipik aralığın (≈ 11 tb) dışında: satır bölütleme hatalı olabilir.
- ⚠ Belirgin kalın/üst üste binmiş mürekkep bölgeleri var (yoğun karalama olabilir).

## 1. Genel değerlendirme (betimleyici)

Görüntü, kopya görevi olarak işlendi (1393x813 px; ölçek: DiaGraMo tablet render'ı (1393x813 px = 4 px/tb)). 9 satır bölütlendi; satır aralığı 7.0 tb. Model, HLS puanlarını (1–5; yüksek puan ölçeğin 'kötü' ucuna denk gelir, ara değerler tanımsızdır) şöyle tahmin etti: Sayfa düzeni: 4; Harf biçimi: 5; Düzeltmeler / ek öğeler: 5. Bunlar uzman değerlendirmesi değildir. Referansta uç bölgeye düşen 6 ölçüm var. Kalite uyarıları var; ölçümler dikkatle yorumlanmalı. Bu çıktı betimleyicidir; yorum ve değerlendirme uzmana aittir.

## 2. Doğrudan ölçümler (görüntüden hesaplanan)

Bu bölümdeki değerler modelden bağımsız, görüntüden hesaplanır. Yüzdelik: DiaGraMo geliştirme örneğinde aynı görevdeki yazılara göre konum (yaş normu ya da sağlıklı akran normu **değildir**).

| Ölçüm | Değer | Referans yüzdeliği | Doğrulama | Not |
|---|---|---|---|---|
| Satır sayısı | 9 adet | 98. | koordinatlarla karşılaştırıldı (aynı sayı %88, ±1 %94) | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Satır aralığı | 7.0 tb | 5. | koordinatlarla karşılaştırıldı (ortalama mutlak fark ≈ 0,4 tb) | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Yazı boyutu (x-yüksekliği) | 8.0 tb | 93. | koordinatla doğrulanmadı |  |
| Yazı boyutu / satır aralığı | 1.143 oran | 95. | koordinatla doğrulanmadı |  |
| Boyut değişkenliği (satırlar arası) | 0.289 CV | 96. | koordinatla doğrulanmadı | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Bileşen boyutu dağılımı | 1.891 IQR/medyan | 29. | koordinatla doğrulanmadı |  |
| Satır eğimi (mutlak) | 0.171 derece | 73. | koordinatla doğrulanmadı |  |
| Taban çizgisi dalgalanması / x-yüksekliği | 0.174 oran | 89. | koordinatla doğrulanmadı |  |
| Satır aralığı düzenliliği | 0.324 CV | 87. | koordinatla doğrulanmadı |  |
| Sol hizalama değişkenliği | 1.443 oran | 94. | koordinatla doğrulanmadı |  |
| Bileşenler arası boşluk (ortanca) | 0.438 oran | 22. | koordinatla doğrulanmadı |  |
| Kesişim/düğüm yoğunluğu | 0.155 oran | 69. | koordinatla doğrulanmadı |  |
| Kalın (üst üste binmiş) mürekkep payı | 0.158 oran | 100. | koordinatla doğrulanmadı | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Satırlar arası bölgedeki mürekkep | 0.388 oran | 95. | koordinatla doğrulanmadı |  |
| Toplam çizgi uzunluğu (iskelet) | 5578.25 tb | 98. | koordinat yoluna göre sistematik kısa (medyan oran ≈ 0,67): yalnız göreli kullanın | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Yazı alanı / tablet alanı | 0.884 oran | 99. | kutu boyutu koordinatlarla doğrulandı (fark ≈ 0,6 tb) | uç bölge: ölçümü ve görüntüyü kontrol edin |

Ölçümlerin anlamı: **Satır sayısı**: Bölütlenen yazı satırı sayısı (kural çizgisi yok; yaklaşık); **Satır aralığı**: Ardışık satırların taban çizgileri arası mesafe (ortanca); **Yazı boyutu (x-yüksekliği)**: Satırların yoğun mürekkep bandının yüksekliği (ortanca); **Yazı boyutu / satır aralığı**: Yazının satır aralığına göre büyüklüğü; **Boyut değişkenliği (satırlar arası)**: Satır başına x-yüksekliğinin değişim katsayısı; **Bileşen boyutu dağılımı**: Bağlı bileşen yüksekliklerinin yayılımı; **Satır eğimi (mutlak)**: Satır taban çizgisi eğiminin ortanca mutlak değeri; **Taban çizgisi dalgalanması / x-yüksekliği**: Satır içi taban kenarı sapması, boyuta göre; **Satır aralığı düzenliliği**: Ardışık satır tabanları arası mesafenin değişim katsayısı; **Sol hizalama değişkenliği**: Satır başlangıçlarının dağılımı, x-yüksekliğine göre; **Bileşenler arası boşluk (ortanca)**: Bileşenler arası yatay boşluk (bitişik yazıda kelime/harf ayrımı güvenilir değil); **Kesişim/düğüm yoğunluğu**: İskelet düğüm pikselleri / iskelet uzunluğu (çizgi kesişimleri, örtüşmeler); **Kalın (üst üste binmiş) mürekkep payı**: Kalem kalınlığına göreli kalın mürekkep payı (karalama/üzeri çizme ile ilişkili görsel özellik); **Satırlar arası bölgedeki mürekkep**: Komşu satırlara taşan/örtüşen yazı payı; **Toplam çizgi uzunluğu (iskelet)**: Görüntüdeki mürekkep yolunun iskelet uzunluğu; **Yazı alanı / tablet alanı**: Yazının kapladığı alanın tablet alanına oranı.

## 3. HLS model tahminleri (**uzman değerlendirmesi değildir**)

Model: S2B−B5 (final-1). Tahminler geometrik ölçümlerden (üstte) ayrıdır: model bu ölçümleri ve başka özellikleri kullanarak HLS puanlarını taklit etmeye çalışır.

HLS (Handwriting Legibility Scale) puanları veri setinde insan derecelendiricilerin 1–5 yargısıdır; kod kitabı yalnız uç değerleri tanımlar (ara değerler tanımsızdır). Okunabilirlik ve çaba maddeleri bu sistemde tahmin edilmez.

| HLS maddesi | Tahmin (1–5) | Ölçek: 1 = … / 5 = … | Dış-CV (QWK / MAE / ±1 doğru) |
|---|---|---|---|
| Sayfa düzeni (HLS madde c (page_layout)) | **4** | 1 = very good layout (çok iyi düzen) / 5 = very poor layout (çok kötü düzen) | 0.556 / 0.468 / 0.962 (n = 1341) |
| Harf biçimi (HLS madde d (letter_formation)) | **5** | 1 = well formed letters (iyi biçimli harfler) / 5 = poorly formed letters (kötü biçimli harfler) | 0.612 / 0.588 / 0.925 (n = 1341) |
| Düzeltmeler / ek öğeler (HLS madde e (alterations)) | **5** | 1 = no additional elements (ek öğe yok) / 5 = additional elements in most words (çoğu kelimede ek öğe) | 0.505 / 0.712 / 0.885 (n = 1341) |

Tahmin sınıfı için dış-CV'de gerçek puanların dağılımı (betimleyici; güven yüzdesi **değildir**; yalnız tablet render'ında geliştirme verisi):

- Sayfa düzeni, tahmin 4: puan 1: %0, puan 2: %7, puan 3: %27, puan 4: %40, puan 5: %26
- Harf biçimi, tahmin 5: puan 1: %0, puan 2: %0, puan 3: %13, puan 4: %40, puan 5: %47
- Düzeltmeler / ek öğeler, tahmin 5: puan 1: %0, puan 2: %6, puan 3: %22, puan 4: %27, puan 5: %45

Tahmine katkıda bulunan özellikler (model duyarlılığı; nedensel değil):

- **Sayfa düzeni**: `wobble_med_tb` 1.395 (referans medyanı 0.533; tahmini yükseltiyor, 0.36); `xh_tb` 8.0 (referans medyanı 5.0; tahmini yükseltiyor, 0.33); `right_margin_tb` 0.0 (referans medyanı 16.75; tahmini yükseltiyor, 0.17)
- **Harf biçimi**: `rbbox_area_frac` 0.884 (referans medyanı 0.292; tahmini düşürüyor, 0.14); `pitch_tb` 7.0 (referans medyanı 11.0; tahmini düşürüyor, 0.10); `xh_over_pitch` 1.143 (referans medyanı 0.425; tahmini yükseltiyor, 0.07)
- **Düzeltmeler / ek öğeler**: `blob_rel_frac` 0.277 (referans medyanı 0.054; tahmini yükseltiyor, 0.29); `wobble_med_tb` 1.395 (referans medyanı 0.533; tahmini yükseltiyor, 0.28); `dens_p99` 1.0 (referans medyanı 0.76; tahmini yükseltiyor, 0.26)

## 4. Dikkat çeken özellikler ve uzmanın inceleyebileceği noktalar

- (ölçüm) Satır sayısı geliştirme referansında yüksek uçta (98. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Satır aralığı geliştirme referansında düşük uçta (5. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Boyut değişkenliği (satırlar arası) geliştirme referansında yüksek uçta (96. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Kalın (üst üste binmiş) mürekkep payı geliştirme referansında yüksek uçta (100. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Toplam çizgi uzunluğu (iskelet) geliştirme referansında yüksek uçta (98. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Yazı alanı / tablet alanı geliştirme referansında yüksek uçta (99. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (model tahmini) Sayfa düzeni için tahmin 4 (ölçek: 1 = very good layout (çok iyi düzen); 5 = very poor layout (çok kötü düzen)); modelin dış-CV başarısı orta düzeydedir.
- (model tahmini) Harf biçimi için tahmin 5 (ölçek: 1 = well formed letters (iyi biçimli harfler); 5 = poorly formed letters (kötü biçimli harfler)); modelin dış-CV başarısı orta düzeydedir.
- (model tahmini) Düzeltmeler / ek öğeler için tahmin 5 (ölçek: 1 = no additional elements (ek öğe yok); 5 = additional elements in most words (çoğu kelimede ek öğe)); modelin dış-CV başarısı orta düzeydedir.

## 5. Sınırlamalar

- Bu rapor DiaGraMo (Çekçe, tablet, 3.–4. sınıf; geliştirme verisinde 8,2–11,9 yaş) verisi üzerinde geliştirilmiş **deneysel** bir sistemin çıktısıdır; **gerçek el yazısı fotoğraflarında ve başka veri kümelerinde doğrulanmamıştır**.
- HLS tahminleri **uzman değerlendirmesi değildir**; insan derecelendirici puanlarını (1–5) taklit etmeye çalışan bir modelin çıktısıdır. Tanı, disgrafi sınıflaması, gelişim değerlendirmesi, okunabilirlik yargısı ya da risk skoru içermez.
- Modelin dış-CV başarısı orta düzeydedir (QWK ≈ 0,5–0,6) ve tek bir yazı için hata beklenir; tahmin sınıfı için verilen dağılım yalnız geliştirme verisindeki betimleyici bir göstergedir, güven yüzdesi değildir.
- Sonuçlar tablet render'ına aittir (kağıt, kalem, lekeler ve kamera etkileri yok). Fotoğraf ya da tarama girdisinde ölçüm ve tahmin doğruluğu bilinmiyor.
- Referans yüzdelikleri DiaGraMo geliştirme örneğinden (≈ 227 çocuk, 28 okul) hesaplanır; **yaş normu ya da sağlıklı akran normu değildir** ve popülasyonu temsil ettiği doğrulanmamıştır.
- 'tb' (tablet birimi): veri seti README'si birim belirtmiyor (muhtemelen mm; doğrulanmadı). Mutlak boyutlar yalnız ölçek bilindiğinde ve DiaGraMo ile aynı birimde yorumlanabilir.
- Katkıda bulunan özellikler modelin o özelliğe duyarlılığını gösterir; nedensel açıklama değildir. İşaretli ölçümler uzmanın bakacağı yerlerdir, hata ya da bozukluk işareti değildir.
- Derecelendiricilerin sayısı, kimliği ve güvenirliği veri setinde belirtilmemiştir; etiket gürültüsü bilinmiyor.

> Seçim ölçütü: en yüksek kalın mürekkep payı (yoğun üzeri çizme olasılığı). Geliştirme kümesinden; model bu kayıt üzerinde eğitildi: bağımsız test performansı değildir.
