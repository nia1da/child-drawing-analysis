# Doğrulama: sınıf düzeyi tahmini Aşama C (CNN C1/C2, ham vs iz-nötr)

Tarih: 2026-12-02. Denetleyen: dogrulayici (kod ve veriye dokunulmadı).

## Sonuç: ŞÜPHELİ (küçük belge düzeltmeleri gerekli; kod ve veri sağlam)

## Kontrol listesi
1. **20 OOF koşu: GEÇTİ.** 20 csv + 20 json var. Her biri `kat_sube_s42` ile eşleşen kat parçası; her koşulda (c1/c2 x ham/notr) birleşim 9228 satır, 9228 benzersiz dosya, `folds.csv` ile aynı küme. Tüm satırlar kendi katında; json'da egitim_n + heldout_n = 9228, epoch 6, seed 42. Kodda şube ve öğrenci sızıntısı assert'i var. Dosya adından türeyen sınıf, OOF `sinif` sütunuyla %100 aynı. 9228 nötr PNG havuzla birebir aynı küme.
2. **Test görseli: GEÇTİ.** `load_pool` yalnız train+val (metadata: 7842+1386=9228; test 1632 dışarıda; assert var). `cnn.py`, `make_neutral.py`, `neutral.py`, `report_c.py` yalnız `load_pool`/`folds.csv` kullanıyor; nötr klasörde test dosyası yok.
3. **Ham/nötr yalnız girdi bakımından farklı: GEÇTİ.** `run()` aynı seed, hiperparametre, kat, dönüşüm; `GradeDataset` yalnız dosya yolunu değiştiriyor. Epoch başına 6 ve sınıf başlığı aynı.
4. **Son epoch, seçim yok, checkpoint yok: GEÇTİ.** Tahmin 6. epoch sonrası modelden yazılıyor; held-out metrikleri yalnız `history`'ye (tanı) gidiyor, hiçbir karara girmiyor; `torch.save` yok.
5. **Sayı uyumu: büyük ölçüde GEÇTİ, iki küçük hata.**
   - OOF'tan bağımsız hesap (MAE, QWK, ±1, acc): C1 ham 1,159/0,623/0,695; C2 ham 1,068/0,690/0,733; C1 nötr 1,240/0,565/0,663; C2 nötr 1,196/0,614/0,680; belgeyle ve `sonuc_C_birincil.csv` ile birebir. `pred` = olasılık dağılımının medyanı (%100 doğrulandı). Hep-medyan OOF MAE 1,733 = A/B ile tutarlı. Farklar, kat MAE aralıkları (C2 ham, C1 ham, C2 nötr, B), süre (ort. 6,9-7,7, en uzun 9,5, toplam 146,6 dk) ve VRAM (2,77) CSV'lerle uyumlu; "her katta C2 ham < C1 ham < B" doğru.
   - **Hata 1:** belge "hep-medyan kat MAE 1,40–1,95" diyor; CSV'de 1,62–1,95 (1,623; 1,688; 1,692; 1,739; 1,950). Alt sınır yanlış.
   - **Not 2:** tabloda "Acc" sütunu C satırlarında argmax tahminine göre (C1 ham 0,259), MAE/QWK ise medyan tahmine göre (medyan tahminle acc 0,272). Belgede belirtilmemiş; A/B satırlarıyla karşılaştırılabilirlik için not düşülmeli.
   - Not 3: nötr iz sondası paragrafındaki "hep-medyan 1,643 (sabit-4)" havuz geneli içi-örneklem değeri; tablodaki OOF hep-medyan 1,733 ile farklı sayı, açıklanmamış.
6. **Etiketleme ve yorum: GEÇTİ.** Seviyeyi bilen medyan her yerde "ayrıcalıklı" etiketli (belge, CSV sütunları, kararlar.md). Nötr–ham farkı "kesin sızıntı kanıtı değil, olası gösterge", alternatif açıklamalarla verilmiş. Sınır: nötr görüntüde sonda özellikleri yapısal olarak sabitleneceğinden iz sondası kısmen totolojik (nötr MAE 1,586 hâlâ hep-medyan 1,643'ün altında, yani iz tam silinmedi); belge "kusursuz değil" diyor, yeterli.
7. **Kapsam ve commit: GEÇTİ.** `git status`: yalnız docs/durum.md, kararlar.md, plan.md değişik; yeni dosyalar docs/ ve `src/grade/`, `tests/test_grade_level.py`. `src/report.py`, duygu modeli, `src/handwriting/` değişmemiş. Commit/push yok. Drive `deneyler.csv` değişim tarihi 2026-10-19 (dokunulmamış); `src/grade/paths.py` Drive'a yazmıyor.
8. **Tam test paketi: GEÇTİ.** `unittest discover -s tests -t .`: 181 test, OK (95 s).
9. **İddia denetimi: ŞÜPHELİ.**
   - **Abartı:** "seviye bilgisi verildiğinde CNN'ler seviye içi sınıfı seviyeyi bilen medyandan yalnız biraz daha iyi ayırıyor (MAE farkı ≤ 0,02–0,03)". Seviyeli MAE: seviyeyi bilen medyan 0,825; C2 ham 0,803 (daha iyi), ama C1 ham 0,847, C1 nötr 0,853, C2 nötr 0,840 ve B ordinal 0,881 medyandan KÖTÜ. Yani yalnız C2 ham biraz iyi (−0,022, GA yok); genel ifade "biraz daha iyi" yerine "medyanla aynı düzeyde (C2 ham dışında biraz kötü)" olmalı. Belge GA hesaplanmadığını söylüyor, bu doğru ve yeterli; ama yön yanlış genelleniyor. Doğru sonuç (seviye içi kazanç yok/yok denecek kadar) belgenin 4. maddesiyle uyumlu.
   - "Erken durdurma/iyileşme" ifadesi: kullanılmamış; epoch seçimi yok, doğru. "Held-out kaybı 2.–3. epoch'ta dipte" egri CSV'siyle uyumlu (C1 ham 1,89→2,04; C2 ham 0,351→0,375). "MAE 3.–6. arası düz" C1 ham ve C2 ham için doğru; C2 nötr 1,186→1,199 hafif artış (düz sayılabilir).
   - "C2 > C1" ve "CNN > klasik" ifadeleri GA'larla destekli; tek seed uyarısı var. İyi.
   - Not: durum.md'deki "MAE'yi 0,08–0,13 artırdı" doğru (0,081 / 0,129).

## Gerekli düzeltmeler (ben düzeltmedim)
1. `docs/sinif_duzeyi_c.md`: hep-medyan kat MAE aralığı 1,62–1,95 olmalı.
2. Aynı belge, "Ayrıcalıklı seviyeye kısıtlı" yorumu: yalnız C2 ham medyandan iyi (0,803 vs 0,825); diğerleri kötü. Cümleyi düzelt.
3. Tabloya "Acc/Macro-F1 argmax tahminine göre" notu ve iz sondasındaki 1,643 (içi-örneklem sabit-4) ile 1,733 (OOF) farkının açıklaması.

## Çıktı dosyaları
data/ciktilar/sinif_duzeyi/ (oof_cnn, sonuc_C_*.csv, notr_*.csv, cnn_log.txt: hata satırı yok).

## Yeniden doğrulama (2026-12-02)

Sonuç: **GEÇTİ.** Kod ve veriye dokunulmadı; yalnız bu bölüm eklendi. Üç düzeltme `docs/sinif_duzeyi_c.md` ile `sonuc_C_kat_mae.csv` ve `sonuc_C_birincil.csv` karşılaştırılarak kontrol edildi.

1. **Hep-medyan kat MAE aralığı: düzeltildi.** CSV değerleri 1,623 / 1,688 / 1,692 / 1,739 / 1,950, yani 1,62–1,95. Belge aynı aralığı veriyor. Diğer kat aralıkları da CSV ile uyuşuyor (C2 ham 1,01–1,14; C1 ham 1,06–1,25; C2 nötr 1,15–1,28; B 1,45–1,77).
2. **Seviye içi cümlesi: düzeltildi.** `seviyeli_mae` değerleri: seviyeyi bilen medyan 0,825; C2 ham 0,803 (daha iyi); C1 ham 0,847, C1 nötr 0,853, C2 nötr 0,840 ve B ordinal 0,881 (hepsi daha kötü). Belgenin sayıları ve "CNN'ler medyanla aynı düzeyde, yalnız C2 ham biraz iyi" ifadesi bunlarla uyumlu. Seviyeli QWK de doğru (0,81, 0,82, 0,79, 0,80). GA hesaplanmadığı belgede yazıyor.
3. **Acc/Macro-F1 notu ve 1,733 / 1,643 farkı: eklendi.** Tablo başlığı Acc ve Macro-F1'in argmax'a, MAE/QWK/±1'in medyan tahmine göre olduğunu söylüyor. Hep-medyan 1,733 (kat-eğitim medyanı, OOF) ile 1,643 (tüm havuz için sabit 4) arasındaki fark açıklanmış. `sonuc_C_birincil.csv` hep-medyan MAE 1,733 veriyor.
4. **Tablo satırları** (MAE, GA, QWK, ±1, Acc, Macro-F1, ≥3 hata, seviye hatası, Spearman, ilk/orta MAE) `sonuc_C_birincil.csv` ile satır satır aynı.
5. **İlk raporun diğer maddeleri hâlâ geçerli.**
   - `git status`: yalnız docs/durum.md, kararlar.md ve plan.md değişik. Yeni dosyalar docs/, `src/grade/` ve `tests/test_grade_level.py` altında. `src/report.py`, duygu modeli ve `src/handwriting/` değişmemiş. Commit yok.
   - Tam test paketi: 181 test, OK.
   - `oof_cnn` 20 koşu dosyası yerinde. Test seti kullanılmadı.
6. **Kalan not (engelleyici değil).** Belgedeki "[ör. C1 ham Acc argmax 0,259, medyan 0,272]" örneğinin medyan tarafı (0,272) bu turda yeniden hesaplanmadı. İlk raporda doğrulanmıştı. Argmax değeri 0,259, CSV ile aynı.
