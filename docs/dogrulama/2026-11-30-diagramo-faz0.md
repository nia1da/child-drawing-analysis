# Doğrulama: DiaGraMo Faz 0 (altyapı, 2026-11-30)

Kaynak: `dogrulayici` subagent'ı (kod değiştirmeden denetledi). **Sonuç: GEÇTİ; kritik hata yok; 2 şüpheli madde, ikisi de Faz 1'den önce giderildi.**

| Madde | Sonuç | Not |
|---|---|---|
| DATA/OUT izolasyonu | GEÇTİ | `out_path` `resolve()` ile DATA içine yazmayı reddediyor (testli); doğrudan yazan satırların hepsi `out_path` kullanıyor; OUT `.gitignore` kapsamında. Küçük: `models.LOCK` yazımı `out_path` dışı (ama `TEST_CLOSED` engelliyor); `DIAGRAMO_OUT=DATA` verilirse koruma kapanır (yalnız `protocol check` yakalar). |
| `find()` gölgeleme | ŞÜPHELİ → **giderildi** | Önce: `load_table`, `dev_children`, `cnn.embed` OUT'taki eski/yarım kopyayı seçebilirdi (şu an OUT'ta yalnız baseline ile baytı baytına aynı iki `metadata` tablosu vardı). Şimdi: sabit girdiler (`manifests/*`, `processed/*`) `io.pinned()` ile her zaman DATA'dan; `splits.csv` `io.splits_path()` ile her okunuşta sha256'ya karşı doğrulanır; Faz 1 ayrıca `pin_inputs()` ile yol + hash kontrolü yapar. `samples` çıktısı `processed/samples/`'a taşındı (`processed/images`'ı gölgelemesin). `find()` yalnız yeniden üretilen `metadata` tabloları için kaldı. |
| Veri bütünlüğü | GEÇTİ | `protocol check` 22/22; 20 baseline dosyasının hash'i değişmedi; DATA'daki en yeni mtime registry'den önce. |
| Test kilidi | GEÇTİ (+ 1 ŞÜPHELİ giderildi) | `TEST_CLOSED`, `final_test`, `final_test_emb`; CV katları bağımsız doğrulandı (sha256 `f88c9e5f…`, 227 çocuk, 28 okul, okul tek katta, test pid yok). Şüphe: `report_dg.pick_examples` örnekleri test çocuklarından seçiyordu (etiket kullanmadan); **val'den seçecek şekilde değiştirildi.** |
| Staged değişiklikler | GEÇTİ | Yalnız kod/test/docs; veri, PNG, CSV, öğrenci kimliği yok; `check_no_student_data.py` rc=0; KIDO/çizim dosyaları değişmedi. |
| Metodoloji | GEÇTİ | `_assign` hedeflere bakmıyor; deterministik; yeniden üretim iddiaları hash ile doğrulandı. Not: `render_robustness_qwk` sütun adı `variant` → `val_render` olmuş (içerik aynı). |
| Testler | GEÇTİ | 36/36 (Faz 0 sonunda); düzeltmelerden sonra güncel sayı `docs/el_yazisi_diagramo_gelisim.md`'de. |
