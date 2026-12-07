# Anotasyon kılavuzu (insan referansı; ilk iş: 15 geliştirme çizimi)

## Başlatma (PowerShell, depo kökünde)
```
.venv\Scripts\python -m src.composition.annotate --annotator a1 --side dev
```
Tarayıcıda `http://127.0.0.1:8765/` açın (yalnız bu bilgisayar). Sayfa başlığı ve üst çubuk **"KIDO kompozisyon anotasyonu"** yazmalı, sağ üstte **"Tamamlanan: x / 15"** sayacı görünmeli; farklı bir sayfa görüyorsanız eski/başka bir sekmedir (sekmeyi kapatıp yeniden açın; port doluysa araç açık bir hata verir, `--port 8770` ile başka port deneyin).
Durdurmak: terminalde Ctrl+C. `--annotator` kendi kodunuz (küçük harf/rakam; ikinci anotatör `a2`).
`--side eval`/`all` yalnız `--allow-eval` ile açılır; şimdilik kullanmayın (35 değerlendirme çizimi kapalı).
Kayıtlar: `data/composition/annotations/<kod>/cXX.json` (git dışı; geçici dosyayla atomik yazılır).

## Arayüz
- **Sol:** çizim, ekrana sığacak en büyük boyutta. Altta "3×3 ızgarayı göster" kutusu bölge adlarını çizimin üstüne çizer.
- **Sağ üst:** 15 numaralı gezinme düğmesi (yeşil = tamamlandı, mavi çerçeve = şu an). Üst çubukta ilerleme sayacı ve çubuğu.
- **Figürler:** "+ çocuk", "+ yetişkin", "+ insan (yaş belirsiz)", "+ hayvan", "+ belirsiz figür" düğmeleriyle satır eklenir. Her satırda 3×3 küçük **bölge seçici** (tıklayın; sayfayı kaplıyorsa "birden çok bölge"), **kesin / belirsiz** düğmesi, isteğe bağlı görünür eylem.
- **Nesneler:** sözlükteki 21 kategorinin her biri bir düğme (tıklayınca satır eklenir); aynı bölge seçici ve kesin/belirsiz. "diğer" seçilirse nesnenin adını yazmak zorunlu.
- **Sahne:** mekân (iç / dış / belirsiz) ve çevre ögeleri (gökyüzü, zemin çizgisi, boyalı arka plan, çerçeve).
- **Baskın renkler:** renkli düğmeler, en çok 4.
- **Görünür eylem** ve **Not** kutuları.
- **Alt çubuk:** ◀ Önceki · Taslak kaydet · **Tamamla ▸ sonraki** · Sonraki ▶. Klavyede ← / → ile de gezilir (yazı kutusundayken değil).

## Kayıt davranışı
- Değişiklik yaptıktan 1,5 sn sonra **taslak otomatik kaydedilir**; çizim değiştirirken de kaydedilir. Sayfayı yenilemek veri kaybettirmez.
- "Tamamla" eksik kayıtları kırmızı çerçeveyle gösterir (bölge seçilmemiş, "diğer" için ad yok) ve tamamlamaz.
- Tamamlanmış bir kaydı bozacak bir değişiklik otomatik kayıtta taslağa düşürülür (rozet "taslak" olur).

## Kurallar (sabit; protokol 04 + sözlük `src/composition/lexicon.json` v1)
- Yalnız **görüneni** yazın: duygu, niyet, anlam, "mutlu/üzgün" yorumu yazmayın.
- Emin olmadığınız her öğe `belirsiz`; tanıyamadığınız şekil için nesne eklemeyin ya da `belirsiz` ekleyin. `belirsiz` öğeler hesapta nötr tutulur.
- `ev/bina` tek kategoridir. Gökyüzü/zemin nesne değil sahne ögesidir. Yazı/sayı `yazı/sayı`'dır, figür değildir.
- Bölge: öğenin ağırlıklı olduğu hücre. Aynı kategoriden birden çok varsa her biri ayrı satır.
- Çizimin sınıf, görev, cinsiyet bilgisi ve **model çıktıları arayüzde yoktur**. Anotasyon bitmeden model sonuçlarına bakmayın.
- Anotasyonu başka bir yapay zekâ yapmaz; araç yalnız sizin girdinizi kaydeder.

## Arayüz testi (geliştirici)
Sunucu testleri `tests/test_composition_annotate.py` (HTTP, geçici klasör). Gerçek tarayıcı testi `tools/e2e_annotate.py` (Playwright + Edge; yalnız `e2e` anotatörüyle, 17 kontrol: sayfa açılışı, büyük çizim, kayıt, yenileme sonrası kalıcılık, sayaç, gezinme, JS hatası yok).
