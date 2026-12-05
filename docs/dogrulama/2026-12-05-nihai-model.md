# Doğrulama: nihai model (C2 ham) ve tek seferlik test kontrolü (2026-12-05)

Sonuç: **GEÇTİ** (önemli bulgu yok).

- **Sıra/ön kayıt:** plan + kod (d4fe8f9, 17:03:10), config (f94f89e, 17:03:16, push 17:03:24) eğitimden ve test çıktısından önce; config ve plan sonradan değişmedi (`git diff f94f89e HEAD -- final_config.json` boş); checkpoint 17:12; manifest commit'i 17:16; test çıktısı 17:17.
- **İzolasyon:** `train_final` yalnız `load_pool` (n = 9228, test yok); `test_once` T'yi yalnız config'ten alır ve kilitlerden (temiz ağaç, commit'li plan/config/manifest, çıktı yok, kararlar.md işareti yok, eşdeğerlik geçmiş) geçer; `predict_grade` kayıtlı sınıf almaz, dosya adı okumaz; tahmin nesnesi/JSON/metin kayıtlı sınıf içermez; `report.py` değişmedi.
- **Yeniden hesap (kendi kodu, CSV'den):** MAE 1,0355, QWK 0,7134, ±1 0,7512, ≥3 0,0790, ilkokul/ortaokul MAE 0,9926/1,0784; T sonrası ECE10 0,0455, NLL 1,7715, Brier 0,7631, ±1 boşluğu +0,016; bant payları ve gözlenen ±1 belgeyle aynı; checkpoint ve test CSV hash'leri manifest/sonuç/kararlar.md ile aynı. Hüküm eşiklerle tutarlı.
- **Eşdeğerlik ve sağlık:** en büyük fark 5,2e-4, medyan %100; CPU bilgi satırı 0,031 ve %98,5; 6. epoch kaybı 0,1391.
- **Testler:** 208 geçti.
- **Küçük gözlemler (işlendi):** bayat tarihli satırlara yönlendirme notu eklendi (`plan_sinif_duzeyi.md`, `sinif_duzeyi_seed.md`); hüküm testi diğer metrik dallarını da kapsayacak şekilde genişletildi. Kalan: `tohumlar_arasi_mae_sd` koda sabit yazılı (0,008; `sinif_duzeyi_seed.md` ile uyumlu); `test_once`/`train_final` uçtan uca testsiz (GPU/test gerektirir); kararlar.md 2026-12-03 satırı tarihli kayıt olarak bırakıldı.
