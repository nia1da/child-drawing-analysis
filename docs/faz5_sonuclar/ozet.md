# DiaGraMo Faz 5, Aşama 0 ve CPU pilotları: sonuç özeti (2026-12-02)

Plan: `docs/plan_diagramo_faz5.md` (onay kararları ve §C pilot protokolü çalıştırmadan önce sabitlendi). Çıktılar: `data/handwriting/diagramo_dev/phase5/` (git dışı); bu klasördeki CSV'ler yalnız özet tablolardır (kişisel veri yok). Kod: `src/handwriting/diagramo/phase5.py`, `geom5.py`; testler `tests/test_diagramo_phase5.py`.
**Bağımsızlık uyarısı:** dış katlar Faz 1–3'te görüldü; buradaki hiçbir sonuç tamamen bağımsız doğrulama değildir. Pilot sonuçları **yalnız iç CV'dir** (dış test kayıtlarına tahmin yapılmadı; `phase5 checks`: pilot dosyalarında dış test kaydı 0, test kümesi kaydı 0, bir okul birden çok iç katta 0). Eski test kümesi açılmadı; GPU kullanılmadı.

## 1. Aşama 0: S0 ve S0n (dış CV; 5 kat x 3 tekrar; okul bootstrap %95 GA)
H0: bu altyapının P2a uydurması Faz 3 OOF'uyla aynı (en büyük |fark| 1,8e-15).
| yöntem | 3 madde QWK | MAE | sayfa düzeni | harf biçimi | düzeltmeler |
|---|---|---|---|---|---|
| **S0** P2a (tarihsel; dış sonuca bakılarak seçilmişti) | 0,527 [0,451; 0,593] | 0,562 | 0,577 | 0,570 | 0,435 |
| **S0n** P2a-nested (doğrulayıcı referans; 10 yapılandırma/havuz iç CV, 1-SE kuralı) | **0,488** [0,410; 0,551] | 0,591 | 0,543 | 0,545 | 0,378 |
| S0n − S0 | **−0,039** [−0,051; −0,025] | +0,029 [0,018; 0,041] | −0,034 | −0,025 | −0,057 |
**Yorum:** S0n − S0 ≈ −0,04 farkı büyük ölçüde (ama yalnız) seçim iyimserliğidir (16 aday → 1; sabit yapılandırma): S0n ayrıca 10 adayla sınırlı, 1-SE parsimoni kuralını ve yoğunluk bloğunu çoğu maddede dışlamanın maliyetini de içerir; bu paylar ayrıştırılmadı. Dürüst iç içe prosedürde taban ≈ 0,49. S0n'in seçimleri: sayfa düzeni ve harf biçiminde P2 havuzu (yoğunluk bloğu seçilmedi; blok al payı %0), düzeltmelerde blok %65 oranında alındı (yoğunluk bloğunun yalnız düzeltmelerde değeri var). Yeni prosedürler **S0n'e göre** değerlendirilecek.

## 2. İç-CV pilotu (dış-eğitim kümeleri rep 0 x 5, iç 4 kat x 2 tohum = 10 değer/yöntem; taban P2a_fixed@a)
Taban iç QWK 0,503 (eğitim ≈ 270 kayıt; dış CV sayılarıyla doğrudan kıyaslanamaz). "Umut" = ortalama ΔQWK ≥ +0,02 ve ≥ 7/10 pozitif; "elendi" = ΔQWK ≤ 0 ya da ≤ 4/10 pozitif. 10 değer örtüşen verilere dayanır, bağımsız değildir; çözünürlük ≈ 0,02–0,03.

**Tek bir ailede (ham sürekli çıktı, yuvarlama):**
| yöntem | QWK | ΔQWK | pozitif | MAE (Δ) | karar |
|---|---|---|---|---|---|
| OL sınıf-ağırlıklı (OLc) | 0,532 | +0,029 | 10/10 | 0,618 (+0,036) | umut (MAE kötüleşiyor) |
| MLP çok görevli (MLPmt) | 0,525 | +0,021 | 9/10 | 0,609 (+0,027) | umut (zayıf) |
| OL çocuk-eşit ağırlık | 0,510 | +0,007 | 7/10 | | belirsiz |
| HGB, Ridge, ENet, RF-çocuk/sınıf ağırlık, RF/ET/OL diğer yapılandırmalar | 0,47–0,50 | −0,03…0 | ≤ 5/10 | | **elendi** (HGB, Ridge, ET **ayarsız tek yapılandırma**; ENet'in iç `cv=4`'ü okul gruplu değil, alfa gevşek seçilmiş olabilir: eleme kötümser olabilir) |
| P2 (yoğunluk bloksuz) | 0,498 | −0,005 | 3/10 | | elendi (blok iç CV'de +0,005; dış CV HA1'in küçük etkisiyle uyumlu) |

**Yeni özellik blokları (aynı modelin bloksuz hâline göre):** B1 (harf biçimi) tutarlı fayda: OL +0,042 (0,483 → 0,525), RF +0,028 (0,489 → 0,517), kazancın maddelere dağılımı modele göre değişiyor: RF'de harf biçimi +0,051 (düzeltmeler +0,016); OL'de düzeltmeler +0,074 (−0,052 → +0,022), harf biçimi +0,040, sayfa düzeni +0,012. **B1, MAE güvenlik kısıtını (≤ +0,01) geçen tek umutlu yol** (OL+B1 +0,006; RF+B1 −0,022); ama tek başına eşiğin sınırında (OL+B1 +0,021, 8/10 "umut"; RF+B1 +0,014, "belirsiz"). Metin sürümü proxy kontrolü (dogrulayici): B1 özellikleri ile sınıf (3/4) arasında |ρ| ≤ 0,18; sınıf içinde özellik–hedef ilişkisi aynı işaret ve benzer büyüklükte (ör. loops_per_comp–sayfa düzeni 0,54 / 0,60): belirgin karıştırıcı yok. **B2, B3, B4 tek başına fayda yok (elendi).** Tüm bloklar birlikte ≈ B1 (OL 0,522, RF 0,513, ET 0,508).

**Çıktı işleme (kesim noktası ve açılım) en büyük kaldıraç:**
- SPREAD (tek parametre k: ortalama korunarak tahmin yayılımı; iç OOF'ta öğrenilir): kendi tabanına göre +0,006 (OLc) ile +0,108 (ölçeksiz kolda ET) arası; çoğu yöntemde +0,03…+0,08; çoğunda 10/10, bazılarında (OL C0,1/C0,3 dahil) 9/10 pozitif. En iyiler: **SPREAD(ET@a+B1..B4) 0,590, SPREAD(RF@a+B1) 0,587** (taban 0,503; +0,08).
- CUTS (monoton 4 kesim; **plandan sapma:** < 15 kayıtlı düzeyin komşu kesimi birleştirilip aranmak yerine varsayılan değerde (1,5/2,5/3,5/4,5) sabit tutulur; sonuçlar yine 1–5 ölçeğinde): +0,03…+0,06; SPREAD tek parametre olduğundan genelde ondan iyi ya da eşit. En iyi CUTS(RF@a+B1) 0,564.
- Topluluk (RF+OL+ET(+HGB)) **ham hâlde fayda vermedi** (−0,003…−0,012); kesim/açılımla birlikte tek modelden iyi değil (CUTS(ENS) 0,536 ≈ CUTS(P2a) 0,537).
- **MAE bedeli:** her çıktı işleme MAE'yi kötüleştiriyor (tabana göre +0,055…+0,136; çoğu +0,07…+0,10) (tahminler uçlara açılıyor; QWK uç düzeylerde doğru tahminleri ödüllendirir, MAE hatayı da büyütür). Bu, plandaki güvenlik kısıtıyla (MAE farkı ≤ +0,01) **çelişir**: kesim/açılım kullanan hiçbir prosedür kısıtı geçemez. Karar kullanıcıya ait (bkz. rapor): ya birincil metrik QWK iken MAE kısıtının gevşetilmesi ya da QWK−λ·MAE birleşik hedefi.

**Ölçeksiz kol (P4a tabanlı, render artırmalı; taban P4a_fixed@sfa iç QWK 0,455):** ham RF/ET/P4 aileleri tabanın altında ya da eşit (elendi); **SPREAD(ET@sfa) 0,529 (+0,075), SPREAD(P4a) 0,523 (+0,068)**, CUTS +0,05; MAE +0,06…+0,10. Ölçeksiz kolda da kazanç çıktı işlemeden geliyor.

## 3. Hesaplama maliyeti (CPU, 4 işçi; bellek ayrı izlenmedi)
| iş | süre |
|---|---|
| geom5 blok çıkarımı (447 kayıt) | 118 s |
| pilot: base 70 iş + models/weights/blocks 200 iş + sf 40 iş | ≈ 2 + 5 + 4 dk |
| S0n (15 iş: 5 kat x 3 tekrar; 10 yapılandırma x 3 madde x 8 iç fit) | 489 s |
| iç 4 kat x 3 madde fit süresi (sn): OL 0,8–6; RF 8–10; ET 5,6; HGB 1,3; MLP 5,7 | |
Plandaki 2–4 günlük tahmin pilot ölçeğinde gereksizdi (toplam ≈ 30 dk); tam S1/S2 için bu sayılardan saatler.

## 4. Sınırlamalar
- Pilot iç-CV skorları, aynı iç sonuçlara bakarak yöntem eleme/seçme (kazananın laneti) içerir; yalnız S1/S2 aday seçmek için kullanılır, doğrulayıcı kanıt değildir. Kesim pilotunda çapraz öğrenilen kesimler küçük bir sızıntı payı taşır (OOF tahminleri kat j etiketini görmüş modellerden gelir); S1'de bu yok.
- CatBoost/LightGBM/XGBoost **koşulmadı** (kurulu değil, kurulum onayı bekliyor). HGB (sklearn gradyan artırma) elendi; CatBoost'un sıralı artırmasının küçük veride farklı davranması dışlanamaz.
- Madde bağlama/zincirleme ve yığınlama pilotu bu turda yapılmadı (OOF girdi için ikinci düzey iç CV gerekir; yöntem eleme sırasına göre ikinci planda).
- B5 (8 px/mm), satır/bölge CNN ve tüm görüntü modelleri GPU/sonraki turda.
- Etiket gürültüsü ve kısıtlı aralık: QWK'yi yükselten uç tahmin açılımı MAE'yi kötüleştirir; "daha iyi" metrik seçimine bağlıdır.
