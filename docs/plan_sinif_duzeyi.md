# Plan: Sınıf düzeyi tahmini, model birleştirme ve rapor bağlama

Durum: **taslak v2, onay bekliyor** (2026-11-30; denetleyici bulguları işlendi, aşağıda "Denetim sonrası değişiklikler"). Uygulama ve eğitim başlamadı (tarihsel; sonradan: A–D1, seed, komşu, sıcaklık ve nihai model tamamlandı, bkz. `docs/sinif_duzeyi_nihai.md`). Çizim modülü, `kido-development` dalı.

## Denetim sonrası değişiklikler (v1 → v2)
- **Kapsam daraltıldı:** çekirdek = A, B, C1, C2, D1. D2–D4, D6 ve ViT yalnız "A–B ve C sonucu anlamlıysa" kapısı geçilirse. **D5 (OOF duygu modeli) ve D6 (çok görevli, duygu başı) çıkarıldı:** ikisi yeni duygu modeli eğitimi demek, 2026-10-19 donma kararıyla çelişir; istenirse ayrı istisna kararı. Val'de `p_sad`–sınıf ilişkisi ön kontrolü kalır.
- **Öncelik sorusu:** `docs/kararlar.md` (2026-11-10) görüntü modülünü donmuş sayıp önceliği uçtan uca dilime vermişti; bu iş şimdi mi yapılacak, dilimden sonra mı → onay maddesi 0.
- **Bölme kararı açık:** okul bazlı bölme ilkesi ile şube bazlı CV arasındaki ilişki onay maddesi 1'de; seçilirse `kararlar.md`'ye yazılır. Şube bazlı CV okul izine karşı korumaz; bu yüzden **seviye içi metrikler (1–4 ve 5–8 içinde MAE/QWK) birincil rapora girer** ve D-okul tanılaması zorunlu.
- **Karar kuralı:** bootstrap birimi **şube** (öğrenci değil); aday sayısı önceden sabit (C: 4 yapılandırma, D1: 1 birleşik) ve nihai OOF "seçim yanlılığı var" notu taşır; seed şartı için C1/C2 kazananı 3 seed; "tekil model" = C1 (8 sınıf CE) ve en iyi klasik B modeli.
- **Birleştirme sızıntısı:** D2 ağırlıkları yalnız dış-kat-dışı OOF'ta seçilir ve dış katta sabit uygulanır (yoksa ağırlıksız); D3 gömmesi her katta o katın eğitim modelinden; D4 iç içe CV (yoksa iyimserlik yazılır); E3 sıcaklık ve "belirsiz" eşiği çapraz uydurulur.
- **Rapor dili:** tahmin ile kayıtlı sınıf arasındaki fark **hesaplanmaz, işaretlenmez, ⚠ ve görüşme önerilerine girmez**; kayıtlı sınıf yan yana basılmaz; `rapor_taslagi.md`'deki ondalıklı "3,4. sınıf" gösterimi aralık + dağılımla değişir. `MIN_FILL` altındaki çizimde tahmin "güvenilir değil"; rapora "tahmin ve yüzdelikler aynı ölçümlere dayanır, bağımsız kanıt değildir" notu. Alt grup hataları 2026-10-21 emsaliyle: ⚠ yok, sınırlama notu herkese aynı.
- Düzeltmeler: `StratifiedGroupKFold` (GroupKFold tabakalı değil; sınıf 1'de ≈ 30 şube, kat başı ≈ 6, kat başı yayılım raporlanır); MAE tabanı **hep-medyan sınıf** (MAE ≈ 2,0), başarı alt sınırı = B modelini ve hep-medyanı yenmek; beklenen MAE aralığı sonuçtan sonra revize edilmez; `plan.md` aşama 3 adı "Çizim yaşı" → "Sınıf düzeyi ve görev uyumu"; test, P-şube sonucuna göre yazılmış hükümle yalnız "çöküş var mı" kontrolü (olumlu iddia kanıtı değil); duygu çıktısı girdi olursa etiket değil görüntüden gelen tahmindir; A2'de kırpma kuralı çıkarsa çıkarımda aynı ön işlem uygulanır, KIDO dışı yüklemede geçerli değil; kapanışta çıktıların Drive'a taşınması ve `kararlar.md` kaydı.
Bu plan `docs/plan.md` aşama 3'ün kalan parçasıdır ("sınıf düzeyi tahmini"). Duygu sınıflandırıcısı donduruldu (2026-10-19);
bu plan onu değiştirmez, yalnız yeni bir sınıf düzeyi modeli ekler.

## Onay ve v3 kesinleştirmeleri (2026-11-30, kullanıcı onayı; karar kaydı `docs/kararlar.md`)
- Öncelik: sınıf düzeyi şimdi; bağımsız worktree. Protokol: şube bazlı 5 kat `StratifiedGroupKFold` (okul bazlı bölme ilkesine bilinçli istisna, okul yanlılığı riski kayıtlı). Test: yalnız nihai seçimden sonra bir kez "çöküş var mı" kontrolü, kanıt/seçim ölçütü değil. `report.py` `sinif_tahmini` anahtarı onaylı (geriye dönük uyumlu; tahmin gelişim yaşı/gerilik göstergesi değil). Duygu modeli donuk; çekirdek (A, B, C1, C2, D1) bitmeden opsiyonel mimari yok.
- **Karar ölçütü (deneylerden önce sabit; kod: `src/grade/metrics.py` sabitleri):** birleşik model tekilin yerine geçer ancak (1) eşleştirilmiş şube-bootstrap (B=1000, seed 42) ΔMAE GA üst sınırı < 0; (2) ortalama ΔMAE ≤ −0,03 ve > 2 × tekil modelin 3 seed'lik MAE SD'si (ddof=1); (3) 3 seed'in her birinde aynı-seed ΔMAE < 0; (4) ±1 doğruluğu > 0,005 düşmez. Kazanan ve en iyi tekil model aynı 3 seed'le. Aday sayısı sabit (B: 6, C: 4, D1: 1); seçim yanlılığı notu. Klasik model B'de "seed" = kat atama tohumu (42, 1, 2; modeller deterministik).
- Tahmin kuralı: olasılık veren modelde dağılım medyanı (MAE için), argmax (Accuracy/Macro-F1); regresyonda yuvarlama.

## 0. Ne yapılmayacak
- Çocuğa gelişimsel "geri/ileri" yargısı, ⚠, risk skoru, tanı dili yok. Tahmin "bu çizimin görsel örüntüleri X. sınıf çizimlerine benziyor" diye sunulur.
- Cinsiyet model girdisi olmaz, gruba özel eşik yok. Dosya adı, okul/şube kodu, görev etiketi girdi olmaz.
- Referans duygu modeli ve mevcut `.pt` dosyaları değişmez, üzerine yazılmaz. Ortak API/rapor altyapısı bu planın onayına kadar değişmez.
- Test seti seçim için kullanılmaz (bkz. 2.4).

## 1. Mevcut durum (ölçüldü 2026-11-30, `data/kido_metadata.csv`)

**Etiket.** Sınıf düzeyi dosya adının 2. parçasından (`101-3B-...` → 3). 1–8, 10 860 çizim, 5 430 öğrenci, her öğrencinin tam 2 çizimi (mutlu + üzgün), öğrenci tek sınıfta. Duygu her sınıfta tam dengeli.

| Sınıf | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| train | 516 | 648 | 1392 | 1366 | 1316 | 1088 | 912 | 604 |
| val | 88 | 106 | 268 | 230 | 232 | 186 | 166 | 110 |
| test | 140 | 130 | 272 | 274 | 292 | 206 | 200 | 118 |

Dengesiz: en büyük sınıf (3) %17,8, en küçük (1) %6,9. Hep-3 tahmini ≈ %17,8 doğruluk (şans tabanı); hep-4/5 ile MAE ≈ 2,0.

**Sızıntı riskleri (asıl bulgu).**
1. **Şube sızıntısı (en önemli).** 32 okul, 492 şube (`okul-sınıf+harf`), şube başına medyan 10 öğrenci. **Şube sınıfı tamamen belirler.** Bölme öğrenci bazlı olduğu için şubeler bölümlere dağılıyor: test çizimlerinin %98,7'si, val çizimlerinin %99,6'sı train'de de bulunan şubelerden. Aynı şubenin çocukları aynı gün/öğretmen/kâğıt/tarama partisiyle çizmiş olabilir; model sınıf yerine şube izini öğrenip iyimser sonuç verebilir. Resmi test de bu riski taşıyor (test–train okul örtüşmesi %100).
2. **Okul ≈ eğitim seviyesi.** 1xx okullar yalnız 1–4, 2xx okullar yalnız 5–8. İlkokul/ortaokul ayrımı okul izinden (kâğıt, tarama) öğrenilebilir; sınıf 4↔5 sınırı en çok etkilenecek.
3. **Dosya adı.** Sınıf adın içinde: yükleme ve veri yolu `Image.open` ile yalnız piksel okur, ama metadata tabloları modele girmemeli (kod kuralı + test).
4. **Piksel ipuçları.** İlk örnekleme (600 görüntü): hepsi 512×362 (1 tanesi 512×366), RGB, 300 dpi, EXIF yok, dosya boyutu sınıfla belirgin değişmiyor. 8 örnek görüntüde yazı görünmüyor; kenarlarda tarama gölgesi/çizgisi var. Kenar şeridi ve gömülü metin için tam tarama yapılacak (adım A2).
5. **Normlarla döngüsellik.** Ölçüm normları gerçek sınıfa göre; tahmin edilen sınıfla "akran" seçmek aynı bilgiyi geri besler. Akran karşılaştırması **kayıtlı sınıfla** kalır, tahmin yalnız ayrı bilgi (bkz. 4).
6. Duygu modeli (referans) train'de eğitildi: train tahminleri aşırı güvenli; stacking/füzyonda girdi olarak ancak out-of-fold (OOF) ya da val üzerinden kullanılabilir.
7. Test seti duygu ve görev uyumu için kullanıldı (hash `docs/kararlar.md`); sınıf düzeyi yeni bir iş, kullanımı ayrı karar (bkz. 2.4).

## 2. Değerlendirme protokolü (eğitimden önce sabitlenir)

### 2.1 Geliştirme havuzu ve bölmeler
- **Geliştirme havuzu = train + val** (9 228 çizim, 4 614 öğrenci). Resmi test kilitli.
- **Birincil protokol P-şube:** 5 katlı **şube bazlı** (`GroupKFold`, grup = okul+şube, sınıfa göre tabakalı, seed 42) çapraz doğrulama. Tüm model seçimi, hiperparametre, birleştirme ağırlığı, stacking bu OOF tahminlerle. Şube dışarıda bırakılınca şube izi işe yaramaz; sonuç daha güvenilir ve muhtemelen daha düşük.
- **Karşılaştırma protokolü P-öğrenci:** mevcut `bolum` bölmesi (train eğit, val değerlendir; öğrenci bazlı). Şube sızıntısı dahil. **P-öğrenci − P-şube farkı sızıntı tahminidir**, raporlanır.
- **Tanılama D-okul:** leave-school-out (okul grubu) küçük bir kontrol (yalnız klasik model + 1 CNN); okul izi sınıfı ne kadar etkiliyor. Eğitim seviyesi okulla özdeş olduğu için ilkokul/ortaokul ayrımında beklenen düşüş yorumlanır.
- **Olumsuz kontrol (A3):** modelden *okul kimliği* tahmin ettirilir (klasik özellikler + CNN gömme, öğrenci bazlı CV); sınıf bilgisi sabitken okul ne kadar ayrılabiliyor? Yüksekse sinyalin bir kısmı okul izidir.

### 2.2 Metrikler (hepsi OOF/val üstünde, öğrenci bazlı bootstrap %95 GA)
Accuracy, Macro-F1, MAE (sınıf cinsinden), QWK (ikinci dereceden ağırlıklı), ±1 sınıf doğruluğu, karışıklık matrisi (satır-normalize). Ek: ilkokul/ortaokul sınır hatası (4↔5), "uzak hata" payı (|fark| ≥ 3), sınıf başına MAE, ordinal olasılık kalibrasyonu (ECE, beklenen sınıfın sapması). Alt grup (cinsiyet, görev) yalnız raporlanır, eşik ya da girdi değil. Seed başına yayılım ölçülür; 1 puandan küçük accuracy farkları (≈ 0,05 MAE) tek seed'le yorumlanmaz.
- **Birincil metrik: MAE** (sıralı yapıyı yakalar), ikincil QWK. Karar kuralı (önceden): bir yöntem tekilden "daha iyi" sayılır ancak **OOF MAE farkının öğrenci-bootstrap GA'sı 0'ın tamamen altındaysa ve fark seed yayılımından büyükse**; aksi hâlde sadeliği tercih edilir (tekil model).

### 2.3 Taban çizgileri (yorum için)
Hep-3 (şans), eğitim seviyesi biliniyormuş gibi sınıf ortalaması (üst sınır tipi değil, tarif), yalnız ölçümlerle klasik model.

### 2.4 Test seti kararı (kullanıcıdan onay gerekir)
Önerilen: test **bir kez**, tüm seçimler dondurulup yapılandırma hash'i ve plan commit'inden sonra, yalnız nihai tekil + nihai birleşik modele bakmak için kullanılır (`docs/plan_test_metrikleri.md`'deki yöntem: önceden yazılmış hüküm, tahmin dosyası hash'i `docs/kararlar.md`'ye). Test şubeleri train'de de olduğundan test sonucu **şube sızıntısına açık, iyimser** bir üst sınır olarak etiketlenir; birincil sonuç P-şube'dir. Test, seçime hiçbir aşamada girmez. Alternatif: testi hiç kullanmamak (yalnız P-şube).

## 3. Aşamalı deney planı

Hepsi `src/` altında, notebook'ta mantık yok. Deneyler `deneyler.csv` yerine bu işin kendi kaydına yazılır (aşağıda "Çıktı yeri"); şema bu iş için `grade_experiments.csv`: tarih, deney adı, aile, hedef tipi, boyut, seed, protokol, kat, MAE, QWK, Macro-F1, accuracy, ±1, not. Başarısız ve işe yaramayan deneyler de satır alır.

### Aşama A: veri ve sızıntı denetimi (CPU, GPU yok)
- A1. Etiket ve dağılım doğrulama testi (`tests/`: dosya adı → sınıf, sınıf-eğitim seviyesi uyumu, öğrenci tek sınıfta, şube sınıfı tek).
- A2. Tüm 10 860 görüntü: boyut, kenar şeritleri (tarama gölgesi) istatistiği, gömülü yazı için basit tarama (koyu, ince, köşelerde tekrarlayan bileşenler), sınıfa göre dağılım. Bulgu: ya "temiz" ya da **kırpma/maskeleme kuralı** (örn. dış %3 kenar beyaza); karar bulguya göre, belgelenir.
- A3. Okul kimliği olumsuz kontrolü (klasik özellikler; sonra CNN gömmesiyle).
- A4. P-şube katlarının üretimi ve dondurulması (`data/grade_folds.csv`, sha256 `docs/kararlar.md`'ye).

### Aşama B: klasik özellik taban çizgisi (CPU, GPU yok)
- B1. Özellik tablosu: `src/measurements/metrics.py` ölçümleri (doluluk, ağırlık merkezi, kutu, çeyrek, renk, çizgi, bileşen) **tüm 10 860 çizim için** (norm tablosu yalnız train; yeni, ayrı çıktı; ölçüm sürümü 3, maske değişmez). ~dakikalar (çok işlemli).
- B2. Modeller (sklearn; yeni bağımlılık yok): (a) çok sınıflı lojistik regresyon, (b) `HistGradientBoosting` sınıflandırma, (c) `HistGradientBoosting`/ridge **regresyon** + eşik (sıralı), (d) kümülatif eşikli ordinal lojistik (iki ikili "≥k" sınıflandırıcı yaklaşımıyla; `mord` eklenmez).
- B3. **Özellik grubu katkısı:** kompozisyon / renk / çizgi / hepsi, çıkarma ve tek grup; permütasyon önemi (şube gruplu). Soru: bu ölçümler sınıf bilgisi taşıyor mu?
- Çıktı: ölçümlerle sınıf tahmini "gerçekten bir şey öğreniyor mu" cevabı; CNN'e eklenti olup olmayacağına kanıt.

### Aşama C: derin modeller (GPU; **başlamadan onay**)
Referans: `convnext_tiny`, 320px (kararı: ≥320px; 320px mevcut ve hızlı), ImageNet ön eğitimli, beyaz pad kare, mevcut `build_transforms`. Güncel önkoşul testi: `--quick` yerelde.
- C1. **8 sınıf çapraz entropi** (baseline).
- C2. **Ordinal:** (i) regresyon (SmoothL1, çıktı ≈ sınıf), (ii) CORAL/kümülatif ikili baş (7 eşik), (iii) soft/Gauss etiket yumuşatma ile 8 sınıf (komşu sınıf cezası düşük). Hepsi aynı gövde, farkı yalnız baş+kayıp.
- C3. **Veri artırma:** `temel` (çevirme + küçük döndürme) vs `renk` (+ renk bozma): sınıfla ilişkili renk kullanımı bilgi olabilir, artırma bunu bozar; ikisi karşılaştırılır. Dikey kırpma/ölçekleme yok (boyut bilgisi anlamlı).
- C4. **ViT:** torchvision `vit_b_16` (224px; konum gömmesi yeniden örneklenerek 320px olabilir) ya da `swin_t`. 8 GB'ta batch 8–16, accum. **Ön koşullu:** C1–C2 ölçümlerden CNN'in sınıfla ilişkili bilgi öğrendiği kanıtlanırsa, tek yapılandırma, 1–2 seed. Mantık: veri 10 bin çizim, ViT küçük veride CNN'e geri kalma eğiliminde ve çözünürlüğe duyarlı; bu yüzden öncelik düşük, ölçerek karar.
- Bütçe tahmini (320px, convnext_tiny, yerel RTX 4060 16×2): ≈ 8–10 dk/8 epoch/çalıştırma (duygu işiyle aynı büyüklük; sınıf başına dengesizlik için sınıf ağırlığı/dengeli örnekleme ayrı bir kolda). 5 kat × 3 baş tipi × 1 seed ≈ 2,5 saat; kazanan yapılandırma 3 seed ≈ +2 saat. Hepsi sıralı, tek GPU, yerelde; Colab ve yerel aynı anda koşmaz.
- Çıktılar: OOF olasılık matrisleri (`oof/` altında, deney başına CSV), kat başına `.pt` **kaydedilmez** (yalnız son seçilen yapılandırma tüm havuzla yeniden eğitilir ve kaydedilir; checkpoint'ler diske sığar ve dağınık kalmaz).

### Aşama D: birleştirme (D1–D5, yalnız C sonrası ve bulguya göre)
Her biri tekil baseline ile **aynı OOF katlarında** karşılaştırılır, kural 2.2.
- D1. **Soft voting:** CNN tohumları (ve klasik model) olasılıklarının ortalaması. Ucuz, önce bu.
- D2. **Ağırlıklı soft voting:** ağırlıklar yalnız OOF üzerinde, iç içe (nested) değil basit ızgara, ağırlıkları seçerken aynı OOF'a bakmak iyimser: ağırlıklar 2 katın OOF'una ayarlanıp kalan katlarda değerlendirilir (ya da ağırlıksız kalınır).
- D3. **Özellik füzyonu:** CNN gömmesi (dondurulmuş) + ölçüm vektörü → küçük baş (lojistik/ordinal). Aşama B'de ölçümler sınıf bilgisi taşıyorsa anlamlı.
- D4. **Stacking:** yalnız OOF üstünde meta model (düzenli lojistik / ordinal). İç içe OOF olmadan seviye-1 tahminlerinde meta eğitimi sızdırır: meta model **dış katlarda** eğitilip dışarıda değerlendirilir. Meta girdi: CNN olasılıkları + klasik model olasılıkları (+ duygu modeli çıktısı, bkz. D5).
- D5. **Duygu modeli çıktısı sınıf özelliği mi?** Referans duygu modeli yalnız val'de dürüst (train'de aşırı uygun). Ucuz ön kontrol: val'de `p_sad` ile sınıf ilişkisi (Spearman, mutlu/üzgün ayrı). Anlamlı değilse duygu çıktısı sınıf modeline girdi yapılmaz; anlamlıysa OOF duygu modeli (5 kat, ≈ 40 dk GPU, ayrı onay) gerekir.
- D6. **Çok görevli öğrenme (sınıf + duygu):** ortak gövde, iki baş (sınıf, duygu). Duygu modeli donduğu için **ayrı bir deney**, mevcut modeli değiştirmez. Soru: duygu doğruluğu 0,81'den düşmeden sınıf MAE'si iyileşiyor mu, ya da ters. Kayıp ağırlığı (1:1, 1:0,5) küçük ızgara. Yalnız C'de ordinal baş çalışırsa denenir.
- **Çıkarım:** D1 (ve D3 koşullu) en ucuz ve en olası; D4 yalnız D1–D3'te çeşitlilik varsa; D6 en pahalı, sona. "Hepsini uygulamak zorunda değiliz": D2 ve ViT'i veri belirlerse atlarız, nedenini yazarız.

### Aşama E: nihai seçim ve rapor
- E1. Seçilen en basit modelin tüm havuzla yeniden eğitimi (aynı hiperparametre), donmuş kayıt (`docs/kararlar.md`).
- E2. Test seti **bir kez** (2.4 onaylanırsa), önceden yazılmış hükümle.
- E3. Kalibrasyon: sıcaklık ölçeği OOF'ta; tahmin belirsizliği için (a) beklenen sınıf ± std, (b) %80 olasılık kütlesini içeren en küçük bitişik aralık (ör. "3–5. sınıf"), (c) olasılık dağılımı çubuğu, (d) güven düşükken "belirsiz" (eşik OOF'ta önceden).

## 4. Rapor bağlama (ortak altyapı değişmeden, onaydan sonra)
Mevcut: `report.build_report` → `model_olcumleri` (görev uyumu, ayrışma), akran yüzdelikleri kayıtlı sınıfa göre (`norms.norm_group(grade, emotion)`). Taslak raporda (`docs/rapor_taslagi.md`) "Sınıf düzeyi tahmini (henüz yok)" satırı zaten ayrılmış.

Önerilen ayrı bölümler (birbirine karışmaz):
1. **Tahmin edilen sınıf düzeyi** (yeni `sinif_tahmini` anahtarı): beklenen/en olası sınıf, %80 aralık, olasılık dağılımı, belirsizlik notu, sürüm (`GRADE_MODEL_VERSION`, model hash'i). Dil: "görsel örüntüler X. sınıf çizimlerine daha yakın"; kayıtlı sınıfla fark "gelişim" olarak yorumlanmaz (⚠ yok, sapma etiketi yok). Model sınırlama notları herkese aynı (şube/okul izi, KIDO'ya özgü, tarama koşulu, eğitimsel örneklem).
2. **Duygusal temaya ilişkin model çıktısı:** mevcut görev uyumu/ayrışma bölümü olduğu gibi (ruh hali değil).
3. **Gerçek sınıf düzeyindeki akranlarla görsel özellik karşılaştırması:** mevcut sınıf × görev normları, **kayıtlı** sınıfla.
4. **Nesnel özet:** mevcut beş metin ölçümü + JSON'daki bütün ölçümler.

Kayıtlı sınıf yoksa (KIDO dışı yükleme): tahmin norm seçmek için **kullanılmaz** (döngüsellik ve hata yayılımı); sınıf kullanıcıdan istenir. Bu ayrı bir karar ve KIDO dışı alan farkı (tarama/kâğıt) doğrulanana kadar sınıf tahmini KIDO dışı görsellerde "doğrulanmadı" etiketiyle sunulur.

Teknik: yeni modül `src/grade.py` (model, çıkarım, kalibrasyon, bölüm üretimi); `report.py` yalnız yeni anahtarı ekler (ortak API değişikliği olarak ayrı onay). `PATHS` ve `model_normlari.csv` düzeni korunur.

## 5. Çıktı yeri ve tekrarlanabilirlik
- Bu worktree'de bütün yeni çıktı: `data/ciktilar/` (kod `PATHS` fallback ile aynı, `CIZIM_DRIVE` ayarlanmaz). Veri `data/kido*` **salt okunur**: orijinal repodan `CIZIM_ROOT`/yol ile okunur (worktree'ye kopyalanmaz); mevcut Drive checkpoint'leri **yalnız okunur**, `deneyler.csv`'ye yazılmaz.
- Tohumlar sabit (42, 1, 2); `torch.backends.cudnn.deterministic` kapalı kalır (hız); seed yayılımı zaten ölçülüyor.
- Başarısız ve nötr sonuçlar dahil her çalıştırma `grade_experiments.csv` ve `docs/sinif_duzeyi_deneyler.md`'ye yazılır.
- Testler: etiket, katlar (şube başına tek kat, sınıf tabakası), ordinal başlar (eşik monotonluğu), metrikler (MAE/QWK elle hesaplı küçük örnek), sızıntı (katlar arasında ortak şube yok).

## 6. Riskler ve kabul edilen sınırlar
- Şube sızıntısı sonuçları şişirir; bu yüzden birincil protokol şube dışı. Beklenti: sınıfı tam doğru bilmek zor (komşu sınıflar çizim olarak çok benzer); makul hedef MAE ≈ 1,3–1,6 ve ±1 doğruluğu ≈ %55–65 (tahmin, ölçmeden doğrulanmadı; hedef ölçüt değil, beklenti).
- Örneklem tek ilin (Şanlıurfa) okulları; genellenebilirlik bilinmiyor.
- 4↔5 sınırı okul seviyesiyle karışık.
- Sınıf düzeyi çizim yaşına tam eşdeğer değil (aynı sınıfta yaş farkı, tekrar eden öğrenci); "çizim yaşı" demeyiz.
- Normlar ile tahmin arasındaki döngüsellik (madde 1.5) ve kayıtlı sınıf yokken tahminle norm seçilmemesi.

## 7. Onayınızı beklediğimiz kararlar
0. **Öncelik:** 2026-11-10 kararı uçtan uca dilimi öne almıştı. Sınıf düzeyi şimdi mi (yalnız A, B, C1, C2, D1 çekirdeği), yoksa dilimden sonra mı?
1. **Protokol:** birincil = şube bazlı 5 kat (train+val havuzu); öğrenci bazlı bölme yalnız karşılaştırma. Uygun mu?
2. **Test seti:** 2.4'teki "yalnız nihai, bir kez, iyimser üst sınır olarak etiketli" mi, yoksa hiç kullanılmasın mı?
3. **Karar kuralı:** MAE farkı bootstrap GA ve seed yayılımına göre, sadelik tercih (2.2).
4. **Kapsam:** ViT ve çok görevli yalnız koşullu/son; D3–D5'in sırası bulguya göre. Onay.
5. **Rapor:** `sinif_tahmini` ayrı bölüm, kayıtlı sınıfsız norm seçilmez; `report.py`'ye anahtar ekleme (ortak API) ayrı onayla.
6. **GPU:** aşama A–B (CPU) onayla hemen başlanabilir; **aşama C başlamadan ayrıca onay** (talimatınız gereği).

## 8. Aşama C yürütme notu (2026-12-02)
İz-nötr girdi deneyi (ham vs nötr, aynı katlar/mimari/seed) plana eklendi ve C1/C2 ile birlikte 20 koşu olarak tamamlandı; tasarım, sonuçlar, süre/VRAM, aşırı uyum ve yorum `docs/sinif_duzeyi_c.md`'de. En iyi: C2 ham (MAE 1,068). D1, ViT, birleşik modeller, test kontrolü ve rapor entegrasyonu başlamadı (kullanıcı onayı bekliyor).

## 9. D1 soft voting: önceden sabitlenen adaylar (2026-12-02, sonuçlara bakılmadan yazıldı)
C aşaması doğrulayıcıdan GEÇTİ (`docs/dogrulama/2026-12-02-sinif-duzeyi-c.md`) ve kullanıcı C sonuçlarını kabul etti; D1 için mevcut OOF çıktıları kullanılır, **yeni eğitim yok**.
- Ham ve iz-nötr yaklaşımlar **ayrı** değerlendirilir; ham ile nötr modeller birbirine karıştırılmaz.
- Olasılık uyumu: yalnız gerçek sınıf olasılığı üreten modeller birleştirilir. C1 (softmax), C2 (kümülatif lojitlerden monoton sınıf dağılımı), B ordinal HGB (kümülatif olasılıktan dağılım). **`hgb_regresyon` ve `ridge_regresyon` olasılık üretmediği için birleştirilmez; regresyon çıktısı sınıf olasılığına dönüştürülmez.** Birleştirmeden önce olasılıkların geçerliliği (toplam 1, ≥0), sınıf başına ortalama olasılık/sınıf sıklığı, güven (ortalama max olasılık, entropi), log-loss/Brier ve modeller arası beklenen sınıf uyumu raporlanır.
- Sabit adaylar (aday sayısı 4, seçim yanlılığı notu taşır): her girdi türü için (a) **D1a = ortalama(C1, C2)**, (b) **D1b = ortalama(C1, C2, B ordinal HGB)**; eşit ağırlık, ağırlık seçimi yok (D2 yapılmaz). Tahmin = ortalama dağılımın medyanı (MAE), argmax (Acc/F1).
- Karşılaştırma: her aday kendi girdi türündeki en iyi tekil modele (C2) ve C1'e karşı, eşleştirilmiş şube-bootstrap (B=1000, seed 42). Karar kuralı 2.2: (1) ΔMAE GA üst sınırı < 0 ve (4) ±1 düşüşü ≤ 0,005 şimdi, (2) ve (3) yalnız 3 seed ile değerlendirilebilir (şu an yalnız seed 42 var): bu yüzden D1 sonucu **ön sonuçtur, kesin seçim 3 seed sonrası**.
- Ek raporlar: MAE, QWK, ±1, ±2, tam sınıf doğruluğu, mutlak hata dağılımı, Spearman (tüm/ilk/orta), seviye içi metrikler; seviyeyi bilen medyan ayrıcalıklı; C2 ham'ın seviyeyi bilen medyana karşı seviyeli MAE farkı (≈ 0,022) için eşleştirilmiş şube-bootstrap GA.
- Test seti yok; opsiyonel mimari, nihai seçim, rapor entegrasyonu yok. (Tarihsel; sonradan nihai model seçildi ve test bir kez kullanıldı: `docs/sinif_duzeyi_nihai.md`. Rapor entegrasyonu hâlâ yok.)

## 10. D1 sonucu (2026-12-02)
D1 `docs/sinif_duzeyi_d1.md`'de: D1a/D1b hiçbiri en iyi tekil C2'ye karşı kural 2.2'yi geçmedi (ham: ΔMAE −0,004/+0,009; nötr D1a −0,023, eşik −0,03 altı). Seed 42 ön sonucu; 3 seed koşu planı (asgari 20 koşu ≈ 2,4 saat) ve komşu-toleranslı ordinal ek deney planı (`docs/plan_komsu_tolerans.md`) onay bekliyor. D2–D4, ViT, test kontrolü, rapor entegrasyonu başlamadı.

## 11. 3 seed sonucu (2026-12-03)
`docs/sinif_duzeyi_seed.md`: ham girdide tohum 42/1/2 ile C2 > C1 her tohumda (ΔMAE −0,077, kural 2.2 geçti), D1a > C2 değil (ΔMAE −0,011, eşik −0,03). Nötr girdide ek tohum yok. Komşu-toleranslı deney sonradan tamamlandı (`docs/sinif_duzeyi_komsu.md`, iyileşme kanıtlanmadı, C2 kalır). Sıradaki onay bekleyenler: test çöküş kontrolü (yalnız nihai seçimden sonra tek sefer), rapor entegrasyonu.
