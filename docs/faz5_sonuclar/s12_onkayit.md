# DiaGraMo Faz 5: S1/S2/S1s/S2s ön-kayıt (dış CV'den ÖNCE sabitlendi; 2026-12-02)

Bu belge, dış-CV sonuçları görülmeden yazıldı. Dış katlara bakarak prosedür, aday listesi ya da karar kuralı değiştirilmez. S2, S1'in dış sonuçlarına göre yeniden tasarlanmaz.
Kapsam: yalnız DiaGraMo el yazısı modülü; eski test kümesi kapalı; GPU yok (G0 ayrı); gerçek fotoğraflarda başarı doğrulanmış değildir.

## 1. Kullanıcı kararı (2026-12-02) ve uygulanışı
- QWK–MAE ödünleşimi için iki kol: **P** (yalnız QWK, λ = 0) ve **B** (dengeli: seçim ölçütü J = QWK − λ·MAE, **λ = 1**, ön-kayıtlı). Pareto analizi için λ = 0,5 ve 2 de koşulur (keşifsel; birincil aileye girmez).
- Seçim yalnız iç CV'de (dış-eğitim kümesi içinde 4 kat okul gruplu x 2 tohum = 8 iç skor). Dış katlar hiçbir seçimde kullanılmaz.
- Birincil raporlama metriği: üç HLS maddesinin ortalama QWK'si (özgün 1–5 ölçek); MAE ve madde bazlı QWK de raporlanır.

## 2. Prosedürler
| ad | havuzlar (özellik kümeleri) | not |
|---|---|---|
| S1 | p2, a | P2 ve P2a havuzları; model + HPO + son-işlem seçimi |
| S2 | p2, a, a+B1, p2+B1, a+B1+B2+B3+B4, a+B1+B5 | S1'in üst kümesi; B1 öncelikli, B2–B4 yalnız birleşik olarak, B5 (8 px/tb + satır özetleri) |
| S1s | sf, sfa | ölçeksiz kol (P4/P4a özellikleri; eğitim render artırmalı; değerlendirme özgün render) |
| S2s | sf, sfa, sfa+B1 | S1s üst kümesi (B1 artırma render'larında da çıkarıldı) |
Ölçeksiz kolda (S1s/S2s) artırmalı eğitim 6x veri olduğundan aday modeller alt kümedir: OL_tum_C0.03, OL_secilen_C0.3, RF_tum, ETg_l2_m0.6, XGB_a (S2s: 5 x 3 havuz = 15 aday).
Her prosedür x {P, B} = 8 birincil sonuç; ayrıca λ = 0,5 ve 2 (Pareto).

**Aday modeller** (basitten karmaşığa; 1-SE bağ kırma sırası; hepsi iç CV'de değerlendirilir): OL_tum_C0.03, OL_secilen_C0.1, OL_secilen_C0.3, OLc (sınıf-dengeli ordinal lojistik), RF_secilen, RF_tum, RFg_l5_m0.3, ETg_l2_m0.6, XGB_a, CB_a.
Gerekçe (iç-CV pilotları, `pilot_ozet.csv`): küçük ızgaralı RF/ET/HGB ve LightGBM/XGBoost/CatBoost ham skorda P2a tabanını (0,503) anlamlı geçmedi (≤ +0,010, en iyisi CB_a/XGB_a 0,513, "belirsiz"); LightGBM ek bilgi vermediği için çıkarıldı (XGB ile benzer). Bu nedenle model ailesi ayrımı tek yapılandırmaya dayanarak yapılmadı: her aile için ≥ 2 ızgara noktası denendi (RFg 6, ETg 4, HGBg 2, LGB 2, XGB 2, CB 2). OLc pilotta +0,029 (MAE kötü); son-işlemle birlikte iç seçime bırakıldı. MLPmt (çok görevli MLP, pilot +0,021 'umut') bu turda yalnız uygulama maliyeti/çok çıktılı arayüz nedeniyle S1/S2'ye alınmadı (eleme değil). RFg_l5_m0.3 ve ETg_l2_m0.6 ızgara noktaları pilot son-işlemli iç skorlarının en iyileri oldukları için seçildi. Aşama A (yalnız iç OOF) bu belgeden ≈ 12 dk önce başlamıştır; dış sonuç üretilmeden önce sabitlendi.

**Son-işlem** (basitten karmaşığa): `none` (yuvarlama), `spread` (ortalamayı koruyan açılım, k ∈ [1, 2], QWK ile), `cuts` (4 monoton kesim; komşu düzeylerden biri < 15 kayıtlıysa o kesim varsayılan 1,5/2,5/3,5/4,5'te sabit).
Parametreler yalnız **eğitim katındaki OOF** tahminlerinden öğrenilir. İç skor: her iç kat j için parametreler yalnız diğer iç katların OOF'unda öğrenilir ve j katında değerlendirilir (çapraz uydurma). Sınırlama: diğer katların OOF tahminlerini üreten modeller j katının etiketini görmüştür (küçük, dolaylı sızıntı; pilotta da aynı). Dış test kaydı hiçbir parametreye girmez.

**Madde bağlama / yığınlama:** pilotta (`pilot_chain.csv`) üç maddenin iç-OOF sürekli tahminleri üzerinde Ridge ile bağlama kendi tabanına göre ΔQWK ≈ −0,04…0 (≤ 5/10 pozitif), **elendi** (yalnız doğrusal Ridge bağlama sınandı; doğrusal olmayan bağlama sınanmadı). Topluluklar (RF+OL+ET) pilotta tabana göre ≤ 0 → S1/S2'ye alınmadı. İkisi de kesin elenmiş sayılmaz; yalnız bu turda eklenmedi.

## 3. Seçim kuralı
Her dış kat, hedef ve λ için: adaylar x son-işlem seçeneklerinin 8 iç skorunun J ortalaması; en iyi J'nin 1 standart hatası içindeki en basit seçenek (sıra: havuz sırası, model sırası, son-işlem sırası) seçilir. Seçilen aday dış-eğitimin tamamında yeniden uydurulur; son-işlem parametreleri iki tohumun iç OOF'larının birleşiminden öğrenilir; dış test kümesi bir kez tahmin edilir.

## 4. Değerlendirme ve karar kuralları (dış CV: aynı 5x3 katlar; S0n ile aynı)
- Birincil karşılaştırma referansı **S0n** (P2a-nested: 0,488). Tarihsel S0 (0,527) ayrıca raporlanır. Yeni sonuçlar aynı dış katlarda üretildiği için tam bağımsız doğrulama değildir (dış katlar daha önce görüldü).
- Ölçüm: ΔQWK(ortalama 3 madde) = prosedür − S0n; okul-küme bootstrap (1000, eşli) %95 GA; p = ΔQWK ≤ 0 çekim payı; **Holm** düzeltmesi 8 birincil karşılaştırma üzerinde (S1P, S1B, S2P, S2B, S1sP, S1sB, S2sP, S2sB).
- **Doğrulanmış iyileşme:** ΔQWK ≥ +0,03 **ve** Holm-düzeltmeli p < 0,05 **ve** hiçbir maddede ΔQWK < −0,03 **ve** ortalama MAE farkı ≤ +0,01. Bunlardan biri sağlanmazsa sonuç **keşifsel** olarak raporlanır (elenmez, doğrulanmış denmez). Bu kural P ve B kollarına aynı uygulanır; P kolu QWK'yi yükseltip MAE'yi bozarsa keşifsel kalır.
- Daha küçük kazançlar (< +0,03) keşifsel.
- Pareto: her (λ) için dış QWK ve MAE (3 madde ortalaması) tablosu/grafiği; λ = 0,5 ve 2 yalnız keşifsel.
- Seçim iyimserliği için: iç J(seçilen) ile dış sonuç yan yana raporlanır.
- 0,6–0,7 QWK kanıtlanmış bir tavan sayılmaz.

## 5. Bilinen sınırlamalar (önceden)
- Aday x son-işlem seçenek sayısı büyük (S2: 60 aday x 3 = 180 seçenek/madde); 1-SE kuralı iyimserliği azaltır, kaldırmaz; dış sonuçlar S0n'den küçük çıkabilir.
- İç skorlar 8 değerin ortalaması ve örtüşen verilere dayanır (bağımsız değil).
- Ölçeksiz kolda S2s'in B1'i artırma render'larında yeniden çıkarılmıştır; B5 ölçeksiz kola alınmadı.
- Gerçek fotoğraflarda başarı doğrulanmamıştır; sonuçlar tablet render'ına aittir.

## 6. Hesaplama ve yeniden üretilebilirlik
Ortam: git dışı `.venv-hw` (sürümler `docs/requirements_hw.txt`); ortak venv değiştirilmedi. Önbellek: `OUT/phase5/cache/s12_in_*` (aşama A), `s12_out_*` (aşama B); kesintide devam eder. İşçi sayısı 4.
