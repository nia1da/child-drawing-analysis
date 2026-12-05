# Plan: C2 ham ordinal CNN'in nihai araştırma modeli olarak kesinleştirilmesi (v2; kullanıcı 2026-12-05'te "en uygun gördüğün işlemlerin hepsini sırayla yap" yetkisiyle onayladı: öneriler uygulanır)

Tarih: 2026-12-05. Üst planlar: `docs/plan_sinif_duzeyi.md` (v3), `docs/plan_sicaklik.md`. **Bu belge yazılırken test seti açılmadı, yeni eğitim başlatılmadı, `report.py` değiştirilmedi.**
v2: denetleyici bulguları işlendi (kayıtlı `report.py` kararıyla çelişen gösterim kaldırıldı; yasak dil/sabit not çelişkisi giderildi; çöküş kontrolü hükmü daraltıldı; ölçülmeyen şeyler açıkça yazıldı).
Onaydan sonra sıra: kod + testler → bu plan ve `final_config.json` commit → eğitim → eşdeğerlik denetimi → manifest commit → tek seferlik test kontrolü (bölüm 5) → sonuç.

## 1. Karar ve gerekçe (önceden sabit seçim kurallarına göre)
Seçim kuralı 2.2 (`docs/kararlar.md` 2026-11-30): aday, tekilin yerine ancak ΔMAE GA üst sınırı < 0, ΔMAE ≤ −0,03 ve ±1 düşüşü ≤ 0,005 ise geçer.
- C2 ordinal > C1 (3 tohumda ΔMAE −0,077, her tohumda < 0): kural geçti (`sinif_duzeyi_seed.md`).
- D1a (C1+C2 soft voting) > C2 değil (ΔMAE −0,011, eşik −0,03). Üç tohumun olasılık ortalaması (MAE 1,037) yalnız keşifsel; kuraldan geçmediği ve 3× maliyet getirdiği için nihai model **tek modeldir**.
- Komşu toleranslı adaylar (e1s075, e1s100, e2): hiçbiri kuralı geçmedi (ΔMAE +0,011 / −0,001 / +0,035; ≥3 sınıf hata azalmadı; QWK düştü; `sinif_duzeyi_komsu.md`). **Nihai seçime etkisi:** baş/kayıp araması kapandı, C2 doğrulandı, seçim değişmedi. Gauss yumuşatmanın kalibrasyon üstünlüğü (ECE 0,044) eğitimle değil, nihai modele sonradan uygulanan ordinal sıcaklık ölçekleme ile (ECE 0,101; ±1 kütlesi ECE 0,027) kısmen alınır; e1s100 QWK kaybı nedeniyle alınmaz.
- Ham ve iz-nötr girdi: ham daha iyi (C2 ham MAE 1,068 vs nötr 1,196). **Sınırlama:** nötrleme MAE'yi 0,13 artırdı; bu, modelin kâğıt/kenar/tarama izlerine kısmen yaslanabileceğinin göstergesi olabilir (kanıt değil). Ham girdi, kural bunu gerektirdiği için seçildi; sınırlama rapor notunda yer alır.
- **Nihai araştırma modeli: C2 ham, convnext_tiny 320 px, tohum 42, ordinal (7 eşik) baş, ordinal sıcaklık ölçekleme.** "Araştırma modeli" = klinik karar aracı değil.
- **Ölçülmemiş olan (açıkça):** *Üretilecek bu checkpoint için bağımsız bir performans ya da kalibrasyon ölçümü yoktur.* Bütün sayılar (MAE 1,068, ECE vb.) aynı tarifle eğitilmiş, verinin %80'iyle eğitilen OOF modellerine aittir; ayrıca aday ve ayar seçimi (C, D1, tohum, komşu, T) aynı geliştirme havuzunda (train + val) yapıldığından seçim yanlılığı taşırlar.
  Tek tohum riski: seçim 3 tohumlu kuralla yapıldı (tohumlar arası MAE SD'si 0,008), ama artifact tek koşudur. **Tohum 42, hiçbir test sonucuna bakılarak seçilmemiştir** (test henüz açılmadı; 42, tüm önceki belgelerin referans tohumudur).

## 2. Nihai ağırlıkların hazırlanması (kullanıcı onayı gerekir)
Bugüne kadarki hiçbir koşu ağırlık kaydetmedi (yalnız OOF olasılıkları var), yani nihai model **yeniden eğitilmeli**.
- **Veri:** geliştirme havuzunun tamamı, 9 228 çizim (train + val; `load_pool`, test satırlarını eler). Held-out yok, erken durdurma yok, epoch seçimi yok: **6. epoch (son)** sabit, OOF koşularıyla aynı.
  **Aynı tarif, ama aynı eğitim değil:** eğitim kümesi OOF'tan ≈ %25 büyük (7 068–7 614 → 9 228); adım sayısı da ≈ %25 artar (cosine takvimi adıma göre ölçeklenir, epoch sabit). Daha fazla uyum T'yi değiştirebilir (bölüm 3).
- **Sabitlenen yapılandırma** (`docs/final_model/final_config.json`, git'te; eğitimden önce `python -m src.grade.final --write-config` ile yazılır ve commit edilir; manifest `docs/final_model/final_manifest.json`, test sonucu `docs/final_model/test_once_result.json`):

| Öğe | Değer |
|---|---|
| Baş / girdi | `c2` (7 kümülatif eşik lojiti, BCE), `ham` |
| Gövde | torchvision `convnext_tiny`, `weights="DEFAULT"` (ImageNet); torch 2.11.0, torchvision 0.26.0 |
| Ön işleme | `transforms_for(320)`: beyaz pad ile kare, 320 px, ImageNet ortalama/std; eğitimde yatay çevirme + ±5° döndürme (`temel`), değerlendirmede artırma yok; model yalnız **piksel** görür |
| Eğitim | AdamW lr 1e-4, wd 1e-4, cosine (T_max = 6 × adım), 6 epoch, batch 16 × accum 2 (etkin 32), fp16 AMP, tohum 42, `--workers 1`, shuffle üreteci tohumu 42 |
| Kalibrasyon | ordinal sıcaklık ölçekleme (`calibrate.py`): `z_k / T`, sigmoid, cummin, fark; **T = 1,6282389** (bölüm 3) |
| Tahmin kuralı | medyan sınıf (kümülatif olasılığı ≥ 0,5 olan ilk sınıf); %80 aralık: medyandan, olasılığı yüksek komşuya doğru genişleyen en küçük bitişik aralık (eşitlikte alt sınıf; uçta diğer yana), kütle ≥ 0,80; ±1 kütlesi; güven bandı eşikleri 0,60 / 0,80 (**keşifsel**) |
| Kod sürümü | eğitimden önceki commit hash'i `final_config.json`'a yazılır |

- **Checkpoint:** `data/ciktilar/sinif_duzeyi/final/sinif_c2_ham_s42_full.pt` (git dışı, `*.pt`). Worktree silinirse hash'li artifact kaybolur: **öneri:** model (klinik veri değil) hash'iyle birlikte Drive'a kopyalanır (§8.3, onay). Eğitim sonrası SHA-256, eğitim geçmişi, süre, VRAM, ve (a) tohumlar arası MAE SD'si 0,008, (b) bölüm 3'ün T duyarlılık bandı `final_manifest.json`'a yazılıp commit edilir.
  GPU eğitimi bit düzeyinde yeniden üretilebilir değildir (cuDNN); **sabitlenen şey tarif + üretilen checkpoint'in hash'idir**. Var olan checkpoint'in üzerine yazılmaz (kod hata verir).
- **Eğitim sonrası sağlık ve eşdeğerlik denetimi (test dışı; ölçüt yalnız pipeline bozukluğunu yakalar, performans ölçmez):**
  (a) NaN yok; 6. epoch eğitim kaybı OOF aralığında (15 koşuda 0,126–0,148; kabul 0,10–0,18);
  (b) **eşdeğerlik:** havuzdan sabit 200 çizimde (seed 42 ile seçilmiş), eğitim kodunun `evaluate` yolu ile `predict_grade` (rapor yolu) aynı checkpoint'ten aynı olasılıkları (aynı cihazda en çok fark ≤ 1e-3, medyan sınıf %100 aynı) vermeli (CPU–GPU farkı yalnız bilgi olarak manifest'e yazılır); `predict_grade` yola (dosya adı) değil piksellere bakar: aynı görüntü nötr adla kopyalanınca aynı çıktı.
  Pool tahminleri eğitimde görüldüğü için doğruluk ölçüsü olarak raporlanmaz.
- **Kod (onaydan sonra):** `src/grade/final.py`: `train_final()` (havuzda test satırı yok, n = 9228, GPU meşgulse durur, var olan checkpoint'i ezmez), `predict_grade()` (bölüm 6), `--test-once`. Mevcut `cnn.py` tarifi yeniden kullanılır, kopyalanmaz.

## 3. Sıcaklık parametresinin sızıntısız öğrenilmesi
- **T = 1,6282389:** tohum 42, C2 ham, 5 katlı P-şube OOF olasılıklarının tamamından (9 228) held-out NLL'ini en aza indirerek öğrenildi (`sicaklik_c2.json`). Her OOF olasılığı, o çizimi ve şubesini görmemiş modelden gelir.
  Çapraz-uydurma kanıtı (`sinif_duzeyi_sicaklik.md`): ECE 0,218 → 0,101, NLL 2,111 → 1,951, ±1 kütlesi ECE 0,160 → 0,027. T'nin yalnız tohum 42 OOF'undan geldiği not edilir; tohum 1 ve 2'de 1,655 ve 1,624 (kat T'leri 1,57–1,68).
- **Nihai modelin kendi eğitim verisi üzerinde T öğrenilmez** (eğitimde görülen çizimlerde model aşırı güvenli). **Test seti T için kullanılmaz**; test etiketlerinden T asla öğrenilmez/ayarlanmaz.
- **Varsayım ve kalan risk:** OOF modelleri verinin %80'iyle, nihai model %100'üyle ve ≈ %25 fazla adımla eğitilir; nihai artifact için bağımsız etiketli veri yoktur, T'nin aktarımı **sınanamaz, varsayılır**. Desteleyen (kanıt değil) bilgi:
  (i) kat/tohum T'leri dar (1,57–1,68); (ii) NLL T ∈ [1,5; 1,8] aralığında düz (1,949–1,955); ±1 kütlesi ECE bu aralıkta 0,019–0,048 (`final_manifest.json` ve raporda `T_duyarlilik` olarak yer alır); (iii) kat modellerinin **kendi** held-out'unda optimum T 1,53–1,89 (zor kat 1,89): T örneklemden örnekleme ±0,15 oynar.
  Rapor T'yi ve kaynağını yazar; bantlar "yaklaşık kalibre" diye nitelenir.
- **Reddedilen alternatifler:** (a) kalibrasyon için veri ayırma (eğitimi %15–20 azaltır, değerlendirilen tariften farklı model); (b) 5 kat modelinin topluluğu (topluluk kalibrasyonu OOF'ta tahmin edilemez); (c) tohum 1/2 ile ek nihai modeller (kuraldan geçmeyen birleşik yöntem); (d) T'yi test etiketlerinden öğrenmek (yasak).

## 4. Akran karşılaştırması ve yorum sınırları (bağlayıcı; `docs/kararlar.md` 2026-11-30 `report.py` kararıyla uyumlu)
- **Akran normları yalnız kayıtlı sınıfa göre** seçilir (mevcut `norms`: sınıf düzeyi × görev). Model tahmini norm grubunu **seçmez, değiştirmez, yüzdelik hesabına girmez.**
- **Kayıtlı sınıf ile tahmin arasındaki fark hesaplanmaz, işaretlenmez, yan yana basılmaz.** Kayıtlı sınıf tahmin cümlesinde ve JSON'daki tahmin nesnesinde geçmez; akran karşılaştırması bölümünde ayrı kalır. (Önceki taslaktaki `kayitli_sinif_aralikta` alanı ve "Kayıtlı sınıf: Y" cümlesi kaldırıldı.) Tahmin ⚠ ve görüşme önerilerine girmez.
- **Küçük çizimde** (doluluk < 0,03; `MIN_FILL`) tahmin satırına "bu çizim için güvenilir değil" notu eklenir ve bant "düşük" sayılır.
- **Sabit not (her raporda, yasak sözcük içermez):** "Bu satır yalnız çizimin görsel örüntü benzerliğini gösterir; başka bir anlam taşımaz. Tahmin ve akran yüzdelikleri aynı ölçümlere dayanır, birbirinin bağımsız kanıtı değildir. Model kâğıt/tarama gibi çizim dışı izlerden de etkilenmiş olabilir."
- **Yasak sözcükler (metin raporda sözcük taramasıyla test edilir, sabit not dahil):** "gelişim", "yaş" (ve ekli biçimleri), "gerilik", "geri", "ileri", "risk", "anormal", "normal dışı", "tanı", "belirti", "⚠". Liste ve test bu belgede kesinleşir.
- **Güven bandı adı:** "yüksek/orta/düşük güven" doğruluk garantisi gibi okunabilir (aralık ortalama 3,7 sınıf geniş). Öneri: "tahmin kararlılığı: yüksek/orta/düşük" + sayısal ±1 kütlesi (%77 gibi); eşikler keşifsel olarak işaretlenir (§8.5 kullanıcı kararı).
- **Dağılım dışı girdi:** model KIDO okul taramalarıyla (512 × 362) eğitildi. Klinik fotoğraf/farklı tarama dağılım dışıdır ve bant bunu **yakalamaz**; rapor bunu sınırlama olarak yazar, boyut farkında `kalite_notu` verir.
- Diğer sınırlamalar: normlar sınıfa göre olduğundan döngüsel doğrulama riski; P-şube protokolü okul yanlılığı riski; seviye içi ayrım zayıf (Spearman 0,45 / 0,35); aralık ortalama 3,7 sınıf geniş.

## 5. Tek seferlik çöküş kontrolü (test; ölçütler test görülmeden önce burada sabitlenir)
**Ne değildir:** bağımsız genelleme testi değildir. Test çizimlerinin şubelerinin %98,7'si train'de de var (şube sınıfı tamamen belirler); test öğrencileri ayrı olsa da sonuç **iyimser** olur. Birincil kanıt P-şube OOF'tur.
**Ne söyler:** yalnız **kaba pipeline hatası** (ön işleme, checkpoint yükleme, dosya eşleşmesi, bariz kalibrasyon kayması) var mı. "Hata saptanmadı" sonucu genelleme, kalibrasyon ya da klinik kullanım hakkında kanıt **değildir**.
- **Sıra ve kilit:** (1) bu plan, `final_config.json` (hüküm eşikleri dahil) ve `final_manifest.json` commit edilir; (2) `python -m src.grade.final --test-once` çalışır: temiz çalışma ağacı ve bu üç dosyanın HEAD'de commit'li olması şart, çıktı dosyası varsa ya da `docs/kararlar.md`'de test kullanım kaydı varsa çalışmaz (dosya silinse de kayıt kilitler); (3) tahmin CSV'sinin hash'i ve tarihi `docs/kararlar.md`'ye yazılır; eşikler sonradan değişmez. Test görüntüleri başka hiçbir yerde yüklenmez. Test etiketleri T'yi, eşikleri, bantları, modeli ya da seçimi etkilemez.
- **Referans (geliştirme verisi, 3 tohum × 5 kat = 15 kat-düzeyi koşu; `sonuc_N_kat_araliklari.csv`, test içermez):** kat boyutu 1 614–2 160 (test: 1 632). Ortalamalar: MAE 1,072, QWK 0,680, ±1 0,731, ≥3 hata 0,075. **En kötü** kat-düzeyi değerler: MAE 1,164; QWK 0,625; ±1 0,696; ≥3 hata 0,092; ilkokul MAE 1,080; ortaokul MAE 1,220; ±1 kütlesi boşluğu 0,079.
- **Hüküm (yalnız nokta tahminleri; sonuca bakıp değiştirilmez):**
  - **"Kaba pipeline hatası saptanmadı":** MAE ≤ 1,164, QWK ≥ 0,625, ±1 ≥ 0,696, ≥3 hata ≤ 0,092, ilkokul MAE ≤ 1,080, ortaokul MAE ≤ 1,220.
  - **"Sınırda":** ihlal var ama MAE ≤ +0,05, QWK ≥ −0,05, ±1 ≥ −0,02, ≥3 ≤ +0,015 tolerans içinde (en kötü kat değerlerine göre).
  - **"Pipeline hatası olasılığı":** toleransın dışı. Hiçbir durumda model testle ayarlanmaz/yeniden eğitilmez; sonuç raporlanır, neden araştırılır (ön işleme, checkpoint, eşleşme) ve karar kullanıcıya bırakılır.
  - **Eşik gevşekliği (açıkça):** eşikler 15 koşunun kendi en kötü değerlerinin birleşimidir (gerçek hiçbir koşunun ulaşmadığı bir zarf); ortalama MAE 1,07 iken eşik 1,164 ve test şube sızıntısıyla iyimser olduğundan MAE 0,09 kötüleşse bile hüküm değişmez. Bu yüzden hüküm yalnız **kaba** bozulma içindir; ek olarak **bilgi amaçlı** işaret: herhangi bir ölçü ortalamadan 0,05 MAE / 0,05 QWK / 0,02 ±1'den fazla kötüyse "dikkat" yazılır (hükme girmez).
  - **Kalibrasyon aktarımı (betimsel; hükme girmez):** öngörülen − gözlenen ±1 oranı |boşluk| ≤ 0,08 ise "makul"; test iyimser olduğundan gözlenen ±1 yüksek çıkabilir (boşluk negatif), yön yazılır. T yeniden öğrenilmez.
- **Raporlanacak hepsi:** MAE, QWK, ±1, ±2, ≥3, tam doğruluk, seviye ayrımı, sınıf başına MAE, ECE/NLL/Brier (T öncesi/sonrası), bant payları ve gözlenen ±1, %80 aralık kapsaması/genişliği; GA'lar şube bazlı bootstrap, betimsel. Metrik eklenmez/çıkarılmaz.
- **Dürüstlük notu:** test seti duygu modeli için daha önce kullanıldı (hash `docs/kararlar.md`'de); sınıf düzeyi için ilk ve tek kullanım olacak.

## 6. Rapor entegrasyonu için API tasarımı (öneri; bu iş `report.py`'yi DEĞİŞTİRMEZ)
Yeni modül `src/grade/final.py` (rapor modülünden bağımsız). `report.py` ileride yalnız bunu çağırır (ayrı plan). Kayıtlı karar korunur: yeni `sinif_tahmini` anahtarı isteğe bağlı, eski anahtarlar ve sıra değişmez (ileride **sözleşme testiyle** sabitlenir); model/dosya yoksa "çalışmadı" bölümü.
```python
@dataclass(frozen=True)
class GradePrediction:           # başarılı sonuç
    median_grade: int            # 1..8, kalibre dağılımın medyanı
    interval80: tuple[int, int]  # bitişik en küçük aralık, kütle >= 0.80 (eşitlikte alt sınıf, uçta diğer yana)
    interval_mass: float
    within1_mass: float          # P(|y - medyan| <= 1)
    stability_band: str          # "yuksek" (>=0.80) | "orta" | "dusuk" (<0.60) ; küçük çizimde "dusuk"
    band_thresholds: tuple[float, float]  # (0.60, 0.80)
    threshold_status: str        # "kesifsel"
    probabilities: tuple[float, ...]      # 8 sınıf; yalnız JSON, metne girmez
    calibration: dict            # {"yontem": "ordinal_sicaklik", "T": 1.6282389, "T_kaynak": "OOF s42 n=9228", "T_duyarlilik": {...}}
    quality: dict                # {"kucuk_cizim": bool, "olcum_surumu": int, "boyut_notu": str | None}
    model: dict                  # {"surum": "sinif-c2-ham-v1", "checkpoint_sha256": ..., "config_sha256": ...}

@dataclass(frozen=True)
class GradeUnavailable:          # hata durumu: alanlar anlamsız olmasın diye ayrı tür
    reason: str                  # "model_yok" | "hash_uyusmuyor" | "bozuk_goruntu" | ...

predict_grade(image_path) -> GradePrediction | GradeUnavailable
to_json(result) -> dict          # "sinif_tahmini"; kayıtlı sınıf İÇERMEZ; sinirlamalar sabit liste
to_text(result) -> str           # sabit şablon + sabit not (bölüm 4); kayıtlı sınıf İÇERMEZ
```
- `predict_grade` **kayıtlı sınıfı bilmez ve almaz**: kayıtlı sınıf yalnız akran normlarına gider; tahmin ile karşılaştırılmaz. Dosya adı/yoldan sınıf okumaz (yalnız piksel; test: aynı görüntü nötr adla aynı çıktı). `registered_grade` doğrulaması (1–8 ya da None, aralık dışı) norm tarafının işidir.
- **Metin şablonu (tek cümle, kayıtlı sınıf yok):** "Sınıf düzeyi benzerliği (yardımcı bilgi): çizimin ölçüm örüntüsü tipik olarak {median}. sınıf çizimlerine benziyor (%80 aralık: {lo}–{hi}. sınıf; tahmin kararlılığı: {yüksek/orta/düşük}, ±1 kütlesi %{w})." Düşük bantta: "Aralık geniş; bu çizim için tahmin kararlılığı düşük." Küçük çizimde: "Çizim küçük; bu tahmin güvenilir değil." + sabit not. Sınıf başına olasılık metne girmez (en yüksek sınıf olasılığı hâlâ tam kalibre değil, ECE 0,10).
- **Hata durumları:** model/checkpoint yok ya da hash uyuşmuyor, bozuk görüntü, boyut farkı (`kalite_notu`), küçük çizim bayrağı, ölçüm sürümü uyuşmazlığı → `GradeUnavailable` ya da `quality`; diğer rapor bölümleri etkilenmez.
- **Testler (onaydan sonra):** T=1'de olasılık yeniden üretimi; aralık/bant mantığı (eşitlik, uç, kırpma); yasak sözcük taraması (sabit not ve şablon dahil); kayıtlı sınıfın tahminle karşılaştırılmadığı (tahmin nesnesinde ve metinde yer almadığı) sözleşme testi; piksel-yalnız (nötr dosya adı) testi; eşdeğerlik (eğitim yolu = rapor yolu); checkpoint hash uyuşmazlığında `GradeUnavailable`; var olan checkpoint'i ezmeme; test satırı kabul etmeme; `--test-once` kilitleri (kirli ağaç, commit'siz config, var olan çıktı).

## 7. Kaynak ve süre
- Nihai eğitim: tek koşu, 9 228 çizim; OOF koşuları ortalama 6,3 dk (5,9–8,5; 7 380 çizim, held-out değerlendirme dahil) × 1,25 → **≈ 8–11 dk GPU**, VRAM ≈ 2,8 GB (RTX 4060, batch 16 × 2). Eşdeğerlik denetimi ve test çıkarımı (1 632 çizim): ≈ 2 dk. Toplam GPU < 15 dk. Colab gerekmez; çıktılar worktree'de kalır.
- Eğitim sırasında GPU'da başka iş çalışmamalı (kod korumasıyla durur: > 3 000 MiB).

## 8. Onay bekleyen kararlar
1. Nihai ağırlıklar: tüm havuzla (9 228) yeniden eğitim, 6. epoch, tohum 42; T = OOF'tan 1,6282389 (aktarım varsayımı, bölüm 3).
2. Test çöküş kontrolünün ölçütleri, daraltılmış hüküm dili ve kilitleri (bölüm 5).
3. Checkpoint: yerel `data/ciktilar/sinif_duzeyi/final/` + öneri: hash'iyle Drive `bitirme/` altına kopya (model, klinik veri değil). Onay?
4. API (bölüm 6): kayıtlı sınıf tahmin nesnesinden ve metinden tamamen çıkarıldı; bu hâli onaylıyor musunuz?
5. Güven bandı adı: "tahmin kararlılığı" + sayısal ±1 kütlesi (öneri) mi, yoksa "güven" mi?
