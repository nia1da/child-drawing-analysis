# Doğrulama: Sınıf düzeyi tahmini, Aşama D1 (soft voting)

Tarih: 2026-12-02. Sonuç: **GEÇTİ** (yalnız küçük belge düzeltmeleri önerilir; sonuçları etkilemiyor).

## Kontrol listesi
1. **Yeni eğitim yok, test yok: geçti.** `oof_cnn` 40 dosya = 20 koşu (csv+json); en son değişiklik 2026-12-02 11:51, D1 çıktıları 13:58–14:00. Yeni `.pt/.pth` yok. `ensemble.py` ve `neutral_grid.py` yalnız `load_pool` kullanıyor (train+val, test elenir; pool 9228 satır, bolum = train/val). `deneyler.csv` değişmedi (2026-10-19).
2. **Adaylar plan bölüm 9'daki gibi: geçti.** D1a = C1+C2, D1b = C1+C2+B ordinal HGB, eşit ağırlık, ham/nötr ayrı. B olasılığı yalnız `ordinal_hgb__sube__s42.csv` p1..p8; `hgb_regresyon` yalnız tahmin olarak tabloda, olasılığa çevrilmemiş.
3. **Olasılık uyumu: geçti.** Satır toplamı sapması ≤ 1,6e-7, min olasılık ≥ 0. B OOF dosyasının `dosya` ve `sinif` sütunları `pool` sırasıyla bağımsız doğrulandı (birebir aynı, 9228). CNN OOF'lar `.loc[pool.dosya]` ile hizalanıyor (dosya kümesi eşit ve benzersiz). Not: `load_b_proba(pool)` içinde `pool` kullanılmıyor ve B için hizalama assert'i yok. Bugün doğru, ama ileride B dosyası yeniden üretilirse sessizce kayabilir (öneri: assert ekle).
4. **Belge sayıları CSV'lerle: geçti.** Birincil, farklar, olasılık uyumu, hata dağılımı ve seviye-medyan fark tabloları birebir (yuvarlama dahil) eşleşiyor. Tek yuvarlama sapması: C2 nötr seviyeli fark alt sınırı CSV'de −0,0395, belgede −0,040 (doğrusu −0,039). Bağımsız yeniden hesap (OOF'tan, sklearn QWK, kendi bootstrap döngüm, şube bazlı, seed 42, B=1000, 485 şube):
   - C2 ham: MAE 1,0675, QWK 0,6898, ±1 0,7334, ±2 0,9264, tam 0,2911 (belge ile aynı).
   - D1a ham − C2 ham ΔMAE = −0,00444, GA (−0,01543; +0,00677): `paired_bootstrap` ve kendi döngüm aynı.
   - Seviyeli MAE farkı C2 ham − seviyeyi bilen medyan = −0,02146, GA (−0,07582; +0,03819); seviyeli MAE 0,8034 vs 0,8249: belgedeki −0,0215 (−0,0758/+0,0382) doğru.
5. **Kural 2.2 uygulaması: geçti.** (1) GA üst < 0, ΔMAE ≤ −0,03, ±1 düşüşü ≤ 0,005 doğru hesaplanmış (D1b ham Δ±1 −0,00498: sınırda geçiyor, belge "sınırda" diyor). (2) ve (3) değerlendirilmemiş, "ön sonuç" denmiş. D1a nötr (−0,023, GA 0'ı içermiyor) "anlamlı üstünlük" sayılmamış, eşik altı ve tek seed notu var. Aşırı iddia yok.
6. **Açıklamalar: büyük ölçüde doğru.** C2 kümülatif BCE hedefi `loss_for` ile uyumlu (`y > k`, k=1..7, 7 lojit, ortalama BCE); "d sınıf hata ≈ d eşik ihlali" doğru, `to_proba` monotonlaştırıp dağılıma çeviriyor. Entropi/log-loss yorumları sayılarla uyumlu (C2 ham entropi 1,20 ve log-loss 2,11 > C1 1,93; D1a log-loss 1,785; Spearman 0,90/0,89; medyan uyuşmazlığı %51/%53; B–C2 0,33/0,35). Düzeltilecekler (düşük önem):
   - `plan_komsu_tolerans.md` bölüm 1: "yumuşatma yanlış sınıflara ε/7". PyTorch `label_smoothing` hedefi (1−ε)·onehot + ε/K (K=8, doğru sınıf dahil) kullanır; yanlış sınıflara ε/8. "Eşit dağılım, mesafe yok" sonucu değişmiyor.
   - `sinif_duzeyi_d1.md`: "B çeşitlilik getiriyor ama zayıf" (olasılık uyumu bölümü) ile "B'nin eklenmesi çeşitlilik getirmiyor" (değerlendirme) çelişik okunuyor; asıl bulgu B'nin yumuşaklığı yüzünden QWK'yi düşürmesi, ifade birleştirilmeli.
   - C2'nin sınıf dağılımı L1 sapması (0,099) diğerlerinin (0,02–0,03) ~4 katı; "modeller aynı sınıf dağılımını kullanıyor" cümlesi etiketler için doğru ama bu sapma belgede yorumlanmamış.
7. **3 seed kaynak planı: geçti.** 2 model × 5 kat × 2 tohum = 20 koşu, +20 nötr. `sonuc_C_sure_vram.csv` ortalaması 7,33 dk/koşu (toplam 2,44 saat; belge 7,2 dk yazıyor, ≈2,4 saat sonucu aynı), VRAM 2,77 GB (belge 2,8). `cnn.py`'de `SEED = 42` sabit ve `run_name` ona bağlı: belgelendiği gibi. Hiçbir eğitim başlatılmamış. `plan_komsu_tolerans.md` yalnız plan: eğitim yok, etiketler değişmiyor (yumuşatma yalnız kayıp hedefinde), değerlendirme gerçek etiketle; MAE birincil, ±1, ±2, tam doğruluk, hata dağılımı raporlanacak, aday sayısı sabit (3), karar kuralı C2 ham'a karşı kural 2.2.
8. **Sınırlar korunmuş: geçti.** Okul yanlılığı riski ve "seviye içi başarı sınırlı" (GA sıfırı içeriyor) belgede ve durum/kararlar kayıtlarında var.
9. **Dokunulmamışlar: geçti.** git status'ta yalnız docs (durum, kararlar, plan), `src/grade/`, `tests/test_grade_level.py` ve yeni belgeler var; `report.py`, duygu modeli, `src/handwriting/` değişmemiş. HEAD hâlâ c9196ce, commit/push yok.
10. **Nötrleme görseli: geçti.** `notr_ornekler.jpg` (503 KB) ve `notr_ornekler_liste.csv` var; 16 dosyanın 15'i train, 1'i val, test yok; her sınıf düzeyinden 2.
11. **Testler: geçti.** Tam paket (183 test) OK. `EnsembleTests` (2 test) yalnız hata dağılımı, olasılık kontrolü ve ortalama dağılımın geçerliliğini sınıyor; aday kuralı ve hizalama sınanmıyor (öneri, bloklayıcı değil).

## Sonuç
GEÇTİ. Sayılar bağımsız yeniden hesapla doğrulandı, kural ve ön-sonuç dili doğru, yeni eğitim ve test kullanımı yok. Önerilen küçük düzeltmeler: B hizalama assert'i, −0,040 → −0,039, ε/7 → ε/8, "çeşitlilik" ifadesi, 7,2 → 7,3 dk.
