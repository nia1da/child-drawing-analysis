# DiaGraMo el yazısı, Faz 5: model optimizasyon planı (taslak, onay bekliyor; 2026-12-02)

Durum: **yalnız plan.** Kod yazılmadı, eğitim başlatılmadı, GPU kullanılmadı. Faz 4 (fotoğraf sondası) askıda; hazırlıklar korunuyor. Kapsam: yalnız DiaGraMo el yazısı modülü.
Kurallar (değişmedi): eski test kümesi kapalı; ana veri salt okunur; çıktılar `data/handwriting/diagramo_dev/phase5/` (git dışı); commit/push yok; diğer worktree'lere dokunulmaz; paket kurulumu, GPU kullanımı, ağırlık indirme **ayrı onay** ister (§9); dinamik (SVC hız/basınç) özellikler statik modele girdi olmaz; yaş/sınıf/cinsiyet/grup/şehir girdi değil; distilasyon yok.

## 1. Hedef ve başarı ölçütü
- **Birincil:** özgün görüntüde 3 HLS maddesinin (sayfa düzeni, harf biçimi, düzeltmeler) ortalama QWK'si. İkincil: MAE, madde bazlı QWK/MAE, ±1 içinde oran. Karşılaştırma noktası **P2a: 0,527** (MAE 0,562; 3 tekrar, okul bootstrap GA yaklaşık ±0,07).
- P2a'nın 0,527'si **iyimserdir**: 16 aday arasından dış katlardaki sonuca bakılarak seçildi ve yerel yoğunluk özelliği (HA1) dış kat tanılarıyla bulundu. Bu yüzden "P2a'yı geçmek" muhafazakâr bir eşiktir; ama P2a'nın tahmini Faz 5 prosedürlerinin tarafsız tahminiyle birebir kıyaslanamaz (bkz. §6, §10).
- **Çözülebilirlik sınırı:** eşli (aynı çocuk) fark GA'ları ≈ ±0,02–0,03. Yani **ΔQWK < ~0,03 gerçek sayılmaz.** Tek tek 0,01'lik "iyileştirmelerin" peşine düşmek gürültüyü eğitmektir.

## 2. Veri ve yapıdan çıkan kısıtlar (önceki bulgular)
| bulgu | sonucu plana |
|---|---|
| n = 447 kayıt, 227 çocuk (çocuk başına ≈ 2 kayıt), 28 okul; dış kat ≈ 90 kayıt | Derin ağ fine-tuning'i aşırı uyum açısından çok riskli; küçük, düzenlenmiş modeller öncelikli |
| Etiketler 2–4'e yığılmış (düzey 1: 12 kayıt, düzey 5: 54); modeller 1 ve 5'i neredeyse hiç tahmin etmiyor | **Eşik/kesim noktası optimizasyonu** ve ağırlıklandırma en ucuz kaldıraç |
| Çocuk içi tutarlılık: düzeltmeler ρ 0,46, harf biçimi 0,65 (etiket gürültüsü/çocuk bileşeni); derecelendirici uyumu veri setinde yok | QWK tavanı bilinmiyor (muhtemelen 0,6–0,7); 0,6 üstü beklenmemeli |
| Frozen ResNet18 tek başına 0,385–0,406; füzyon P4'e +0,07 (post-hoc), P2'ye +0,01 | Görüntü yolu özellik yoluna ikincil; kazanç sınırlı ve belirsiz |
| Düzeltmeler zayıf (≈ 0,43 P2a; yoğunluk özellikleri +0,05 kazandırdı); en güçlü statik ilişki mürekkep birikimi | Yeni özellik aramasının en umutlu hedefi düzeltmeler ve harf biçimi |
| Nested seçim ≈ sabit yapılandırma (Faz 1: −0,00) | HPO tek başına büyük kazanç vaat etmez |
| Metin sürümü (sınıf 3/4) ile sayım özellikleri ρ 0,33–0,41 | Yeni özelliklerde metin uzunluğu karıştırıcısı bayrağı sürdürülür |
| Kurulu: sklearn 1.6.1 (RF, ExtraTrees, HistGradientBoosting), torch 2.11 + torchvision, scipy, skimage. **Yok:** lightgbm, xgboost, catboost, timm, transformers, peft, optuna | Boosting/ViT yöntemleri paket + indirme onayı ister |
| RTX 4060 8 GB; önceki ölçüm: convnext_tiny 448 px batch 16 ≈ 5 GB | ResNet18/EffNet-B0/ConvNeXt-T 512 px sığar; ViT-B tam fine-tune sığmaz (LoRA/son bloklar) |

## 3. Değerlendirme çerçevesi (aşırı uyumu önleyen çekirdek)
1. **Dış katlar aynı** (`cv_outer_folds.csv`, sha256 `f88c9e5f…`; 5 kat x 3 tekrar, okul gruplu). Dış kat test kayıtları hiçbir seçimde, ayarda, özellik/ön işleme kararında kullanılmaz.
2. **Prosedür = seçim algoritmasının tamamı.** Her dış katta, yalnız dış-eğitim kısmında **iç 4 katlı okul gruplu CV** (iç CV 2 farklı bölme tohumuyla tekrarlanır; iç OOF QWK ortalaması) ile yapılandırma, özellik bloğu ve topluluk bileşenleri seçilir; seçilen yapı dış-eğitimde yeniden uydurulur; dış test bir kez tahmin edilir. Dış sonuç, prosedürün tarafsız tahminidir.
3. **Parsimoni kuralı:** iç CV'de en iyi skorun 1 standart hatası içinde en basit yapı seçilir.
4. **Dış değerlendirme bütçesi:** Faz 5'te dış katlarda yalnız **7 önceden tanımlı prosedür** (S0, S0n, S1–S4 ve ölçeksiz kol S1s, S2s; §5) bir kez değerlendirilir (her biri aynı 5 kat x 3 tekrar; S4 istisnası §5). Prosedür içeriği dış sonuca bakarak değiştirilmez. Yeniden koşu yalnız **dış sonuç görülmeden** (birim test/tutarlılık kontrolüyle) saptanmış uygulama hatası için; "hata" kararını sonuca bakarak vermek yasak, her yeniden koşu gerekçesiyle kayda geçer. Ara keşif **yalnız iç CV üzerinde** yapılır ve dış sonuç görülmeden yapılır.
5. **Doğrulayıcı aile (tek referans):** **S1–S4 − S0n** (S0n = P2a-nested, adil prosedür-prosedür kıyas; 4 karşılaştırma). Birincil metrik: 3 madde ortalama QWK. Çiftli okul bootstrap'ında (1000 çekim, aynı çekimler) her karşılaştırma için tek yönlü p = (ΔQWK ≤ 0 çekim oranı); **Holm** bu p'lere uygulanır (eşdeğeri: α/k düzeyli GA). Prosedürler iç içe olduğundan Holm muhafazakârdır (kabul). **Artımlı katkılar (S2−S1, S3−S2, S4−S3) ve S0'a (iyimser P2a) göre farklar yalnız açıklayıcıdır;** "S4 en iyi" çıksa bile artımlı katkı doğrulanmış sayılmaz. Madde bazlı QWK ve MAE **güvenlik kısıtıdır, doğrulayıcı hipotez değildir** (düzeltmesiz, bilgi amaçlı).
6. **Karar kuralı (önceden):** bir prosedür yalnız şu durumda "iyileşme" sayılır: ΔQWK(3 madde, S0n'e göre) ≥ +0,03 ve Holm-düzeltmeli p < 0,05 **ve** güvenlik kısıtları: hiçbir maddede ΔQWK < −0,03 ve ortalama MAE farkı ≤ +0,01. Aksi hâlde "kanıtlanmadı".
   **İç CV kuralları:** (a) 1-SE'deki SE = iç kat QWK'lerinin (okul bazlı katlar) ortalamasının standart hatası (iç bölme tohumları ve katlar birlikte; iç katlar bağımsız sayılmaz, SE yaklaşık ve muhafazakâr yorumlanır); (b) **yığınlama/meta-model** üçüncü bir iç katman gerektirir ya da meta-model yalnız iç OOF tahminleri üzerinde ve sıfır-serbestlikli (eşit ağırlık/tek ağırlık parametresi) tutulur: serbest meta-öğrenici yok; (c) **madde bağlama/zincirleme** girdileri her zaman OOF tahmin olmalı (eğitimde iç OOF, testte dış-eğitimle uydurulmuş model); (d) kapı eşiği iç CV çözünürlüğüyle uyumlu: ≥ +0,03.
7. **Sızıntı:** gömme/PCA/ölçekleme/özellik seçimi/eşik optimizasyonu/PCA boyutu yalnız ilgili eğitim satırlarında. Çocuğun iki kaydı aynı kata (okul bazında zaten). Test kümesi kapalı. Tüm tohumlar, sürümler, girdi hash'leri kayıt altında.
8. **Tarafsız son tahmin:** Faz 5 sonunda seçilen prosedürün **gerçekten tarafsız** tek bir ölçümü yalnız yeni veri/kapalı test kümesiyle mümkündür; test kümesini açma kararı kullanıcıya aittir (öneri: proje sonunda tek seferlik, önceden bildirilmiş).

## 4. Yöntemlerin değerlendirmesi ve önceliği
Beklenen katkı, maliyet ve risk: **ön-bilgi tahminleridir (ölçüm değil)**; ΔQWK = P2a'ya göre. **Literatür notları (kaynaklar bu plan hazırlanırken kısa web aramasıyla ve bellekten alındı; ayrıntılı doğrulanmadı, atıf ve sıfatlar ihtiyatla okunmalı; beklenen katkı aralıkları örtüşür ve toplanamaz, tavan 0,6–0,7 civarı olabilir):** ordinal kayıplar/CORN-CORAL (Cao, Mirjalili, Raschka 2020; Shi, Cao, Raschka 2023: kayıp, ağırlık paylaşımı olmadan sıralı tutarlılığı sağlar; deneyleri büyük/orta veri kümelerinde, küçük veri kanıtı yok); küçük tabular veride ağaç toplulukları rekabetçi, TabPFN/vakıf modeller küçük veride iddialı ama kıyaslama ayarları tartışmalı (TabArena, 2025); DINOv2 donuk özellik + doğrusal başlık güçlü, tam fine-tuning küçük veride aşırı uyum ve özellik bozulması riski taşıyor (DINOv2, 2023; Kumar ve ark., 2022; PEFT çalışmaları); bu plan hazırlanırken DiaGraMo statik HLS tahminine doğrudan kıyaslanabilir bir çalışma tespit edilmedi (kısa arama; sistematik tarama yapılmadı) (DiaGraMo verisini kullanan yayınlar çevrimiçi kinematik ve disgrafi sınıflamasına odaklanıyor).

| # | yöntem | beklenen katkı | maliyet | aşırı uyum riski | gerekçe / not | öncelik |
|---|---|---|---|---|---|---|
| 1 | **Ordinal çıktı: eşik (kesim) optimizasyonu** (sürekli tahmin → iç CV'de QWK-optimal kesimler; kısmi sınıf ağırlığı; alternatif: **izotonik/doğrusal yeniden ölçekleme** iç OOF üzerinde) | +0,01–0,04 | düşük (CPU) | düşük-orta (2–4 parametre/madde; iç CV'de) | Etiketler yığılı, tahminler 2–4'e büzülüyor; QWK yuvarlama kesimlerine duyarlı. **Seyrek uç kuralı:** kesimler monoton; bir uç düzey için eğitimde < 15 kayıt varsa komşu düzeyle birleştirilerek kesim aranır (düzey 1 = 12 kayıt: 1–2 birleşik); kesim sayısı ≤ 4; kaba ızgara (0,1 adım) | **1** |
| 2 | **Topluluk** (RF + OL + HistGB/ExtraTrees; sabit eşit ağırlık ya da iç CV yığınlama) | +0,01–0,03 | düşük | düşük | Faz 1–3'te füzyon/ensemble kısmen denendi (E1) ama kayıtlı iç CV prosedürüyle değil | **2** |
| 3 | **Yeni geometrik özellik blokları** (§7) | +0,02–0,04 (özellikle düzeltmeler, harf biçimi) | orta (CPU, çıkarım saatler) | **yüksek** (447 örnek; çok özellik) | HA1 kanıtı: tek blok +0,05 düzeltmelerde; blok bazlı ekleme, iç CV'de | **3** |
| 4 | **Satır/bölge düzeyi özellikler** (özellikleri satır başına hesapla, sayfa düzeyinde özet: medyan/IQR/min/maks/en kötü satır) | +0,01–0,03 | orta | orta | Düzeltmeler ve harf biçimi yerel olaylar; mevcut özellikler sayfa ortalaması. Zaten satır segmentasyonu var | **3** (4. blok) |
| 5 | **Madde bağlama:** zincirleme/yığınlama (madde A'nın tahmini madde B'ye girdi), çok çıktılı modeller (sığ MLP / indirgenmiş rank), çok görevli ağ (§5-S4) | +0,00–0,02 | düşük (CPU) | orta | Harf biçimi ↔ düzeltmeler/sayfa düzeni ilişkisi bilinmiyor; önce korelasyon tanısı | **4** |
| 6 | **Hiperparametre optimizasyonu (mevcut geometrik)**: RF (yaprak, max_features, derinlik), OL (C, özellik seçimi eşiği q), seçilen özellik sayısı; rastgele arama (≤ 40 deneme/madde, iç CV) | +0,00–0,02 | düşük | orta (iç CV gürültüsü) | Faz 1: nested ≈ sabit (−0,00); büyük kazanç beklenmez | **4** |
| 7 | **Alternatif sınıflandırıcılar:** HistGradientBoosting, ExtraTrees, GradientBoosting (kurulu); regresyon + kesim, sıralı ayrıştırma (Frank-Hall); L1/elastic-net sıralı model (özellik seçimi q eşiğine alternatif); **CatBoost/LightGBM/XGBoost yalnız kurulu yöntemler topluluğa değer katarsa** (paket onayı o zaman istenir) | +0,00–0,02 | düşük-orta | orta (ayar) | Ağaç toplulukları küçük/orta tabular veride rekabetçi (Grinsztajn ve ark. 2022); n ≈ 360 eğitim satırında HistGB varsayılanla RF/ET'den kötü olabilir (iç bölme gerekir); çeşitlilik topluluğa değer katar | **4** |
| 8 | **Etiket dengesizliği ve çocuk yapısı:** karekök ters-frekans ağırlıkları, sıralı ayrıştırma, bulanık (yumuşak) etiketler; **çocuk başına eşit ağırlık** (her çocuğun iki kaydı toplamda 1) | +0,00–0,02 (eşiklerle örtüşür) | düşük | düşük | #1 ile birlikte değerlendirilir; ayrı kazanç beklenmez | **5** |
| 9 | **Donuk gömme: alternatif omurgalar** (EfficientNet-B0/ConvNeXt-T, DINOv2-S/B, CLIP), yüksek çözünürlük ve satır kırpıkları (satır gömmesi → ortalama/maks havuz) + PCA | **−0,05…+0,03** | orta (çıkarım; ağırlık indirme onayı) | orta (PCA boyutu iç CV) | Faz 3 dersleri: **geç füzyon negatifti** (F2L −0,053, P2'ye göre); erken füzyon F4E +0,068 ama post-hoc ve P4'e göre; gömme tek başına 0,385; çözünürlüğe duyarlı (düşük çözünürlükte 0,28; dışa uzanımda çöküş) ve ölçeği örtük taşıyor. Yani P2a'ya göre kazanç belirsiz; tahmin Faz 3'ten kalibre edildi. DINOv2'nin ince çizgi yazıda doğrudan kanıtı yok. Baz model: S3'te **P2a özellikleri + erken füzyon** (F2E tarzı); ölçeksiz kolda P4a + erken füzyon (F4E tarzı) | **5** |
| 10 | **ResNet18 fine-tuning** (ordinal başlık, artırma, erken durdurma) | −0,05…+0,03 (tek başına), füzyonda +0,00–0,03 | **yüksek (GPU)** | **çok yüksek** | n = 447; B donuk 0,41 < A 0,50; ince ayar küçük veride özellik bozabilir | **6** (kapı sonrası) |
| 11 | **EfficientNet-B0 / ConvNeXt-T / DINOv2-S (LoRA) fine-tuning** | belirsiz, ≈ #10 | çok yüksek (GPU) | çok yüksek | ConvNeXt-T 448 px/16 sığar; DINOv2 tam fine-tune aşırı uyum riskli (PEFT çalışmaları) | **7** (yalnız #10 umut verirse) |
| 12 | **Fine-tune + geometrik özellik füzyonu** (geç füzyon, ya da geometrik tahmin üstüne artık/kalibrasyon) | #10'a bağlı | yüksek | yüksek | Füzyon Faz 3'te en faydalı yaklaşım; erken füzyon ağırlıklı (ölçek ve PCA) | **7** |
| 13 | **Ordinal kayıplar** (CORN, CORAL, EMD/yumuşak etiket, sınıf dengeli CE) — yalnız sinir ağı yolunda | +0,00–0,02 (ağ varsa) | düşük ek | düşük | CORN ağırlık paylaşımı kısıtı olmadan sıralı tutarlılık; küçük veride kanıt yok | **7** (ağla birlikte) |
| 14 | **Çok görevli öğrenme (üç madde, ortak gövde)** | ±0,02 | orta | orta | Küçük veride düzenleyici olabilir; negatif aktarım riski; tek görevliyle iç CV'de karşılaştırılır | **6** (ağla) |
| 15 | **Yüksek çözünürlüklü özellik çıkarımı** (render 8 px/mm, ince çizgi/kıvrım) | +0,00–0,02 | orta (CPU, 4x süre) | düşük | v2 kalınlık-dayanıklı; yoğun/ince bölgelerde (düzeltmeler) ayrıntı yardımcı olabilir; yalnız statik görüntüden | **5** (blok 3'ün parçası) |
| 16 | TabPFN / tabular vakıf modeli | belirsiz | orta (paket+ağırlık+lisans) | düşük | 5 düzeyli ordinal ve 447 kayıt için kanıt yok; **planın dışında bırakıldı** | — |
| 17 | Dışlananlar: distilasyon (karar), dinamik girdi (kural), yaş/sınıf/cinsiyet/grup/şehir girdisi (kural), tam sayfa çoklu ölçek TTA (fotoğraf aşaması) | | | | | — |

**Öncelik mantığı:** (i) en ucuz, en kanıta yakın kaldıraçlar önce (kesimler, topluluk, özellik blokları); (ii) CPU'da ve mevcut paketlerle yapılabilenler (HistGB, ExtraTrees, sklearn MLP) önce; (iii) GPU gerektiren ve aşırı uyum riski en yüksek yöntemler (fine-tuning) **kapı** arkasında: iç CV'de donuk gömme + özellik füzyonu en az +0,02 vermedikçe açılmaz.

## 5. Prosedürler (dış katlarda değerlendirilecek; her biri öncekini kapsar)
| kod | içerik | donanım |
|---|---|---|
| **S0** | P2a (referans; Faz 3 OOF'u olduğu gibi; ayrıca "P2a-nested": aynı yapının iç CV'de yeniden seçilmiş sürümü, H0 kontrolü) | CPU |
| **S1** | P2a özellikleri + iç CV'de seçilen: model ailesi (RF/OL/HistGB/ExtraTrees), HPO (rastgele arama), **kesim optimizasyonu**, sınıf ağırlığı, **topluluk** (eşit ağırlık ya da yığınlama) | CPU |
| **S2** | S1 + yeni özellik blokları (§7; blok başına iç CV'de al/alma) + madde bağlama (zincir/yığın; OOF girdi) | CPU |
| **S0n** | **P2a-nested (doğrulayıcı referans):** özellik havuzu = P2 özellikleri + P2a yerel yoğunluk bloğu; blok al/alma iç CV'de; aynı katlarda | CPU |
| **S1s, S2s** | **Ölçeksiz paralel kol** (fotoğraf hedefi / Faz 3 "P4 korunur" kararı): S1 ve S2'nin P4a tabanlı (23 ölçeksiz + yoğunluk, render artırma) sürümleri; kendi referansı P4a (0,458). Aynı kurallar; doğrulayıcı aileye girmez (açıklayıcı) | CPU |
| **S3** | S2 + donuk gömme füzyonu (ResNet18 mevcut; alternatif omurga/yüksek çözünürlük/satır gömmesi; iç CV'de seçim) | CPU/GPU* |
| **S4** | S3 + fine-tune edilmiş görüntü modeli (ordinal başlık; **çok görevli tek ağ** birincil; üç tek-görevli ağ 3x maliyet, yalnız kapıda umut verirse; geç füzyon). **Dış katta yalnız 5 kat x 1 tekrar (donanım kısıtı):** bu 5x1 sonucu hiçbir karar/genişletme ölçütü değildir; S4, S1–S3'ün aynı 5 kat x 1 alt kümesine göre eşli ΔQWK ile kıyaslanır; tam 15 kat yeni onay ister | GPU* |
\*S3'ün yeni omurgaları ve S4 için GPU/ağırlık onayı §9'da.
Kapılar (iç CV, dış sonuç görülmeden): S2 → S3'e geçiş için S3 bileşeninin iç CV'de S2'ye göre ≥ +0,03; S3 → S4 için fine-tune bileşeninin (smoke test + iç CV) füzyonda ≥ +0,03 (iç CV çözünürlüğü ≈ 0,03; daha düşük eşik rastgele geçilebilir). Kapı geçilmezse prosedür dış katta değerlendirilmez (dış bütçe boşa harcanmaz) ve "kapıda elendi" diye raporlanır.

## 6. P2a ile adil karşılaştırma
- S0 = Faz 3 OOF'u (dış sonuca göre seçilmiş; iyimser). **S0n = P2a-nested** (havuz §5'te tanımlı; blok al/alma iç CV'de; dış katlarda bloğun kaç kez "al" seçildiği raporlanır). S0 − S0n farkı **aday-seçim iyimserliğini (16 aday → 1)** ölçer; bu, Faz 1'de nested ≈ sabit bulunan **yapılandırma-ızgarası iyimserliğinden** ayrıdır. Doğrulayıcı kıyas S0n'e göre; S0'a göre fark bilgi içindir.
- Yeni özellik blokları dış kat tanısı olmadan tanımlanır (aşağıda). P2a'nın yerel yoğunluk bloğu "bilinen, seçim-kirli" olarak işaretlenir ve S1–S4'e dahildir.

## 7. Yeni özellik blokları (önceden; hepsi statik görüntüden)
Çıkarım 4 ve 8 px/mm; v2 kalınlık-dayanıklı iskelet temelli. Blok başına ≤ 15 özellik; blok iç CV'de bir bütün olarak alınır/alınmaz.
- **B1 Harf biçimi:** iskelette eğrilik istatistikleri (medyan/IQR, yüksek eğrilik payı), halka/döngü sayısı ve kapalılığı, uç ve kavşak noktası yoğunluğu, bileşen başına yuvarlaklık/sıkılık, ince-kalın çizgi kararlılığı (yarıçap CV).
- **B2 Düzeltmeler:** üst üste binme/karalama (yoğunluk dağılımı kuyrukları, P2a bloğunun ötesi), vuruş yeniden izleme proxy'si (iskelet çakışma), delik/lekelenme bölgeleri, silinti benzeri açık-koyu bölge sayıları, bileşen başına mürekkep yoğunluğu aykırılığı.
- **B3 Sayfa düzeni:** satır başı/sonu hizası ve üst-alt kenar boşluğu dağılımı, satır aralığı düzgünlüğü (eğrisel taban çizgisi), kelime/bileşen boşluğu dağılımı (yüksek momentler), satır uzunluğu profili.
- **B4 Satır düzeyi özetler:** mevcut özelliklerin satır başına hesaplanıp sayfaya özetlenmesi (medyan, IQR, en kötü satır, ilk/son satır farkı).
- **B5 Yüksek çözünürlük:** B1–B2'nin 8 px/mm sürümü ve ince çizgi ayrıntıları.
Karıştırıcı kontrolü: sayım türü özelliklerde `comps_per_line` biçimi (metin uzunluğundan bağımsız normalizasyon) ve sınıf içi ilişki raporu sürdürülür. Blok seçimi iç CV'de; "tüm blokları ekle" varsayılanı yok.

## 8. Hesaplama ve takvim (tahmini; ölçülecek)
*Düzeltme (denetim sonrası):* 8 px/mm çıkarımı ≥ 4x süre (Faz 3'te 4 px/mm: 447 x ~20 varyant ≈ 26 dk/10 işçi baz alınarak tek görünüm 8 px/mm ≈ 5–10 dk); iç içe yığınlama ve HistGB eklenirse CPU toplamı **2–4 gün** olabilir; toplam küçük fit sayısı ≈ (60–200 yapılandırma) x 8 iç x 15 dış x 3 madde ≈ 20 000–70 000.
- **CPU (S0–S2):** özellik çıkarımı (B1–B5) ≈ 1–3 saat (10 işçi); iç/dış CV: iç 4 kat x 2 tohum x aday sayısı (≈ 60–200 yapılandırma/madde) x 15 dış kat ≈ saatler (RF/OL/HistGB küçük). Tahmini toplam 1–2 gün.
- **GPU (S3 yeni omurga):** gömme çıkarımı 447 x (birkaç görünüm/satır kırpığı) ≈ dakikalar–yarım saat/omurga.
- **GPU (S4):** ResNet18/ConvNeXt-T, ~512 px, batch 16, AMP: bir fit 5–10 dk (20 epoch; **ölçülecek**); iç CV 4 kat x 2 tohum + dış 15 kat ≈ 15 x 9 = 135 fit ≈ 11–22 saat bir yapılandırma için; bu yüzden yalnız **tek yapılandırma** (iç CV'de smoke test + en fazla 3 ön-kayıtlı ön ayar) ve dış katlarda 5 kat x 1 tekrar ilk aşama; tüm tekrarlar kapı geçilirse.
- Bellek: ConvNeXt-T 448 px/16 ≈ 5 GB; DINOv2-B yalnız donuk çıkarım; ViT-B tam fine-tune ve ≥ 1024 px tam sayfa fine-tune sığmaz (LoRA/son bloklar, kırpık).

## 9. Onaylar (ayrı, aşamalı)
1. **Plan onayı** (bu belge).
2. **Paket kurulumu** (kurulu değil: catboost, lightgbm, xgboost; timm, transformers/peft, optuna). **Önerim: şimdilik hiçbiri**; önce kurulu yöntemler (RF, ExtraTrees, HistGB, OL, sklearn rastgele arama). Paket yalnız kurulu yöntemlerin topluluğa değer kattığı iç CV'de görülürse ve ayrı onayla; o durumda mevcut `.venv`'e (yeni venv yok), sürüm sabitlenerek, `requirements.txt`'in Colab'a sabitli sürümleriyle çakışma kontrolü ve sürüm kaydıyla.
3. **GPU kullanımı:** S3 yeni omurga çıkarımı ve S4 (smoke test önce).
4. **Ağırlık indirme/ağ erişimi:** DINOv2, EfficientNet vb. (şu an önbellekte yalnız ResNet18 ve ConvNeXt-T).
5. Eski test kümesi: kapalı; açma kararı yalnızca sende.

## 10. Sınırlamalar ve riskler
- Tüm beklenen katkılar öncül tahminidir; çoğu iç CV gürültüsüyle ayırt edilemeyebilir (çözünürlük ≈ 0,03).
- İç CV'de çok sayıda yapılandırma seçmek iç skoru şişirir (kazananın laneti); parsimoni kuralı ve iç CV tekrarı kısmen korur; dış sonuç bunu ölçer.
- 227 çocuk/28 okul: okul düzeyi bağımsız örnek sayısı küçük; GA'lar yalnız okul örneklemesini yansıtır.
- Etiket güvenilirliği bilinmiyor; QWK tavanı < 1 ve muhtemelen 0,6–0,7. Gerçek bir "en yüksek" performans sınırı iddia edilemez.
- Tablet render'ına ilişkin sonuçlar fotoğrafa **doğrulanmamıştır**; Faz 5 sonuçları gerçek fotoğraf başarısı hakkında hiçbir şey söylemez. Fotoğraf dayanıklılığı sonraki aşamada.
- Peer referans tabloları değişmez: "bu veri setindeki yazılar" referansı; yaş/sınıf normu ya da klinik değerlendirme değildir.
- Dış bütçe 7 prosedürle sınırlı; yalnız birincil metrik (S1–S4 − S0n, Holm) doğrulayıcıdır; madde bazlı QWK ve MAE güvenlik kısıtıdır, düzeltmesizdir.
- **Dolaylı dış-kat bilgisi:** Faz 1–3 sonuçları görüldü (v2/P2 tercihi; Faz 1 sabit yapılandırmaları val dahil seçildi; HA1 bloğu Faz 3 dış kat tanılarına dayanıyor; B2 bloğu bununla ilişkili). S1–S4 başlangıç noktası bu bilgiyle **kirlidir**; S0n de aynı havuzu paylaştığından kıyas kısmen dengelenir, ama mutlak QWK'ler iyimserdir.
- **Metin sürümü sızıntısı:** satır/bileşen sayısı türü yeni özellikler metin sürümünü (sınıf 3/4) dolaylı taşıyabilir; yeni bloklarda sınıf içi ilişki raporu (Faz 3 HT1 yöntemi) ve `comps_per_line` tipi normalizasyon zorunlu; sınıf/sürüm doğrudan girdi değil.
- **Fotoğraf hedefi:** tek hedef "özgün görüntü QWK" olsa da P2a ölçekli özellikler içerir ve fotoğrafa doğrudan aktarılamayabilir; ölçeksiz kol (S1s, S2s) paralel raporlanır ki sonraki aşamada seçim bilgisiz kalmasın.

## 11. Teslimler (onaydan sonra)
Aşama 0 (CPU): iç/dış CV koşum altyapısı, S0 ve P2a-nested, H0 yeniden üretme, gürültü tabanı. Aşama 1 (CPU): S1. Aşama 2 (CPU): özellik blokları, S2. Aşama 3 (onaylarla): S3, kapı, S4. Her aşamada dogrulayici, `docs/dogrulama/` raporu; aşama sonunda durup sonuç sunulur. Commit/push yok.

---
# Onay kararları ve güncellemeler (2026-12-02, kullanıcı onayı; bu bölüm yukarıdakileri geçersiz kılar)

## A. Kararlar
1. **Öncelik:** DiaGraMo'da bilimsel olarak güvenilir en yüksek HLS tahmin performansı. Fotoğraf dayanıklılığı, ölçek bağımsızlığı, kalite kontrolü, uygulama entegrasyonu ikincil. Faz 4 çalışmaları korunur, geliştirilmez (tek istisna: Faz 5 sonuçlarının fotoğrafa aktarılabilirliğinin raporlanması için ölçeksiz kol S1s/S2s).
2. **Prosedürler korunur:** S0, S0n, S1, S2, S1s, S2s, S3, S4. P2a'nın 0,527'si **tarihsel karşılaştırma noktası**; **S0n doğrulayıcı referans**.
3. **Bağımsızlık uyarısı:** Dış katlar Faz 1–3'te görüldü. Aynı katlarda üretilen yeni sonuçlar **tamamen bağımsız doğrulama değildir**; her rapor tablosunda bu not yer alır.
4. **Eşikler:** Holm düzeltmesi ve **+0,03 QWK** "doğrulanmış iyileşme" eşiği korunur; daha küçük kazanımlar **keşifsel** raporlanır.
5. **Seyrek etiket birleştirme yalnız eğitim/kesim arama içindir.** Nihai tahmin ve **bütün metrikler orijinal 1–5 HLS ölçeğinde** hesaplanır (birleştirilmiş düzeyler kesim noktalarıyla yine 1–5'e açılır).
6. **S4:** yalnız 5x1 tekrar ise karşılaştırılan diğer prosedürlerin **aynı katlardaki** (rep 0) sonuçları kullanılır; karşılaştırma **keşifsel**.
7. **0,6–0,7 QWK** bir tavan değildir; kanıtlanmış performans sınırı sayılmaz (yalnız etiket gürültüsü nedeniyle "bilinmiyor" notu).
8. **Eski test kümesi:** kapalı.
9. **Yöntemler (vurgulu):** kesim noktası optimizasyonu; özellik/kombinasyon geliştirme; HPO; ordinal alternatifler; RF/ExtraTrees/HistGB; **CatBoost/LightGBM/XGBoost (geri plana atılmaz)**; topluluk ve yığınlama; madde bazlı ve çok görevli; alternatif önceden eğitilmiş görüntü modelleri; CNN fine-tuning; satır/bölge analizi; yüksek çözünürlük; füzyon. Distilasyon ve dinamik veri askıda.
10. **CPU stratejisi:** küçük ölçekli **iç-CV pilotları**; 2–4 günlük doğrudan kapsamlı arama yok; umut vadetmeyen yönteme kaynak harcanmaz (§C elenme kuralı).
11. **CNN fine-tuning:** geometrik sonuçlara bağlı değil; **en az bir düşük maliyetli fine-tuning pilotu** planlanır (ayrı GPU planı `docs/plan_diagramo_faz5_gpu.md`). Donuk ResNet18'in zayıflığı veri setine özel eğitilmiş CNN'in zayıf olacağını göstermez; ayrı sınanır.
12. **Paketler:** ortak `.venv` değiştirilmez. Boosting paketleri için **ayrı ortam** (`.venv-hw`, worktree içinde, git dışı) değerlendirilir; paket kurulumunun gerekçesi sunulur (rapora bkz.). DINOv2 ve EfficientNet ağırlıklarının indirilmesi **onaylandı**. GPU (eğitim ya da gömme çıkarımı) **önce kullanıcı onayı** ister; KIDO worktree ile kaynak çakışması istenmiyor. CPU işçi sayısı ≤ 4, bellek kullanımı ölçülür.
13. **Sürdürülebilirlik:** her koşu (yöntem x dış-eğitim kümesi x tohum x madde) `OUT/phase5/cache/` altına tek dosya olarak yazılır; yeniden başlatmada var olanlar atlanır.
14. **Sürüm kontrolü:** commit/push kısıtı kaldırıldı. Doğrulanmış değişiklikler tek commit ile `handwriting-development` branch'ine push edilir; sonra her mantıksal, doğrulanmış aşamada commit+push. Commit öncesi testler; veri, ağırlık, geçici çıktı, kişisel veri Git'e girmez; yapılandırmalar, özet sonuç tabloları ve yeniden üretilebilirlik belgeleri girer. Main'e merge yok; force push yok.
15. **İzolasyon:** KIDO/çizim/diğer worktree'lere dokunulmaz; ana veri değişmez; `DIAGRAMO_DATA`/`DIAGRAMO_OUT` ayrımı korunur; eski fazların çıktıları korunur.

## B. Uygulama sırası
1) Bu bölümün plana işlenmesi; 2) doğrulanmış değişikliklerin commit+push'u; 3) **Aşama 0:** CV altyapısı (iç/dış katlar, kesim, QWK/MAE, bootstrap, önbellek), **S0** (Faz 3 OOF'u yeniden üretilir) ve **S0n**; 4) CPU **iç-CV pilotları**; 5) umut vadeden aileler/bloklar; 6) CPU'nun sonraki adımları için öneri; 7) GPU planı (`docs/plan_diagramo_faz5_gpu.md`). Pilotlar bitince `dogrulayici`, sonra **dur**.

## C. İç-CV pilot protokolü (çalıştırmadan önce sabitlendi)
- **Veri:** dış kat tekrar 0'ın 5 dış-eğitim kümesi (`fold_r0`). Her küme içinde **iç 4 katlı okul gruplu CV, 2 bölme tohumu** (tohum 0 ve 1; okullar kata kayıt sayısına göre dengeli atanır). **Dış test kayıtlarına hiç tahmin yapılmaz**; pilot yalnız iç OOF QWK/MAE üretir. Dış-eğitim kümeleri tüm kayıtları kapsadığından pilot, her kaydı dış-eğitimde bir iç-OOF tahminiyle görür; bu iç tahminler dış CV tahminleriyle **karıştırılmaz**.
- **Ölçü:** madde başına ve 3 madde ortalaması iç-OOF QWK (orijinal 1–5, yuvarlanmış) ve MAE; yöntem − taban farkı, 5 küme x 2 tohum = 10 değerin ortalaması ve işaret tutarlılığı.
- **Taban:** pilotta "P2a-sabit" (S0'ın yapılandırması) aynı iç katlarda.
- **Umut vadeden:** ortalama ΔQWK ≥ +0,02 **ve** 10 değerin ≥ 7'sinde pozitif (pilot eşiği doğrulayıcı eşikten gevşektir; yalnız S1/S2'ye aday seçer). **Elenen:** ortalama ΔQWK ≤ 0 ya da pozitif değer sayısı ≤ 4. Arası "belirsiz, ucuzsa tutulur".
- **Kesim noktası** pilotunda kesimler iç katlar üzerinden çapraz öğrenilir (kat j'nin kesimi diğer iç katların OOF tahminleriyle); küçük bir sızıntı payı (OOF tahminleri kat j etiketlerini eğitimde görmüş modellerden gelir) pilot yanlılığıdır ve raporlanır; S1'de kesim iç OOF'tan öğrenilip dış teste uygulanır, bu sızıntı yoktur.
- **Pilot yöntem listesi (CPU, mevcut paketler):** RF (A yapılandırmaları), OL (C ızgarası), ExtraTrees, HistGradientBoosting, ridge/elastic-net regresyon + kesim, topluluk (RF+OL, RF+OL+ET+HGB), kesim noktası (P2a ve topluluk üstünde), çocuk-eşit ağırlık, sınıf ağırlığı, madde bağlama (OOF zincir), çok çıktılı sığ MLP (çok görevli), yeni özellik blokları (aşağıda). Boosting paketleri ayrı ortam kurulursa aynı pilot protokolüyle.
- **Yeni özellik blokları (pilot; 4 px/mm, yalnız özgün görünüm, statik):** B1 harf biçimi (iskelet eğriliği medyan/IQR/yüksek-eğrilik payı, halka sayısı/kapalılığı, uç ve kavşak yoğunluğu, bileşen sıkılığı, yarıçap CV), B2 düzeltmeler (yoğunluk kuyrukları, iskelet çakışma/yeniden izleme proxy'si, bileşen yoğunluk aykırılığı), B3 sayfa düzeni (satır başı/sonu ve kenar boşluğu dağılımı momentleri, satır aralığı düzgünlüğü, bileşen boşluğu yüksek momentleri), B4 satır düzeyi özetler (mevcut satır özelliklerinin medyan/IQR/en kötü satır/ilk-son farkı). B5 (8 px/mm) pilot sonucu B1–B2 umut verirse. Metin sürümü proxy kontrolü: blok başına sınıf-içi ilişki raporu.
- **Ek yaklaşım:** her pilot sonucu, hesaplama maliyeti (CPU saniye, bellek) ile birlikte kaydedilir.
