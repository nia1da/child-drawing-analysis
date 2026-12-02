# Plan: DiaGraMo el yazısı modülünün geliştirilmesi (taslak v1, 2026-11-30)

Durum: **v2, kullanıcı onayladı (2026-11-30): Faz 0–3 onaylı (her faz sonunda durulur, sonraki faz için onay alınır); GPU, CNN ince ayar ve distilasyon onaylı DEĞİL.** Aşağıdaki §0 kararları geçerlidir. Kapsam: yalnız `src/handwriting/diagramo/` ve bu worktree (`handwriting-development`). KIDO/çizim ve ortak API'ye dokunulmaz.
Amaç: yalnız statik el yazısı görüntüsünden HLS üç maddesini (sayfa düzeni, harf biçimi, düzeltmeler) mümkün olduğunca güvenilir ve açıklanabilir değerlendirmek. Tanı, risk skoru, toplam puan, okunabilirlik yok (`docs/kararlar.md`).

## 0. Onaylanan kararlar (2026-11-30, kullanıcı)

- **K1:** Eski test kümesi kapalı; yeni iç içe CV protokolüne de dahil edilmez (test hiçbir biçimde açılmaz, "ikinci kullanım" seçeneği iptal).
- **K2:** `DIAGRAMO_DATA` (salt okunur, ana repo) ve `DIAGRAMO_OUT` (worktree) ayrımı onaylandı. Ana repodaki veriye yazılmaz.
- **K3:** Seçenek A: gerçek fotoğraflarla özellik ve tahmin kararlılığı ölçülecek; gerçek fotoğraf desteği temel hedeflerden. Faz 2 sonunda küçük ölçekli fotoğraf ön sondasının fizibilitesi değerlendirilir (Faz 4'ten önce).
- **Faz 0–3 onaylı;** her faz sonunda durulur, sonuç sunulur, sonraki faz için onay alınır. **GPU, CNN ince ayar, distilasyon onaylı değil.**
- **Ek koşullar:** (1) üç HLS maddesi için ayrı metrikler ve güven aralıkları; (2) tekrarlı CV gözlemleri bağımsız örnek sayılmaz (çıkarım okul kümesi düzeyinde, tekrarlar üzerinden ortalanmış OOF; tekrar sayısı serbestlik derecesi değildir); (3) okul, katılımcı ve render varyasyonu sızıntısı engellenir (aynı kaydın bütün render varyantları aynı katta); (4) şehir/grup dengesi sağlanamazsa açıkça raporlanır; (5) **akran referansı yaşa/sınıfa özgü norm olarak sunulmaz;** veri setinin referans popülasyonu (DiaGraMo, 8–12 yaş, tek ülke) üzerinden "bu örneklemde" diye değerlendirilir (Faz 2d buna göre daraltıldı: sınıf/yaş katmanı yok); (6) mevcut baseline kodları, sabit bölmeler, yapılandırmalar ve sonuç tabloları korunur (üzerine yazılmaz); (7) KIDO, çizim modülü, diğer worktree'lere müdahale yok; (8) push ve merge yok.

## 1. Mevcut durum (`docs/el_yazisi_diagramo_deney.md`)

- Veri: 525 kullanılabilir yazma kaydı, 267 çocuk, 35 okul. HLS maddeleri 1–5 tam sayı, tek derecelendirici bilgisi yok. Eğitimde 369 kayıt / 187 çocuk / 23 okul, val 78 / 40 / 5, test 78 / 40 / 7. Her çocuk hem dikte hem kopya yazıyor (≈ 2 kayıt/çocuk); bu yüzden okul bazlı bölme zorunlu.
- Model A (43 geometrik özellik, ordinal lojistik / RF): test QWK 0,41 / 0,38 / 0,40, GA geniş (alt sınırlar 0,13–0,26). Model B (ResNet18 donuk gömme + PCA + ordinal): 0,33 / 0,19 / 0,09. CNN ince ayarı yapılmadı.
- Test kümesi **kullanıldı** (`metadata/test_used.json`, kilit). Seçim yalnız eğitim CV + val ile yapılmıştı.
- Alan farkı: çizgi kalınlığı 3→5 px'te harf biçimi val QWK 0,56→0,13; render rastgeleleştirme en kötü durumu 0,13→0,51 yaptı (yalnız val). Özelliklerin yalnız 24/43'ü render değişiminde kararlı.
- Klinik grup: şehir `group`'u AUC 0,98 ile ayırıyor; sınıflandırma ertelendi, kapsam dışı kalır.

### Bulgular (inceleme)
1. **Eğitilmiş model dosyası yok.** Model A scikit-learn ile her çalıştırmada yeniden eğitiliyor; Model B yalnız donuk gömmeler (`processed/embeddings_*.npz`, 39 MB). Korunacak "baseline", kod + sabit bölme + yapılandırma + sonuç tablolarıdır, ağırlık değil. Eksik `.pt`/`.pkl` aranacak bir şey değil.
2. **Yol sorunu:** `io.py` `ROOT = REPO/data/handwriting/diagramo` kullanıyor; worktree'de `data/` yok, kod şu an burada çalışmaz. Veri ana repoda (`C:/Users/user/Desktop/child-drawing-analysis/data/handwriting/diagramo`, ham 13 GB, işlenmiş 39 MB).
3. **Doğrulama gücü düşük:** val 40 çocuk / 5 okul; küçük farklar (QWK ±0,1) gürültü. Test kullanıldığı için yeni yöntemler için bağımsız son kontrol yok.
4. **Etiket tavanı bilinmiyor:** derecelendirici sayısı/uyumu yok; okul etkisi etiketlerde anlamlı (Kruskal p ≤ 0,03), derecelendirici etkisiyle ayrışmıyor.
5. Uç sınıflar (1 ve 5) neredeyse hiç tahmin edilmiyor (karışıklık matrisleri); MAE bazı maddelerde baseline ile aynı. QWK tek başına yetmez.
6. En güçlü özellikler **mutlak ölçekli** (`xh_tb`, `wobble_med_tb`: ρ ≈ 0,5–0,65). Fotoğrafta fiziksel ölçek (kâğıt boyutu) bilinmeden bu özellikler kullanılamaz; yalnız oranlı halleri zayıf (ρ ≈ 0,4–0,5).
7. Ham SVC'de zaman, basınç, kalem durumu, azimut, yükseklik var; spiral/döngü gibi "element" görevleri aynı çocuklarda mevcut (HLS etiketsiz).

## 2. Önce alınacak kararlar (kullanıcı)

- **K1 Test kümesi (karar: kapalı, §0; aşağıdaki seçenekler tarihî):** Yeni yöntemler için test'e bakılmaz. **Önerim: test bir daha açılmaz**; sonuçlar "iç içe CV tahmini" diye raporlanır (test zaten bir kez görüldü, ikinci kullanım bağımsız son kontrol değildir). Açılırsa yalnız önceden yazılmış tek aday için, kullanıcı kararıyla ve **keşifsel** etiketiyle. Beyan: önceki seçimler (RF_secilen, OL C0.3, RF_tum) test görülmeden, eğitim CV + val ile yapıldı; render rastgeleleştirme önerisi yalnız val'e dayanır. Kilit tek kaynaktan (ana repodaki `metadata/test_used.json`) okunur ve hash'lenir; ikinci kilit oluşturulmaz.
- **K2 Yol/çıktı ayrımı:** `io.py`'ye iki ortam değişkeni (`DIAGRAMO_DATA` salt okunur kök, varsayılan ana repo; `DIAGRAMO_OUT` yazılabilir kök = worktree `data/handwriting/diagramo_dev/`). Yalnız el yazısı modülü değişir. `splits.csv` ve kilit okunur, hash doğrulanır. `.gitignore`'un `data/`'yı kapsadığı ve `tools/check_no_student_data.py`'nin DiaGraMo yollarını/çıktılarını (rapor görselleri dahil) denetlediği Faz 0'da doğrulanır; kapsamıyorsa eklenir. Gerçek çocuk yazısı içeren her çıktı (PNG, rapor, basılı/fotoğraf) yalnız yerel; Drive/GitHub'a gitmez.
- **K3 Gerçek-fotoğraf sondası:** "Güvenilir" iddiası için gerekli. Ya (a) zorunlu yapılır: val kayıtlarından ~30 sayfa basılıp telefonla fotoğraflanır, etiket değil **özellik/tahmin kararlılığı** ölçülür (aktarılan doğruluk kanıtı değildir; etiketli foto ve puanlayıcı yok), ya da (b) hedef "render-dayanıklı deneysel tahmin" diye daraltılır ve fotoğraf iddiası yapılmaz. Karar sende.
- **K4 Yaş/sınıf:** model girdisi olmaz (karar korunur); yalnız referans yüzdelikleri için, cinsiyete göre ayrı referans yok.

## 3. Değerlendirme protokolü (tüm yeni deneylerden önce, sonuçlara bakmadan sabitlenir)

- **Veri:** train+val = 227 çocuk, 28 okul. **İç içe, okul gruplu CV:** dış 5 kat x 3 tekrar (performans tahmini), iç 4 kat (yapılandırma/hiperparametre seçimi yalnız dış katın eğitim kısmında). Aynı CV hem seçim hem rapor için kullanılmaz (iyimser yanlılık). Seed listesi önceden yazılır. Katlar okul bütünlüğünü korur ve **group/şehir dağılımına göre dengelenir** (kat başına ≈ aynı HD/tipik oranı; olmuyorsa raporlanır). Önişleme, özellik seçimi, PCA, ince ayar, artırma yalnız eğitim kısmında. Artırılmış kopyalar aynı katta kalır. Donuk embedding sızıntı değil; ince ayarlı CNN'de her kat ayrı eğitilir. Küme sayısı 28: okul-küme bootstrap kenar durumda, GA'lar geniş çıkacak; güç sınırı raporda açıkça yazılır.
- **Aday sınırı:** yapılandırma ailesi başına en çok 6 aday, her biri çalıştırılmadan önce hipotezle kayıtlı; aranan toplam yapılandırma sayısı raporlanır. Faz 2b listesi bu sınıra göre budanır (ilk tur: ordinal lojistik/RF ayarı + render rastgeleleştirme + kalınlık-bağımsız özellikler; CORAL, monoton GBM, soft etiket yalnız ilk tur sonrası gerekçeyle).
- **Birincil karşılaştırma:** 3 maddenin ortalama QWK'si (tek karşılaştırma ailesi). Madde bazlı sonuçlar betimleyici (iddia gerekirse Holm); en zayıf madde (düzeltmeler) ortalamada saklanmaz, ayrı ve öne çıkarılarak raporlanır. Diğer metrikler betimleyici.
- **İki yol:** (1) **ölçeksiz/fotoğrafa aktarılabilir** (oranlı ve kalınlık-bağımsız özellikler; **birincil model**, fotoğraf iddiası yalnız bunun için) ve (2) ölçekli (mutlak tb özellikleri; yalnız tablet-render, fiziksel ölçek bilinmeden fotoğrafta kullanılmaz). İkisi ayrı raporlanır; aradaki QWK farkı = ölçeğin değeri.
- **Dayanıklılık:** en kötü varyant QWK'si, eğitimde **görülmeyen** bir varyant ailesinde (örn. 4 px kalınlık, farklı bulanıklık/gürültü, perspektif) ölçülür; aynı aileden varyantla ölçmek iyimser olur. Bu hâlâ gerçek fotoğraf yerine geçmez.
- **Baseline (korunur):** Model A (seçilen yapılandırmalar: layout RF_secilen, letter OL C0.3, alter RF_tum), Model B (seçilen), medyan baseline: **aynı CV'de yeniden hesaplanır**; eski val/test sayıları karşılaştırma değil bağlam.
- **Metrikler (madde başına ve 3 maddenin ortalaması):** QWK (birincil), MAE, Spearman, bitişik doğruluk (|hata| ≤ 1), sınıf başına recall (uç sınıf körlüğü), %80 aralık kapsama (kalibrasyon), **en kötü render varyantında QWK** (dayanıklılık), okul/şehir içi QWK.
- **Karşılaştırma:** out-of-fold tahminler üzerinde eşleşik, **okul-küme bootstrap** farkı (ΔQWK, %95 GA). Karar eşiği önceden: GA sıfırı dışlamalı **ve** ΔQWK ≥ 0,05; aksi hâlde "fark yok", daha basit/açıklanabilir yöntem kalır. Aday sayısı sınırlı tutulur; aranan yapılandırma sayısı raporlanır (çoklu karşılaştırma).
- **Karıştırıcılar:** (a) `group`/şehir girdi değil; (b) **zorunlu raporlama:** `group` içi ve şehir içi QWK, `group`/şehir kontrol edilince QWK'nin ne kadar düştüğü (HLS puanları `group` ile ρ ≈ 0,32–0,38; mutlak ölçekli özellikler toplama yeri/kâğıt farkı taşıyabilir), OOF kalıntıların şehir/okul türüne göre dağılımı; küçük alt kümeler gürültülü, notla; (c) okul tek bölümde; (d) dikte ve kopya aynı çocuk → aynı katta; görev türü birleşik eğitimde girdi kalır; (e) özellik seçimi yalnız eğitim kısmında, **hangi özelliğin kaç katta seçildiği raporlanır**; (f) `extra_content` bayraklı 33 kayıt: CV'de de bayraklı-çıkarılmış duyarlılık (düzeltmeler modeli karalama yerine ek yazı/leke öğrenmesin).
- **Etiket tavanı:** derecelendirici güvenirliği **bilinmiyor**; dikte↔kopya uyumu güvenirlik değil (aynı çocuk, farklı görev), yalnız bağlam olarak verilir. QWK ≈ 0,5–0,6 beklentisi kaynaksız tahmindir.
- **Kayıt:** her deney `data/handwriting/diagramo_dev/experiments_log.csv`'ye (tarih, id, hipotez, yapılandırma, seed, kod commit'i, veri/split hash, metrikler) ve `docs/el_yazisi_diagramo_gelisim.md`'ye işlenir; ön-kayıt: hipotez ve karar eşiği çalıştırmadan önce yazılır (akademik kullanım için).

## 4. Seçeneklerin değerlendirmesi ve sıra

| # | Seçenek | Beklenen değer | Maliyet / risk | GPU | Karar |
|---|---|---|---|---|---|
| 1 | Geometrik model optimizasyonu | **Yüksek**: açıklanabilir, 369 kayıtla CNN'den iyi çıkmış | Düşük; seçim gürültüsü (→ §3) | Hayır | Faz 2 |
| 6 | Dayanıklılık | **Yüksek**: kalınlıkta QWK 0,56→0,13; aktarım şartı | Orta; gerçek foto yok | Hayır (özellik), ops. | Faz 2–3 |
| 5 | Yaşa duyarlı referans | **Orta–düşük**: yaş/sınıf HLS ile ilişkisiz (|ρ| < 0,12), hücre n küçük; yalnız yorum kalitesi | Düşük | Hayır | Faz 2d, düşük öncelik: basit sınıf/yaş yüzdeliği, kayan pencere regresyonu yok |
| 3 | Özellik + CNN füzyonu | Orta; donuk gömme zayıf (0,09–0,33), ince ayar sonrası yeniden bakılır | Düşük (CPU) | Hayır; ince ayar sonrası evet | Faz 3 (donuk), Faz 5 (ince ayarlı) |
| 4 | HLS puan tahmini | Zaten ana hedef; yeni: kalibre olasılık dağılımı, madde-arası ortak öğrenme, soft etiketler | Düşük | Hayır | 1 ile birleştirildi |
| 2 | CNN ince ayar | **Belirsiz/düşük**: 187 çocuk; donuk gömme Model A'nın gerisinde | Yüksek (aşırı uyum, süre) | **Evet (onay)** | Faz 5, kapı koşulu |
| 7 | Dinamik veriden distilasyon | Önce teacher tavanı sınanmalı; küçük n'de lojit distilasyon zayıf, yardımcı görev (görüntüden hız/basınç özeti) daha gerçekçi | Yüksek; "motor beceri ölçüyoruz" iddiasına kayma riski | Evet (onay), 7a hayır | Faz 3 (7a), Faz 5 (kapı) |

## 5. Aşamalar (her aşama sonunda durulur, sonuç sunulur)

**Faz 0: Altyapı (CPU, eğitim yok).** K2 yol ayrımı + test; `splits.csv` sha256 (`a0d7a267…4cd8`) ve `test_used.json` doğrulaması; mevcut testler (`tests/test_diagramo*.py`) yeni yollarla geçsin; `experiments.py` ile eski val/test tablolarının yeniden üretilebilirliği kontrol edilir (belge sayıları geçici betiklerden, yeniden doğrulanmamıştı) ve fark varsa not düşülür; deney kayıt şeması; CV bölüşümleri üretilip hash'lenir. Çıktı: çalışan, salt okunur veriyle çalışan dal.

**Faz 1: Baseline'ları yeni protokolde yeniden ölç (CPU).** Model A, B, medyan: 5x5 okul gruplu CV, tüm metrikler, GA'lar. Ek: etiket tavanı analizi (dikte↔kopya uyumu, madde-arası, okul varyansı payı), uç sınıf körlüğü ve kalibrasyon. Çıktı: "başlangıç çizgisi" tablosu; sonraki her şey buna kıyaslanır.

**Faz 2: Geometrik özellikler (CPU).**
- 2a Kararlılık: kalınlıktan bağımsız yeniden tanımlama (iskelet tabanlı `n_comps`, `blob`, boşluk, kavşak; ya da girişte kalınlık kanonikleştirme: ikilileştir → iskelet → standart kalınlıkta yeniden çiz); kararlı olmayan özellikleri çıkar/yeniden tanımla; oran/ölçek ayrımı (mutlak özellikler için ölçek kalibrasyonu şartı: A4/kâğıt boyutu ya da çizgi aralığı).
- 2b Model: çok çıktılı/ortak ordinal (CORAL vb.), monoton kısıtlı GBM, düzenlileştirme taraması (küçük, önceden belirlenmiş ızgara), dikte+kopya birleşik eğitim, soft/etiket-yumuşatmalı ordinal, uç sınıf düzeltmesi, kalibre %80 aralık.
- 2c Render rastgeleleştirmeyi varsayılan yap ve genişlet: kalınlık, çözünürlük, bulanıklık, gürültü, kâğıt dokusu/çizgi, hafif perspektif/eğim, aydınlatma, JPEG; her varyantta özellik kararlılığı + en kötü durum QWK.
- 2d Yaşa/sınıfa duyarlı akran referansı (etiket gerektirmez): sınıf x görev x cinsiyetten bağımsız; hücre n küçük → yumuşatılmış nicel regresyon / kayan pencere yüzdeliği; yalnız train+val; "bu örneklemde akranlara göre". Rapora ekleme (`report_dg.py`) ayrı küçük adım; ortak raporlamaya dokunulmaz.

**Faz 3: Füzyon ve teacher tavanı (CPU).**
- 3a Donuk gömmeler + seçilmiş geometrik özellikler: geç (OOF tahmin yığınlama) ve erken füzyon (PCA küçük); yalnız Faz 2 sonrası en iyi geometrik yöntemle kıyas.
- 3b (7a) **Teacher tavanı:** SVC'den dinamik özellikler (hız/ivme/jerk dağılımı, NIV, duraklama, basınç, kalem-havada payı, azimut/yükseklik) + statik özellikler ile HLS tahmini; statik-yalnız Model A'ya göre ΔQWK. Kapı: ΔQWK < 0,05 ya da GA sıfırı kapsıyorsa **distilasyon yapılmaz** (verilecek bilgi yok). Teacher/öğrenci ayrımı: öğrenci girdisi yalnız görüntü; dinamik veri tahmin zamanında kullanılmaz.

**Faz 4: Gerçek-fotoğraf sondası (K3, isteğe bağlı) + ölçek kalibrasyon yöntemi.** Basılı-fotoğraflanmış val sayfalarında özellik kararlılığı ve tahmin tutarlılığı (render↔foto). FD-LEX taramaları kullanılırsa `require_permission` geçidi ve yerel-only kuralı geçerli.

**Faz 5: GPU deneyleri (yalnız ayrı onayla, RTX 4060 8 GB).** Kapı koşulları: (i) Faz 1–3'te açıklanabilir yol belirgin tavana dayanmış, (ii) kullanıcı onayı.
- 5a CNN ince ayar: küçük ağ (ResNet18 / ConvNeXt-tiny), kırpılmış görüntü, parça (tile) tabanlı, son bloklar açık, güçlü render artırma, ordinal baş (CORAL), erken durdurma, okul gruplu 5-kat CV; tahmini süre ve bellek önceden ölçülür (`--quick`).
- 5b Yardımcı görev / distilasyon: **ayrı karar**; yalnız 3b kapısı geçilirse ve sen onaylarsan. Görüntüden dinamik özet hedefleri (hız, duraklama, basınç) iç regülarizasyon olarak kalır; **raporda hiçbir biçimde görünmez** (motor beceri iddiası yok; Faz 6 kontrol listesinde denetlenir).
- 5c İnce ayarlı özellikler ile geometrik özelliklerin füzyonu.

**Faz 6: Seçim, kapanış ve belge.** Önceden yazılmış eşikle tek aday seçilir; K1'e göre test açılır ya da CV tahmini raporlanır; `docs/el_yazisi_diagramo_gelisim.md` (hipotez, yapılandırma, sonuç, başarısız denemeler dahil), `docs/kararlar.md`, `docs/durum.md`/`plan.md` güncellemesi, dogrulayici raporu `docs/dogrulama/<tarih>-diagramo-gelisim.md`, commit (push/merge yok, kullanıcı onayı).

## 6. Riskler ve kabuller
- Gerçekçi beklenti: etiket gürültüsü ve n ≈ 190 nedeniyle QWK tavanı muhtemelen ≈ 0,5–0,6; "büyük sıçrama" vaat edilmez. Başarı = güvenilir ölçüm + dar GA + dayanıklılık.
- Sentetik→fotoğraf aktarımı, doğrulanamadığı sürece her sonuç "DiaGraMo üzerinde geliştirilmiş deneysel tahmin" olarak etiketlenir (karar 2026-11-27).
- Tek ülke/dil/kurum, 8–12 yaş; derecelendirici belirsiz; `group` karıştırıcılı: klinik sınıflandırma yok.
- GPU: sabit onay kuralı; CPU işleri paralel yürütülebilir.
- Başka worktree ile çakışma: yalnız `src/handwriting/`, `tests/test_diagramo*.py`, `docs/el_yazisi_*`, `docs/plan_diagramo_gelistirme.md`; `docs/durum.md`/`kararlar.md` kapanışta (çakışma olursa merge öncesi el ile birleştirilir).
