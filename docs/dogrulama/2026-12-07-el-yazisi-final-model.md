# Doğrulama: DiaGraMo nihai model ve rapor sistemi (2026-12-07)

Dogrulayici (salt okunur) hükmü: **ŞÜPHELİ (hafif)** → düzeltmelerden sonra kapandı. Kontrol listesinin 1–3, 5–6, 8. maddeleri GEÇTİ: belge sayıları `tablo_s12_ana/karar.csv` ile birebir; seçim yalnız QWK'ye dayanmıyor (S2P MAE +0,054 ile elendi); eğitim `phase5s` ile tutarlı, yalnız train+val, test hiçbir yerde okunmuyor; artefakt sha256'ları ve `dis_cv` sayıları OOF dosyalarından yeniden hesaplanınca aynı; HLS yönleri ham `Codebook.xlsx` ile uyumlu (2–4 tanımsız); 8 rastgele kayıtta ölçümler 1,8e-15 içinde tutarlı, yüzdelik elle yeniden hesaplandı, koordinat doğrulama iddiaları `coord_validation.csv` ile uyumlu; commit denetimi ihlal bulmadı; raporlarda güven yüzdesi, aralık, tanı iddiası yok, gerçek fotoğraf notu 7 raporda var.

Bulgular ve işlem:
1. Ölçek kararı yalnız piksel boyutuna bakıyordu (aynı boyuta getirilmiş gürültülü görüntü render sayılıyordu). **Düzeltildi:** render = 1393x813 ve iki seviyeli (≥ %95 uç gri; gerçek render'larda ≥ %96); test eklendi.
2. Ornek-6'da (kırpık, kullanıcı ölçeği) tam sayfa referansıyla yüzdelik veriliyordu. **Düzeltildi:** tuval yoksa satır sayısı, satır aralığı ve ölçekli ölçümlerde yüzdelik yok.
3. "Doğruluk" yerine "tutarlılık" denmeli; kanıtsız cümle (ilk sürüm farkı) silindi; atıf verilen bu doğrulama dosyası yazıldı; ilgisiz `phase5g.py` değişikliği belgede (§7) not edildi, commit'e alınmadı.
Test notu: kodun kendi sabitleriyle kıyaslayan kod kitabı testi, openpyxl varsa ham `Codebook.xlsx` ile de karşılaştırır; yasaklı ifade ve kalite kapısı testleri dar kaldı (sınırlama).
