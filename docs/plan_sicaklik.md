# Plan: C2 ordinal modeli için sıcaklık ölçekleme (kalibrasyon) (TAMAMLANDI; sonuç `docs/sinif_duzeyi_sicaklik.md`)

Tarih: 2026-12-05. Kapsam: yalnız CPU, mevcut OOF olasılıkları (C2 ham, tohum 42 birincil; tohum 1 ve 2 dayanıklılık kontrolü). Yeni CNN eğitimi yok, test seti yok, duygu modeline dokunulmaz.
Kural aşağıdaki ölçütler **sonuçlar görülmeden önce** yazıldı (yazar beyanı; bu dosya sonuçlardan önce commit edilmedi, bkz. `docs/sinif_duzeyi_komsu.md` Kısıtlar).

## Yöntem
- **Ordinal yapıya uygun ölçekleme.** C2 yedi kümülatif eşik lojiti üretir: `P(y>k) = sigmoid(z_k)`, k = 1..7. Kayıtlı OOF dosyalarında lojitler yok, yalnız sınıf olasılıkları var; bu yüzden
  `P(y>k) = Σ_{j>k} p_j` hesaplanıp `z_k = logit(P(y>k))` geri kazanılır (uçlar [1e-7, 1−1e-7]'ye kırpılır; T = 1 ile orijinal olasılıkların yeniden üretildiği testle doğrulanır).
  Tek skaler sıcaklık: `z_k / T`, sonra sigmoid, monotonluk (cummin) ve fark alma (eğitimdeki `to_proba` ile aynı). Çok sınıflı softmax sıcaklığı **kullanılmaz** (ordinal yapıyı bozar).
- **T'nin öğrenilmesi:** held-out NLL'i en aza indirir (1 boyutlu, log T üzerinde sınırlı arama).
- **Sızıntı önlemi (çapraz-uydurma):** dış kat f için T yalnız diğer dört katın OOF olasılık ve etiketlerinden öğrenilir; kat f'nin etiketleri T'yi hiç etkilemez, sonra T kat f'ye uygulanır.
  Değerlendirme yalnız bu çapraz-uydurulmuş olasılıklarla yapılır. Kalan ince sızıntı: diğer katların OOF olasılıklarını üreten modeller kat f'nin görüntüleriyle eğitildi (kat f'nin etiketleriyle de); T tek parametre olduğu için etkisi ihmal edilebilir sayılır, belgede yine de belirtilir.
  Tüm OOF'a uydurulan tek T yalnız rapor sistemi için "dağıtım parametresi" olarak kaydedilir, değerlendirme tablosunda kullanılmaz.
- Tahmin kuralı değişmez: dağılım medyanı (MAE), argmax (doğruluk).

## "Gerçek iyileşme" ölçütü (önceden sabit)
Kalibrasyon yalnız hepsi sağlanırsa iyileşme sayılır:
1. Eşleştirilmiş şube-bootstrap (B = 1000, seed 42) ΔNLL, ΔECE10 ve ΔBrier için %95 GA üst sınırı < 0.
2. Sınıf tahmini bozulmaz: ΔMAE ≤ +0,01, Δ±1 ≥ −0,005 (nokta tahmini).
3. Her 5 dış katta NLL düşer (tutarlılık); tohum 1 ve 2'de de ΔNLL < 0.
4. Aşırı güvenin düzeldiği güvenilirlik diyagramında da görülür (yalnız betimsel).
Ölçütlerden biri sağlanmazsa sonuç "kanıtlanmadı / kısmi" olarak raporlanır, ölçüt gevşetilmez.

## Raporlanacaklar
ECE (10 eşit genişlikli kutu, en yüksek sınıf olasılığı), NLL, Brier (çok sınıflı), MAE, QWK, ±1 doğruluğu; öncesi/sonrası ve Δ (GA); kat bazında T ve NLL; seviye (ilk/orta) ayrımı;
güvenilirlik diyagramları (en yüksek olasılık; ve ordinal "±1 içinde" kütlesi); %80 merkezi aralık kapsaması ve genişliği; güven bantlarına göre gerçek ±1 doğruluğu (rapor önerisi için).

## Kapsam dışı
Yeni eğitim, test seti, rapor entegrasyonu (`report.py`'ye `sinif_tahmini` bağlama ayrı karar), duygu modeli.
