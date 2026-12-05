# Sınıf düzeyi: nihai araştırma modeli (C2 ham, sıcaklık ölçekli) ve tek seferlik çöküş kontrolü

Tarih: 2026-12-05. Protokol (test görülmeden önce sabitlendi): `docs/plan_nihai_model.md` v2; yapılandırma `docs/final_model/final_config.json` (commit f94f89e, eğitimden önce push'landı); manifest `docs/final_model/final_manifest.json`; test sonucu `docs/final_model/test_once_result.json`.
Kod: `src/grade/final.py`, testler `tests/test_grade_final.py`. "Araştırma modeli": klinik karar aracı değil; yalnız betimleyici yardımcı bilgi.

## 1. Seçim ve nihai model
- Seçim kuralı 2.2 sonuçları: C2 > C1 (geçti); D1a ve komşu toleranslı adaylar (e1s075, e1s100, e2) kuralı geçmedi → **C2 ham, tek model** (`sinif_duzeyi_seed.md`, `sinif_duzeyi_komsu.md`). Komşu deneylerin nihai seçime etkisi: seçim değişmedi; baş/kayıp araması kapandı. Gauss yumuşatmanın kalibrasyon üstünlüğü kısmen sonradan sıcaklık ölçeklemeyle alındı.
- **Eğitim:** convnext_tiny 320 px, tohum 42, 9 228 çizim (train + val), 6. epoch (seçim yok), AdamW 1e-4, batch 16 × 2, fp16. Süre 8,8 dk, VRAM 2,47 GB. 6. epoch eğitim kaybı 0,139 (OOF koşularında 0,126–0,148); NaN yok. Checkpoint SHA-256 `3b91d1903c7d91e88382f0aef7f0483fecc9c4350b7e8ee55954b4d5035569c5` (yerel, git dışı: `data/ciktilar/sinif_duzeyi/final/sinif_c2_ham_s42_full.pt`; **yedek (2026-12-05, kullanıcı izniyle):** yalnız checkpoint ve manifest, özel Drive model arşivine (`bitirme/sinif_c2_ham_s42_full.pt`, `bitirme/sinif_c2_ham_s42_full_manifest.json`) kopyalandı; iki dosyanın SHA-256'sı kaynakla birebir aynı (manifest `a7f11a86…3254`), veri seti ve öğrenci bazlı çıktı aktarılmadı).
- **Kalibrasyon:** ordinal sıcaklık ölçekleme, T = 1,6282389 (OOF tohum 42'den; nihai modelin kendi eğitim verisinden ve test setinden öğrenilmedi).
- **Eşdeğerlik denetimi (test dışı, havuzdan 200 çizim):** eğitim yolu ile rapor yolu aynı cihazda en çok 5,2e-4 fark, medyan sınıf %100 aynı (geçti). Bilgi: CPU fp32, GPU fp16'dan en çok 0,031 fark ve medyan sınıfta %0,6 ayrışıyor (n=500 ölçümü; eğitim görüntülerinde); `predict_grade` varsayılanı bu yüzden `device="auto"` (GPU varsa GPU).
- **Ölçülmemiş olan:** bu checkpoint için bağımsız performans/kalibrasyon ölçümü yoktur; OOF sonuçları tarife aittir ve seçim yanlılığı taşır. T'nin %80 → %100 veriye aktarımı varsayımdır (aşağıda test, iyimser bir kontrol sağlar).

## 2. Tek seferlik test kontrolü (BAĞIMSIZ GENELLEME TESTİ DEĞİL)
Resmi test (1 632 çizim) şubelerinin %98,7'si train'de de var; sonuç iyimserdir. Yalnız kaba pipeline hatası aranır. Kilitler: temiz çalışma ağacı, commit'li plan/config/manifest, eşdeğerlik geçmiş, çıktı yok, `kararlar.md`'de kullanım kaydı yok. Test CSV SHA-256: `51325a84d112db5340f1ff0e586feb56efea0e0714a7ef114d633e4fdd28b8e6`.

| Ölçü | Test (GA: şube bootstrap) | Geliştirme OOF (ortalama / en kötü kat) | Eşik (en kötü kat) |
|---|---|---|---|
| MAE | 1,036 (0,981–1,092) | 1,072 / 1,164 | ≤ 1,164 ✔ |
| QWK | 0,713 (0,675–0,745) | 0,680 / 0,625 | ≥ 0,625 ✔ |
| ±1 | 0,751 (0,727–0,776) | 0,731 / 0,696 | ≥ 0,696 ✔ |
| ≥ 3 sınıf hata | 0,079 (0,064–0,095) | 0,075 / 0,092 | ≤ 0,092 ✔ |
| MAE ilkokul / ortaokul | 0,993 / 1,078 | — / — | ≤ 1,080 / ≤ 1,220 ✔ |
| ±2, tam doğruluk | 0,921, 0,314 | | |

**Hüküm (önceden sabit): "kaba pipeline hatası saptanmadı"**; eşik ihlali yok, tolerans dışı yok, "dikkat" işareti yok. Bu hüküm genelleme, kalibrasyon ya da klinik kullanım kanıtı **değildir**; test iyimser olduğu için test MAE'sinin OOF'tan biraz iyi çıkması beklenen bir şeydir (şube sızıntısı).
Sınıf başına MAE: 1: 1,17; 2: 0,99; 3: 0,98; 4: 0,92; 5: 0,86; 6: 0,89; 7: 1,27; 8: 1,63 (uçlarda büyük: ordinal modelin ortaya çekilmesi).

**Kalibrasyon aktarımı (betimsel, hükme girmedi):** T uygulandıktan sonra öngörülen ±1 kütlesi 0,767, gözlenen 0,751 (boşluk +0,016; eşik 0,08: "makul"). T öncesi 0,902 / 0,751 (boşluk 0,151). ECE10 0,181 → 0,045, NLL 1,918 → 1,772, Brier 0,811 → 0,763; %80 aralık kapsaması 0,697 → 0,848, ortalama genişlik 2,5 → 3,6 sınıf.
Bantlar (±1 kütlesi): düşük (< 0,60) %5,6 çizim, gözlenen ±1 0,54; orta %54,3, 0,71; yüksek (≥ 0,80) %40,1, 0,83. Yani T, %100 veriyle eğitilmiş modele makul biçimde aktarıldı gibi görünüyor, ama test şube sızıntısıyla iyimser olduğundan bu **sınırlı bir kanıttır**; T test etiketlerinden öğrenilmedi ve öğrenilmeyecek.

## 3. Sınırlamalar ve kullanım
- Rapor kullanımı (rapora isteğe bağlı entegre edildi, 2026-12-05): `predict_grade(image_path) -> GradePrediction | GradeUnavailable`, `to_json`, `to_text` (`src/grade/final.py`). Kayıtlı sınıfı bilmez ve almaz; kayıtlı sınıfla fark hesaplanmaz/işaretlenmez/yan yana basılmaz; akran normları yalnız kayıtlı sınıfa göre; yasak sözcük taraması testlidir. `report.py`: `sinif_tahmini` isteğe bağlı olarak eklendi (`docs/olcumler.md`); tahmin ve akran yüzdelikleri notu düzeltildi (`docs/kararlar.md` 2026-12-05).
- Bilinen sınırlar: normlar sınıfa göre → döngüsel doğrulama riski; P-şube protokolü okul yanlılığı riski; seviye içi ayrım zayıf; aralık ortalama 3,6–3,7 sınıf geniş; model KIDO okul taramalarıyla eğitildi, başka kaynaklı görüntüler dağılım dışı (bant bunu yakalamaz); ham girdi çizim dışı izlere kısmen yaslanıyor olabilir (nötr girdide MAE 0,13 kötü).
- Test seti bir daha sınıf düzeyi için kullanılmaz (`docs/kararlar.md` kilit işareti).
