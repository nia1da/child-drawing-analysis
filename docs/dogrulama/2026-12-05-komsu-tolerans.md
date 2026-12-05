# Doğrulama: komşu toleranslı ordinal deney (2026-12-05)

Sonuç: **GEÇTİ** (2. tur). 1. tur ŞÜPHELİ (hafif), yalnız belge düzeltmeleri; düzeltildi, 2. turda geçti.

## 1. tur (ŞÜPHELİ)
Geçenler: kayıp fonksiyonları plan bölüm 9 ile birebir (Gauss hedef σ 0,75 / 1,0; kare-CDF 7 eşik, λ 0,1, smoothing yok); C1/C2 davranışı değişmedi;
15 koşunun held-out kümesi `kat_sube_s42` ile aynı (birleşim 9228), tohum 42, 6 epoch, olasılık toplamı 1; test seti kullanılmadı (`data.py` test satırlarını eler);
MAE, QWK, ±1, ≥3, log-loss, ECE, entropi ve şube-bootstrap ΔMAE bağımsız yeniden hesapla tuttu; kural 2.2 doğru uygulandı; 188 test geçti.
Bulgular (belge): (1) ön kayıt zamanlaması commit ile kanıtlanamıyor ve tarih notu kendi içinde çelişiyor; (2) bayat "başlatılmadı/başlamaz" ifadeleri;
(3) "sınıf tahmini değişmedi" ifadesi QWK düşüşünü gizliyor, e2 açıklaması doğrulanmamış neden olarak yazılmıştı, seviye içi cümlesi karışıktı.

## 2. tur (GEÇTİ)
Hepsi düzeltildi: ön kayıt "yazar beyanı, commit ile doğrulanamıyor" olarak yazıldı (sonuç belgesi, durum, kararlar), tarihsel notlar eklendi, QWK düşüşü (ΔQWK −0,009 ile −0,022, GA'lar 0'ın altında) belirtildi,
e2 açıklaması hipotez oldu, seviye içi cümlesi netleşti. ΔQWK/ΔMAE/Δ±1/Δ≥3 `sonuc_K_farklar.csv` ile uyuşuyor; bölüm 9 kural metni sonuç belgesiyle birebir.
Sınırlama: bölüm 9 hiç commit edilmemişti, bu yüzden "sonradan değiştirilmedi" git ile kanıtlanamaz.
