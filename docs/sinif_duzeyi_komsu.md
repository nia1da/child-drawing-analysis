# Sınıf düzeyi: komşu toleranslı ordinal deney sonuçları

Değerlendirme: 2026-12-05 (`python -m src.grade.neighbor`; log `data/ciktilar/sinif_duzeyi/komsu_log.txt`, git dışı). Plan ve ön kayıtlı kural:
`docs/plan_komsu_tolerans.md` bölüm 9 (yazar beyanına göre eğitimden ve sonuçlardan önce yazıldı, değiştirilmedi; commit ile doğrulanamıyor, bkz. Kısıtlar). Test seti kullanılmadı; yeni eğitim başlatılmadı.

## Ne yapıldı
- 3 aday × 5 kat = 15 koşu (convnext_tiny, 320 px, `temel` artırma, ham girdi, 6 epoch, lr 1e-4, batch 16×2, tohum 42; yalnız baş ve kayıp farklı):
  `e1s075` (Gauss yumuşatma σ = 0,75), `e1s100` (σ = 1,0), `e2` (kare-CDF + 0,1·CE). Referans: C2 ham tohum 42 (yeniden eğitilmedi).
- **Çıktı bütünlüğü (değerlendirmeden önce kontrol edildi):** 20 koşunun (3 aday + C2, 5 kat) hepsinde held-out dosya kümesi `folds.csv`
  `kat_sube_s42` ile birebir aynı, dosya tekrarı yok, birleşim 9228 = havuz, tohum 42, 6 epoch, olasılık satırları toplamı 1 ve sonlu, etiketler havuzla aynı.
- Toplam eğitim 127 dk (≈ 6 dk/koşu), VRAM 2,77 GB.

## Sonuç (OOF, 9228 çizim; ayrıntı `sonuc_K_birincil.csv`, `sonuc_K_farklar.csv`)
| Model | MAE | QWK | Tam | ±1 | ±2 | ≥3 hata | MAE ilk | MAE orta | Spearman ilk / orta | log-loss | ECE10 | ort. entropi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C2 ham (ref.) | 1,068 | 0,690 | 0,291 | 0,733 | 0,926 | 0,0736 | 1,030 | 1,105 | 0,452 / 0,349 | 2,111 | 0,218 | 1,20 |
| e1s075 | 1,079 | 0,676 | 0,285 | 0,735 | 0,923 | 0,0765 | 1,030 | 1,128 | 0,443 / 0,340 | 1,720 | 0,095 | 1,49 |
| e1s100 | 1,067 | 0,681 | 0,285 | 0,739 | 0,926 | 0,0737 | 1,031 | 1,103 | 0,447 / 0,346 | 1,682 | 0,044 | 1,58 |
| e2 | 1,102 | 0,668 | 0,283 | 0,722 | 0,918 | 0,0819 | 1,046 | 1,158 | 0,441 / 0,335 | 1,822 | 0,193 | 1,36 |

Seviye içi (ayrıcalıklı: gerçek seviyeyi bilen) MAE / QWK: C2 0,803 / 0,813; e1s075 0,776 / 0,831; e1s100 0,764 / 0,838; e2 0,818 / 0,817.
Tablodaki "MAE ilk / orta" ve Spearman sütunları ilkokul / ortaokul için ayrı hesaplanmış, sistemin gerçek çıktısıdır. "Seviye içi" MAE / QWK satırı ise gerçek seviyeyi bilen ayrıcalıklı bir üst sınırdır, sistem çıktısı değildir.

### C2 ham'a karşı eşleştirilmiş şube-bootstrap (B = 1000, seed 42; Δ = aday − C2, %95 GA)
| Aday | ΔMAE | ΔQWK | Δ±1 | Δ≥3 hata |
|---|---|---|---|---|
| e1s075 | +0,011 (−0,006; +0,029) | −0,014 (−0,022; −0,007) | +0,002 (−0,008; +0,011) | +0,003 (−0,002; +0,008) |
| e1s100 | −0,001 (−0,019; +0,018) | −0,009 (−0,017; −0,001) | +0,006 (−0,003; +0,014) | +0,000 (−0,005; +0,005) |
| e2 | +0,035 (+0,016; +0,053) | −0,022 (−0,031; −0,013) | −0,012 (−0,021; −0,003) | +0,008 (+0,003; +0,014) |

## Karar kuralı (plan bölüm 9, değiştirilmedi)
Üç koşul birlikte: (1) ΔMAE GA üst sınırı < 0, (2a) ΔMAE ≤ −0,03, (4) ±1 doğruluğu 0,005'ten fazla düşmez.
- e1s075: (1) hayır, (2a) hayır, (4) evet → **sağlanmadı**.
- e1s100: (1) hayır, (2a) hayır, (4) evet → **sağlanmadı**.
- e2: (1) hayır, (2a) hayır, (4) hayır → **sağlanmadı** (MAE anlamlı biçimde daha kötü).

**Sonuç: iyileşme kanıtlanmadı.** Ek tohum doğrulaması planlanmadı. **C2 ordinal CNN referans model olarak kalır.**

## Komşu tolerans uzak hataları azalttı mı? (`hata_dagilimi_komsu.png`)
Hayır. ≥ 3 sınıflık hata oranı C2'de %7,4; e1s100'de %7,4 (Δ +0,000), e1s075'te %7,7, e2'de %8,2 (Δ +0,008, GA 0'ın üstünde: uzak hata daha da arttı).
Gauss yumuşatma komşu (±1) hata payını az artırdı (C2 %44,2 → %45,0 / %45,4) ve tam doğruluğu bir miktar düşürdü; beklenen "komşuya hoşgörü" bu kadar, uzak hatayı azaltmıyor.
Kare-CDF (e2) uzak hatayı azaltmak üzere tasarlanmıştı; azaltmadı. Nedeni bu deneyle sınanmadı; olası bir hipotez: C2 zaten mesafe-farkındaydı (plan bölüm 1) ve bu veride seviye içi ayrım zayıf olduğu için ek mesafe cezası kazanç getirmedi.

## Kalibrasyon (keşifsel, karar kuralına girmez)
Gauss yumuşatma kalibrasyonu belirgin düzeltti: log-loss 2,11 → 1,72 (σ 0,75) / 1,68 (σ 1,0), ECE10 0,218 → 0,095 / 0,044, ortalama entropi 1,20 → 1,49 / 1,58.
Yani olasılıklar daha dürüst; MAE, ±1 ve ≥3 oranında anlamlı fark yok, ama QWK her üç adayda küçük ve anlamlı biçimde düştü (ΔQWK −0,009 ile −0,022, GA'lar 0'ın altında). Bu, rapora olasılık ya da güven göstermek istenirse e1s100'ün işe yarayabileceğini gösterir;
ancak bu kazanç ön kayıtlı başarı ölçütünün parçası değildi, bu yüzden model değiştirme gerekçesi sayılmadı. Kalibrasyon için ayrı karar gerekir (örn. C2 olasılıklarına sıcaklık ölçekleme, yeni eğitim gerektirmez).

## Keşifsel: C2'nin üç tohumunun olasılık ortalaması (karar kuralına girmez)
MAE 1,037, QWK 0,703, ≥ 3 hata %6,7; C2 s42'ye göre ΔMAE −0,030 (GA −0,041; −0,018). Tekil modellerden iyi, ama üç eğitimin maliyeti ve `seed.md`'de
D1a'nın kural 2.2'yi geçmemesi nedeniyle (D1 aynı karşılaştırma ailesi) bu bulgu keşifsel kalır.

## Kısıtlar
- Tek tohum (42); ΔMAE GA'ları yalnız şube yeniden örneklemesini içerir, eğitim rastgeleliğini değil (C2'nin üç tohum SD'si 0,008).
- Seçim yanlılığı: C (4 yapılandırma) + D1 (4 aday) + bu 3 aday; sonuç zaten "kazanan yok", yani yanlılık kararı değiştirmiyor.
- Eğitim çıktılarının tarihi dosya zamanlarına göre 2026-12-02; plan bölüm 9'daki "2026-12-03" tarihi oturumun saat dilimi farkı olabilir (belge tarihleri dosya saatlerinden bir gün ileri; 3 seed işi için de aynı). **Ön kayıt zamanlaması commit ile doğrulanamıyor:** bölüm 9 eğitimden önce yazıldı (yazar beyanı; dosya saatleri bununla çelişmiyor ama commit kaydı yok, bölüm 9 bu deneyle birlikte ilk kez commit edildi).
- Test seti kullanılmadı.
