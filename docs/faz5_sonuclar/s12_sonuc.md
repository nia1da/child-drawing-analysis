# DiaGraMo Faz 5: S1/S2/S1s/S2s dış-CV sonuçları ve G0 smoke test (2026-12-02)

Ön-kayıt: `s12_onkayit.md` (dış CV'den önce yazıldı; sonuçlara bakılarak değiştirilmedi). Dış CV: 5x3 okul gruplu katlar, S0n ile aynı. Sonuçlar tablet render'ına aittir; **gerçek fotoğraflarda başarı doğrulanmamıştır.** Dış katlar daha önce görüldüğü için bu sonuçlar tam bağımsız doğrulama değildir. Eski test kümesi açılmadı.

## 1. Ana tablo (3 madde ortalama QWK, MAE; okul-bootstrap %95 GA)
| yöntem | QWK | GA | MAE | düzen | harf | düzeltme |
|---|---|---|---|---|---|---|
| S0 (P2a, tarihsel) | 0,527 | [0,451; 0,593] | 0,562 | 0,577 | 0,570 | 0,435 |
| **S0n (referans)** | 0,488 | [0,410; 0,551] | 0,591 | 0,543 | 0,545 | 0,378 |
| S1B (dengeli) | 0,542 | [0,459; 0,607] | 0,594 | 0,559 | 0,583 | 0,483 |
| S1P (yalnız QWK) | 0,565 | [0,483; 0,633] | 0,673 | 0,592 | 0,626 | 0,477 |
| **S2B** | 0,558 | [0,481; 0,620] | 0,589 | 0,556 | 0,612 | 0,504 |
| S2P | 0,593 | [0,518; 0,657] | 0,646 | 0,607 | 0,630 | 0,542 |
| S1sB (ölçeksiz) | 0,505 | [0,410; 0,585] | 0,623 | 0,546 | 0,522 | 0,448 |
| S1sP | 0,537 | [0,448; 0,613] | 0,666 | 0,589 | 0,577 | 0,444 |
| S2sB | 0,534 | [0,446; 0,604] | 0,585 | 0,540 | 0,606 | 0,457 |
| S2sP | 0,563 | [0,484; 0,630] | 0,646 | 0,589 | 0,620 | 0,480 |
Pareto (keşifsel λ): S2 λ=0 → (0,593; 0,646), λ=0,5 → (0,573; 0,606), λ=1 → (0,558; 0,589), λ=2 → (0,530; 0,583). Tam tablo: `tablo_s12_ana.csv`.

## 2. Karar (ön-kayıtlı: ΔQWK ≥ +0,03, Holm p < 0,05 (8 karşılaştırma), madde ΔQWK ≥ −0,03, ΔMAE ≤ +0,01)
| yöntem | ΔQWK (S0n'e göre) | GA | ΔMAE | Holm p | karar |
|---|---|---|---|---|---|
| S1B | +0,053 | [0,035; 0,071] | +0,003 | 0,008 | **doğrulanmış iyileşme** |
| S2B | +0,069 | [0,044; 0,090] | −0,002 | 0,008 | **doğrulanmış iyileşme** |
| S2sB | +0,046 | [0,013; 0,073] | −0,006 | 0,008 | **doğrulanmış iyileşme** (ölçeksiz kol) |
| S1P | +0,077 | [0,052; 0,101] | +0,082 | 0,008 | keşifsel (MAE kısıtı) |
| S2P | +0,105 | [0,075; 0,133] | +0,054 | 0,008 | keşifsel (MAE kısıtı) |
| S1sP | +0,048 | [0,017; 0,078] | +0,075 | 0,010 | keşifsel |
| S2sP | +0,075 | [0,043; 0,105] | +0,055 | 0,008 | keşifsel |
| S1sB | +0,017 | [−0,010; 0,044] | +0,032 | 0,135 | keşifsel |
Tarihsel S0 (0,527) ile karşılaştırma (aynı katlar; S0 seçim iyimserliği içerir): S2B +0,031, S2P +0,066, S1B +0,015, S2sB +0,007. Yani dürüst iç içe referansa göre kazanç büyük, tarihsel P2a'ya göre yalnız S2B/S2P +0,03'ü geçiyor.
Holm p = 0,008 bootstrap çözünürlük tabanıdır (p ≤ 0,008 okunmalı). Kural nokta tahmine dayanır; S2sB için GA alt ucu +0,013 (0,03'ün altında), yani ölçeksiz kolun kazancı daha belirsiz.
"Doğrulanmış" etiketi ön-kayıtlı ölçütleri karşılamak demektir; dış katlar tekrar kullanıldığından bağımsız doğrulama değildir ve gerçek fotoğraf başarısı hakkında bilgi vermez.

## 3. Yorum ve seçim istatistikleri
- Seçim sayımları dış test satırlarıyla verilmiştir (4023 satır); bağımsız karar sayısı 45'tir (3 tekrar x 5 kat x 3 madde; örn. S2B'de a+B1 45 kararın 24'ü). Havuz olarak **a+B1** baskın; B5 seçimlerin ~%4'ü, B2–B4 birleşimi hiç seçilmedi. Son-işlem: P kolunda `spread` ~%92; B kolunda `none` %50, `cuts` %27, `spread` %23. Özgün kolda model ailesi dağınık (OL, RF, ET, XGB, CB seçiliyor); ölçeksiz S2s kolunda OL_tum_C0.03 seçimlerin ≈ %65'i. Kazancın büyük kısmı çıktı kalibrasyonundan gelir (S1'de zaten var); B1/B5 ek katkısı S1→S2 farkıyla sınırlı (+0,016 B, +0,028 P). Aile/blok ablasyonu bu turda yapılmadı.
- Madde bazında en büyük kazanç **düzeltmeler** (0,378 → 0,504 S2B / 0,542 S2P) ve **harf biçimi** (0,545 → 0,612/0,630).
- İç J (seçilen) dış sonuca yakın (S2P iç 0,582 / dış 0,593; S2B iç J −0,004); iç J ile dış J arasında S2B için fark 0,027 (iç −0,004, dış −0,031; J = QWK − MAE), yani küçük ama sıfır değil; ayrıca iç skorlar küçük eğitim kümelerinden gelir ve dış katlar zaten görülmüş.
- QWK kazancının MAE bedeli: P kolunda +0,05…+0,08 (yayılımla uçlara açılma). S1B/S2B/S2sB'de MAE S0n ile aynı kalıyor (aynı MAE'de QWK +0,05…+0,07); S1sB'de MAE +0,032 (ΔQWK +0,017).
- Ölçeksiz kol (fiziksel ölçekten bağımsız): S2sB 0,534; özgün kola göre ≈ −0,024. Ölçek bağımsızlığının QWK bedeli küçük.
- 0,6 civarı kanıtlanmış bir tavan değildir.
- Madde bağlama (Ridge) ve topluluk pilotta elendi (yalnız doğrusal bağlama sınandı); küçük ızgaralı RF/ET/HGB/LightGBM/XGBoost/CatBoost ham skorda tabanı geçmedi, ancak aile seçimi iç CV'ye bırakıldı.

## 4. Sınırlamalar
Aday listesi (ön-kayıt §2) tüm kayıtlar üzerindeki iç-CV pilotlarından seçildi; dış katlar bu açıdan da bağımsız değildir. Pilotta "elendi" etiketli bazı yapılandırmalar (RF_tum, OL_tum_C0.03, RF_secilen, ETg_l2_m0.6, RFg_l5_m0.3) aday listesindedir: son-işlemle birlikte iç skorda ve 1-SE bağ kırmada yer almaları savunulabilir bulunduğu için tutuldu; RFg_l5_m0.3 ve ETg_l2_m0.6 ızgara noktaları pilot son-işlemli iç skorlarının en iyileri oldukları için seçildi. MLPmt (pilot +0,021) uygulama maliyeti nedeniyle alınmadı, eleme değildir.
Son-işlem çapraz uydurmasında dolaylı küçük sızıntı (yalnız iç skor); 60 aday x 3 son-işlem seçenek sayısı; dış katlar önceden görülmüş; Holm ailesi 8 birincil karşılaştırma (λ=0,5/2 ve S0 dışarıda); iç CV skorları bağımsız değil; tek veri seti, tek tablet kaynağı; ölçeksiz kolda B5 yok, model alt kümesi küçük.

## 5. G0 smoke test (GPU; onaylı; yalnız 1 iç kat, performans kanıtı değil)
ResNet18 (ImageNet), 640x374 gri → 3 kanal, çok görevli CORN başlığı, AMP, batch 16, 20 epoch (ilk 3 gövde donuk), ±%5 ölçek/±12 px öteleme. KIDO/başka GPU süreci yoktu (denetim `nvidia-smi`; boş bellek ≥ 5 GB koşulu).
- **Süre 98 sn/fit** (kapı ≤ 10 dk), **tepe ayrılan bellek 1,14 GB** (`max_memory_allocated`; rezerve bellek ayrıca ölçülmedi, kapı ≤ 6 GB ile uyumlu görünür), görüntüler RAM'de olduğundan veri yükleme darboğazı beklenmez (ölçülmedi).
- Eğitim kaybı 0,69 → 0,19 (ilk epoch ≈ 0,69) (öğreniyor, aşırı uyum işareti: doğrulama QWK dalgalı 0,16–0,34); iç doğrulama kıvrımı (92 kayıt) 3 madde QWK 0,302 (düzen 0,215, harf 0,396, düzeltme 0,296), MAE 0,70. Tek kat ve gürültülü olduğu için P2a ile kıyas anlamsız; G2 pilotu (5 küme x 4 kat) bunu karşılaştırmalı ölçer. G2 tahmini ≈ 20 fit x 1,7 dk ≈ 35–45 dk (plandaki 1,5–2,5 saatten çok daha ucuz).
- G1 ve G2 için ayrı onay beklenir; başlatılmadı.

## 6. Maliyet (CPU, 4 işçi)
Aşama A (özgün kol, 900 iş) 62 dk; aşama B 104 sn; ölçeksiz kol aşama A 23 dk, B 45 sn; B5 çıkarımı 404 sn; artırma render'larında B1–B4 645 sn; tuned+boost pilotları 6 dk; B5 pilotu 3,5 dk.
