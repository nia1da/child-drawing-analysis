# 05. Deney sonuçları (kendi ölçümlerimiz; literatür sayıları `02`'de)

**Durum (2026-12-07): yalnız geliştirme (dev) 15 çizim üzerinde ilk fizibilite koşuları. 35 değerlendirme çizimi açılmadı. İnsan anotasyonu yok → anotasyon gerektiren hiçbir metrik hesaplanmadı.**
Pilot çalışma; n = 15, tek koşu, tek istem sürümü (v2), tek seed (42), GA yok. Genellenemez; yalnız fizibilite ve hata türü göstergesi.

## 1. Anotasyon gerektirmeyen ölçümler (dev, n = 15)
| Yaklaşım | Model (revizyon) | Şema uyumu | JSON ayrıştı | Yasak sözcüklü çıktı | Süre/çizim (medyan; min–maks) | Tepe VRAM | Yükleme (süre; VRAM) |
|---|---|---|---|---|---|---|---|
| A | – (kural) | tanımsız (semantik yok) | – | – | ölçüm süresi ihmal edilebilir (CPU) | – | – |
| B1 | SmolVLM2-2.2B bf16 (`be92141c8d…`), istem v2 | **0 / 15** | 15 / 15 | 0 / 15 | 18,4 sn (6,9–20,9) | 5,06 GB | 25,7 sn; 4,49 GB |
| B2 | Qwen3-VL-4B nf4 | henüz koşulmadı | | | | | |
| C | (B2 ile) | henüz koşulmadı | | | | | |

Süre: ilk çizim ısınma sayılıp hariç. Koşul: RTX 4060 8 GB, torch 2.11.0+cu128, transformers 5.26.0, `do_sample=False`, `max_new_tokens=700`, `use_kernels=False`.
Not: diğer GPU işleri eş zamanlı yürütülmedi; GPU'da bu koşu dışında ≈1,2 GB (masaüstü) kullanım vardı.

## 2. B1 şema hatası türleri (çizim sayısı; bir çizimde birden çok tür olabilir)
renk listesi dört öğeyi aşıyor (sözlüğün tamamını yazmış): 8 · zorunlu alan eksik (çoğunlukla `region`): 11 · fazla/yanlış alan (alan adlarını bozma, düzleştirme): 7 · enum dışı değer (nesne kimliği yerine sayı): 3.
Yorum (hipotez, test edilmedi): küçük model, uzun kapalı sözlük + katı şemayı birlikte izleyemiyor; çözüm yolları (kısıtlı kod çözme, daha kısa şema, hata düzeltmeli tek yeniden deneme) ayrı protokol kararıdır; şema gevşetilerek "uyum" artırılmadı.
Şema uyumu eşiği (≥ 0,95) B1 için **sağlanmadı** (0/15); bu, protokol 04 §6 uyarınca B1'in bu istemle ileri etiketleme için aday olmadığı anlamına gelir (istem v2, 15 çizim, tek koşu).

## 3. Hesaplanmayanlar (neden)
Halüsinasyon oranı, nesne kapsama (recall), atlama, nesne P/R/F1, renk ve yerleşim doğruluğu, isabetli kaçınma: **insan anotasyonu bekleniyor** (15 dev çizimi, kullanıcı). Değerlendiriciler arası uyum (κ): ikinci anotatör yok → ölçülemez.
Öğe sayıları (B1 ortalama 5,75 nesne/çizim; `unclear` 1,0/çizim) doğruluk değil, yalnız çıktı hacmidir.

## 4. Ablation, hata analizi, hesaplama maliyeti
Ablation (A–B–C farkı, istem sürümleri), nesne düzeyi hata analizi: anotasyon sonrası. Hesaplama maliyeti: yukarıdaki tablo; B2/C eklenecek.
