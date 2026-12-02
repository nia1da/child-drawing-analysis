# Sınıf düzeyi tahmini — Aşama C (CNN: C1 sınıflandırma, C2 ordinal; ham ve iz-nötr girdi)

Tarih: 2026-12-02. Plan: `docs/plan_sinif_duzeyi.md` v3 + kullanıcı onaylı iz-nötr girdi deneyi. Kod: `src/grade/cnn.py`, `neutral.py`,
`make_neutral.py`, `verify_neutral.py`, `report_c.py`. Çıktılar (git dışı): `data/ciktilar/sinif_duzeyi/` (`oof_cnn/`, `sonuc_C_*.csv`, `egriler.png`).
**Test seti kullanılmadı.** Duygu modeli ve el yazısı modülüne dokunulmadı. Commit/push/merge yok.

## Tasarım (deneylerden önce sabit)
- Havuz train+val (9228 çizim), mevcut `folds.csv` şube bazlı 5 kat (tohum 42), 20 koşu = 5 kat × {ham, nötr} × {C1, C2}; hepsi tamamlandı.
- convnext_tiny (ImageNet), 320 px beyaz pad, çevirme + ±5° döndürme, AdamW lr 1e-4 wd 1e-4, cosine, batch 16×2, fp16, **6 epoch, son epoch kullanılır**,
  seed 42; ham/nötr arasında yalnız girdi farklı. C1: 8 sınıf CE (ls 0,1). C2: 7 kümülatif ikili lojit (CORAL benzeri), olasılıklar monoton yapılır.
  Tahmin = olasılık dağılımının medyanı. Held-out metrikleri epoch başına yalnız tanı içindir, seçimde kullanılmadı.
- Tek seed (42): seed yayılımı ölçülmedi; birleşik model seçim kuralı (3 seed) bu aşamada uygulanmadı (birleşik model yok).
- Kesinti: ilk çalıştırma sistem belleği azlığı nedeniyle (kod hatası değil) 6/20 koşuda durdu; `--workers 1` ile yeniden başlatıldı, biten koşular
  yeniden eğitilmedi (yarım kalan c1_notr kat 1 baştan koşuldu). 20/20 tamam, hata yok.

## İz-nötr girdinin doğrulaması
- Yöntem: onaylı çizim maskesi; kâğıt beyaz dengelenir, maske dışı (3 px genişletilmiş) beyaz, 4 px kenar beyaz.
- Çizim içeriği korunuyor mu: 26 ölçümün özgün–nötr Spearman uyumu ortalama 0,997 (en düşük 0,98) (`notr_uyum.csv`). Örnek görüntü ızgarası ayrıca üretildi
  (geçici dizinde, kalıcı değil; `make_neutral` çıktısından yeniden üretilebilir).
- İz silindi mi: kenar/kâğıt izi sondası (P-şube): özgün MAE 1,451 / QWK 0,28 → nötr 1,586 / 0,09 (hep-medyan 1,643 sabit-4 tahmini); okul bazlı 1,524 → 1,648 (`notr_iz_sondasi.csv`).
- Bilinen kayıp: çok soluk renkler maske dışı kalıp beyaza dönebilir; nötrleme kusursuz değildir.

## Karşılaştırmalı tablo (A + B + C; Acc ve Macro-F1 argmax tahminine göre, MAE/QWK/±1 medyan tahmine göre [ör. C1 ham Acc argmax 0,259, medyan 0,272]; hep-medyan MAE 1,733 katlarda eğitim-kat medyanıyla hesaplanır, iz sondasındaki 1,643 ise tüm havuz için sabit 4 tahminidir; P-şube OOF, 9228 çizim, MAE için şube-bootstrap %95 GA)
| Model | MAE (GA) | QWK | ±1 | Acc | Macro-F1 | ≥3 hata | Seviye hatası | Spearman (tüm / ilk / orta) | MAE ilk / orta |
|---|---|---|---|---|---|---|---|---|---|
| A: hep-medyan (taban) | 1,733 (1,614–1,856) | −0,08 | 0,476 | 0,142 | 0,052 | 0,261 | 0,590 | – | 1,603 / 1,863 |
| A: seviyeyi bilen medyan **(ayrıcalıklı: gerçek eğitim seviyesini kullanır)** | 0,825 (0,758–0,891) | 0,82 | 0,857 | 0,318 | 0,120 | 0 | 0 | – | 0,771 / 0,879 |
| B: HGB regresyon (26 ölçüm) | 1,547 (1,448–1,654) | 0,13 | 0,526 | 0,190 | 0,091 | 0,206 | 0,407 | 0,22 / 0,11 / 0,08 | 1,540 / 1,554 |
| B: ordinal HGB | 1,560 (1,464–1,662) | 0,16 | 0,534 | 0,178 | 0,145 | 0,214 | 0,411 | 0,21 / 0,13 / 0,06 | 1,499 / 1,621 |
| C1 ham | 1,159 (1,114–1,204) | 0,62 | 0,695 | 0,259 | 0,252 | 0,096 | 0,212 | 0,68 / 0,43 / 0,30 | 1,090 / 1,228 |
| **C2 ham** | **1,068 (1,031–1,107)** | **0,69** | **0,733** | 0,289 | 0,281 | 0,074 | 0,196 | 0,72 / 0,45 / 0,35 | 1,030 / 1,105 |
| C1 iz-nötr | 1,240 (1,196–1,287) | 0,57 | 0,663 | 0,246 | 0,232 | 0,117 | 0,255 | 0,63 / 0,40 / 0,29 | 1,186 / 1,293 |
| C2 iz-nötr | 1,196 (1,159–1,237) | 0,61 | 0,680 | 0,257 | 0,246 | 0,104 | 0,243 | 0,64 / 0,41 / 0,31 | 1,165 / 1,228 |

Ayrıcalıklı "seviyeye kısıtlı" tahmin (gerçek seviye dışındaki sınıflar sıfırlanır; model girdisi değil, yalnız seviye içi ayrımı görmek için), MAE / QWK:
B ordinal HGB 0,881 / 0,80; C1 ham 0,847 / 0,82; **C2 ham 0,803 / 0,81**; C1 nötr 0,853 / 0,81; C2 nötr 0,840 / 0,79; referans seviyeyi bilen medyan 0,825 / 0,82.
Yorum: seviye bilgisi verildiğinde CNN'ler seviye içi sınıfı seviyeyi bilen medyanla aynı düzeyde ayırıyor; yalnız C2 ham biraz daha iyi (0,803 vs 0,825; GA hesaplanmadı). C1 ham (0,847), C1 nötr (0,853), C2 nötr (0,840) ve B ordinal HGB (0,881) medyandan daha kötü.

Eşleştirilmiş farklar (ΔMAE, şube-bootstrap %95 GA; negatif = ilki daha iyi):
| Karşılaştırma | ΔMAE (GA) | ΔQWK |
|---|---|---|
| C2 ham − C1 ham | −0,091 (−0,113; −0,069) | +0,066 |
| C2 nötr − C1 nötr | −0,043 (−0,064; −0,022) | +0,049 |
| C1 nötr − C1 ham | +0,081 (+0,057; +0,105) | −0,058 |
| C2 nötr − C2 ham | +0,129 (+0,108; +0,150) | −0,076 |
| C1 ham − B ordinal HGB | −0,401 (−0,476; −0,328) | +0,468 |
| C2 ham − B ordinal HGB | −0,492 (−0,576; −0,413) | +0,535 |
| C2 nötr − B ordinal HGB | −0,363 (−0,442; −0,291) | +0,458 |

Kat bazında MAE (`sonuc_C_kat_mae.csv`): C2 ham 1,01–1,14; C1 ham 1,06–1,25; C2 nötr 1,15–1,28; B 1,45–1,77; hep-medyan 1,62–1,95. Her katta C2 ham < C1 ham < B.

## Eğitim süresi, VRAM, eğriler, aşırı uyum
- Koşu başına ortalama 6,9–7,7 dk (en uzun 9,5 dk); 20 koşu toplam ≈ 147 dk. VRAM (max_reserved) 2,77 GB, RTX 4060. Eğitimden önce GPU boştu (koddaki 3 GB eşik koruması).
- Eğitim kaybı sürekli düşerken held-out kaybı kat başına ortalama 1,6–2,6. epoch'ta dipte, sonra artıyor (C1 ham 1,89 → 2,04; C2 ham 0,351 → 0,375): aşırı uyum işareti,
  ama held-out MAE/QWK 3.–6. epoch arasında yaklaşık düz (C2 ham MAE 1,089 → 1,070; C1 ham 1,162 → 1,164): bozulan şey olasılık kalibrasyonu, sıralama değil.
  6 epoch önceden sabitlendi; epoch seçimi held-out'a bakılarak yapılmadı. Eğri: `egriler.png`, tablo `sonuc_C_egriler.csv`.

## Yorum ve sınırlar
1. CNN, klasik ölçümlerden belirgin iyi (C2 ham MAE 1,07 vs 1,55; GA'lar ayrık). Kazancın büyük kısmı ilkokul/ortaokul ayrımından geliyor (seviye hatası 0,41 → 0,20); seviye içinde Spearman düşük–orta (0,30–0,45): ince sınıf ayrımı sınırlı.
2. Ordinal (C2), C1'den hem ham hem nötr girdide iyi (GA 0'ı içermiyor); tek seed olduğundan seed yayılımı bilinmiyor.
3. İz-nötrleme MAE'yi 0,08 (C1) / 0,13 (C2) artırdı, QWK düştü. Bu **kesin sızıntı kanıtı değildir**; modelin kâğıt/kenar/tarama gibi istenmeyen görsel ipuçlarına bağımlı olabileceğinin
   olası bir göstergesidir. Alternatif açıklamalar: nötrleme gerçek çizim bilgisinin bir kısmını da siliyor (soluk renkler, maske hataları); nötr görüntüler farklı bir görüntü alanı.
   Nötr girdide de model B'den çok iyi (C2 nötr MAE 1,196, ΔMAE −0,36), yani sinyalin önemli kısmı çizim içeriğinden geliyor görünüyor; yine de P-şube protokolü okul yanlılığı riskini taşır (bkz. `kararlar.md`) ve bağımsız genelleme kanıtı değildir.
4. Seviye içi başarım seviyeyi bilen medyana yakın: sınıf düzeyi tahmini bu hâliyle esas olarak ilkokul/ortaokul ve kaba sıralama bilgisi veriyor. Gelişim yaşı ya da gerilik yorumu yapılmaz.
5. Tek seed, tek mimari; test seti kullanılmadı; D1 ve opsiyonel deneylere geçilmedi.
