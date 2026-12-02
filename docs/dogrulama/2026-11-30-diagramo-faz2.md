# Doğrulama: DiaGraMo Faz 2 (2026-11-30)

Kaynak: `dogrulayici` subagent'ı (kod ve veriyi değiştirmeden denetledi). **Genel sonuç: ŞÜPHELİ → bulgular düzeltildi; kritik hata yok.**

| Madde | Sonuç |
|---|---|
| Test kümesi / sızıntı | GEÇTİ: 6258 varyant satırı (447 x 14) ve OOF dosyalarında test pid/image yok; her kaydın bütün varyantları aynı katta (cv_outer_folds ile %100 tutarlı); `TRAIN_AUG` yalnız altı standart varyant (u* ve s_p6_l4 eğitimde yok); özellik seçimi yalnız eğitimin özgün görünümlü satırlarında; imputer/kuantil yalnız eğitimde. |
| Ön-kayıt ve sayılar | Büyük ölçüde GEÇTİ: belgedeki özet tablo ve H1–H5 ΔQWK/GA sayıları CSV'lerle tutuyor; u3b log/mtime ile model sonuçlarından önce, u2r/u2d sonra eklenmiş (belgedeki etiketle uyumlu). |
| Kod | GEÇTİ: `features_v2`, `degrade`, `deskew`, `group_stat`, aynı bootstrap çekimleri; P0 ↔ Faz 1 `A_fixed` farkı 1e-12; yeniden koşu belirlenimci (3e-15). |
| DATA/OUT, git | GEÇTİ: DATA'da değişiklik yok; girdiler `pinned`; Faz 2 çıktıları `OUT/phase2`; staged/untracked'da veri/PNG/CSV/yeni öğrenci kimliği yok; KIDO/çizim dosyaları değişmedi. |
| Testler | GEÇTİ: 45 test (`test_diagramo*.py`). |

**Bulunan ve düzeltilen metodolojik sorunlar** (`docs/el_yazisi_diagramo_gelisim.md`):
1. Kararlılık özetinde ham u3 için "11 kararlı" yanlıştı (tanımsız ρ kararlı sayılmıştı); doğrusu 0 (v1: 15, v2: 12 özellik tanımsız). `phase2.stability` düzeltildi (tanımsız = kararsız; `n_tanimsiz` sütunu). Standart/temiz gruplar ve H1 kararı etkilenmedi.
2. Ön-kayıtlı birincil çıktı (ham u1–u4 ortalama ve en kötü) başlık tablosundan düşmüştü: eklendi; H2/H3 ham grupta da sağlanmıyor; "P2 en iyi dayanıklılık" cümlesi görülen + temiz gruplarla sınırlandı (ham en kötü varyantta P2 − P0 = −0,078).
3. H4 cümlesi abartılıydı ("her grupta −0,04…−0,06": ham en kötü +0,011); "ölçek bilgisinin değeri" ifadesi "ölçeksiz kümeye geçişin toplam bedeli" yapıldı (konum ve kalınlık/alan özellikleri de çıkıyor).
4. Eşitsiz özellik sayısı (P4 23, P5 20), artırmada etkin düzenlileştirme değişimi, "24" yerine 23 ölçeksiz özellik, u2r'nin bulanıklık/gürültü içermesi, u2d seed farkı, deskew'in sentetik açıyı bilen aralığı: belgeye notlandı.
5. Küçük: `BR10301` örnek dosya adı olarak `io.py` docstring'inde ve `tests/test_diagramo.py`'de HEAD'den beri var (Faz 2 getirmedi); `check_no_student_data.py` rc=0.
