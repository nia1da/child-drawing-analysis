# 06. Pilot yapılandırması ve protokol eki (sürüm 1.1, 2026-12-07; §1–8 koşudan önce, §9 ve sonrası koşu sırasında/sonrasında eklendi)

Kullanıcı onayı (2026-12-07): protokol sürüm 1 ve başarı eşikleri onaylandı; hazırlık + yalnız **15 geliştirme çizimi** üzerinde pilot.
**35 değerlendirme çizimi bu aşamada açılmaz** (`pilot.py` yalnız `taraf == dev` okur); optimizasyonda kullanılmaz. İnce ayar yok.

## 1. Model kartı doğrulaması (Hugging Face Hub API, 2026-12-07; `huggingface_hub.HfApi.model_info`)
| Model | Revizyon (sha) | Lisans etiketi | Parametre | Depo ağırlık boyutu |
|---|---|---|---|---|
| HuggingFaceTB/SmolVLM2-2.2B-Instruct | be92141c8d… | apache-2.0 | 2,25 B | 8,99 GB (fp32 depolama; bf16 yüklenir ≈ 4,5 GB) |
| Qwen/Qwen3-VL-4B-Instruct | ebb281ec70… | apache-2.0 | 4,44 B | 8,88 GB (bf16); nf4 ile yüklenir |
| microsoft/Florence-2-large | 21a599d414… | mit | 0,78 B | 3,11 GB |
| Qwen/Qwen2.5-VL-3B-Instruct | 66285546d2… | **etiket yok** (yalnız qwen-research LICENSE dosyası) | 3,75 B | 7,51 GB |
| Qwen/Qwen2.5-VL-7B-Instruct | cc59489813… | apache-2.0 | 8,29 B | 16,58 GB (8 GB'a nf4 ile sığması olası, bu çalışmada denenmedi) |
Önceki belgelerdeki "Qwen2.5-VL-7B lisansı belirsiz" notu çözüldü: kart etiketi Apache-2.0; 3B ise Apache-2.0 değil. Tam sha'lar `deney_kaydi.md`'de; sonraki koşuların `summary_*.json`'una `model_revizyonu` yazılır (ilk üç koşu özetinde yok).
Kullanılan sürüm = indirme anındaki `main` revizyonu; koşu kaydına tam sha yazılır.

## 2. Ortam (ana ortama dokunulmadı)
`.venv-vlm/` (git'e girmez; Python 3.12, torch 2.11.0+cu128, `requirements-vlm.txt`: transformers 5.26.0, bitsandbytes 0.50.2, accelerate 1.16.0, jsonschema).
`torch.cuda.is_available() == True` (RTX 4060 8 GB, Windows). bitsandbytes 0.50.2 Windows'ta içe aktarıldı; nf4 yükleme **doğrulandı** (Qwen3-VL-4B, koşu 2026-12-07; sonuç `05_sonuclar.md`). `use_kernels=False` (Hub kernel kodu çalıştırılmaz).
Model önbelleği `data/composition/hf_cache` (disk: C: başta ≈ 16 GB boştu, koşu sonunda ≈ 13 GB → iki büyük modeli aynı anda tutmayız; sırayla indirilir, işi biten model önbelleği silinir).
GPU deneyleri başka worktree ile eş zamanlı yürütülmez (koşu öncesi `nvidia-smi` ve çalışan python işlemleri kontrol edilir).

## 3. Yaklaşımlar (pilotta)
- **A:** `rule.rule_summary` (26 ölçüm + ton bölmesi → renk adı + dolu bölge listesi). Semantik alan yok.
- **B1:** SmolVLM2-2.2B bf16. **B2:** Qwen3-VL-4B nf4 (bnb, compute bf16). İstem `prompts/v2.txt` (v1 hiç koşulmadı; bkz. §9), `do_sample=False`, `max_new_tokens=700`, seed 42, tek istem sürümü; **geliştirme çizimlerinde istem değişirse yeni sürüm (v2…) ve değişiklik kaydı**.
- **C:** B ile aynı model + istemin sonuna **ölçümden gelen olgular** (mevcut tonlar, ink içeren bölgeler) eklenir; çıktı aynı şema. Sonraki adımda post-hoc tutarlılık denetimi (VLM bölgesi boşsa/rengi pikselde yoksa işaret) ayrı raporlanır.
- **Florence-2 (D) fizibilite:** küçük pilot (≤ 15 geliştirme çizimi) yalnız B/C sonuçlarından sonra, kullanıcı onayıyla; `trust_remote_code` gerektirir (transformers 5.x uyumu doğrulanmadı) → ayrı risk notu.

## 4. Ortak çıktı alanlarında adil karşılaştırma
A semantik üretmez; bu yüzden yöntemler yalnız ortak alanlarda karşılaştırılır:
| Alan | A | B/C | Karşılaştırma |
|---|---|---|---|
| `renkler` | ton bölmesinden | model beyanı | insan listesi ile Jaccard |
| `dolu_bolgeler` | doluluk > 0,01 | öğelerin bölge birleşimi | insan (öğelerin bölge birleşimi) ve ölçüm ile bölge Jaccard |
| şema uyumu, süre, VRAM | var | var | doğrudan |
Nesne/figür/sahne/eylem: yalnız B/C (A için tanımsız; "0" yazılmaz, "yok" yazılır).

## 5. Hangi metrik ne zaman hesaplanır
| Metrik | Anotasyon gerekir mi | Pilotta durum |
|---|---|---|
| Şema uyumu, süre, tepe VRAM, yükleme süresi, yasak sözcük sayısı, öğe sayıları, kaçınma sayısı (`unclear`) | hayır | **hesaplanır** (`pilot.py`) |
| Halüsinasyon, nesne kapsama (recall), atlama, nesne P/F1, renk ve yerleşim doğruluğu, isabetli kaçınma | **evet** | **hesaplanmaz**; kullanıcının 15 geliştirme anotasyonu tamamlanınca (`evaluate.py`, ayrı adım) |
| Değerlendiriciler arası uyum (κ) | ikinci insan anotatör | **şimdilik yok** |

## 6. Sınırlamalar (önceden)
- **Tek anotatör:** ikinci insan anotatör bulunamazsa uyum ölçülemez; referans tek kişinin kararıdır ve bunun hatası ölçülemez; sonuçlar "tek-anotatör referansına göre" diye yazılır. Yapay zekâ üretimi anotasyon insan referansı olarak **kullanılmaz** (Claude dahil; araç yalnız insan girdisi alır).
- Anotasyon tek kişiyle yapıldığından sözlük kararları (ör. ev ve bina birleşik) sonuçları etkiler.
- Geliştirme örnekleri (15) küçük: GA hesaplanmaz, yalnız betimsel sayılar; istem 15 çizime uyarlanabilir.
- Örneklem tercihi: dev tarafında kadın payı yüksek (11/4), sınıf 8'de 1 çizim.
- Renk adı eşlemesi ton bölmesine dayanır (kahverengi, gri, pembe ayrımı zayıf).
- KIDO `Texts/` hiçbir yerde modele verilmez.

## 7. Örneklem (sabitlendi)
Kural: `ornekleme_kurali.json` (seed 42). Seçilen dosya kimlikleri ve görüntüler yalnız yerel `data/composition/sample.json` (git'e girmez).
Dağılım (yalnız toplu): geliştirme 15 (sınıf 1–7: 2'şer, sınıf 8: 1; mutlu 8/üzgün 7; karmaşıklık terzili alt 7/orta 1/üst 7; 10 geliştirme okulu ayrı kümede), değerlendirme 35 (sınıf 1, 5, 8: 5'er; diğerleri 4; mutlu 17/üzgün 18; kadın 18/erkek 17; terzil 11/12/12).
Görev (mutlu/üzgün) yalnız denge için; analiz değişkeni değil, VLM'ye verilmez.

## 8. Anotasyon aracı
`python -m src.composition.annotate --annotator <ad> --side dev` → `http://127.0.0.1:8765/` (yalnız yerel; model çıktısı gösterilmez; sözlük `lexicon.json` v1: figür (insan/hayvan/belirsiz_figur), 21 nesne kategorisi, mekân, çevre ögeleri, renkler, 3x3 bölge, her öğe için `kesin`/`belirsiz`, görünür eylem). Kayıt `data/composition/annotations/<ad>/cXX.json`. İlk iş: **15 geliştirme çizimi**.

## 9. Doğrulayıcı sonrası değişiklikler (2026-12-07; koşudan önce)
Doğrulayıcı hükmü ŞÜPHELİ (engelleyici bulgu yok; rapor `docs/dogrulama/2026-12-07-kompozisyon-pilot.md`). Düzeltmeler:
- **İstem v2** (`prompts/v2.txt`; v1 hiç koşulmadı, dosya geçmiş için duruyor): v1'deki "interpret / feelings / personality" ifadeleri protokol 04 §2 sözcük kısıtını çiğniyordu ve yasak-sözcük denetimini şişirecekti; v2 yalnız "plain physical terms" der. Testle istemde yasak sözcük ve "child" yok. `cocuk` bir **Türkçe şema kimliği** (insan alt türü: cocuk/yetiskin/belirsiz); istem metninde İngilizce "child" geçmez. Bu ayrım protokol 04 §2'ye açık not olarak işlendi.
- `annotate.py` varsayılanı `--side dev`; eval/all yalnız `--allow-eval` ile. Doğrulama `cevre` ve `alt` alanlarını da denetler.
- A'nın `siyah` kuralı (belgelenmemişti): koyu ton oranı > 0,5 ise renk listesine `siyah` eklenir (`rule.BLACK_DARK_SHARE`). A hiçbir zaman kahverengi, gri, pembe (ton bölmesinden ayrışmaz) üretmez; sınırlama.
- Testler eklendi: `rule.py`, `hybrid_prompt`, `pilot.summarize` kenar durumu, veri denetimi kaçış varyantları.
- Veri denetimi (ayrı commit): ipynb dışı yük deseni boşluk/URL-güvenli base64/`;base64` her alt türe genişledi; anahtardan bağımsız PNG/JPEG/GIF/WEBP base64 başlangıçları her dosyada (ipynb dahil) aranır; kapak kullanıcı satırının iki nokta öncesi boşluklu biçimi; `.gif .webp .bmp .heic` ikili uzantı listesinde. İzlenen 185 dosyada yanlış pozitif yok.
- Bilinen kalan: 04 §7'deki "istem kod yazmadan önce commit" sırası ilk koşu için kanıtlanamıyor (istem v1, kodla aynı commit'lerde); v2 koşudan önce ayrı commit'lenir.
