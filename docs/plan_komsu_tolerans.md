# Ek araştırma planı: komşu sınıflara toleranslı ordinal eğitim (TAMAMLANDI; sonuç `docs/sinif_duzeyi_komsu.md`: iyileşme kanıtlanmadı)

Tarih: 2026-12-02. Kaynak: kullanıcı notu ("sınıf düzeyleri kesin görsel sınırlarla ayrılmıyor; 2. sınıfı 3 sanmak 8 sanmak kadar ağır olmamalı").
Zamanlama: D1 sonuçlarından sonra, kontrollü ek deney; onay ve kaynak kararı gelmeden başlamaz (tarihsel not: onay alındı, deney yapıldı; bkz. bölüm 9 ve `docs/sinif_duzeyi_komsu.md`). Test seti kullanılmaz; MAE birincil metrik, protokol (`folds.csv` P-şube) değişmez.

## 1. Mevcut C2'nin hedefi ve kaybı: mesafe cezaya nasıl yansıyor?
- **C1 (8 sınıf CE, label smoothing 0,1):** hedef one-hot, yumuşatma tüm sınıflara eşit (PyTorch: (1−ε)·onehot + ε/8; yanlış sınıflara ε/8). Sınıflar arası **mesafe yok**: gerçek 2'ye 3 demek ile 8 demek aynı cezayı alır (yalnız p₂ önemli).
  Bu yüzden C1 sıralı yapıyı kendi başına öğrenmek zorunda.
- **C2 (`cnn.py: loss_for`):** 7 kümülatif ikili hedef `t_k = 1[y > k]` (k = 1..7), 7 lojit, ikili çapraz entropi (ortalama). Gerçek sınıf y iken tahmin d sınıf uzakta olursa **d eşik yanlış** olur,
  yani ceza yaklaşık d ile doğrusal artar (kümülatif dağılım uzayında L1 benzeri, ranked probability score'a yakın). Komşu hata 1 eşiği ihlal eder, 6 sınıflık hata 6 eşiği.
  Yani mesafe-farkındalığı C2'de **zaten var**; bunu C2'nin C1'den iyi olması (ΔMAE −0,09, GA −0,11/−0,07) destekliyor.
  Sınırlar: (i) eşikler eşit ağırlıklı; (ii) hedefler yine kesin (tam etiket); komşu sınıfa "kısmi doğruluk" tanınmıyor, yalnız uzak hata daha pahalı; (iii) lojitler bağımsız, tek tek eşikler tutarsız olabilir (monotonluk çıkarımda zorlanıyor, eğitimde değil); (iv) güçlü aşırı güven (C2 entropisi 1,20, log-loss 2,11 > C1'in 1,93).

## 2. Karşılaştırılacak yaklaşımlar
| Yaklaşım | Hedef/ceza | Komşuya tolerans | Not |
|---|---|---|---|
| Mevcut C2 (CORAL benzeri) | kümülatif ikili CE | örtük (d eşik) | referans, mevcut OOF seed 42 |
| E1: Gauss/ordinal etiket yumuşatma + 8 sınıf CE | hedef dağılımı `q_k ∝ exp(−(k−y)²/2σ²)`, σ ∈ {0,75, 1,0} (sabit 2 aday), `KL(q‖p)` | açık: komşu sınıfa olasılık kütlesi | yalnız eğitim hedefi; etiket dosyaları değişmez |
| E2: mesafe-farkındalıklı kayıp (kare-CDF/EMD) | `Σ_k (F_p(k) − F_y(k))²` (+ küçük CE terimi, λ = 0,1 sabit) | açık: ceza sınıf mesafesiyle artar | MAE'ye yakın hedef; eğitim kararlılığı için CE terimi |
| E3: beklenen mutlak hata terimi | CE + λ·E_p[\|ŷ − y\|] | açık | basit ama medyan tahminle uyumsuz olabilir |
Ordinal label smoothing (E1) ile E2'nin farkı: E1 hedefi yumuşatır (öğrenme sinyali sınıf komşuluğunu bilir ama ceza fonksiyonu hâlâ log-loss), E2 doğrudan mesafeyi cezalandırır (hedef kesin).
Aday sayısı sabit: **E1 (σ = 0,75 ve 1,0) ve E2 (λ = 0,1)** = 3 yeni yapılandırma; E3 öneri düzeyinde, çalıştırılmaz (medyan tahminle tutarsız). Seçim yanlılığı notu: C aşamasındaki 4 yapılandırmaya +3 eklenir (toplam 7).

## 3. Bilimsel fizibilite
- **Gerekçe güçlü:** CNN hataları çoğunlukla komşu (C2 ham: %44 ±1, %19 ±2, %7 ≥ 3; ±2 doğruluğu 0,93), seviye içi Spearman 0,30–0,46; yani veri sınıf sınırlarını kesin ayırmıyor. Komşu tolerans, etiket gürültüsüne dayanıklılık sağlayabilir.
- **Beklenen kazanç sınırlı:** C2 zaten mesafe-farkında; kalan tavan, seviye içi ayrımın veri içinde zayıf olmasıyla belirleniyor (seviyeyi bilen medyan MAE 0,825 vs C2 seviyeli 0,803, GA farkı sıfırı içeriyor). Büyük iyileşme beklenmez; MAE farkının −0,03 eşiğine ulaşması şüpheli.
- **Riskler:** (i) tolerans tam sınıf doğruluğunu düşürebilir (±1 yükselirken Acc düşebilir): bu yüzden tam sınıf doğruluğu, ±1, ±2 ve mutlak hata dağılımı birlikte raporlanır; (ii) ölçütü eğitim hedefiyle aynı yöne çekmek "metrik kovalama" olabilir: değerlendirme gerçek etiketlerle, MAE birincil, aday sayısı sabit; (iii) okul/şube kaynaklı ipuçları yumuşatmayla değişmez; (iv) tek seed gürültüsü: karar 3 seed gerektirir (kural 2.2).
- **Etiket politikası:** KIDO etiketleri değiştirilmez; yumuşatma yalnız eğitim sırasında kayıp hedefinde uygulanır, `folds.csv`, OOF dosyaları ve değerlendirme gerçek (tam sayı) etiketle yapılır.

## 4. Teknik fizibilite
- Gövde, girdi, katlar, hiperparametreler (6 epoch, lr 1e-4, batch 16×2, 320 px) aynı; yalnız `loss_for` ve baş (E1/E2 için 8 lojit, softmax; C2 başı 7 lojit kalır). `cnn.py`'ye `head` seçenekleri (`e1s075`, `e1s100`, `e2`) eklenir, `to_proba` aynı; OOF formatı aynı → `report_c`/`ensemble` ile doğrudan karşılaştırılır.
- Maliyet: koşu başına ≈ 7 dk, 2,8 GB VRAM; yalnız **ham** girdi ve seed 42: 3 yapılandırma × 5 kat ≈ 15 koşu ≈ 1,8 saat. Umut verirse 3 seed (ek 2 seed × 15 = 30 koşu ≈ 3,6 saat) ve C2 ham ile aynı 3 seed karşılaştırması.
- Karar: kural 2.2 (ΔMAE GA üst < 0, ΔMAE ≤ −0,03 ve > 2 × seed SD, 3 seed'in hepsi < 0, ±1 düşüşü ≤ 0,005) C2 ham'a karşı.

## 5. Raporlanacak metrikler (her yapılandırma ve C2 ham için)
MAE (birincil, GA), QWK, tam sınıf doğruluğu, ±1, **±2**, mutlak sınıf hatası dağılımı (0, 1, 2, ≥3; ortanca, %90), Spearman (tüm/seviye içi), seviyeli metrikler (ayrıcalıklı etiketli), ayrıca olasılık kalibrasyonu (log-loss/Brier). Mevcut referanslar `sonuc_D1_hata_dagilimi.csv`'de.

## 6. Mevcut kanıttan ön gözlem (yeni eğitim olmadan)
C2 ham'ın ±2 doğruluğu 0,926, tam doğruluk 0,291; D1a (C1+C2 ortalaması, daha yumuşak dağılım) MAE'de C2'den ayırt edilemiyor (−0,004). Dağılımı yumuşatmanın tek başına MAE'yi iyileştirmemesi, E1'in büyük kazanç getirmeyeceğine hafif işaret; deney yine de ucuz ve ön kayıtlı biçimde yapılabilir.

## 7. Onay bekleyenler
GPU kullanımı (≈ 1,8 saat, yalnız ham, seed 42), aday sayısının 3 olması ve D1'den sonra yapılması. (Tarihsel: o tarihte başlatılmamıştı; sonradan yapıldı, bölüm 9.)

## 8. 3 seed sonrası güncel durum ve ne kazandırabileceği (2026-12-03)
- Referans artık 3 tohumlu: C2 ham MAE 1,070 ± 0,008 (SD, ddof=1), C1 ham 1,147 ± 0,011. Kural 2.2'de 2×SD = 0,016 < 0,03: bağlayıcı eşik **ΔMAE ≤ −0,03** (C2'ye karşı). Her aday C2 ham ile aynı 3 tohumla (42, 1, 2) doğrulanır (aday başına 5 kat × 2 ek tohum).
- Mevcut C2'nin mesafe değerlendirmesi: kümülatif ikili CE; d sınıf hata d eşiği ihlal eder, ceza ≈ d ile doğrusal (bölüm 1). C1'in tekdüze label smoothing'i mesafe bilmez; C2'nin C1'e üstünlüğü (3 tohumda −0,077) mesafe-farkındalığının değerini gösteren tutarlı kanıt.
- Alternatifler ne kazandırabilir: (i) **Gauss etiket yumuşatma (E1)** komşu sınıfa kütle verir; C2'nin aşırı güvenini (entropi 1,20, log-loss 2,11) azaltabilir, kalibrasyon/log-loss iyileşir, MAE'de küçük kazanç beklenir; tam doğruluk düşebilir. (ii) **Kare-CDF/EMD (E2)** ceza uzak hatada kare büyür: ≥ 3 sınıf hatayı (C2 ham %7,4) azaltabilir, MAE'yi doğrudan hedefler; komşu hatayı daha hoşgörür. (iii) Her ikisinin ortak sınırı seviye içi ayrımın veride zayıf olması (Spearman 0,30–0,45): tavan düşük. Dolaylı kanıt: C1+C2 ortalaması (daha yumuşak dağılım) MAE'yi yalnız −0,011 iyileştirdi; üç tohumun C2 ortalaması −0,033 (keşifsel): kazançlar küçük, çoğu varyans/kalibrasyon azaltımı; −0,03 eşiğini tek eğitimle aşmak olası değil. Bu yüzden deney **düşük-orta öncelikli, ucuz, ön kayıtlı** bir kontrol olarak önerilir.
- Kaynak (plan anındaki tahmin; gerçekleşen ≈127 dk, 15 koşu): 3 aday × 5 kat (tohum 42) ≈ 15 koşu ≈ 1,8 saat; umut verirse seçilen aday için +10 koşu (2 tohum) ≈ 1,2 saat; VRAM 2,8 GB; yalnız ham girdi; test seti yok.

## 9. Önceden sabitlenen adaylar ve hiperparametreler (2026-12-03, eğitimden ve sonuçlardan ÖNCE yazıldı)
Kullanıcı onayı: C2 ordinal CNN referans model; komşu toleranslı deney yapılacak. Değiştirilemeyecek tasarım:
- **Referans:** C2 ham, tohum 42 (mevcut OOF, yeniden eğitilmez). Aynı mimari (convnext_tiny, 320 px, `temel` artırma), aynı `folds.csv` (`kat_sube_s42`), ham girdi, 6 epoch (son epoch), AdamW lr 1e-4 wd 1e-4 cosine, batch 16×2, fp16, tohum 42; yalnız baş ve kayıp farklı. `--workers 1`.
- **Adaylar (3, bundan başka aday eklenmeyecek, hiperparametre taraması yok):**
  - `e1s075`: 8 sınıf softmax; hedef `q_k ∝ exp(−(k−y)²/(2σ²))`, k = 1..8 üzerinde normalize, **σ = 0,75**; kayıp = `Σ_k −q_k log p_k` (soft-hedef CE; ek label smoothing yok).
  - `e1s100`: aynı, **σ = 1,0**.
  - `e2`: 8 sınıf softmax; kayıp = `Σ_{k=1}^{7} (F_p(k) − F_y(k))²` (kare-CDF/EMD tipi; F kümülatif dağılım, F_y one-hot'tan) **+ 0,1 · CE(one-hot, smoothing yok)**; λ = 0,1.
  - Etiket dosyaları ve değerlendirme etiketleri değişmez; yumuşatma yalnız eğitim hedefinde. Tahmin = olasılık dağılımının medyanı (MAE), argmax (Acc/F1), C2 ile aynı.
- **Başarı ölçütü (kural 2.2, değiştirilmeyecek):** aday C2 ham'ın yerine geçebilmek için tek tohumda ön değerlendirme: (1) eşleştirilmiş şube-bootstrap ΔMAE GA üst sınırı < 0, (2a) ΔMAE ≤ −0,03, (4) ±1 doğruluğu 0,005'ten fazla düşmez. (2b) ve (3) için 3 tohum gerekir (C2 3 tohum MAE SD = 0,0080, 2×SD = 0,016 < 0,03: bağlayıcı eşik −0,03). Üçü de sağlanırsa "anlamlı iyileşme" sayılır ve 3 tohum doğrulaması **planlanır (başlatılmaz)**; sağlanmazsa sonuç "iyileşme kanıtlanmadı" olarak raporlanır, ölçütler sonuçlara göre gevşetilmez.
- **Seçim yanlılığı:** C aşamasındaki 4 yapılandırma ve D1'in 4 adayına bu 3 aday eklenir; çoklu karşılaştırma notu raporda yer alır.
- **Raporlanacaklar:** MAE (GA), QWK, tam sınıf doğruluğu, ±1, ±2, mutlak hata dağılımı (0/1/2/≥3; özellikle ≥3 oranı), seviye içi Spearman (beklenen sınıf), kalibrasyon (log-loss, Brier, ECE 10 kutu, ortalama entropi, ortalama max olasılık), seviyeli metrikler (ayrıcalıklı etiketli), kat bazında MAE, süre/VRAM/eğriler; her aday C2 ham'a karşı eşleştirilmiş şube-bootstrap (B=1000, seed 42).
- **Keşifsel (ayrı raporlanır, seçim sürecine ve ölçütlere dahil değil):** C2'nin üç tohumunun olasılık ortalaması (MAE 1,037, `sinif_duzeyi_seed.md`).
- Test seti yok; nihai model seçimi, rapor entegrasyonu, push/merge yok. GPU boş doğrulanmadan eğitim başlamaz (kod koruması: >3000 MiB ise durur); diğer worktree eğitimine müdahale edilmez.
