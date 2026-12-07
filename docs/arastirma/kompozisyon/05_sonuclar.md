# 05. Deney sonuçları (kendi ölçümlerimiz; literatür sayıları `02`'de)

**Durum (2026-12-07): yalnız geliştirme (dev) 15 çizim üzerinde ilk fizibilite koşuları. 35 değerlendirme çizimi açılmadı. İnsan anotasyonu yok → anotasyon gerektiren hiçbir metrik hesaplanmadı.**
Pilot çalışma; n = 15, tek koşu, tek istem sürümü (v2), tek seed (42), GA yok. Genellenemez; yalnız fizibilite ve hata türü göstergesi.

## 1. Anotasyon gerektirmeyen ölçümler (dev, n = 15)
| Yaklaşım | Model (revizyon) | Şema uyumu | JSON ayrıştı | Yasak sözcüklü çıktı | Süre/çizim (medyan; min–maks) | Tepe VRAM | Yükleme (süre; VRAM) |
|---|---|---|---|---|---|---|---|
| A | – (kural) | tanımsız (semantik yok) | – | – | ölçüm süresi ihmal edilebilir (CPU) | – | – |
| B1 | SmolVLM2-2.2B bf16 (`be92141c8d…`), istem v2 | **0 / 15** | 15 / 15 | 0 / 15 | 18,4 sn (6,9–20,9) | 5,06 GB | 25,7 sn; 4,49 GB |
| B2 | Qwen3-VL-4B nf4 (bnb nf4, bf16 hesap; `ebb281ec70b0…`), istem v2 | **8 / 15 (0,53)** | 15 / 15 | 0 / 15 | 30,2 sn (12,8–60,5) | 3,52 GB | 23,1 sn; 3,12 GB |
| C | B2 + ölçüm olguları istemde, istem v2 | **9 / 15 (0,60)** | 15 / 15 | 0 / 15 | 28,7 sn (12,2–46,3) | 3,59 GB | 23,0 sn; 3,12 GB |

Süre: ilk çizim ısınma sayılıp hariç. Koşul: RTX 4060 8 GB, torch 2.11.0+cu128, transformers 5.26.0, `do_sample=False`, `max_new_tokens=700`, `use_kernels=False`.
Not: diğer GPU işleri eş zamanlı yürütülmedi; GPU'da bu koşu dışında ≈1,2 GB (masaüstü) kullanım vardı.

## 2. B1 şema hatası türleri (çizim sayısı; bir çizimde birden çok tür olabilir)
renk listesi dört öğeyi aşıyor (sözlüğün tamamını yazmış): 8 · zorunlu alan eksik (çoğunlukla `region`): 11 · fazla/yanlış alan (alan adlarını bozma, düzleştirme): 7 · enum dışı değer (nesne kimliği yerine sayı): 3.
Yorum (hipotez, test edilmedi): küçük model, uzun kapalı sözlük + katı şemayı birlikte izleyemiyor; çözüm yolları (kısıtlı kod çözme, daha kısa şema, hata düzeltmeli tek yeniden deneme) ayrı protokol kararıdır; şema gevşetilerek "uyum" artırılmadı.
Şema uyumu eşiği (≥ 0,95) B1 için **sağlanmadı** (0/15); bu, protokol 04 §6 uyarınca B1'in bu istemle ileri etiketleme için aday olmadığı anlamına gelir (istem v2, 15 çizim, tek koşu).

B2 hata türleri (çizim sayısı): renk listesi > 4: 6 · enum dışı değer: 2 · fazla/yanlış alan: 1 · zorunlu alan eksik: 1. C'de yeni hata türü yok (şema ihlalleri aynı ailede: `cocuk`/`kedi` gibi alt tür değerinin yanlış alana yazılması, renk > 4).
Protokol eşikleri (04 §6, dev 15, tek koşu): şema uyumu ≥ 0,95 → B1, B2, C **sağlanmadı**; tepe VRAM ≤ 7 GB → sağlandı (5,06 / 3,52 / 3,59); medyan ≤ 30 sn → B1 18,4 sağlandı, B2 30,2 **sınırın hemen üstünde**, C 28,7 sağlandı; yasak içerik 0 → sağlandı. Halüsinasyon ve recall eşikleri anotasyon olmadan değerlendirilemez. **Sonuç: hiçbir yaklaşım henüz ileri etiketleme için aday değil**; B2/C'de şema uyumu istem/şema çalışmasıyla iyileştirilebilir mi sorusu açık (yeni istem sürümü = ayrı kayıt).

## 2b. Ölçüm tutarlılığı (insan referansı DEĞİL; `consistency.py`, dev 15)
VLM beyanlarının deterministik ölçümle (A) çelişki sayısı. Şema ihlali olan çıktılar da alan düzeyinde dahildir. Çelişki "yanlış" demek değildir (ölçüm soluk rengi kaçırabilir; kahverengi/gri/pembe karşılaştırma dışı).
| Yaklaşım | Bölge beyanı → ink olmayan bölge | Renk beyanı → pikselde desteği olmayan renk |
|---|---|---|
| B1 SmolVLM2 | 0 / 33 (0,0) | 37 / 56 (0,66) |
| B2 Qwen3-VL-4B | 6 / 109 (0,055) | 24 / 61 (0,39) |
| C (B2 + olgular) | 1 / 112 (0,009) | 9 / 53 (0,17) |
Dikkat: (i) C istemine bu renkler ve dolu bölgeler **verildi**; düşüş kısmen yapı gereğidir (model olguları kopyalayabilir), doğruluk kanıtı değildir. Gerçek katkı ancak insan referansıyla (T4) ve semantik doğrulukta nesne F1'in korunmasıyla ölçülür. (ii) B1'in düşük bölge çelişkisi, bölge beyanlarının azlığından (33; şemaya uymayan çıktılar) gelir. (iii) Renk çelişkisi oranı, modellerin 4'ten fazla renk yazma eğiliminden etkilenir.

## 3. İnsan referanslı sonuçlar (dev 15; tek anotatör; `evaluate.py`)
**Kapsam ve uyarılar (önce okuyun).** Referans: kullanıcının (a1) 15 geliştirme çizimi anotasyonu (46 kesin + 1 belirsiz nesne, 33 figür; 7 nesne serbest metinli `diger`). Tek anotatör: değerlendiriciler arası uyum (κ) **ölçülemez**. n = 15, güven aralıkları (çizim yeniden örnekleme, 2000 tekrar, seed 42) geniştir; bunlar **ön bulgu**dur, eşik kararı için değerlendirme kümesi (35, kapalı) gerekir. Anotatör yalnız belirgin nesneleri etiketledi; küçük ayrıntılar (pencere/kapı vb.) etiketlenmediyse model "halüsinasyon" sayılır: halüsinasyon oranı bu yüzden **üst sınır yönünde şişmiş** olabilir (aşağıdaki hata türlerine bakın). `diger` öğeleri kapalı sözlükle eşlenemediği için P/R dışındadır. Aşağıdaki satırlar şema uyumsuz çıktılar dahil, ayrıştırılabilen bütün çıktılar üzerindedir (B1: 15, B2: 15, C: 15); yalnız şema uyumlu alt küme ayrıca verilir.

| Metrik | B1 SmolVLM2 | B2 Qwen3-VL-4B | C hibrit |
|---|---|---|---|
| Çizim sayısı (ayrıştırılan) | 15 | 15 | 15 |
| Nesne precision (GA95) | 0,057 (0,00–0,25) | 0,422 (0,32–0,58) | 0,463 (0,37–0,60) |
| Nesne recall, kesin referans (GA95) | 0,051 (0,00–0,13) | 0,897 (0,75–1,00) | 0,974 (0,93–1,00) |
| Nesne F1 (mikro) | 0,054 | 0,574 | 0,628 |
| Halüsinasyon oranı (GA95) | 0,943 (0,75–1,00) | 0,470 (0,32–0,60) | 0,439 (0,29–0,58) |
| Fazla tekrar (kategori var, sayı aşıldı) | 0 | 9 | 8 |
| Atlama oranı | 0,949 | 0,103 | 0,026 |
| Sözlük dışı model kimliği (geçersiz öğe) | 9 | 3 | 5 |
| Bölge tam / komşu (eşleşen, `birden_cok_bolge` hariç) | 0/1 | 0,385 / 0,846 (n=26) | 0,586 / 0,828 (n=29) |
| Figür sayısı: model / referans / tür-eşleşen | 21 / 33 / 13 | 23 / 33 / 21 | 25 / 33 / 17 |
| Renk Jaccard ort. (GA95) | 0,073 (0,03–0,11) | 0,223 (0,15–0,31) | 0,310 (0,24–0,38) |
| Mekân doğru (ref. belirsiz olmayan 8) | 0/8 | 5/8 | 7/8 |
| Çevre ögeleri Jaccard ort. | 0,367 | 0,150 | 0,217 |

Yaklaşım A (kural) yalnız renk üretir: renk Jaccard ort. **0,391** (ton bölmesi; pembe/kahverengi/gri ayırt edilemez, bkz. 06 §3). Ortak alan (renk) sırası: A 0,391 > C 0,310 > B2 0,223 > B1 0,073 (hepsi n = 15, tek anotatör; A–C farkı için GA hesaplanmadı).

Yalnız şema uyumlu alt küme (katı): B2 n = 8: precision 0,583, recall 0,955, halüsinasyon 0,278; C n = 9: precision 0,404, recall 0,955, halüsinasyon 0,500; B1 alt küme boş. Alt kümeler küçük ve seçilmiş (uyumlu çıktılar) olduğundan genellenmez.

**Hata türleri (B2 / C, halüsinasyon sayısı; referansta kategorisi hiç olmayan öğeler).** Yazı 8 / 3, pencere-kapı 7 / 4, balon 4 / 5, yağmur-kar 4 / 4, bulut – / 7 (C), yol – / 3 (C), top-oyuncak 3 / 2, çiçek 3 / –. Pencere-kapı, yazı ve çim gibi küçük ayrıntılar anotatör ayrıntı düzeyine duyarlıdır; balon, yağmur-kar, top-oyuncak gibi öğelerin gerçek hata olma olasılığı daha yüksektir. Bunun ayrımı için çizim bazında insan incelemesi gerekir (yapılmadı). Atlananlar B2: ev-bina 1, ağaç 2, kalp 1; C: ev-bina 1.

**Eşik karşılaştırması (ön; dev 15, tek anotatör; ileri çalışma ölçütleri 04 §6).**
| Ölçüt | Eşik | B2 | C | Sonuç |
|---|---|---|---|---|
| Şema uyumu | ≥ 0,95 | 0,53 | 0,60 | sağlanmadı |
| Halüsinasyon | ≤ 0,20 | 0,47 | 0,44 | sağlanmadı (anotatör ayrıntı düzeyi şişirme yönünde olabilir) |
| Kesin-nesne recall | ≥ 0,50 | 0,90 | 0,97 | sağlandı |
| Yasak içerik | 0 | 0 | 0 | sağlandı |
| Tepe VRAM | ≤ 7 GB | 3,5 | 3,6 | sağlandı |
| Medyan süre | ≤ 30 sn | 30,2 | 28,7 | B2 sınırda aşıldı, C sağlandı |
Hiçbir yaklaşım bütün ölçütleri sağlamadı: protokol 04 §6 gereği **ileri etiketlemeye aday değil**; sonuç "bu yöntem klinik rapora girmez, yalnız araştırma notu" şeklinde yazılır. C > B hibrit katkısı (renk/yerleşim): renk Jaccard 0,310 vs 0,223, yerleşim tam eşleşme 0,586 vs 0,385; ancak GA'lar örtüşüyor ve C'ye ölçülen olgular istemde verildi (kısmen kopyalama), n = 15: **kanıtlanamadı**. Okuma önerisi: kesin-nesne recall yüksek (0,90–0,97) iken precision düşük; asıl sorun şema/sözlük disiplini ve fazlalık nesnelerdir.

## 3b. İstem v3 (dev 15; Qwen3-VL-4B nf4; v3 dev-15 hata analizinden türetildi: AYARLANMIŞ, bağımsız değil)
Değişiklik yalnız istem (şema aynı; 04 deney kaydında koşudan önce commit'lendi, `8885012`). Aynı model revizyonu, seed 42, tek koşu.
| | B v2 | B v3 | C v2 | C v3 |
|---|---|---|---|---|
| Şema uyumu | 8/15 | 12/15 | 9/15 | **14/15 (0,93)** |
| Sözlük dışı kimlik | 3 | 0 | 5 | 0 |
| Nesne precision | 0,422 | 0,433 | 0,463 | 0,463 |
| Nesne recall | 0,897 | 0,744 | 0,974 | 0,949 |
| Halüsinasyon oranı (GA95) | 0,470 (0,32–0,60) | 0,537 (0,27–0,71) | 0,439 (0,29–0,58) | 0,438 (0,23–0,62) |
| Model nesne sayısı | 83 | 67 | 82 | 80 |
| Figür (model; referans 33; tür-eşleşen) | 23; 21 | 12; 10 | 25; 17 | 13; 11 |
| Bölge tam / komşu | 0,385 / 0,846 | 0,318 / 0,773 | 0,586 / 0,828 | 0,500 / 0,821 |
| Renk Jaccard | 0,223 | 0,249 | 0,310 | 0,302 |
| Medyan sn / tepe VRAM | 30,2 / 3,52 | 22,0 / 3,68 | 28,7 / 3,59 | 21,6 / 3,73 |
| Piksel desteği olmayan renk beyanı | 24/61 | 16/51 | 9/53 | 7/51 |
Yorum: v3 şema uyumunu belirgin artırdı (C: 9 → 14; eşik 0,95'in hemen altında, 14/15 = 0,933) ve sözlük dışı kimlikleri sıfırladı, süreyi ~%25 kısalttı. **Halüsinasyon oranı değişmedi** (GA'lar tamamen örtüşüyor; eşik ≤ 0,20 hâlâ çok uzak). Bedeli: figür sayısı yarıya düştü (kural 1 figürleri kısıtlıyor/atlatıyor olabilir; 33 referans figürün 11–13'ü), B'de recall 0,90 → 0,74. Halüsinasyonun asıl kaynağının (balon, yağmur-kar, bulut gibi tür tahmini hataları ve anotatör ayrıntı düzeyi) istemle giderilemediği görülüyor. Eşiklerin hiçbiri tamamlanmadı: ileri etiketlemeye aday yok. Not: bu kıyas aynı 15 çizimde ve v3, bu çizimlerin hata analiziyle ayarlandı; v3'ün üstünlüğü yeni veride doğrulanmadı.

## 3c. Kısıtlı kod çözme (v3 istemi + şemaya zorlama; dev 15; Qwen3-VL-4B nf4)
`lm-format-enforcer` 0.11.3 çekirdeği, `OUTPUT_SCHEMA`'ya `prefix_allowed_tokens_fn` ile (koşudan önce commit'lendi, `779491f`). İstem, şema, seed, `max_new_tokens = 700` aynı; tek koşu.
| | B v3 | B v3 + kısıt | C v3 | C v3 + kısıt |
|---|---|---|---|---|
| Şema uyumu | 12/15 | 14/15 | 14/15 | **15/15** |
| Nesne precision / recall | 0,433 / 0,744 | 0,439 / 0,744 | 0,463 / 0,949 | 0,463 / 0,949 |
| Halüsinasyon oranı (GA95) | 0,537 (0,27–0,71) | 0,530 (0,27–0,71) | 0,438 (0,23–0,62) | 0,438 (0,23–0,62) |
| Figür (model; tür-eşleşen) | 12; 10 | 12; 12 | 13; 11 | 13; 13 |
| Renk Jaccard | 0,249 | 0,249 | 0,302 | 0,302 |
| Medyan sn / tepe VRAM | 22,0 / 3,68 | 23,6 / 3,68 | 21,6 / 3,73 | 23,4 / 3,73 |
Sonuç: kısıtlama beklendiği gibi **yalnız biçim güvencesi** verdi: C için şema uyumu 15/15 (≥ 0,95 eşiği sağlandı), içerik metrikleri (precision, recall, halüsinasyon, bölge, renk) pratikte aynı kaldı. B'de kalan 1 şema hatası (c27) bir uzunluk kesilmesi: kısıtlı üretim 700 belirteç sınırına kadar tekrarlı `unclear` girdisi yazdı, JSON kapanmadı (üretim sınırı artırılmadı: bu yeni bir yapılandırma olurdu). Kısıtlama süreyi ~1,5–1,8 sn artırdı (çizim başına); VRAM aynı. C + v3 + kısıt şimdi şema (1,00), yasak içerik (0), VRAM (3,7 GB), süre (~23 sn), kesin-nesne recall (0,95) ölçütlerini sağlıyor; **halüsinasyon ölçütünü (0,44 > 0,20) sağlamıyor**: 04 §6'ya göre ileri etiketlemeye aday değil. Halüsinasyonun anotatör ayrıntı düzeyinden ne kadarının geldiği çizim bazında incelenmedi. Aynı 15 çizimde, v3 ayarlanmış bir istem.

## 4. Ablation, hata analizi, hesaplama maliyeti
Ablation (A–B–C farkı, istem sürümleri) tek istem sürümüyle (v2) sınırlıdır; nesne düzeyi hata analizi yukarıda kategori sayımıyla verildi, çizim bazında inceleme yapılmadı. Hesaplama maliyeti: yukarıdaki tablo; B2/C eklenecek.
