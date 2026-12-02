# Doğrulama: sınıf düzeyi 3 seed doğrulaması (2026-12-03)

Sonuç: **GEÇTİ** (küçük notlarla). Denetim dogrulayici subagent'ı tarafından yapıldı (dosya yazma aracı olmadığı için bu rapor ana oturum tarafından, subagent'ın bulgularından aktarılarak kaydedildi). Aşağıdaki notlar sonrasında belge/test düzeltmeleri yapıldı.

## Bulgular
1. **Koşular ve bütünlük:** 20 yeni koşu (c1/c2 ham × f0–f4 × tohum 1, 2) tam; json'larda seed/kat/girdi/baş/epoch doğru. Her model-tohum için 5 katın birleşimi 9228 benzersiz dosya, `folds.csv` `kat_sube_s42` ile birebir; şube/öğrenci sızıntısı yok. Tohum fiilen kullanılıyor (aynı katta s1/s2/s42 tahminleri %38–48 oranında ayrışıyor). Seed 42 dosyaları değişmemiş (en geç değişiklik 2026-12-02 11:51), adlandırma aynı. Günlükte 20 "bitti", atlama/hata yok.
2. **Test seti kullanılmamış** (`load_pool` train+val, 9228).
3. **Sayılar OOF'tan bağımsız yeniden hesapla birebir tuttu:** C1 MAE 1,159/1,142/1,140; C2 1,068/1,063/1,079; D1a 1,063/1,056/1,057; ortalama ± SD (ddof=1): 1,1469 ± 0,0105; 1,0697 ± 0,0080; 1,0587 ± 0,0038. ΔMAE C2−C1 ortalama −0,0772 (GA −0,0915; −0,0618); D1a−C2 −0,0110 (GA −0,0187; −0,0036); seviyeli fark −0,0170 (−0,0709; +0,0429); keşifsel topluluk MAE 1,037.
4. **Kural 2.2:** sabitler (0,03; 2; 0,005) kararlar.md ve plan ile uyumlu; kararlar hesaplanan değerlerle tutarlı: C2 geçer (5/5 koşul), D1a geçmez (2a ve 2b başarısız).
5. **İddia disiplini:** keşifsel topluluk ön kayıtlı değil/karar dışı diye etiketli; tohum yayılımının yalnız eğitim tohumunu kapsadığı, okul yanlılığı ve seviye içi sınırlı başarı korunmuş; iz-nötr için ek tohum yapılmadığı açık.
6. **Komşu-tolerans planı bölüm 8** sayılarla tutarlı (C2 SD 0,008; eşik −0,03; 15 + 10 koşu; süre), eğitim başlatılmamış, komşu-tolerans çıktısı yok.
7. **Kapsam:** HEAD c9196ce (commit yok); `report.py`, handwriting, duygu modeli değişmemiş; tam paket 184 test OK.

## Küçük notlar ve yapılan düzeltmeler
1. `SeedRuleTests` zayıftı → "açık kazanç geçer", "eşiğin altındaki küçük kazanç geçmez (D1a benzeri)" ve "aynı tahmin geçmez" testleriyle güçlendirildi.
2. Belgede D1a için "QWK değişmiyor" → "C2'ye göre −0,004" olarak düzeltildi.
3. GA yaklaşımının plandan uyarlama olduğu belgeye açıkça yazıldı.
4. Seed koşuları `grade_experiments.csv`'ye eklenmedi; kayıt günlük ve json'larda (belgeye not düşüldü).
