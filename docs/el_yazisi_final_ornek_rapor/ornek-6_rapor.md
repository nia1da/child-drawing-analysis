# El yazısı analiz raporu (ornek-6) (DiaGraMo üzerinde geliştirilmiş deneysel sistem)

Görüntü: `ornek-6` · görev: kopya · boyut: 1291x238 px · ölçek: kullanıcı belirtti (doğrulanmadı) · ön işleme: eşik128 (iki seviyeli görüntü; eğitim render'ıyla aynı)
Kalite durumu: **uyarı**

- ⚠ 3'ten az satır: satır tabanlı ölçümler güvenilir değildir.
- ⚠ Ölçeksiz kol (S2sB) kullanıldı: görüntü tablet tuvali değil; kenar boşluğu/mutlak boyut özellikleri modelde yok.

## 1. Genel değerlendirme (betimleyici)

Görüntü, kopya görevi olarak işlendi (1291x238 px; ölçek: kullanıcı belirtti (doğrulanmadı)). 2 satır bölütlendi; satır aralığı 10.5 tb. Model, HLS puanlarını (1–5; yüksek puan ölçeğin 'kötü' ucuna denk gelir, ara değerler tanımsızdır) şöyle tahmin etti: Sayfa düzeni: 3; Harf biçimi: 4; Düzeltmeler / ek öğeler: 4. Bunlar uzman değerlendirmesi değildir. Ölçümlerin hiçbiri referansta uç bölgede (≤ %5 / ≥ %95) değil. Kalite uyarıları var; ölçümler dikkatle yorumlanmalı. Bu çıktı betimleyicidir; yorum ve değerlendirme uzmana aittir.

## 2. Doğrudan ölçümler (görüntüden hesaplanan)

Bu bölümdeki değerler modelden bağımsız, görüntüden hesaplanır. Yüzdelik: DiaGraMo geliştirme örneğinde aynı görevdeki yazılara göre konum (yaş normu ya da sağlıklı akran normu **değildir**).

| Ölçüm | Değer | Referans yüzdeliği | Doğrulama | Not |
|---|---|---|---|---|
| Satır sayısı | 2 adet | - | koordinatlarla karşılaştırıldı (aynı sayı %88, ±1 %94) |  |
| Satır aralığı | 10.5 tb | - | koordinatlarla karşılaştırıldı (ortalama mutlak fark ≈ 0,4 tb) |  |
| Yazı boyutu (x-yüksekliği) | 4.75 tb | - | koordinatla doğrulanmadı |  |
| Yazı boyutu / satır aralığı | 0.452 oran | 53. | koordinatla doğrulanmadı |  |
| Boyut değişkenliği (satırlar arası) | 0.105 CV | 58. | koordinatla doğrulanmadı |  |
| Bileşen boyutu dağılımı | 2.815 IQR/medyan | 78. | koordinatla doğrulanmadı |  |
| Satır eğimi (mutlak) | 0.085 derece | 46. | koordinatla doğrulanmadı |  |
| Taban çizgisi dalgalanması / x-yüksekliği | 0.109 oran | 48. | koordinatla doğrulanmadı |  |
| Sol hizalama değişkenliği | 0.707 oran | 87. | koordinatla doğrulanmadı |  |
| Bileşenler arası boşluk (ortanca) | 0.947 oran | 56. | koordinatla doğrulanmadı |  |
| Kesişim/düğüm yoğunluğu | 0.149 oran | 59. | koordinatla doğrulanmadı |  |
| Kalın (üst üste binmiş) mürekkep payı | 0.027 oran | 50. | koordinatla doğrulanmadı |  |
| Satırlar arası bölgedeki mürekkep | 0.165 oran | 79. | koordinatla doğrulanmadı |  |
| Toplam çizgi uzunluğu (iskelet) | 1662.75 tb | - | koordinat yoluna göre sistematik kısa (medyan oran ≈ 0,67): yalnız göreli kullanın |  |

Ölçümlerin anlamı: **Satır sayısı**: Bölütlenen yazı satırı sayısı (kural çizgisi yok; yaklaşık); **Satır aralığı**: Ardışık satırların taban çizgileri arası mesafe (ortanca); **Yazı boyutu (x-yüksekliği)**: Satırların yoğun mürekkep bandının yüksekliği (ortanca); **Yazı boyutu / satır aralığı**: Yazının satır aralığına göre büyüklüğü; **Boyut değişkenliği (satırlar arası)**: Satır başına x-yüksekliğinin değişim katsayısı; **Bileşen boyutu dağılımı**: Bağlı bileşen yüksekliklerinin yayılımı; **Satır eğimi (mutlak)**: Satır taban çizgisi eğiminin ortanca mutlak değeri; **Taban çizgisi dalgalanması / x-yüksekliği**: Satır içi taban kenarı sapması, boyuta göre; **Sol hizalama değişkenliği**: Satır başlangıçlarının dağılımı, x-yüksekliğine göre; **Bileşenler arası boşluk (ortanca)**: Bileşenler arası yatay boşluk (bitişik yazıda kelime/harf ayrımı güvenilir değil); **Kesişim/düğüm yoğunluğu**: İskelet düğüm pikselleri / iskelet uzunluğu (çizgi kesişimleri, örtüşmeler); **Kalın (üst üste binmiş) mürekkep payı**: Kalem kalınlığına göreli kalın mürekkep payı (karalama/üzeri çizme ile ilişkili görsel özellik); **Satırlar arası bölgedeki mürekkep**: Komşu satırlara taşan/örtüşen yazı payı; **Toplam çizgi uzunluğu (iskelet)**: Görüntüdeki mürekkep yolunun iskelet uzunluğu.

## 3. HLS model tahminleri (**uzman değerlendirmesi değildir**)

Model: S2sB (final-1). Tahminler geometrik ölçümlerden (üstte) ayrıdır: model bu ölçümleri ve başka özellikleri kullanarak HLS puanlarını taklit etmeye çalışır.

HLS (Handwriting Legibility Scale) puanları veri setinde insan derecelendiricilerin 1–5 yargısıdır; kod kitabı yalnız uç değerleri tanımlar (ara değerler tanımsızdır). Okunabilirlik ve çaba maddeleri bu sistemde tahmin edilmez.

| HLS maddesi | Tahmin (1–5) | Ölçek: 1 = … / 5 = … | Dış-CV (QWK / MAE / ±1 doğru) |
|---|---|---|---|
| Sayfa düzeni (HLS madde c (page_layout)) | **3** | 1 = very good layout (çok iyi düzen) / 5 = very poor layout (çok kötü düzen) | 0.54 / 0.478 / 0.956 (n = 1341) |
| Harf biçimi (HLS madde d (letter_formation)) | **4** | 1 = well formed letters (iyi biçimli harfler) / 5 = poorly formed letters (kötü biçimli harfler) | 0.606 / 0.557 / 0.947 (n = 1341) |
| Düzeltmeler / ek öğeler (HLS madde e (alterations)) | **4** | 1 = no additional elements (ek öğe yok) / 5 = additional elements in most words (çoğu kelimede ek öğe) | 0.458 / 0.721 / 0.892 (n = 1341) |

Tahmin sınıfı için dış-CV'de gerçek puanların dağılımı (betimleyici; güven yüzdesi **değildir**; yalnız tablet render'ında geliştirme verisi):

- Sayfa düzeni, tahmin 3: puan 1: %0, puan 2: %28, puan 3: %52, puan 4: %15, puan 5: %4
- Harf biçimi, tahmin 4: puan 1: %0, puan 2: %4, puan 3: %28, puan 4: %49, puan 5: %19
- Düzeltmeler / ek öğeler, tahmin 4: puan 1: %0, puan 2: %14, puan 3: %34, puan 4: %24, puan 5: %28

Tahmine katkıda bulunan özellikler (model duyarlılığı; nedensel değil):

- **Sayfa düzeni**: `n_lines` 2.0 (referans medyanı 5.0; tahmini düşürüyor, 0.28); `n_comps` 42.0 (referans medyanı 64.0; tahmini yükseltiyor, 0.20); `right_edge_sd_over_width` 0.002 (referans medyanı 0.11; tahmini yükseltiyor, 0.07)
- **Harf biçimi**: `b1_slant_med` 7.07 (referans medyanı 18.9; tahmini yükseltiyor, 0.22); `n_comps` 42.0 (referans medyanı 64.0; tahmini yükseltiyor, 0.21); `n_lines` 2.0 (referans medyanı 5.0; tahmini yükseltiyor, 0.16)
- **Düzeltmeler / ek öğeler**: `b1_slant_med` 7.07 (referans medyanı 18.9; tahmini yükseltiyor, 0.19); `n_comps` 42.0 (referans medyanı 64.0; tahmini düşürüyor, 0.12); `b1_vert_share` 0.793 (referans medyanı 0.627; tahmini düşürüyor, 0.10)

## 4. Dikkat çeken özellikler ve uzmanın inceleyebileceği noktalar

- (model tahmini) Harf biçimi için tahmin 4 (ölçek: 1 = well formed letters (iyi biçimli harfler); 5 = poorly formed letters (kötü biçimli harfler)); modelin dış-CV başarısı orta düzeydedir.
- (model tahmini) Düzeltmeler / ek öğeler için tahmin 4 (ölçek: 1 = no additional elements (ek öğe yok); 5 = additional elements in most words (çoğu kelimede ek öğe)); modelin dış-CV başarısı orta düzeydedir.

## 5. Sınırlamalar

- Bu rapor DiaGraMo (Çekçe, tablet, 3.–4. sınıf; geliştirme verisinde 8,2–11,9 yaş) verisi üzerinde geliştirilmiş **deneysel** bir sistemin çıktısıdır; **gerçek el yazısı fotoğraflarında ve başka veri kümelerinde doğrulanmamıştır**.
- HLS tahminleri **uzman değerlendirmesi değildir**; insan derecelendirici puanlarını (1–5) taklit etmeye çalışan bir modelin çıktısıdır. Tanı, disgrafi sınıflaması, gelişim değerlendirmesi, okunabilirlik yargısı ya da risk skoru içermez.
- Modelin dış-CV başarısı orta düzeydedir (QWK ≈ 0,5–0,6) ve tek bir yazı için hata beklenir; tahmin sınıfı için verilen dağılım yalnız geliştirme verisindeki betimleyici bir göstergedir, güven yüzdesi değildir.
- Sonuçlar tablet render'ına aittir (kağıt, kalem, lekeler ve kamera etkileri yok). Fotoğraf ya da tarama girdisinde ölçüm ve tahmin doğruluğu bilinmiyor.
- Referans yüzdelikleri DiaGraMo geliştirme örneğinden (≈ 227 çocuk, 28 okul) hesaplanır; **yaş normu ya da sağlıklı akran normu değildir** ve popülasyonu temsil ettiği doğrulanmamıştır.
- 'tb' (tablet birimi): veri seti README'si birim belirtmiyor (muhtemelen mm; doğrulanmadı). Mutlak boyutlar yalnız ölçek bilindiğinde ve DiaGraMo ile aynı birimde yorumlanabilir.
- Katkıda bulunan özellikler modelin o özelliğe duyarlılığını gösterir; nedensel açıklama değildir. İşaretli ölçümler uzmanın bakacağı yerlerdir, hata ya da bozukluk işareti değildir.
- Derecelendiricilerin sayısı, kimliği ve güvenirliği veri setinde belirtilmemiştir; etiket gürültüsü bilinmiyor.

> Seçim ölçütü: kırpılmış render + kullanıcı ölçeği (ölçeksiz kol yolu gösterimi). Geliştirme kümesinden; model bu kayıt üzerinde eğitildi: bağımsız test performansı değildir.
