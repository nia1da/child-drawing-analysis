# El yazısı analiz raporu (ornek-5) (DiaGraMo üzerinde geliştirilmiş deneysel sistem)

Görüntü: `ornek-5` · görev: kopya · boyut: 1393x813 px · ölçek: DiaGraMo tablet render'ı (1393x813 px = 4 px/tb) · ön işleme: eşik128 (iki seviyeli görüntü; eğitim render'ıyla aynı)
Kalite durumu: **uyarı**

- ⚠ Satır aralığı (7.0 tb) tipik aralığın (≈ 11 tb) dışında: satır bölütleme hatalı olabilir.

## 1. Genel değerlendirme (betimleyici)

Görüntü, kopya görevi olarak işlendi (1393x813 px; ölçek: DiaGraMo tablet render'ı (1393x813 px = 4 px/tb)). 3 satır bölütlendi; satır aralığı 7.0 tb. Model, HLS puanlarını (1–5; yüksek puan ölçeğin 'kötü' ucuna denk gelir, ara değerler tanımsızdır) şöyle tahmin etti: Sayfa düzeni: 4; Harf biçimi: 5; Düzeltmeler / ek öğeler: 3. Bunlar uzman değerlendirmesi değildir. Referansta uç bölgeye düşen 7 ölçüm var. Kalite uyarıları var; ölçümler dikkatle yorumlanmalı. Bu çıktı betimleyicidir; yorum ve değerlendirme uzmana aittir.

## 2. Doğrudan ölçümler (görüntüden hesaplanan)

Bu bölümdeki değerler modelden bağımsız, görüntüden hesaplanır. Yüzdelik: DiaGraMo geliştirme örneğinde aynı görevdeki yazılara göre konum (yaş normu ya da sağlıklı akran normu **değildir**).

| Ölçüm | Değer | Referans yüzdeliği | Doğrulama | Not |
|---|---|---|---|---|
| Satır sayısı | 3 adet | 16. | koordinatlarla karşılaştırıldı (aynı sayı %88, ±1 %94) |  |
| Satır aralığı | 7.0 tb | 5. | koordinatlarla karşılaştırıldı (ortalama mutlak fark ≈ 0,4 tb) | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Yazı boyutu (x-yüksekliği) | 11.25 tb | 100. | koordinatla doğrulanmadı | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Yazı boyutu / satır aralığı | 1.607 oran | 100. | koordinatla doğrulanmadı | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Boyut değişkenliği (satırlar arası) | 0.028 CV | 3. | koordinatla doğrulanmadı | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Bileşen boyutu dağılımı | 4.214 IQR/medyan | 97. | koordinatla doğrulanmadı | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Satır eğimi (mutlak) | 0.126 derece | 60. | koordinatla doğrulanmadı |  |
| Taban çizgisi dalgalanması / x-yüksekliği | 0.119 oran | 56. | koordinatla doğrulanmadı |  |
| Satır aralığı düzenliliği | 0.299 CV | 86. | koordinatla doğrulanmadı |  |
| Sol hizalama değişkenliği | 0.044 oran | 1. | koordinatla doğrulanmadı | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Bileşenler arası boşluk (ortanca) | 1.933 oran | 80. | koordinatla doğrulanmadı |  |
| Kesişim/düğüm yoğunluğu | 0.115 oran | 14. | koordinatla doğrulanmadı |  |
| Kalın (üst üste binmiş) mürekkep payı | 0.033 oran | 69. | koordinatla doğrulanmadı |  |
| Satırlar arası bölgedeki mürekkep | 0.522 oran | 99. | koordinatla doğrulanmadı | uç bölge: ölçümü ve görüntüyü kontrol edin |
| Toplam çizgi uzunluğu (iskelet) | 3697.25 tb | 87. | koordinat yoluna göre sistematik kısa (medyan oran ≈ 0,67): yalnız göreli kullanın |  |
| Yazı alanı / tablet alanı | 0.286 oran | 61. | kutu boyutu koordinatlarla doğrulandı (fark ≈ 0,6 tb) |  |

Ölçümlerin anlamı: **Satır sayısı**: Bölütlenen yazı satırı sayısı (kural çizgisi yok; yaklaşık); **Satır aralığı**: Ardışık satırların taban çizgileri arası mesafe (ortanca); **Yazı boyutu (x-yüksekliği)**: Satırların yoğun mürekkep bandının yüksekliği (ortanca); **Yazı boyutu / satır aralığı**: Yazının satır aralığına göre büyüklüğü; **Boyut değişkenliği (satırlar arası)**: Satır başına x-yüksekliğinin değişim katsayısı; **Bileşen boyutu dağılımı**: Bağlı bileşen yüksekliklerinin yayılımı; **Satır eğimi (mutlak)**: Satır taban çizgisi eğiminin ortanca mutlak değeri; **Taban çizgisi dalgalanması / x-yüksekliği**: Satır içi taban kenarı sapması, boyuta göre; **Satır aralığı düzenliliği**: Ardışık satır tabanları arası mesafenin değişim katsayısı; **Sol hizalama değişkenliği**: Satır başlangıçlarının dağılımı, x-yüksekliğine göre; **Bileşenler arası boşluk (ortanca)**: Bileşenler arası yatay boşluk (bitişik yazıda kelime/harf ayrımı güvenilir değil); **Kesişim/düğüm yoğunluğu**: İskelet düğüm pikselleri / iskelet uzunluğu (çizgi kesişimleri, örtüşmeler); **Kalın (üst üste binmiş) mürekkep payı**: Kalem kalınlığına göreli kalın mürekkep payı (karalama/üzeri çizme ile ilişkili görsel özellik); **Satırlar arası bölgedeki mürekkep**: Komşu satırlara taşan/örtüşen yazı payı; **Toplam çizgi uzunluğu (iskelet)**: Görüntüdeki mürekkep yolunun iskelet uzunluğu; **Yazı alanı / tablet alanı**: Yazının kapladığı alanın tablet alanına oranı.

## 3. HLS model tahminleri (**uzman değerlendirmesi değildir**)

Model: S2B−B5 (final-1). Tahminler geometrik ölçümlerden (üstte) ayrıdır: model bu ölçümleri ve başka özellikleri kullanarak HLS puanlarını taklit etmeye çalışır.

HLS (Handwriting Legibility Scale) puanları veri setinde insan derecelendiricilerin 1–5 yargısıdır; kod kitabı yalnız uç değerleri tanımlar (ara değerler tanımsızdır). Okunabilirlik ve çaba maddeleri bu sistemde tahmin edilmez.

| HLS maddesi | Tahmin (1–5) | Ölçek: 1 = … / 5 = … | Dış-CV (QWK / MAE / ±1 doğru) |
|---|---|---|---|
| Sayfa düzeni (HLS madde c (page_layout)) | **4** | 1 = very good layout (çok iyi düzen) / 5 = very poor layout (çok kötü düzen) | 0.556 / 0.468 / 0.962 (n = 1341) |
| Harf biçimi (HLS madde d (letter_formation)) | **5** | 1 = well formed letters (iyi biçimli harfler) / 5 = poorly formed letters (kötü biçimli harfler) | 0.612 / 0.588 / 0.925 (n = 1341) |
| Düzeltmeler / ek öğeler (HLS madde e (alterations)) | **3** | 1 = no additional elements (ek öğe yok) / 5 = additional elements in most words (çoğu kelimede ek öğe) | 0.505 / 0.712 / 0.885 (n = 1341) |

Tahmin sınıfı için dış-CV'de gerçek puanların dağılımı (betimleyici; güven yüzdesi **değildir**; yalnız tablet render'ında geliştirme verisi):

- Sayfa düzeni, tahmin 4: puan 1: %0, puan 2: %7, puan 3: %27, puan 4: %40, puan 5: %26
- Harf biçimi, tahmin 5: puan 1: %0, puan 2: %0, puan 3: %13, puan 4: %40, puan 5: %47
- Düzeltmeler / ek öğeler, tahmin 3: puan 1: %1, puan 2: %35, puan 3: %38, puan 4: %18, puan 5: %8

Tahmine katkıda bulunan özellikler (model duyarlılığı; nedensel değil):

- **Sayfa düzeni**: `xh_tb` 11.25 (referans medyanı 5.0; tahmini yükseltiyor, 0.77); `n_comps` 27.0 (referans medyanı 64.0; tahmini yükseltiyor, 0.54); `wobble_med_tb` 1.336 (referans medyanı 0.533; tahmini yükseltiyor, 0.49)
- **Harf biçimi**: `xh_over_pitch` 1.607 (referans medyanı 0.425; tahmini yükseltiyor, 1.02); `n_comps` 27.0 (referans medyanı 64.0; tahmini yükseltiyor, 0.83); `b1_slant_med` 6.045 (referans medyanı 18.9; tahmini yükseltiyor, 0.59)
- **Düzeltmeler / ek öğeler**: `junction_density` 0.115 (referans medyanı 0.146; tahmini düşürüyor, 0.35); `ink_overlap_proxy` 1.151 (referans medyanı 1.197; tahmini düşürüyor, 0.24); `largest_blob_rel_xh2` 0.122 (referans medyanı 0.522; tahmini düşürüyor, 0.16)

## 4. Dikkat çeken özellikler ve uzmanın inceleyebileceği noktalar

- (ölçüm) Satır aralığı geliştirme referansında düşük uçta (5. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Yazı boyutu (x-yüksekliği) geliştirme referansında yüksek uçta (100. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Yazı boyutu / satır aralığı geliştirme referansında yüksek uçta (100. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Boyut değişkenliği (satırlar arası) geliştirme referansında düşük uçta (3. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Bileşen boyutu dağılımı geliştirme referansında yüksek uçta (97. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Sol hizalama değişkenliği geliştirme referansında düşük uçta (1. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (ölçüm) Satırlar arası bölgedeki mürekkep geliştirme referansında yüksek uçta (99. yüzdelik); ölçümü ve görüntüyü birlikte inceleyin.
- (model tahmini) Sayfa düzeni için tahmin 4 (ölçek: 1 = very good layout (çok iyi düzen); 5 = very poor layout (çok kötü düzen)); modelin dış-CV başarısı orta düzeydedir.
- (model tahmini) Harf biçimi için tahmin 5 (ölçek: 1 = well formed letters (iyi biçimli harfler); 5 = poorly formed letters (kötü biçimli harfler)); modelin dış-CV başarısı orta düzeydedir.

## 5. Sınırlamalar

- Bu rapor DiaGraMo (Çekçe, tablet, 3.–4. sınıf; geliştirme verisinde 8,2–11,9 yaş) verisi üzerinde geliştirilmiş **deneysel** bir sistemin çıktısıdır; **gerçek el yazısı fotoğraflarında ve başka veri kümelerinde doğrulanmamıştır**.
- HLS tahminleri **uzman değerlendirmesi değildir**; insan derecelendirici puanlarını (1–5) taklit etmeye çalışan bir modelin çıktısıdır. Tanı, disgrafi sınıflaması, gelişim değerlendirmesi, okunabilirlik yargısı ya da risk skoru içermez.
- Modelin dış-CV başarısı orta düzeydedir (QWK ≈ 0,5–0,6) ve tek bir yazı için hata beklenir; tahmin sınıfı için verilen dağılım yalnız geliştirme verisindeki betimleyici bir göstergedir, güven yüzdesi değildir.
- Sonuçlar tablet render'ına aittir (kağıt, kalem, lekeler ve kamera etkileri yok). Fotoğraf ya da tarama girdisinde ölçüm ve tahmin doğruluğu bilinmiyor.
- Referans yüzdelikleri DiaGraMo geliştirme örneğinden (≈ 227 çocuk, 28 okul) hesaplanır; **yaş normu ya da sağlıklı akran normu değildir** ve popülasyonu temsil ettiği doğrulanmamıştır.
- 'tb' (tablet birimi): veri seti README'si birim belirtmiyor (muhtemelen mm; doğrulanmadı). Mutlak boyutlar yalnız ölçek bilindiğinde ve DiaGraMo ile aynı birimde yorumlanabilir.
- Katkıda bulunan özellikler modelin o özelliğe duyarlılığını gösterir; nedensel açıklama değildir. İşaretli ölçümler uzmanın bakacağı yerlerdir, hata ya da bozukluk işareti değildir.
- Derecelendiricilerin sayısı, kimliği ve güvenirliği veri setinde belirtilmemiştir; etiket gürültüsü bilinmiyor.

> Seçim ölçütü: en büyük yazı / satır aralığı oranı. Geliştirme kümesinden; model bu kayıt üzerinde eğitildi: bağımsız test performansı değildir.
