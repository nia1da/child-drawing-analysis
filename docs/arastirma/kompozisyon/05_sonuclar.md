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

## 3. Hesaplanmayanlar (neden)
Halüsinasyon oranı, nesne kapsama (recall), atlama, nesne P/R/F1, renk ve yerleşim doğruluğu, isabetli kaçınma: **insan anotasyonu bekleniyor** (15 dev çizimi, kullanıcı). Değerlendiriciler arası uyum (κ): ikinci anotatör yok → ölçülemez.
Öğe sayıları (B1 ortalama 5,75 nesne/çizim; `unclear` 1,0/çizim) doğruluk değil, yalnız çıktı hacmidir.

## 4. Ablation, hata analizi, hesaplama maliyeti
Ablation (A–B–C farkı, istem sürümleri), nesne düzeyi hata analizi: anotasyon sonrası. Hesaplama maliyeti: yukarıdaki tablo; B2/C eklenecek.
