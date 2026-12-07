# Doğrulama: kompozisyon pilot hazırlığı (2026-12-07)

Kapsam: commit 29c3373 (`src/composition/`, testler, veri denetimi değişikliği 51c8c3c, `docs/arastirma/kompozisyon/`). Doğrulayıcı: dogrulayici alt ajanı; rapor ana oturumca buraya kaydedildi.
**Hüküm: ŞÜPHELİ** (engelleyici bulgu yok) → bulgular düzeltildi (aşağıda); düzeltme sonrası testler yeniden koşuldu.

| # | Bulgu | Durum |
|---|---|---|
| 1 | İstem v1, protokol 04 §2 sözcük kısıtını çiğniyor ("interpret / feelings / personality"); yasak-sözcük ölçüsünü şişirir | Düzeltildi: istem v2 (v1 hiç koşulmadı), istemde yasak sözcük testi; `cocuk` Türkçe şema kimliği olarak 04'e not |
| 2 | Veri denetimi ipynb dışı dosyalarda eskisinden gevşek (boşluk, kısa ilk eleman, ayrı elemanlı yük, `-_` base64) | Düzeltildi (commit 96c099b): kapsam genişletildi, regresyon testleri; ipynb kuralı aynı; 185 izlenen dosyada yanlış pozitif yok |
| 3 | Önceden de kaçan yollar: anahtardan bağımsız base64, `DATA:IMAGE/..`, gif/webp/svg, kapak kullanıcı satırında iki nokta öncesi boşluk, ikili uzantılar | Düzeltildi (aynı commit); tırnaksız/tek tırnaklı YAML anahtarı biçimi: **kalan sınırlama** (anahtar bağımsız PNG/JPEG/GIF/WEBP başlangıç deseni yükü yine yakalar) |
| 4 | `annotate.py` varsayılanı `--side all` (35 eval çizimi açılabiliyordu) | Düzeltildi: varsayılan dev; eval için `--allow-eval` |
| 5 | `annotate.validate` çevre ve alt tür denetlemiyor | Düzeltildi |
| 6 | `rule.py` siyah kuralı belgesiz; `rule`, `hybrid_prompt`, `summarize` testsiz | Düzeltildi (06 §9, testler) |
| 7 | `pilot.summarize` boş listede istisna riski | Düzeltildi + test |
| 8 | 04 §7 "istem kod yazmadan önce commit" sırası ilk koşu için kanıtlanamıyor | Kabul (v2 koşudan önce commit'lendi: e13a1e5) |
| 9 | Dev cinsiyet 11/4, orta terzil 1 | Önceden belgeli sınırlama (06 §6) |

Geçenler: testler (ana ortam 253 OK, VLM ortamı 15 OK), pilot yalnız dev okur, `Texts/` kullanılmaz, git'e çocuk verisi girmemiş (150 dosya adı terimi `git log --all -p` ve izlenen dosyalarda 0 isabet), örneklem özellikleri (50/15/35, 50 öğrenci, okul ayrık, seed 42), belgelerde yapılmamış deney iddiası yok.
Yeniden doğrulama: yeni testler (VLM ortamı 20, veri denetimi 11) geçti; tam yeniden doğrulayıcı koşusu pilot sonuçlarından sonra.
