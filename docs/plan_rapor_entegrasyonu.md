# Plan: sınıf düzeyi tahmininin çizim raporuna entegrasyonu (v2; denetleyici bulguları işlendi, kullanıcı onayı bekliyor)

Tarih: 2026-12-05. Üst belgeler: `docs/sinif_duzeyi_nihai.md` (nihai model), `docs/plan_nihai_model.md` §4 ve §6, `docs/kararlar.md` 2026-11-30 (`report.py`'ye `sinif_tahmini` kararı).
**Bu belge yazılırken `report.py` değiştirilmedi, eğitim yapılmadı, test seti açılmadı, main'e merge yapılmadı.** Uygulama onaydan sonra `kido-development` dalında yapılır.
v2 değişiklikleri: kayıtlı kararın "aynı ölçümlere dayanır" notu model gerçeğine göre düzeltilmek üzere kullanıcıya soruldu (§7.1); "yan yana" riski için yerleşim ve nota ek; CLI varsayılanı iki seçenekli; hata matrisi genişledi; ölçümün eğitim görüntülerinde yapıldığı sınırı; altın fixture değişiklikten önce üretilir; ek karar maddeleri.

## 1. Amaç ve değişmeyen koşullar
Çizim raporuna (`src/report.py`: `build_report`, `format_text`, `save`) isteğe bağlı bir **`sinif_tahmini`** bölümü eklenir: tahmini sınıf, %80 model tahmin aralığı ve tahmin kararlılığı (belirsizlik). Bağlayıcı koşullar:
1. **Geriye dönük uyum (kayıtlı karar 2026-11-30):** yeni anahtar isteğe bağlı; eski JSON anahtarları, değerleri ve sırası ile eski metin satırları değişmez; model/checkpoint yoksa bölüm "çalışmadı" olur.
2. **Kayıtlı sınıfla tahmini sınıf arasında fark hesaplanmaz, işaretlenmez, yan yana basılmaz; gelişimsel/psikolojik çıkarım yok.** Tahmin kodu kayıtlı sınıfı almaz; tahmin bloğu kayıtlı sınıfı anmaz.
3. **Akran karşılaştırması yalnız kayıtlı sınıfa göre** (mevcut `norm_group(norms, grade, emotion)`); tahmin norm grubunu seçmez, yüzdelikleri değiştirmez.
4. **Mevcut çıktılar korunur:** ölçümler/kompozisyon/renk/çizgi (`olcumler`, `kalite`, `karsilastirma_grubu`), duygu tabanlı `model_olcumleri` (görev uyumu) ve çift raporu (`ayrisma`) bayt bayt aynı.
5. **Hata yalıtımı:** model bulunamaz, hash uyuşmaz, görüntü modele uygun değilse, torch/`src.grade` yoksa **yalnız `sinif_tahmini` bölümü "çalışmadı"** olur; rapor üretimi sürer (mevcut `model_part` deseni).
6. **Modül bağımsızlığı:** çizim, el yazısı (`src/handwriting`) ve konuşma modülleri birbirini içe aktarmaz; sınıf düzeyi tahmini çizim modülünün parçasıdır.
7. **Yeni eğitim yok, test seti yok, merge yok.**

## 2. Tasarım
### 2.1 Kod yapısı
- `src/report.py`: yeni `grade_part(path, small_drawing)`. `src.grade.final`'ı **fonksiyon içinde** içe aktarır (`report.py` torch/pandas/git olmadan da yüklenir); **`ImportError`, `ModuleNotFoundError` dahil her `Exception`** (paths.py'nin içe aktarma anındaki `git` çağrısı, torch/CUDA hataları, bozuk `.pt`, OOM) yakalanır ve `{"durum": "çalışmadı", "neden": ...}` döner. `build_report(..., sinif_tahmini=False)`: yeni anahtar-sözcüklü, **sonda** parametre; varsayılan `False` → mevcut çağıranlar (CLI, `tests/test_measurements.py`; `notebooks/colab.ipynb` `build_report`'u çağırmıyor, kontrol edildi) etkilenmez. `True` iken `report["sinif_tahmini"]`, `model_olcumleri`'nden sonra ve `"not"`'tan önce eklenir.
- `grade_part`, `build_report`'un zaten hesapladığı `values["doluluk_orani"] < MIN_FILL` bilgisini `small_drawing=` olarak geçirir (ölçümü yeniden yapmaz; rapordaki `kalite` ile çelişme olmaz). **Kayıtlı sınıf (`grade`) ve görev `grade_part`'a geçirilmez.**
- `src/grade/final.py` küçük değişiklikler (onaydan sonra): `predict_grade(image_path, *, device="auto", small_drawing=None)`; `resolve_checkpoint()` (sıra: ortam değişkeni `CIZIM_SINIF_MODEL` → `PATHS["root"]/sinif_c2_ham_s42_full.pt` (Drive/Colab; **yedek 2026-12-05'te alındı**) → `data/ciktilar/sinif_duzeyi/final/`); manifest ve config **repodan** (`docs/final_model/`); doğrulamalar: checkpoint SHA-256 = manifest `checkpoint_sha256`; **manifest `config_sha256` = mevcut `final_config.json` hash'i** (uyuşmazsa `yapilandirma_degismis`; satır sonu farkına karşı hash LF-normalize edilmiş içerik üzerinden ve testli). Dosya yok / kısmen indirilmiş (Drive yer tutucu) ile gerçek hash uyuşmazlığı ayrı nedenler (`dosya_eksik_ya_da_senkron` ≠ `hash_uyusmuyor`). `torch.load`/`RuntimeError`/CUDA OOM → `GradeUnavailable`; CUDA hatasında bir kez CPU'ya düşülür (log satırı + `quality.cihaz`).
- `report.format_text`: yeni bölüm için küçük bir blok; `sinif_tahmini` anahtarı yoksa hiçbir şey eklemez → eski çıktı aynı.
- CLI (`python -m src.report`): `main()` ayrıştırması fonksiyona çıkarılır (test edilebilsin); `--sinif-tahmini` bayrağı. **Varsayılan seçeneği §7.2'de.**
- Çift raporu (`build_pair_report`) kapsam dışı: ayrışma bölümü sınıf tahmini içermez. İki görüntülü CLI çağrısında her görüntünün tek raporu kendi bloğunu alabilir; aynı çocuğun iki çizimi farklı sınıf tahmini verebilir, bu betimlenir, yorumlanmaz ve belgede yazılır (§7.5'te kapatma seçeneği).

### 2.2 JSON bölümü (`sinif_tahmini`)
```json
"sinif_tahmini": {
  "durum": "tamam",
  "median_grade": 4, "interval80": [3, 5], "interval_mass": 0.83, "within1_mass": 0.77,
  "stability_band": "orta", "band_thresholds": [0.6, 0.8], "threshold_status": "kesifsel",
  "probabilities": [8 değer, yalnız JSON],
  "calibration": {"yontem": "ordinal_sicaklik", "T": 1.6282, "T_kaynak": "OOF s42 n=9228", "T_duyarlilik": {...}},
  "quality": {"boyut_notu": null, "cihaz": "cuda", "egitim_havuzunda": false},
  "model": {"surum": "sinif-c2-ham-v1", "checkpoint_sha256": "...", "config_sha256": "..."},
  "sinirlamalar": [sabit maddeler]
}
```
- Küçük çizim bilgisi **yinelenmez**: tek kaynak `kalite[kucuk_cizim]`; `stability_band` o bayrağı yansıtır. `olcum_surumu` kaldırıldı (yanıltıcı ad). Şema sürümü = `model.surum` (alan eklenirse sürüm artar; `MEASUREMENT_VERSION` değişmez; `kararlar.md`'ye yazılır).
- Durum adları mevcut `task_fit.failed_section` kuralına uyar (`"tamam"` | `"çalışmadı"`, `neden`, `notlar`, `sinirlamalar`); `final.to_json`'un "ok/calismadi" değerleri `grade_part` içinde bu adlara çevrilir. Neden kodları: `model_yok`, `dosya_eksik_ya_da_senkron`, `hash_uyusmuyor`, `yapilandirma_degismis`, `bozuk_goruntu`, `bagimlilik_yok` (torch/`src.grade`/git yok), `cuda_hatasi_cpu_denendi`, `<tür: mesaj>`.
- **Kayıtlı sınıf, fark ya da "aralık içinde mi" alanı yoktur.** `karsilastirma_grubu.sinif` (kayıtlı sınıf) ile `median_grade` aynı JSON'da yan yana bulunur; JSON'da bunu engellemek mümkün değil, **kabul edilir ve belgelenir** (bölüm sözlüğünde kayıtlı sınıfın değeri hiçbir yerde tekrarlanmaz).
- Anahtar adları: mevcut rapor Türkçe (`karsilastirma_grubu`), `sinif_tahmini` içinde `final.py` sözleşmesinden gelen İngilizce adlar var (`median_grade`, `interval80`); tutarsızlık belgelenir, değiştirilmez.

### 2.3 Metin bloğu ve yerleşim
Blok, ölçüm tablosu, notlar ve `Görev uyumu` bloğundan **sonra**, `not` satırından hemen **önce**, boş satır ve ayrı başlıkla yer alır (kayıtlı sınıfı içeren "Karşılaştırma grubu" satırı raporun en üstünde kalır; tahmin bloğu ondan uzak ve kayıtlı sınıfı anmaz):
```
Sınıf düzeyi benzerliği (yardımcı bilgi): çizimin ölçüm örüntüsü tipik olarak 4. sınıf çizimlerine benziyor (%80 aralık: 3–5. sınıf; tahmin kararlılığı: orta, ±1 kütlesi %77).
[Düşük kararlılıkta] Aralık geniş; bu çizim için tahmin kararlılığı düşük.   [Küçük çizimde] Çizim küçük; bu tahmin güvenilir değil.
[Boyut farkında] Not: görüntü boyutu ...   [CPU'da] Not: CPU (fp32) çıkarımı; GPU sonuçlarından küçük farklar olabilir.   [Eğitim havuzunda] Not: bu çizim modelin eğitiminde kullanılmış olabilir; tahmin iyimser olabilir.
<sabit not>
```
**Sabit not (öneri; §7.1'e bağlı):** "Bu satır yalnız çizimin görsel örüntü benzerliğini gösterir; başka bir anlam taşımaz. Akran yüzdelikleri kayıtlı sınıfa göredir; bu bilgi kayıtlı sınıfla karşılaştırılmak için değildir ve onun bağımsız kanıtı sayılmaz. Model çizim dışı izlerden de etkilenmiş olabilir."
Hata: `Sınıf düzeyi benzerliği: çalışmadı (neden).` Yasak sözcük taraması (`final.FORBIDDEN`: gelişim, yaş, gerilik, geri, ileri, risk, anormal, tanı, belirti, ⚠) bloğu ve **tüm rapor metnini yeni bölüm için** tarar; "Görüşme önerisi"/⚠ bölümlerine girmez (testli).

## 3. GPU yoksa CPU davranışı ve sayısal farklar (ölçüldü; `src/grade/final_check.py`, n = 500, tohum 7)
`device="auto"`: CUDA varsa GPU, yoksa CPU. Model, T ve bant eşikleri GPU/fp16 yolunda doğrulandı; **CPU/fp32 yolu doğrulanmış referans değil, ölçülmüş bir sapmadır**.
| Ölçü | Sonuç |
|---|---|
| Ham olasılık farkı (en büyük / ortalama) | 0,029 / 0,0012 |
| Medyan sınıf aynı | %99,4 (fark ≤ 1 sınıf) |
| %80 aralık aynı | %98,4 |
| Güven bandı aynı | %99,4 |
| ±1 kütlesi farkı (en büyük / ortalama) | 0,127 / 0,0018 |
| Süre | CPU ≈ 0,083 sn/çizim, GPU ≈ 0,017 sn/çizim (model yükleme hariç) |
**Sınırlama:** bu 500 çizim nihai modelin **eğitim görüntüleridir** (test açılamaz); görülmemiş çizimlerde CPU–GPU ayrışması daha fazla olabilir. Eski "%1,5" (n = 200, eşdeğerlik denetimi) ve bu "%0,6 / %1,6" aynı olguyu iki örnekle verir; uygulamada `final.py` docstring'i ve belgeler n = 500 sonucuna göre tek sayıya indirilir. CPU'da JSON `quality.cihaz = "cpu"` ve metne tek kısa not düşer. GPU'da bellek hatasında bir kez CPU'ya düşülür (log + `cihaz`). Model yükleme ≈ 2 sn + SHA-256; işlem içinde önbelleğe alınır (iki görüntülü çağrıda bir kez).

## 4. Hata yalıtımı senaryoları (hepsi testli)
`src.grade` modülü yok (ana dalda bu durum olabilir) | torch/torchvision kurulu değil | git yok (`paths.py` içe aktarma) | checkpoint yok | manifest yok | Drive yer tutucu/kısmi dosya | SHA-256 uyuşmuyor | config değişmiş | bozuk `.pt` | CUDA yok (CPU) | CUDA hatası (CPU'ya bir kez) | görüntü okunamıyor | beklenmeyen boyut (`boyut_notu`, tahmin sürer) | küçük çizim → hiçbirinde `build_report` istisna fırlatmaz; `olcumler`, `kalite`, `model_olcumleri` eskisiyle aynı kalır.

## 5. Testler ve süreç
Yeni `tests/test_report_grade.py` (sentetik; checkpoint/GPU/KIDO gerekmez):
1. **Altın fixture (değişiklikten ÖNCE üretilir):** sentetik görüntü + sentetik norm ile şimdiki `build_report`/`format_text`/`save` çıktısının JSON ve metin anlık görüntüsü `tests/fixtures/` altına alınır (test_measurements deseni); `sinif_tahmini=False` çıktısı ona **eşit** olmalı; `True` çıktısında eski anahtarlar aynı değer/sırada, yeni anahtar `model_olcumleri` sonrası ve `not` öncesi. CLI altın testi (`main()` fonksiyonu): `--sinif-tahmini` yokken eski çıktı.
2. **Kayıtlı sınıf:** `predict_grade` sahte nesneyle çağrıldığında argümanlar yalnız yol/`small_drawing`; kayıtlı sınıf **sentetik olarak değiştirildiğinde sınıf-tahmin bloğu metni ve JSON bölümü değişmez** (yalnız norm grubu değişir); bloğun metninde "kayıtlı", "karşılaştırma grubu" ve kayıtlı sınıfın sayısı yok.
3. **Fark/çıkarım yok:** JSON bölümünde `kayitli*`, `fark`, `aralikta` anahtarı yok **ve** kayıtlı sınıf değeri hiçbir iç alanda tekrarlanmıyor; ⚠ ve "Görüşme önerisi"ne girmiyor; yasak sözcük taraması tüm raporda.
4. **Hata yalıtımı:** §4'ün her senaryosu (mock/`sys.modules`/boş `PATH`): `durum == "çalışmadı"`, diğer bölümler değişmez, `save` çalışır.
5. **Duygu/ölçüm korunumu:** `p_sad` verilen çağrıda `model_olcumleri` aynı; `task_fit` değişmedi.
6. **Modül bağımsızlığı (`ast` ile):** (a) `src/handwriting` → {`src.report`, `src.grade`, `src.measurements`, `src.data`, `src.config`, `src.task_fit`} yok; (b) `src.grade` ve `src.report` → `src.handwriting` ve konuşma önekleri (`src.speech*`, `src.konusma*`) yok; (c) `report.py` üst düzeyde `src.grade` içe aktarmaz.
7. **Cihaz/önbellek/serileştirme:** CPU yolunda `cihaz == "cpu"`, mock CUDA'da `"cuda"`; model yükleme iki çağrıda bir kez; `save` JSON döngüsü (numpy türü yok, tuple → liste); hash testi LF-normalize.
Süreç: tam paket (208 + yeni) geçer → `dogrulayici` raporu `docs/dogrulama/<tarih>-rapor-entegrasyonu.md` → "Şüpheli/başarısız" ise düzelt ve tekrar → kapanış: commit/push, `docs/plan.md`, `docs/durum.md`, `docs/kararlar.md`; **aşama sonu denetleyici sonucu da denetler** (CLAUDE.md), çıktı kullanıcıya raporlanır. Main'e merge yok.

## 6. Belgeler (uygulamada)
`docs/olcumler.md` (yeni bölüm, "bu ölçümün doğruluğu": test iyimser, bağımsız değil; CPU–GPU farkı; eğitim görüntüsü sınırı), `docs/rapor_taslagi.md`, `docs/durum.md`, `docs/plan.md`, `docs/kararlar.md`; CLAUDE.md'ye `src/grade/` satırı **merge sırasında** (ana dal dosyası; burada değiştirilmez).

## 7. Onay bekleyen kararlar
1. **Kayıtlı kararın notu düzeltilsin mi?** 2026-11-30 notu "tahmin ve yüzdelikler **aynı ölçümlere** dayanır (bağımsız kanıt değil)" diyor; ama nihai model **piksel tabanlı CNN**, ölçümleri girdi olarak kullanmıyor (ölçüm tabanlı model A–B aşamasında denendi, seçilmedi). Döngüsellik kaygısı geçerli (normlar sınıfa göre, model akran çizimlerinden öğrenildi) ama cümle olgu olarak yanlış. Öneri: yukarıdaki sabit not (kayıtlı sınıfa göre yüzdelikler, kayıtlı sınıfla karşılaştırma için değil, bağımsız kanıt sayılmaz); `final.py` `FIXED_NOTE`/`LIMITS` ve `kararlar.md` buna göre güncellenir.
2. **CLI varsayılanı:** (a) **kapalı**, `--sinif-tahmini` ile açılır (eski CLI çıktısı hiç değişmez); (b) **açık**, ama checkpoint yoksa rapora "çalışmadı" bölümü yazılmaz, yalnız tek satır uyarı (model normları uyarısı gibi). Öneri: (a) ilk sürümde, klinisyen turundan sonra (b).
3. Bölüm adı ve cümle: "Sınıf düzeyi benzerliği (yardımcı bilgi)" / "tahmin kararlılığı" / ±1 kütlesi gösterimi uygun mu; "N. sınıf çizimlerine benziyor" yerine "N. sınıf düzeyindeki çizim örüntülerine yakın" tercih edilir mi.
4. `probabilities` (8 değer) JSON'da kalsın mı (öneri: kalsın, metne girmez)? Şema sürümü `model.surum` (öneri: evet).
5. **Çift rapor / iki görüntülü CLI:** iki görüntülü çağrıda tek raporlardaki blokları kapat mı (öneri: kapat; çiftte aynı çocuğun iki farklı tahmini kafa karıştırabilir) yoksa aç mı?
6. **Eğitim havuzu notu:** raporlanan çizim KIDO eğitim havuzundaysa (dosya adından yalnız arama bayrağı; tahmine girmez) "bu çizim modelin eğitiminde kullanılmış olabilir" notu eklensin mi (öneri: evet)?
7. Dal: uygulama `kido-development`'ta; main'e merge ayrıca kararınızla (`src/report.py` iki dalda aynı). Checkpoint dağıtımı: Drive yedeği mevcut; Colab/klinisyen makinesi için `CIZIM_SINIF_MODEL` ya da Drive kökü (öneri: Drive kökü).
8. GPU belleği yetmezse sessiz CPU'ya bir kez düşüş (öneri: evet; `quality.cihaz` + metin notu + log).

## 8. Süre
Kod ≈ yarım gün, testler ≈ yarım gün, doğrulama ve belge ≈ yarım gün; GPU/eğitim yok.
