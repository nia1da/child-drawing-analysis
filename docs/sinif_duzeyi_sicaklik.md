# Sınıf düzeyi: C2 ordinal modeli için sıcaklık ölçekleme

Tarih: 2026-12-05. Plan ve önceden yazılan ölçütler: `docs/plan_sicaklik.md`. Kod: `src/grade/calibrate.py` (`python -m src.grade.calibrate`), testler `tests/test_grade_level.py` (`TemperatureScalingTests`).
Çıktılar (git dışı, `data/ciktilar/sinif_duzeyi/`): `sonuc_T_*.csv`, `sicaklik_c2.json`, `guvenilirlik_c2.png`, `sicaklik_log.txt`. Yeni CNN eğitimi yok; test seti kullanılmadı; duygu modeli ve el yazısı worktree'sine dokunulmadı.

## 0. Önceki iş: komşu toleranslı deneylerin nihai değerlendirmesi (özet)
`docs/sinif_duzeyi_komsu.md`: 3 aday (Gauss yumuşatma σ 0,75 / 1,0 ve kare-CDF) × 5 kat, tohum 42, ön kayıtlı kural 2.2 değiştirilmeden uygulandı. ΔMAE +0,011 / −0,001 / +0,035; hiçbiri kuralı geçmedi (e2 ±1 koşulunu da bozdu).
≥ 3 sınıflık hata azalmadı (C2 %7,4; e1s100 %7,4; e2 %8,2). QWK üç adayda küçük ama anlamlı düştü. **Sonuç: iyileşme kanıtlanmadı, C2 ordinal CNN referans model olarak kalır.**
Gauss yumuşatma yalnız kalibrasyonu düzeltti (log-loss 2,11 → 1,68), sınıf tahminini değil; bu, bu belgedeki ayrı kalibrasyon çalışmasının gerekçesi oldu (yeniden eğitim yerine yalnız son işlem).

## 1. Yöntem
- C2, yedi kümülatif eşik lojiti üretir (`P(y>k) = sigmoid(z_k)`). Kayıtlı OOF dosyalarında lojit yok, yalnız olasılık var: `z_k = logit(Σ_{j>k} p_j)` geri kazanıldı
  (T = 1'de orijinal olasılıkları en çok 8e-8 farkla yeniden üretiyor; testle de doğrulanıyor).
- **Ordinal sıcaklık ölçekleme:** tek skaler T, `z_k / T`; sonra sigmoid, monotonluk (cummin), fark alma (eğitimdeki `cnn.to_proba` ile aynı). Çok sınıflı softmax sıcaklığı kullanılmadı.
  Eşik lojitlerinin işareti T ile değişmediği için **medyan tahmin sınıfı değişmez**: MAE, QWK ve ±1 doğruluğu tasarım gereği birebir aynı kalır. Kalibrasyon sınıf tahminini iyileştirmez, yalnız olasılıkları düzeltir.
- **Sızıntı önlemi:** dış kat f için T yalnız diğer dört katın OOF olasılık ve etiketlerinden (held-out NLL'i en aza indirerek) öğrenildi, sonra kat f'ye uygulandı. Kat f'nin etiketleri kendi T'sini hiç etkilemez (testle doğrulanıyor).
  Kalan ince sızıntı: diğer katların OOF olasılıklarını üreten modeller kat f'nin görüntüleriyle de eğitildi; tek parametre olduğu için etkisi küçük sayılır ama sıfır değildir.
  Tüm OOF'tan öğrenilen T (1,628) yalnız rapor için "dağıtım parametresi"dir, tablolarda kullanılmadı.

## 2. Sonuçlar (C2 ham, tohum 42, 9228 çizim, çapraz-uydurulmuş; GA: şube bazlı eşleştirilmiş bootstrap B = 1000)
| Ölçü | Önce | Sonra | Δ (GA) |
|---|---|---|---|
| ECE10 (en yüksek sınıf olasılığı) | 0,218 | 0,101 | −0,117 (−0,127; −0,108) |
| NLL | 2,111 | 1,951 | −0,161 (−0,193; −0,131) |
| Brier (çok sınıflı) | 0,862 | 0,808 | −0,054 (−0,062; −0,046) |
| MAE | 1,068 | 1,068 | 0 |
| QWK | 0,690 | 0,690 | 0 |
| ±1 doğruluğu | 0,733 | 0,733 | 0 |
| Ortalama en yüksek olasılık | 0,508 | 0,381 | (argmax doğruluğu önce 0,289, sonra 0,280: T argmax'ı değiştirebilir, medyanı değiştirmez; 0,291 medyan tabanlı doğruluktur) |

- Kat başına T: 1,63 / 1,65 / 1,58 / 1,65 / 1,63 (kararlı); her 5 katta NLL düştü.
- Tohum 1 ve 2 (kendi çapraz-uydurmaları): T 1,65 ve 1,62 (tohum 1 ve 2); ΔNLL −0,171 / −0,158, ΔECE −0,121 / −0,118, GA üst sınırları < 0; sınıf metrikleri değişmedi.
- Seviye (ilkokul / ortaokul): ECE 0,218 → 0,094 ve 0,219 → 0,109; NLL 2,07 → 1,91 ve 2,16 → 1,99. İki seviyede de benzer düzelme.
- **Güvenilirlik diyagramı** (`guvenilirlik_c2.png`): önce model her güven düzeyinde aşırı güvenli (örn. tahmin 0,6–0,8 iken gözlenen ≈ 0,31–0,33). Sonra eğri köşegene yaklaştı, ama en yüksek sınıf olasılığı için orta bölgede (öngörülen 0,35–0,75) gözlenen oran hâlâ 0,08 (0,35'te) ile 0,24 (0,74'te) arasında düşük; 0,5–0,75 aralığında 0,19–0,24 (örn. öngörülen 0,54 → gözlenen 0,35; 0,64 → 0,45; 0,74 → 0,50). Kalıntı aşırı güven küçümsenmemeli.

## 3. Ordinal güven: ±1 kütlesi ve %80 aralık (rapor için daha uygun ölçü)
Sınıf düzeyi sıralı bir ölçek olduğu için "tahminin ±1 sınıf içinde olma olasılığı" (`P(|y − medyan| ≤ 1)`) ve medyandan genişleyen **%80 merkezi aralık** doğal ölçülerdir.
| | Önce | Sonra |
|---|---|---|
| ±1 kütlesi ECE | 0,160 | 0,027 |
| Ortalama öngörülen ±1 kütlesi / gözlenen ±1 | 0,893 / 0,733 | 0,752 / 0,733 |
| %80 aralığın gerçek kapsaması | 0,669 | 0,835 |
| Ortalama aralık genişliği (sınıf) | 2,6 | 3,7 |

Kalibrasyondan sonra ±1 kütlesi gözlenen sıklıkla neredeyse örtüşüyor (ECE 0,027) ve %80 aralık ≈ %80 kapsıyor (0,835; aralık kütle ≥ 0,80 olana kadar genişlediği ve sınıflar ayrık olduğu için kapsama bir miktar nominalin üstünde çıkar, bu yüzden "muhafazakâr" diye okunmamalı). Bantlar da yalnız yaklaşık kalibre: yüksek bantta öngörülen 0,85 / gözlenen 0,80 (hâlâ ≈ 4 puan aşırı güven; bu bantta bile ±1 dışı oran %20). Karşılığı: aralıklar 8 sınıflık ölçekte ortalama 3,7 sınıf geniş; yani tahmin dürüst ama keskin değil.

## 4. "Gerçek iyileşme" değerlendirmesi (plan_sicaklik.md ölçütleri, sonuçlardan önce yazıldı)
1. NLL, ECE, Brier için GA üst sınırı < 0: **sağlandı**.
2. Sınıf tahmini bozulmadı (ΔMAE = 0, Δ±1 = 0): **sağlandı** (tasarım gereği).
3. 5 katta da NLL düştü; tohum 1 ve 2'de ΔNLL < 0: **sağlandı**.
4. Diyagramda aşırı güven düzeldi: **büyük ölçüde** (en yüksek olasılık için kalıntı aşırı güven var).

**Sonuç: olasılık kalibrasyonunda gerçek ve tutarlı iyileşme var; sınıf tahmin doğruluğunda iyileşme yok ve beklenmiyordu.** Kalibrasyon modeli daha isabetli yapmaz, olasılıklarını daha dürüst yapar.
Karşılaştırma: komşu deneyin e1s100 adayı eğitimle çok daha iyi kalibrasyon verdi (NLL 1,68, ECE 0,044; sıcaklıkla 1,95 ve 0,101) ama QWK'si düştü (−0,009, GA 0'ın altında) ve eğitim gerektirir; sıcaklık ölçekleme ise sınıf tahminini hiç değiştirmediği için C2'yi korurken olasılıkları düzeltir. Sınırlar: (i) tek skaler T en yüksek sınıf olasılığı ECE'sini sıfırlamaz (0,101); bu yüzden raporda sınıf olasılıkları tek tek gösterilmemeli; (ii) lojitler olasılıklardan geri kazanıldı (kırpma 1e-7);
(iii) birincil sonuç tek tohum, diğer iki tohum nokta tahminiyle tutarlı; (iv) T, OOF katlarında (%80 veriyle eğitilmiş modeller) öğrenildi, tüm veriyle eğitilecek nihai bir modelde farklı çıkabilir ve tohumların olasılık ortalaması (topluluk) ayrıca kalibre edilmelidir;
(v) güven bantları ve eşikleri keşifsel, aynı OOF üzerinde görüldü; yeni verideki (test) davranış sınanmadı.

## 5. Rapor sisteminde düşük güvenli tahmin önerisi (öneri; `report.py` entegrasyonu ayrı karar)
Tek bir sınıf ve yüzde göstermek yerine **aralık ve güven bandı** gösterilir; "⚠" ve gelişimsel gerilik dili kullanılmaz (CLAUDE.md betimleyici dil ilkesi).
- **Gösterim:** "Çizimin özellikleri tipik olarak 3. sınıf çizimlerine benziyor (%80 aralık: 2–4. sınıf)." Tek sınıf adı medyandır; aralık her zaman yanında. Sınıf başına olasılık tablosu gösterilmez (en yüksek olasılık hâlâ kalibre değil).
- **Güven bandı (kalibre ±1 kütlesine göre; eşikler keşifsel):**

| Bant | Ölçüt | Çizimlerin payı | Öngörülen / gözlenen ±1 | Ortalama hata (sınıf) | ≥ 3 sınıf hata |
|---|---|---|---|---|---|
| Yüksek | ≥ 0,80 | %33,6 | 0,85 / 0,80 | 0,93 | %4,4 |
| Orta | 0,60–0,80 | %59,1 | 0,73 / 0,72 | 1,10 | %8,0 |
| Düşük | < 0,60 | %7,3 | 0,54 / 0,56 | 1,42 | %16,2 |

- **Düşük bantta:** tahmin sınıfı küçük puntoyla, aralık öne çıkarılarak: "Bu çizim için sınıf düzeyi tahmininin güvenilirliği düşük; aralık geniş." (bant adları çocuğa değil tahminin güvenine aittir; yorum yönlendirmesi yapılmaz) Satır gizlenmez (uzman bilgisini saklamayız) ama normlarla karşılaştırma (yüzdelik) bölümlerinden ayrı, "yardımcı bilgi" başlığı altında kalır.
- **Her bantta sabit not:** tahmin akranlardan öğrenilmiş bir benzerlik ölçüsüdür, çocuğun gelişim yaşı değildir; aynı çocuğun iki çizimi arasındaki farklar bu aralıktan küçük olabilir.
- **JSON:** `sinif_tahmini` altında `medyan`, `aralik_80`, `pm1_kutlesi`, `guven_bandi`, `sicaklik` (kullanılan T) ve `kalibrasyon_surumu` alanları; sınıf olasılıkları JSON'da kalır ama metin rapora girmez.
- Uygulamadan önce: tüm veriyle eğitilecek nihai modelde T yeniden öğrenilmeli; bant eşikleri (0,60 / 0,80) bu OOF'ta görüldüğü için bağımsız veride (örn. test, tek seferlik) kontrol edilmeli; Aşama 8 klinisyen turunda "aralık" ve "band" metninin anlaşılıp anlaşılmadığı sorulmalı.
