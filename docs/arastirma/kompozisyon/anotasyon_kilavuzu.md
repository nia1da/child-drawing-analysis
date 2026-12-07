# Anotasyon kılavuzu (insan referansı; ilk iş: 15 geliştirme çizimi)

## Başlatma (PowerShell, depo kökünde)
```
.venv\Scripts\python -m src.composition.annotate --annotator a1 --side dev
```
Tarayıcıda `http://127.0.0.1:8765/` açın (yalnız bu bilgisayar; dışarıya açılmaz). Durdurmak: terminalde Ctrl+C.
`--annotator` kendi kodunuz (küçük harf/rakam; ikinci anotatör `a2`). Değerlendirme çizimlerini açmak için `--side eval` yalnız kullanıcı kararıyla (şimdilik kullanmayın).
Kayıtlar: `data/composition/annotations/<kod>/cXX.json` (git'e girmez).

## Nasıl işaretlenir
Sağ üstte 15 çizimin numarası; yeşil = tamamlandı. Her çizim için:
1. **Figürler:** "+ figür" → tür (insan / hayvan / belirsiz_figur), alt tür (çocuk, yetişkin, belirsiz ya da hayvan türü), 3x3 bölge, `kesin`/`belirsiz`, varsa görünür eylem (yalnız fiziksel: "top tutuyor").
2. **Nesneler:** "+ nesne" → sözlükten seçin; sözlükte yoksa `diğer` seçip metin yazın. Bölge ve `kesin`/`belirsiz`.
3. **Sahne:** mekân (iç/dış/belirsiz) ve çevre ögeleri (gökyüzü, zemin çizgisi, boyalı arka plan, çerçeve).
4. **Baskın renkler** (en çok 4 işaretleyin; kâğıdın beyazı sayılmaz) ve **görünür eylem** (yoksa boş).
5. "Tamamla ve kaydet". Bölüm eksikse araç uyarır; "Taslak kaydet" yarım kaydı saklar.

## Kurallar (sabit; protokol 04 + sözlük `src/composition/lexicon.json` v1)
- Yalnız **görüneni** yazın: duygu, niyet, anlam, "mutlu/üzgün" yorumu yazmayın (çizimin görevi sizi yönlendirmesin).
- Emin olmadığınız her öğe `belirsiz`; tanıyamadığınız şekil için nesne eklemeyin ya da `belirsiz` ekleyin. `belirsiz` öğeler hesapta nötr tutulur.
- `ev_bina` tek kategoridir (ev ve bina ayrılmaz). Gökyüzü/zemin nesne değil, sahne ögesidir. Yazı/sayı `yazi`'dir, figür değildir.
- Bölge: öğenin ağırlıklı olduğu hücre; sayfayı kaplıyorsa `birden_cok_bolge`. Aynı kategoriden birden çok varsa her biri ayrı satır.
- Çizim bilgisi (sınıf, görev, cinsiyet) araçta gösterilmez; modelin çıktısı da gösterilmez. Anotasyon bitmeden model sonuçlarına bakmayın.
- Anotasyonu başka bir yapay zekâ yapmaz; araç yalnız sizin girdinizi kaydeder.
