# Doğrulama: sınıf düzeyi tahmininin rapora entegrasyonu (2026-12-05)

Doğrulayıcı sonucu (ilk tur): **ŞÜPHELİ**; zorunlu ölçütlerde başarısızlık yok. 235 test OK; gerçek checkpoint ile bir KIDO train çiziminde `grade_part` "tamam" (≈2,2 sn, cuda). Altın fixture değişiklikten önce üretildi (27b9961) ve HEAD kopyasında birebir eşleşti; kayıtlı sınıf/görev tahmine geçmiyor; test seti, eğitim ve Drive'a yazma yok.

| # | Bulgu | Düzeltme |
|---|---|---|
| 1 | `egitim_havuzunda` `normda_mi`'den (yalnız train, kayıtlı sınıfa bağlı) geliyordu; val çizimleri kaçıyordu | `final.in_training_pool(dosya_adı)` (train+val, kayıtlı sınıftan bağımsız; metadata yoksa `normda_mi`'ye düşer); testli |
| 2 | `dosya_eksik_ya_da_senkron` dalı ulaşılamazdı (manifestte `checkpoint_bayt` yok) | Dal ve belge/test referansları kaldırıldı; kısmi dosya `hash_uyusmuyor` görünür |
| 3 | Manifest yoksa neden `model_yok` değil istisna metniydi | `_load_checked` manifest okumasını yakalıyor |
| 4 | Belge "kayıtlı sınıfı anmaz" derken sabit not "kayıtlı sınıfa göredir" diyor | `olcumler.md`: "kayıtlı sınıfın **değerini** anmaz" |
| 5 | `src.grade` yüklenemezse `format_text` çökerdi | Metin yolunda yedek ("çalışmadı") + test |
| 6–7 | Import-side-effect testi taklit; izolasyon testi havuz bağımlılığını yakalamıyordu | Kabul (6); havuz testleri eklendi (7) |

İkinci tur: tam paket **238 test OK**. Bilinen: rapordaki `model.config_sha256` LF hash'i, manifestteki CRLF'li dosyanınki; `config_hashes` ikisini de kabul eder (zararsız).
