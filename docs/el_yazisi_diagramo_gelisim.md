# DiaGraMo geliştirme günlüğü (plan: `docs/plan_diagramo_gelistirme.md`)

## Faz 0: altyapı ve yeniden üretilebilirlik (2026-11-30)

**Kod:** `io.py` (`DATA` salt okunur, `OUT` yazılır; `out_path` DATA'ya yazmayı reddeder, `find` önce OUT sonra DATA), yazan modüller `OUT`'a yönlendirildi, `models.TEST_CLOSED` (karar K1: test `force` ile bile açılmaz), `protocol.py` (bütünlük kontrolü, baseline hash kaydı, dış CV katları, deney kayıt şeması), `tests/test_diagramo_protocol.py`.

**Veri bütünlüğü:** `python -m src.handwriting.diagramo.protocol check` → 22 kontrol, hepsi OK (splits sha256 `a0d7a267…4cd8`, 187/40/40 çocuk, 23/5/7 okul, 369/78/78 kayıt, 525 x 2 PNG, özellik/gömme tabloları manifestle aynı sırada, test kilidi var, `OUT` git dışı). 20 baseline dosyasının sha256'sı `{OUT}/baseline_registry.json`'da; yeniden üretimden sonra `DATA` altında değişen dosya yok.

**Baseline yeniden üretimi** (ana depo `.venv` yorumlayıcısı, kod worktree'den; çıktı `OUT`):
| tablo | sonuç |
|---|---|
| model_a_development, model_b_development, model_a_ablation, association_train, clinical_feature_auc_dev, render_randomization_val | baytı baytına aynı |
| coord_validation | yalnız satır sonu (CRLF ↔ LF), sayılar aynı |
| render_robustness_qwk | en çok 0,0005 fark (belgedeki 3 ondalıkla aynı) |
| render_robustness_features | sayısal fark 0; kararlı özellik sayısı 24/43 aynı |
| final_test_results | yeniden çalıştırılmadı (kilit, K1); kayıtlı CSV belge §6 tablosuyla aynı |

**CV katları:** `manifests/cv_outer_folds.csv` (OUT), sha256 `f88c9e5f6cd4114ea750b6a861f5d4965245498fba227a5a48dbc15f25b54fba`; 227 geliştirme çocuğu, 28 okul, 5 kat x 3 tekrar (seed 101–103), okul bölünmez, test çocuğu yok. Denge: kat başına HD payı 0,40–0,69 (genel 0,568), city1 payı 0,38–0,60 (genel 0,454); ±0,20 eşiğini aşan kat yok. Sınırlama: tipik çocukların tümü city1 olduğundan `group` ile şehir neredeyse aynı değişken; iki grubu birlikte içeren okul azdır, kat içi group/şehir ayrımı okul içi karşılaştırma değildir.

## Faz 0 sonrası düzeltmeler (dogrulayici bulguları, `docs/dogrulama/2026-11-30-diagramo-faz0.md`)
Sabit girdiler `io.pinned()` ile DATA'dan okunur (OUT'taki gölge kopya girdiyi değiştiremez); `splits.csv` her okunuşta sha256 ile doğrulanır; `samples` çıktısı `processed/samples/`; `report_dg.pick_examples` val'den örnek seçer (test kapalı).

## Faz 1: baseline'ların iç içe okul gruplu CV'de yeniden değerlendirilmesi (2026-11-30)

**Protokol (çalıştırmadan önce sabitlendi, plan §3):** yalnız train+val (227 çocuk, 28 okul, 447 kayıt); eski test kümesi kullanılmadı (OOF dosyalarında test çocuğu yok, kodda doğrulanıyor). Dış CV: 5 kat x 3 tekrar (`cv_outer_folds.csv`, sha256 `f88c9e5f…4fba`), **bütün modeller aynı katlarda**. Nested modeller (A_nested: 5 aday; B_nested: 12 aday, mevcut ızgara) yapılandırmayı yalnız dış eğitim kısmındaki iç 4 katlı okul gruplu CV'de (birleşik OOF QWK) seçer. `*_fixed`: geliştirme tablosundan (val dahil) önceden seçilmiş yapılandırma (A: RF_secilen / OL_C0.3 / RF_tum; B: tablet_pca16 / tablet_pca64 / crop_pca32). Ölçekleme, medyan imputasyonu, kuantil dönüşümü, özellik seçimi (q<0,10), standartlaştırma ve PCA yalnız ilgili eğitim satırlarında öğrenilir. **GA:** okul bootstrap'i (1000 çekim; her çekimde 28 okul yerine koyarak seçilir, her tekrarın birleşik OOF'u o okullarla hesaplanır, 3 tekrar ortalanır). Tekrarlar bağımsız örnek sayılmaz; GA yalnız okul örnekleme belirsizliğini yansıtır, eğitim kümesi/yapılandırma belirsizliğini değil. Kontrol modelleri (nihai aday değil): yalnız görev türü + `city1` / `group` / ikisi, ordinal lojistik. Ortam: Python 3.12.2, numpy 2.1.3, pandas 2.2.3, scipy 1.16.3, scikit-learn 1.6.1, scikit-image 0.25.2, torch 2.11.0 (CUDA kullanılmadı); ayrıntı ve girdi/kod hash'leri `OUT/phase1/environment.json`.

**Gömme sızıntı denetimi (`phase1 leakage`):** ağırlık dosyası resmi `resnet18-f37072fd`; BatchNorm eval; tek görüntü ve toplu iş gömmesi aynı (fark 0); önbellek ile yeniden hesap farkı ≤ 0,009 (GPU/CPU sayısal); gömme her görüntü için bağımsız (etiket/bölme girmez). Dönüşüm sızıntısı testi: test satırlarının yarısı ağır bozulunca öbür yarının tahmini değişmedi (B: 0, A-RF: 9e-16, A-OL: 0).

### Ana sonuçlar (birleşik OOF; tekrarlar ortalı; [okul bootstrap %95 GA])
| model | sayfa düzeni QWK | harf biçimi QWK | düzeltmeler QWK | 3 madde ort. QWK |
|---|---|---|---|---|
| medyan baseline | −0,01 [−0,05; 0,05] | 0,00 | 0,00 | −0,00 [−0,02; 0,02] |
| **A nested** | 0,53 [0,45; 0,60] | 0,54 [0,44; 0,62] | 0,41 [0,34; 0,47] | **0,50 [0,42; 0,56]** |
| A sabit | 0,55 [0,48; 0,61] | 0,55 [0,45; 0,64] | 0,40 [0,31; 0,47] | 0,50 [0,42; 0,56] |
| **B nested** | 0,49 [0,38; 0,59] | 0,46 [0,38; 0,53] | 0,26 [0,20; 0,31] | 0,40 [0,33; 0,46] |
| B sabit | 0,50 [0,39; 0,59] | 0,48 [0,39; 0,55] | 0,23 [0,18; 0,29] | 0,41 [0,33; 0,47] |
| kontrol: yalnız city1+group | 0,20 [0,06; 0,31] | 0,00 | 0,00 | 0,07 [0,02; 0,11] |

MAE / exact / within-one (A nested): sayfa düzeni 0,48 / 0,57 / 0,96; harf biçimi 0,59 / 0,47 / 0,94; düzeltmeler 0,70 / 0,40 / 0,91 (baseline MAE 0,74 / 0,75 / 0,82; exact 0,42 / 0,39 / 0,33). Tüm tablolar: `OUT/phase1/phase1_ozet.md`, `tablo_*.csv`; kat ve tekrar bazlı OOF: `oof_<model>_rep<r>.csv`.

**Kat değişkenliği (15 dış kat, QWK):** A nested sd 0,07–0,08 (aralık 0,29–0,67); B nested sd 0,07–0,10; kat başına yaklaşık 90 kayıt. Kat QWK'leri tekrarlar arasında aynı çocukları içerdiğinden bağımsız değildir.

**Çiftli farklar (aynı katlar; ΔQWK, okul bootstrap GA):** A nested − B nested: sayfa düzeni +0,04 [−0,02; +0,10], harf biçimi +0,08 [+0,02; +0,13], düzeltmeler +0,15 [+0,08; +0,22], ortalama +0,09 [+0,05; +0,12]. A nested − A sabit −0,00 [−0,02; +0,01]; B nested − B sabit −0,00 [−0,02; +0,02]: **önceden val'le seçilmiş yapılandırmaların iyimserliği ölçülebilir değil.**

### Şehir / group karışması
- **Etiketler `group` ile güçlü ilişkili:** ortalama HLS, group 0 vs 1: sayfa düzeni 2,28 vs 2,74; harf biçimi 2,76 vs 3,42; düzeltmeler 2,77 vs 3,16. Group 0'ın tamamı city1'de ve okul türü 0'da; HD çocukların 5'i city1'de. **Group, şehir ve toplama yeri birbirinden ayrılamıyor** (city1 & group1 yalnız 5 çocuk / 3 okul).
- **Yalnız city1/group bilgisi (kontrol) sayfa düzeninde QWK ≈ 0,20 verir**, harf biçimi ve düzeltmelerde 0 (sürekli tahmin sınıfa yuvarlanınca orta sınıfa düşüyor; kontrolün tabakalı Spearman'ı −0,04…−0,06: tabaka içinde beceri yok). Etiketler toplama yeriyle ortalamada kayıyor ama bu, A'nın başarısının küçük bir parçası: A − (city+group kontrolü) ΔQWK = +0,33 / +0,54 / +0,41.
- **Tabaka içi sıralama (tabaka ortalaması sıralardan çıkarılmış Spearman):** A nested genel 0,57 [0,50; 0,64] → city1 kontrollü 0,54 [0,48; 0,60], group kontrollü 0,53 [0,46; 0,60], okul türü kontrollü 0,55. B nested 0,48 → 0,44 / 0,43 / 0,46. Düşüş küçük: **modelin sıralama becerisinin çoğu toplama yeri farkıyla açıklanmıyor** (bu, etiketlerin derecelendirici/okul etkisinden bağımsız olduğunu göstermez).
- **Alt gruplar (A nested QWK, 3 madde ort.):** city1 (103 çocuk, 8 okul) 0,37 [0,33; 0,43]; city1 dışı (124, 20 okul) 0,52 [0,42; 0,58]; group 0 (98, 8 okul) 0,37; group 1 (129, 23 okul) 0,51 [0,42; 0,57]; okul türü 0 (177, 23 okul) 0,45; okul türü 1 / danışma merkezi (50, 5 okul) 0,55; okul türü 0 & group 1 (79, 18 okul) 0,48. Group 0 ve city1 alt kümelerinde etiket aralığı dar olduğundan QWK mekanik olarak daha düşük çıkar (kısıtlı aralık); tabakalı Spearman bunu düzeltir. **Güvenilmez / hesaplanamayan:** city1 & group1 (5 çocuk, 3 okul): güvenilmez (QWK GA'ları 0'dan 0,6'ya); baseline ve kontrol modellerinde birçok QWK sabit sınıf tahmininden 0 ya da tanımsız. **Group 0 içinde HD, group 1 içinde city1 örneği yok denecek kadar az: şehir ve group etkileri bu veriyle istatistiksel olarak ayrıştırılamaz.**

### extra_content duyarlılığı (32 kayıt)
Değerlendirmeden çıkarınca A nested QWK 0,53 / 0,53 / 0,38 (ort. 0,48; ana 0,50); B nested 0,49 / 0,45 / 0,24. Eğitimde de çıkarılan modeller (aynı kayıtlarda): A sabit 0,54 / 0,54 / 0,37 vs 0,55 / 0,54 / 0,37; B sabit düzeltmeler 0,23 vs 0,20: fark yok. Yalnız extra_content kayıtlarında (n = 32, GA geniş) A nested ort. 0,52 [0,29; 0,66]. **Düzeltmeler** en çok etkilenen madde (0,41 → 0,38) ama ana sonucu değiştirmiyor.

### Eski sonuçlarla fark (EŞDEĞER DEĞİL: farklı protokol, kayıt kümesi ve seçim)
Eski: yalnız train (369 kayıt, 23 okul) 5 katlı CV ve ayrı val (78 kayıt, 5 okul). Yeni: train+val (447 kayıt, 28 okul) 5x3 OOF.

| | eski CV(train) | eski val | yeni sabit OOF | yeni nested OOF |
|---|---|---|---|---|
| A sayfa düzeni | 0,579 | 0,530 | 0,549 | 0,534 |
| A harf biçimi | 0,578 | 0,561 | 0,551 | 0,543 |
| A düzeltmeler | 0,401 | 0,403 | 0,396 | 0,410 |
| B sayfa düzeni | 0,482 | 0,496 | 0,503 | 0,494 |
| B harf biçimi | 0,473 | 0,525 | 0,483 | 0,464 |
| B düzeltmeler | 0,228 | 0,268 | 0,233 | 0,256 |

Anlamlı fark yok. A'nın sayfa düzeni ve harf biçimi QWK'si eski CV'ye göre 0,03–0,05 düşük (seçimde kullanılmış küme iyimserliği + farklı katlar), B'de eski val 0,03–0,05 yüksek (5 okullu val'in gürültüsü). Eski **test** sonuçları (A 0,41 / 0,38 / 0,40) burada kıyaslanmadı (test kapalı).

### Sınırlamalar
Nested seçim yalnız yapılandırma ızgarasını kapsar; özellik havuzu ve q eşiği önceden elle seçilmişti. GA'lar yalnız okul örneklemesini (28 küme) yansıtır. Derecelendirici bilgisi yok, QWK tavanı bilinmiyor. B nested ızgarası 12 aday (plan ≤ 6 kuralı yeni aileler için; mevcut baseline ızgarası korundu). Kontrol modellerinde QWK, sürekli tahminin sınıfa yuvarlanmasıyla 0'a düşer; tabakalı Spearman ve MAE birlikte okunmalı.

## Faz 2 ön-kayıt (sonuçlara bakılmadan yazıldı, 2026-11-30)

**Kapsam (onaylı):** 2a kalınlık/çözünürlükten bağımsız özellikler, 2b sınırlı model denemesi, 2c render artırma + eğitimde görülmeyen bozulma ailesi, 2d akran referansı (yaş/sınıf normu YOK), Faz 2 sonunda foto ön sondası fizibilitesi. CPU; GPU yok; eski test kümesi kullanılmaz; yeni model girdisi olarak cinsiyet/yaş/sınıf/group/şehir yok.

**Özellik kümeleri:** `v1` = mevcut 43 özellik (özgün maskeden). `v2` = aynı maske: 4 px/tb'ye yeniden örnekle → iskelet → 3 px'te yeniden çiz → v1 özellikleri; kalınlığa bağlı beş özellik (`thick_frac`, `blob_frac`, `largest_blob_tb2`, `ink_area_tb2`, `ink_per_line_tb2`) atılır, yerine kalem kalınlığına göreli `thick_rel_frac`, `blob_rel_frac`, `largest_blob_rel_xh2`, `skel_per_line_tb`. **Ölçeksiz alt küme (`SCALE_FREE`: kodda 24 özellik; doluluk/çeşitlilik süzgecinden sonra v2'de 23, v1'de 20):** oranlar, açılar, sayımlar, paylar; mutlak `tb` ve tuval konumu özellikleri yok.

**Varyantlar (yalnız train+val kayıtları, her biri aynı kaydın bir görünümü):** 7 standart render (kalınlık 2–5 px, çözünürlük 3–6 px/tb) + 4 foto benzeri bozulma (u1 yumuşak bulanık+gürültü, u2 dönme+keystone+gürültü, u3 düzensiz aydınlatma+yerel eşik, u4 %60 çözünürlük). **Eğitim artırma ailesi (görülen):** `s_p4_l2, s_p4_l3 (özgün), s_p4_l4, s_p4_l5, s_p3_l2, s_p5_l3`. **Değerlendirme grupları:** özgün; görülen (`s_p4_l2, s_p4_l5, s_p3_l2`); dışa uzanım (`s_p6_l4`, eğitimde yok); **görülmeyen aile** (u1–u4; hiçbir eğitimde yok). Kâğıt dokusu, kâğıt çizgisi, gerçek kamera gürültüsü simüle edilmez: bu aileler gerçek fotoğraf yerine geçmez.

**Boru hatları (aday sayısı ≤ 6; P0 baseline):** P0 = v1 tüm özellikler, artırmasız (Faz 1 `A_fixed` ile aynı sonuç çıkmalı: sağlama); P1 = v1 + artırma; P2 = v2 artırmasız; P3 = v2 + artırma; P4 = v2 ölçeksiz + artırma (**fotoğrafa aktarılabilir birincil yol adayı**); P5 = v1 ölçeksiz + artırma (v2'nin ölçeksiz kümedeki katkısını ayırmak için); E1 = P4 özellikleriyle OL ve RF ortalaması (2b: model topluluğu). Yapılandırma, hedef başına Faz 1'deki sabit seçim (layout RF_secilen, letter OL C0.3, alter RF_tum; E1: OL C0.3 ile RF_tum ortalaması); Faz 1'de nested seçim sabit seçimden farklı çıkmadığı için yapılandırma seçimi bu fazda yapılmaz. Özellik seçimi (q<0,10) her eğitim kısmında yalnız **özgün görünümlü** satırlarda yapılır (kopyalar n'yi şişirmesin); sonra tüm artırılmış satırlarla eğitilir. Ölçekleme/imputasyon/kuantil dönüşümü yalnız eğitim satırlarında. Aynı kaydın bütün varyantları aynı katta.

**Değerlendirme:** Faz 1 ile aynı dış katlar (5x3, okul gruplu, `cv_outer_folds.csv` sha256 `f88c9e5f…`). Tahminler her varyantta test katı kayıtları için üretilir. Birincil: **özgün görünümde 3 madde ortalama QWK** ve **görülmeyen ailede (u1–u4) ortalama ve en kötü QWK**. GA ve farklar: Faz 1'deki okul bootstrap'i (aynı çekimler, çiftli).

**Hipotezler ve karar kuralları (önceden):**
- H1 (2a kararlılık): v2'de özgün↔varyant Spearman ≥ 0,9 olan özellik sayısı (standart varyantlar + dışa uzanım için en kötü varyantta), v1'dekinden en az 8 fazladır. Karşı sonuç ya da belirgin kazanç yoksa v2 tanımı yeniden gözden geçirilir.
- H2 (2c artırma): P1 − P0 ve P3 − P2 için görülmeyen ailede ortalama QWK farkı ≥ +0,05 ve GA sıfırı dışlar; özgün görünümde kayıp ≥ −0,02 değil ise artırma "kabul".
- H3 (2a+2c): P3 − P1: v2'nin artırma üstüne katkısı; görülmeyen ailede ≥ +0,05 ve GA sıfırı dışlarsa v2 benimsenir; aksi hâlde v1 + artırma (daha basit) kalır.
- H4 (ölçeksiz yol): P4 − P3 özgün görünümde ≥ −0,05 ise ölçek bilgisinin kaybı kabul edilebilir ve P4 fotoğraf iddiası taşıyan birincil yol olur; aşağıdaysa ölçeksiz yol "doğruluk kaybı var" diye raporlanır (iddia yine yalnız ölçeksiz yol için yapılır).
- H5 (2b topluluk): E1 − P4 ≥ +0,03 ve GA sıfırı dışlarsa kullanılır; aksi hâlde tek model kalır.
- Hiçbir yapılandırma test kümesiyle seçilmez; en iyi adayın seçimi bu ön-kayıtla yapılır, tek bir "kazanan" ilan edilmez (aday sayısı 6, yalnız çiftli farklar ve GA raporlanır).

**2d akran referansı:** DiaGraMo geliştirme örneği (train+val, 447 kayıt, görev ailesine göre) için ölçeksiz özelliklerin yüzdelik tabloları; "bu örneklemde" diye sunulur, **yaş/sınıfa özgü norm değildir ve cinsiyet/group/şehir ile koşullanmaz.** Örnek kompozisyonu (HD payı %57, tek şehir ağırlıklı) raporda açık yazılır; yaş/sınıf ile özellik ilişkisi yalnız şeffaflık için raporlanır, normu etkilemez.

**Foto ön sondası fizibilitesi (Faz 2 sonu):** protokol taslağı (örnek sayısı, çıktı/çekim koşulları, ölçek tahmini, ölçütler, gizlilik) `docs/el_yazisi_foto_sonda.md`; uygulama kullanıcı onayı ve fiziksel çekim gerektirir, bu fazda yapılmaz.

## Faz 2 sonuçları (2026-11-30)

**Ön-kayıt değişikliği (sonuçlardan önce, tarihli):** (1) ön-kayıtlı `u3_uneven_light` yerel eşikleme sonrası temizlik olmadan maskeyi gürültü lekeleriyle dolduruyordu (iskelet uzunluğu özgün↔varyant ρ = −0,89; çoğu özellik tanımsız ya da ρ ≈ 0); gerçek bir foto hattı lekeleri temizlediği için `u3b` (median + küçük nesne temizliği) **ek** varyant olarak eklendi. Ham u3 de raporlandı ("ham" gruplar). (2) Model sonuçlarına bakıldıktan sonra, **keşifsel** (ön-kayıtlı değil) iki varyant eklendi: `u2r_rotation_only` (−2,5° dönme + hafif bulanıklık/gürültü) ve `u2d_perspective_deskewed` (u2 + dönme düzeltmesi), çünkü u2'de (dönme + keystone) tüm boru hatları çöküyordu. Boru hatları yeniden koşuldu; eski varyantların tahminleri belirlenimci olarak aynı çıktı (maks fark 4e-15).

**Sağlamalar:** P0, Faz 1 `A_fixed` ile aynı OOF tahminlerini veriyor (maks fark 1e-12; 4023 satır). Yeniden render edilen özgün görünüm manifestteki v1 özellikleriyle birebir aynı (fark 0). 4917 + 447 + 894 (ek/keşifsel) varyant satırı, yalnız train+val kayıtları (test çocuğu yok). Testler: `tests/test_diagramo_geom2.py` (6) ve önceki paket.

### 2a Kararlılık (özgün ↔ varyant Spearman, 447 kayıt; kararlı = en kötü varyantta ρ ≥ 0,9)
| özellik sürümü | standart varyantlar (görülen + dışa uzanım) | görülmeyen, u3 ham | görülmeyen, u3b temiz |
|---|---|---|---|
| v1 (43 özellik) | 25 kararlı, medyan en kötü ρ 0,945 | **0** (15 özellikte ρ tanımsız), medyan 0,19 | 14, 0,62 |
| v2 (42 özellik) | 25 kararlı, medyan en kötü ρ 0,957 | **0** (12 özellikte ρ tanımsız), medyan 0,07 | 13, 0,64 |

*(Düzeltme: ilk sürümde ham u3 sütunundaki "11 kararlı" sayısı tanımsız ρ'nun "kararlı" sayılmasından kaynaklanan hataydı; doğrulama denetimi buldu, `stability` tanımsızı kararsız sayacak biçimde düzeltildi; standart ve temiz gruplar etkilenmedi.)*

**H1 sağlanmadı** (v2'de ≥ 8 fazla kararlı özellik bekleniyordu; fark 0). Standart varyantlarda iki sürüm de aynı sayıda kararlı; v2 yalnız bazı varyantlarda biraz fazla (örn. düşük çözünürlük: 28 → 33). Görülmeyen ailede kararlılığı **dönme/perspektif** (u2: 14–15 kararlı özellik, `slope_*`, `wobble`, `pitch_cv`, `xh_cv_lines` ρ ≈ 0) ve ham u3 belirliyor; yumuşak bulanıklık (u1) ve düşük çözünürlük (u4) iyi (v1: 28 ve 25, v2: 24 ve 26).

### 2b/2c Model: QWK (3 madde ortalaması; birleşik OOF; [okul bootstrap %95 GA]; Faz 1 ile aynı katlar)
| boru hattı | özgün | görülen (3 varyant) | dışa uzanım (6 px/tb) | görülmeyen, u3b temiz (ort.) | görülmeyen, en kötü |
|---|---|---|---|---|---|
| P0 v1, artırmasız (Faz 1 A_fixed) | 0,499 [0,42; 0,56] | 0,402 | 0,436 | 0,309 [0,25; 0,36] | 0,118 |
| P1 v1 + artırma | 0,466 [0,38; 0,54] | 0,456 | 0,460 | 0,379 [0,31; 0,44] | 0,170 |
| P2 v2, artırmasız | **0,511** [0,43; 0,58] | 0,470 | 0,482 | 0,365 [0,30; 0,42] | 0,152 |
| P3 v2 + artırma | 0,488 [0,40; 0,56] | 0,468 | 0,475 | **0,390** [0,32; 0,45] | 0,166 |
| P4 v2 ölçeksiz + artırma | 0,435 [0,35; 0,51] | 0,426 | 0,419 | 0,336 [0,27; 0,39] | 0,109 |
| P5 v1 ölçeksiz + artırma | 0,405 [0,32; 0,47] | 0,410 | 0,389 | 0,322 [0,25; 0,38] | 0,110 |
| E1 P4 + OL/RF topluluğu | 0,447 [0,36; 0,52] | 0,431 | 0,417 | 0,335 [0,26; 0,40] | 0,103 |

**Ön-kayıtlı birincil görülmeyen grup (ham u1–u4, u3 bozuk maske) ortalama / en kötü varyant:** P0 0,245 / 0,081; P1 0,272 / 0,022; P2 0,256 / 0,004; P3 0,276 / 0,006; P4 0,239 / 0,016; P5 0,232 / 0,024; E1 0,241 / 0,028. Ham grupta en kötü varyant (u3 ham ya da u2) hep ≈ 0–0,08: **hiçbir boru hattı ham u3'ü yönetemiyor.** Ham ortalamada P1 − P0 +0,027 (H2 yine sağlanmaz), P3 − P2 +0,020, P3 − P1 +0,004 (H3 yine sağlanmaz); en kötü varyantta P2 − P0 −0,078 [−0,109; −0,050].

(En kötü = çekim içi en kötü varyant; bu hep u2 dönme/perspektif ya da ham u3. Madde bazlı tablolar `phase2/tablo_varyant_qwk.csv`, `tablo_grup_qwk.csv`, `phase2_ozet.md`.)

**Ön-kayıtlı hipotezlerin sonucu (ΔQWK, 3 madde ort., okul bootstrap GA):**
- **H2 (artırma): sağlanmadı.** P1 − P0: görülmeyen temiz +0,070 [+0,041; +0,093] ve görülen +0,054 [+0,027; +0,079] (kazanç var) ama **özgün görünümde −0,033 [−0,057; −0,005]** (kabul sınırı −0,02'yi aşıyor; düşüş çoğunlukla "düzeltmeler": 0,40 → 0,30). P3 − P2: görülmeyen temiz +0,025 [+0,010; +0,040] (< +0,05), özgün −0,023 [−0,043; −0,005].
- **H3 (v2'nin artırma üstüne katkısı): sağlanmadı.** P3 − P1: görülmeyen temiz +0,011 [−0,004; +0,024], özgün +0,021 [−0,005; +0,040].
- **H4 (ölçeksiz yol): marjinal ret.** P4 − P3 özgün −0,053 [−0,077; −0,030] (eşik −0,05). Görülen, dışa uzanım ve temiz görülmeyen gruplarda −0,04…−0,06 (ham ortalama −0,037; ham en kötü varyantta +0,011). Kayıp en çok düzeltmelerde (0,35 → 0,26) ve harf biçiminde (0,56 → 0,52), sayfa düzeninde yok denecek kadar az (0,54 → 0,53): **ölçeksiz kümeye geçişin toplam bedeli ≈ 0,05 QWK** (bu fark yalnız fiziksel ölçek değil; tuval konumu ve mutlak kalınlık/alan özelliklerinin çıkarılmasını da içerir, payları ayrıştırılmadı). Fotoğraf iddiası yalnız ölçeksiz yol için yapılacağından bu kayıp kabul edilen bedeldir.
- **H5 (topluluk): sağlanmadı.** E1 − P4 özgün +0,012 [−0,006; +0,031].
- **Ön-kayıtsız ama önceden listelenmiş çift P2 − P0 (yalnız v2, artırmasız):** özgün +0,012 [−0,009; +0,028], görülen +0,068 [+0,042; +0,087], görülmeyen temiz +0,056 [+0,036; +0,074]. **Özgün performanstan ödün vermeden en iyi dayanıklılık kazancı P2'de, görülen ve temiz görülmeyen gruplarda** (ham grupta ortalamada fark yok, ham en kötü varyantta P2 daha kötü; post-hoc yorum: iskelet tabanlı kanonikleştirme kalınlık/çözünürlük duyarlılığının çoğunu zaten gideriyor; artırma ek kazanç getirmiyor ama özgün görünümde "düzeltmeler" maddesini bozuyor).

### Keşifsel: dönme düzeltmesi (ön-kayıtlı değil)
| varyant | P0 | P2 | P3 | P4 |
|---|---|---|---|---|
| özgün | 0,50 | 0,51 | 0,49 | 0,44 |
| u2r: −2,5° dönme + hafif bulanıklık/gürültü | 0,15 | 0,20 | 0,21 | 0,16 |
| u2: dönme + keystone | 0,12 | 0,15 | 0,17 | 0,11 |
| u2d: u2 + dönme düzeltmesi (`geom2.deskew`) | 0,37 | 0,45 | 0,45 | 0,41 |

**2,5°'lik dönme (+ hafif bulanıklık/gürültü; bunun payı ≈ 0,04, u1'e bakınız) QWK'yi ≈ 0,28–0,35 puan düşürüyor** (eğim/dalgalanma/taban çizgisi özellikleri); basit projeksiyon-varyansı tabanlı dönme düzeltmesi bunu büyük ölçüde geri getiriyor (ölçeksiz P4: 0,11 → 0,41). Dönme düzeltmesi ±6° aralığında arar ve sentetik açı (2,5°) bu aralıktadır (açıyı bilen bir düzeltme gibi iyimser); u2d, u2'den farklı gürültü tohumuyla (1006 / 1001) üretildi. Kalan açık (özgün 0,44–0,51 ↔ 0,41–0,45) keystone ve interpolasyondan. **Sonuç:** fotoğraf hattında dönme/homografi düzeltmesi zorunlu bir ön adımdır; bu keşifsel sonuç ayrı onay ve ön-kayıtla doğrulanmadan bulgu sayılmaz ve düzeltmenin özgün (dönmemiş) görüntülerde zarar vermediği ayrıca sınanmalıdır (bu fazda sınanmadı).

### Diğer bulgular
- **Düzeltmeler** her koşulda en zayıf madde (özgün 0,21–0,40) ve en duyarlı olanı (P0'da 5 px'te 0,19; ham artırma özgün performansı düşürüyor).
- **Foto benzeri bozulmaların büyük kısmı** (u1 bulanıklık, u4 düşük çözünürlük) artırmalı ve/veya v2 modellerde 0,40–0,47 QWK ile yönetilebilir; **ham u3 (gürültü lekeli maske) ve geometrik bozulma yönetilemez** (QWK ≈ 0–0,2). Hepsi simülasyondur; kâğıt dokusu, kâğıt çizgisi, gerçek kamera gürültüsü ve gerçek perspektif yok.
- **Metin sürümü karıştırıcısı:** sayım özellikleri (`n_comps`, `n_lines`, `junction_density`) yaş/sınıfla ρ 0,3–0,4 ilişkili: sınıf 3 ve 4 farklı metin yazıyor (görev sürümü), yaştan çok metin uzunluğunu yansıtıyor. Modeller yalnız `is_copy` kullanıyor (görev sürümü girdi değil). Sayıları metin uzunluğuna göre normalleştirmek ya da görev sürümünü kovaryat yapmak Faz 3 için aday.

### 2d Akran referansı
`phase2/tablo_referans_yuzdelik.csv`: görev ailesine (dikte/kopya) göre 23 ölçeksiz v2 özelliğinin p5–p95 yüzdelikleri (kod listesi 24; `stray_ink_frac` doluluk/çeşitlilik süzgecini geçmedi); **DiaGraMo geliştirme örneği (447 kayıt, 227 çocuk, yaş 8,2–11,9; sınıf 3: 169, sınıf 4: 278 kayıt)**. Yaş/sınıfa özgü norm DEĞİL (karar); cinsiyet/group/şehirle koşullanmadı. Örneğin **%57'si HD grubundan** ve tek şehir ağırlıklı olduğundan "tipik akran referansı" değil, "bu veri setindeki yazılar" referansıdır; raporda böyle yazılmalı. Şeffaflık için `tablo_referans_yas_sinif_iliski.csv`: ölçeksiz özelliklerin çoğu yaş/sınıfla |ρ| < 0,2; istisna sayım özellikleri (yukarıdaki metin sürümü karıştırıcısı). Rapora (`report_dg.py`) bu fazda bağlanmadı.

### Sınırlamalar
P4 − P5 farkı (+0,030 özgün) kanonikleştirme katkısı olarak yorumlanmamalı: P4 23, P5 20 özellik kullanıyor (üç göreli kalınlık özelliği yalnız v2'de). Artırma satır sayısını 6 katına çıkardığı için OL `C` ve RF yaprak boyutu sabit kalsa da etkin düzenlileştirme değişir; P1 − P0 özgün kaybı artırmanın kendisinden mi bundan mı geldiği ayrılamıyor. Aynı seed her kayıtta aynı gürültü desenini üretir (kayıtlar arası bağımsızlık biraz azalır; etki küçük). Çiftli farklar (8 çift x 7 grup x 4 hedef) için çoklu karşılaştırma düzeltmesi yok; H2–H5 kararları GA sıfırı dışlama kuralına dayandığından düzeltme sonrası değişmez (P1 − P0 özgün −0,033 [−0,057; −0,005] sınırda).

Aday sayısı 6 (+ P0); 7 varyant grubu ve 3 madde x 3 tekrar: çoklu karşılaştırma düzeltmesi yok, yalnız çiftli farklar ve GA raporlanır. GA yalnız okul örneklemesini (28 küme) yansıtır. Özellik seçimi ve yapılandırma Faz 1'den sabit (nested seçim yapılmadı). Varyantlar sentetiktir. Dönme düzeltmesi keşifseldir. Kâğıt konumu bilinmiyor; ölçekli özellikler fotoğrafta ölçek kalibrasyonu gerektirir (`docs/el_yazisi_foto_sonda.md`).


## Faz 3 ön-kayıt (sonuçlara bakılmadan yazıldı, 2026-12-02)

Kullanıcı kararı (Faz 2 sonrası): P2 ve P4 korunur, nihai model seçilmez; fotoğraf hedefi nedeniyle P4'ün ölçek bağımsızlığı öncelikli. Eski test kümesi kapalı, GPU yok, katlar ve protokol Faz 1/2 ile aynı (`cv_outer_folds.csv`, 5 kat x 3 tekrar, okul bootstrap'i, ΔQWK = 3 madde ortalaması). Sızıntı kuralı: gömme/PCA/ölçekleme/özellik seçimi yalnız eğitim satırlarında.

### Adaylar (16; hepsi önceden)
| ad | tanım |
|---|---|
| P2, P4 | Faz 2'deki gibi (P2: v2 tüm özellikler, artırmasız; P4: v2 ölçeksiz 23, artırmalı); daha geniş varyant kümesinde yeniden koşulur, Faz 2 çıktısıyla aynılığı denetlenir |
| Bt | Donuk ResNet18 gömmesi (tablet tuvali, PCA32, C 0,1; hedefe göre değişmez; eğitim yalnız özgün görünümde); Faz 1 B'sinin foto/varyant değerlendirmesine uygun tek yapılandırması |
| F2L, F4L | Geç füzyon: (P2 ya da P4 sürekli tahmini + Bt) / 2, sabit ağırlık 0,5 (ağırlık ayarlanmaz) |
| P2OL, P4OL | Yalnız geometri, ordinal lojistik C 0,1 (tüm maddeler), erken füzyonun referansı |
| F2E, F4E | Erken füzyon: kuantil-normal geometri özellikleri + is_copy + PCA16 gömme (eğitimde standartlaştırılmış) → ordinal lojistik C 0,1; F4E artırma satırlarını kendi gömmeleriyle eğitir |
| P2n, P4n | Metin uzunluğu karıştırıcısı: ham sayımlar `n_lines`, `n_comps` çıkarılır, `comps_per_line = n_comps/n_lines` eklenir |
| P2a, P4a | Düzeltmeler için aday: P2/P4 özellikleri + 5 yerel yoğunluk özelliği (`dens_p99`, `dens_hi_frac`, `dens_hi_regions`, `dens_max_region_rel`, `ink_overlap_proxy`; kalem kalınlığına göreli pencere = 8 x medyan yarıçap) |
| P2D | P2 + dinamik özellikler (yalnız teacher tavanı; **statik modele girdi olmaz**) |
| DynOnly | Yalnız dinamik özellikler (tavan referansı) |
| P2c | P2, eğitimde ve çıkarımda dönme düzeltmeli (tutarlı eğitim) |

Dinamik özellik listesi (SVC'den; önceden): süre, havada/yüzeyde zaman payı, vuruş sayısı, duraklama sayısı (> 0,5 s havada), yüzey hız medyanı/CV, hız ters dönüş sayısı (NIV), normalleştirilmiş sarsıntı (jerk) medyanı, basınç ort./SS/CV, eğim (altitude) ort./SS, yol uzunluğu/süre, vuruş başına ort. süre, kısa vuruş payı (< 20 nokta), geri-izleme (retrace) payı (önceki mürekkebi yeniden geçen vuruş noktaları payı), zikzak payı (yön ters dönüşü yoğun vuruşlar).

### Dönme/perspektif düzeltme protokolü (önceden)
Varyantlar (özgün render + 4 çekimin gürültü/bulanıklığı = u2r ile aynı; yalnız açı değişir): dönme açıları −5, −2,5 (= u2r), −1, +1, +2,5, +5 derece; her biri ham / M1 (`geom2.deskew`: satır profil varyansı) / M2 (satır profil gradyan enerjisi, ±8°, 0,25° adım) ile düzeltilmiş. Zarar testleri (dönmemiş): özgün+M1, özgün+M2, u1+M1 (bulanık), u4+M1 (düşük çözünürlük). u2 + kestirilen düzeltme (u2d, Faz 2'den) ve u2o (bilinen homografinin tersi; üst sınır, keşifsel).
- **D1 (zarar yok):** özgün+M düzeltmesi − özgün, P2 ve P4 için ΔQWK > −0,02 (nokta tahmini); ayrıca eğim özelliklerinin değişimi raporlanır.
- **D2 (kurtarma):** |açı| ≥ 2,5° varyantlarında ort. QWK(düzeltilmiş) − QWK(ham) ≥ +0,10 ve QWK(düzeltilmiş) ≥ QWK(özgün) − 0,10.
- **D3 (açı doğruluğu):** döndürülmüş varyantlarda uygulanan açıya göre medyan mutlak hata ≤ 0,5° ve dönmemiş görüntülerde kestirilen açının medyan mutlak değeri raporlanır (doğal yazı eğimini silme riski).
- **D4:** M1 ile M2'den D2'de daha iyisi seçilir (eşitlikte M1). P2c, P2 + çıkarım-yalnız düzeltmeyle karşılaştırılır (karar kuralı yok, açıklayıcı).
- Seçilen açı işareti sözleşmesi (±) 20 kayıt üzerinde etiketsiz pilotla bir kez belirlenir.

### Hipotezler (ΔQWK = 3 madde ortalaması; özgün görünüm; okul bootstrap GA)
- **HF1:** F2L − P2 ≥ +0,03. **HF2:** F4L − P4 ≥ +0,03.
- **HF3 (dayanıklılık):** görülmeyen-temiz grupta F2L ≥ P2 − 0,02 ve F4L ≥ P4 − 0,02 (donuk gömme kalınlık/bulanıklık duyarlılığı nedeniyle bu bozulabilir).
- **HF4:** F2E − P2OL ≥ +0,03 ve F4E − P4OL ≥ +0,03 (gömme geometriye ek katkı veriyor mu).
- **HT1:** P4n − P4 ≥ −0,02 ve P2n − P2 ≥ −0,02 (sayımları metin uzunluğuna göre normalleştirmek az kayıpla mümkün). Ayrıca betimleyici: sınıf (= metin sürümü, `grade_ver` ile aynı) içi QWK ve sınıf-tabakalı Spearman; sayım özelliklerinin etiketle ilişkisi sınıf içinde ≥ %50 azalıyorsa "karıştırıcı" bayrağı.
- **HA1:** P4a − P4, düzeltmeler maddesinde ≥ +0,05 (aynı P2a − P2). Ayrıca betimleyici düzeltmeler tanıları: etiket dağılımı, diğer etiketlerle ve aynı çocuğun iki kaydı arasındaki ilişki, karışıklık matrisi, özellik ilişkileri.
- **HD1 (teacher tavanı):** P2D − P2 ≥ +0,05 (3 madde ort.) ise distilasyon ayrı onayla düşünülebilir; aksi hâlde distilasyon önerilmez. Madde bazlı da raporlanır (özellikle düzeltmeler). DynOnly tavan referansı. Dinamik özellikler nihai statik modele girdi yapılmaz.
- **H0 (denetim):** P2/P4 yeniden koşusu Faz 2 OOF'uyla aynı (maks fark < 1e-9).

### Sınırlamalar (önceden)
16 aday + çok sayıda varyant: çoklu karşılaştırma düzeltmesi yok. Dönme varyantları sentetik; gerçek fotoğraf yok. Gömme varyantları görüntüden CPU'da yeniden hesaplanır (tablet tuvali). B'nin Faz 1 yapılandırması (alter için kırpık görüntü) varyantlarda kullanılamadığından Bt tüm maddelerde tablet gömmesiyle sınırlıdır. Yapılandırmalar Faz 1'den sabit (nested seçim yok).


## Faz 3 sonuçları (2026-12-02)

Aynı katlar/okul bootstrap'i; ΔQWK 3 madde ortalaması; çıktılar `data/handwriting/diagramo_dev/phase3/` (git dışı; `phase3_ozet.md`, `tablo_*.csv`). **H0:** P2/P4 yeniden koşusu Faz 2 OOF'uyla aynı (maks fark 3e-15, 56 322 satır). Yeni gömme önbelleği (ikili maskeden) Faz 1 B_fixed'inden biraz farklı: Bt özgün 0,385 ↔ Faz 1 B_fixed 0,406 (aynı aralık).

### Özet tablo (QWK 3 madde ort.; [GA])
| aday | özgün | görülen | dışa uzanım | görülmeyen temiz ort. | görülmeyen temiz en kötü | özgün MAE |
|---|---|---|---|---|---|---|
| P0 (Faz 1 A) | 0,499 | 0,402 | 0,436 | 0,309 | 0,118 | 0,584 |
| P2 | 0,511 [0,43; 0,58] | 0,470 | 0,482 | 0,365 | 0,152 | 0,576 |
| P4 | 0,435 [0,35; 0,51] | 0,426 | 0,419 | 0,336 | 0,109 | 0,613 |
| Bt (donuk gömme) | 0,385 [0,30; 0,46] | 0,274 | 0,059 | 0,220 | 0,182 | 0,643 |
| F2L (P2+Bt geç) | 0,459 | 0,394 | 0,275 | 0,322 | 0,225 | 0,589 |
| F4L (P4+Bt geç) | 0,420 | 0,365 | 0,252 | 0,286 | 0,166 | 0,610 |
| P2OL / P4OL (yalnız geometri, OL) | 0,494 / 0,439 | 0,470 / 0,433 | 0,462 / 0,412 | 0,358 / 0,355 | 0,163 / 0,149 | 0,596 / 0,618 |
| F2E (P2+gömme erken) | 0,522 [0,44; 0,59] | 0,452 | 0,398 | 0,306 | 0,174 | 0,577 |
| F4E (P4+gömme erken) | 0,503 [0,42; 0,57] | 0,479 | 0,434 | 0,364 | 0,263 | 0,602 |
| P2n / P4n (sayım normalleştirilmiş) | 0,510 / 0,428 | 0,470 / 0,416 | 0,485 / 0,415 | 0,370 / 0,341 | 0,167 / 0,133 | 0,581 / 0,621 |
| P2a / P4a (+ yerel yoğunluk) | 0,527 / 0,458 | 0,466 / 0,455 | 0,486 / 0,442 | 0,385 / 0,376 | 0,183 / 0,151 | 0,562 / 0,598 |
| P2D (+ dinamik; yalnız tavan) | 0,513 | | | | | 0,583 |
| DynOnly | 0,327 [0,24; 0,40] | | | | | 0,676 |

### Hipotezler
- **HF1 sağlanmadı:** F2L − P2 = −0,053 [−0,071; −0,031]. **HF2 sağlanmadı:** F4L − P4 = −0,015 [−0,037; +0,011]. Geç füzyon (sabit 0,5) donuk gömmenin zayıflığını (özgün 0,385; dışa uzanımda 0,06) taşıyor; gömme çözünürlük/kalınlık değişimine çok duyarlı.
- **HF3 sağlanmadı:** görülmeyen-temiz grupta F2L − P2 = −0,043 [−0,065; −0,017]; F4L − P4 = −0,050 [−0,071; −0,026].
- **HF4 kısmen:** F4E − P4OL = +0,063 [+0,031; +0,096] (sağlandı); F2E − P2OL = +0,028 [+0,001; +0,053] (eşik +0,03'ün hemen altında; sağlanmadı). Görülmeyen-temiz grupta kazanç yok (+0,009 ve −0,052).
- **Post-hoc (ön-kayıtsız) F4E − P4:** özgün +0,068 [+0,045; +0,089], görülen +0,054, görülmeyen-temiz +0,028 [−0,003; +0,051], görülmeyen-temiz *en kötü varyant* 0,263 ↔ 0,109; düzeltmeler maddesinde özgün +0,124 [+0,075; +0,172]. F4E, P4 yolunun kaybını özgün ve görülen varyantlarda büyük ölçüde kapatıyor (özgün 0,503 ↔ P2 0,511). "En kötü varyant" üstünlüğü (0,263 ↔ 0,109) ham u2 (dönmeli perspektif) varyantından geliyor; dönme düzeltmesiyle (u2_m1) F4E 0,432, P4 0,410, P2 0,445: avantaj kayboluyor. Düşük çözünürlükte (u4) F4E 0,276, P4 0,428, P2 0,436: gömme burada belirgin kötüleşiyor (−0,15). Görülmeyen-temiz ortalamada kazanç belirsiz (GA 0'ı içeriyor). Yani F4E genel olarak daha dayanıklı değil; seçici. Uyarılar: gömme ölçek bağımsız değil (fiziksel ölçek bilgisi gömmede örtük olabilir; bu P4'ün "ölçek bağımsızlığı" iddiasını zayıflatır, F4E için ayrıca sınanmalı); dışa uzanımda ve gerçek fotoğrafta gömme davranışı bilinmiyor; GA'lar 28 okula dayanır.
- **HT1 sağlandı:** P4n − P4 = −0,007 [−0,019; +0,005]; P2n − P2 = −0,001 [−0,009; +0,006]. Sayımları satır başına normalleştirmek küçük kayıpla (non-inferiority sınırı içinde; GA alt ucu −0,019 sınıra çok yakın; büyük dönme+M1 varyantında P4n − P4 −0,015 [−0,024; −0,008]) mümkün. Karıştırıcı bayrağı: sayım özellikleri sınıf (= metin sürümü; `grade_ver` ile aynı) ile ρ 0,33–0,41 ilişkili, **ama etiketle ilişkileri sınıf içinde korunuyor** (n_comps↔layout −0,45 → −0,46; comps_per_line −0,49 → −0,48): hiçbir özellik "ilişkisi sınıf içinde ≥ %50 azalıyor" ölçütünü geçmedi. Sınıf içi QWK sınıf 3 ve 4'te benzer (P2: layout 0,55/0,57, letter 0,60/0,56, alter 0,38/0,38). Yani sayım özellikleri salt metin uzunluğu karıştırıcısı değil; yine de uygulamada metin sürümü bilinmeyeceğinden model girdisi değil ve `comps_per_line` karıştırıcı bayrağını geçmedi (güvenli demek için yeterli kanıt yok; sınıf-içi metin miktarı farkı yazma tamamlama düzeyini de yansıtabilir).
- **HA1 sağlandı:** düzeltmelerde P4a − P4 = +0,073 [+0,030; +0,118]; P2a − P2 = +0,052 [+0,025; +0,081]. 3 madde ortalamasında +0,023 / +0,016; diğer iki maddeye zararsız. Görülmeyen-temiz grupta da kazanç (P4a − P4 +0,039 [+0,025; +0,049]). Yine de P4a'nın düzeltmeler QWK'si (0,330) P2'nin (0,383) altında.
- **HD1 sağlanmadı (teacher tavanı düşük):** P2D − P2 = +0,002 [−0,014; +0,018]; düzeltmelerde +0,039 [−0,002; +0,081]. DynOnly özgün 0,327 (düzeltmeler 0,356 ≈ P2 0,383). Ortalamada kapı (+0,05) geçilmedi, bu yüzden distilasyon önerilmez; düzeltmeler maddesinde belirsiz (+0,039, GA eşiği içeriyor) ve sabit yapılandırma/basit dinamik özelliklerle tavan düşük tahmin edilmiş olabilir. En güçlü dinamik ilişki `dyn_retrace_share` (tanımı kaba: ≥ 2 vuruş önce ziyaret edilmiş hücre payı; harf kesişimi ile düzeltme ayrılmıyor, değerler çok küçük; "düzeltme göstergesi" demek için doğrulanmalı) (ρ 0,45; statik `dens_max_region_rel` 0,42 ile aynı büyüklükte).

### Dönme düzeltmesi (D1–D4)
- **D1 (zarar yok): sınanamadı (ölçüt trivial olarak sağlandı).** Dönmemiş görüntülerde kestirilen açı 447 kaydın neredeyse hepsinde 0 (M1: %0,2 sıfırdan farklı; M2: %0), yani düzeltme birebir özdeşlik ve ΔQWK = 0,000 matematiksel olarak zorunlu (açı 0 → özdeşlik). Ön-kayıttaki "eğim özelliklerinin değişimi" raporu bu yüzden anlamsız (değişim yok) ve yapılmadı. Bu, tablet render'ında satırların yatay olmasının sonucu; gerçek fotoğrafta doğal yazı eğimi ve sayfa eğriliği olacağından zarar testi **gerçek fotoğrafta yeniden yapılmalı**. u1 ve u4 bozulmuş (dönmemiş) görüntülerinde de ≈ 0.
- **D2 sağlandı:** büyük dönme (|açı| ≥ 2,5°) M1 − ham: P2 +0,310 [+0,264; +0,343], P4 +0,326 [+0,262; +0,376]; özgüne kalan fark P2 −0,065, P4 −0,006 (içinde ≤ 0,10). Küçük dönme (±1°) bile ham modelleri −0,12 düşürüyor; M1 bunun yarısını (P2 +0,053) ya da tamamını (P4 +0,103) geri veriyor. Perspektif: u2'de kestirilen düzeltme (M1) bilinen homografinin tersiyle (oracle) aynı (+0,004 [−0,015; +0,022]): bu küçüklükte keystone önemsiz, sorun dönme.
- **D3:** medyan mutlak açı hatası 0,000°, p90 0,25° (arama ızgarası 0,25° ve uygulanan açılar ızgarada → iyimser; gerçek fotoğrafta ızgara dışı açı ve gürültü olacak).
- **D4:** M1 ≈ M2 (fark < 0,01) → M1 seçilir. P2c − P2 ≈ 0,000, ama P2c'nin eğitim görünümü `orig_m1` ≈ özgün olduğundan bu karşılaştırma boş: gerçek tutarlı eğitim (dönmüş + düzeltilmiş varyantlarla eğitim) sınanmadı; "tutarlı eğitim gerekmiyor" sonucu çıkarılamaz.
- Bu bölümün tüm sonuçları sentetik (iyimser) dönmeye dayanır; kâğıt eğriliği, gölge, gerçek perspektif yok.

### Düzeltmeler maddesinin düşük başarımı: tanılar
- Etiket dağılımı: mod payı %0,38–0,39 (sınıf/aile içinde), düzey 1 yalnız 12 kayıt (%3), düzey 5 54 kayıt (%12). Modeller 1 ve 5'i neredeyse hiç tahmin etmiyor (P2: 5'in 54 kaydından 2'si 5 tahmin edildi, 25'i 3); 2–4 aralığına büzülme QWK'yi düşürüyor.
- Etiket güvenilirliği: aynı çocuğun dikte ve kopya kayıtlarının düzeltmeler puanları arasında ρ 0,46 (sayfa düzeni 0,55, harf biçimi 0,65); düzeltmeler diğer iki etiketle de orta ilişkili (0,41; 0,53). Madde, sayfaya özgü olduğu kadar çocuk düzeyi bir bileşen de taşıyor olabilir ve en gürültülü etiket olabilir (puanlayıcılar arası uyum bilinmiyor; veri setinde yok).
- Statik özellikler: ilişki en güçlü yerel yoğunluk/mürekkep birikimi (`dens_max_region_rel` 0,42, `dens_p99` 0,41, `blob_rel_frac` 0,37) ve ölçek özellikleri. Bunlar P4a'ya eklenince madde +0,07 kazandı; P4'ün (ölçeksiz küme) düzeltmeler maddesinde zayıf kalması muhtemelen kalınlık/alan özelliklerinin çıkarılmasıyla ilgili (P4 − P2 düzeltmeler −0,126; P4 ayrıca artırma ve farklı özellik seçimi içerdiğinden nedensellik kanıtlanmadı). P2a − P2 = +0,052 eşiği yalnız nokta tahminle geçiyor (GA alt ucu +0,025). Dinamik tavan düşük (+0,039, anlamsız).
- Ek içerik (`extra_content`) %7; bu kayıtlarda düzeltmeler ortalaması 3,69 ↔ 2,94.

### Sınırlamalar
Dogrulayici (`docs/dogrulama/2026-12-02-diagramo-faz3.md`) sonrası D1/P2c/F4E/"maliyetsiz" ifadeleri düzeltildi. Dönme grupları ham ve düzeltilmiş için aynı bozulmayı (bulanıklık/gürültü, ≈ ×1,27 kalınlaşma) içerir; 0° için ayrı kontrol yok, "özgüne kalan fark" bunu da kapsar. 16 aday + 20 varyant grubu: çoklu karşılaştırma düzeltmesi yok. F4E − P4 ve P4a − P2 post-hoc. Dönme varyantları sentetik ve ızgara-hizalı; gerçek fotoğrafta sonuç değişebilir. Gömme varyantları görüntü işleme farkı nedeniyle yalnız tablet tuvalinde; dönme/düzeltme varyantlarında gömme hesaplanmadı (F modelleri bu gruplarda yok). Dinamik özellikler basit tanımlar (retrace vb.), daha iyi tasarlanmış dinamik özellikler tavanı artırabilir. Yapılandırmalar Faz 1'den sabit; Bt tek yapılandırma. Eski test kümesi kullanılmadı, GPU yok, commit/push yok.

## Faz 5 (model optimizasyonu): Aşama 0 ve CPU pilotları (2026-12-02)
Plan ve onay kararları: `docs/plan_diagramo_faz5.md`; GPU planı (onay bekliyor): `docs/plan_diagramo_faz5_gpu.md`; sonuç özeti ve tablolar: `docs/faz5_sonuclar/`. Özet: S0n (P2a-nested) 0,488 QWK; tarihsel P2a (0,527) ≈ 0,04 iyimser. İç-CV pilotunda en büyük kaldıraç çıktı işleme (açılım/kesim: çoğunlukla +0,03…+0,08 QWK, ama MAE +0,055…+0,136) ve B1 harf biçimi bloğu (+0,03…+0,04; maddelere dağılımı modele göre değişiyor, MAE kısıtını geçen tek umutlu yol); topluluk, HGB, Ridge/ENet, çocuk-eşit ağırlık ve B2–B4 elendi. Fotoğraf başarısı doğrulanmadı.

## Faz 5 ikinci tur (2026-12-02): S1/S2 ve G0
Ayrıntı `docs/faz5_sonuclar/s12_onkayit.md` (ön-kayıt) ve `s12_sonuc.md`. Özet: dengeli kol S2B 0,558 QWK / 0,589 MAE (S0n 0,488 / 0,591; ön-kayıtlı ölçütlerle doğrulanmış iyileşme), yalnız-QWK kolu S2P 0,593 / 0,646 (MAE kısıtı nedeniyle keşifsel). Kazancın büyük kısmı iç-CV'de öğrenilen çıktı kalibrasyonundan (spread/kesim) ve B1 harf biçimi bloğundan gelir. Tablet render'ına aittir; gerçek fotoğraf başarısı doğrulanmamıştır; dış katlar önceden görüldüğü için tam bağımsız doğrulama değildir. G0 GPU smoke testi geçti (98 sn/fit, 1,1 GB); G1/G2 onay bekliyor.
