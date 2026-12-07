# DiaGraMo el yazısı: nihai model ve rapor sistemi (2026-12-07)

Faz 5 model optimizasyonu kapatıldı. Bu belge nihai modelin seçimini, eğitimini, ölçülmüş performansını ve rapor sistemini anlatır. Kod: `src/handwriting/diagramo/final_model.py` (eğitim), `final_report.py` (rapor), `final_samples.py` (örnekler, özellik doğruluğu); testler `tests/test_diagramo_final.py`; çıktılar `docs/faz5_sonuclar/final_model_manifest.json`, `final_model_dogruluk.json`, `docs/el_yazisi_final_ornek_rapor/`.
Kapsam: yalnız DiaGraMo (Çekçe, tablet, 3.–4. sınıf; geliştirme verisinde 8,2–11,9 yaş), HLS üç madde (sayfa düzeni c, harf biçimi d, düzeltmeler e). **Eski test kümesi açılmadı; yeni optimizasyon deneyi yapılmadı; G1/G2 (GPU) deneyleri çalıştırılmadı** (yalnız ön-kayıtları var, `g12_onkayit.md`).

## 1. Nihai model ve seçim gerekçesi
Seçim yalnız QWK'ye göre yapılmadı. Faz 5'te tamamlanan dış-CV sonuçlarından (`docs/faz5_sonuclar/s12_sonuc.md`, 5 kat x 3 tekrar, okul bootstrap %95 GA) ön-kayıtlı ölçütlerle doğrulanmış üç prosedür vardı: S1B, S2B, S2sB (ΔQWK ≥ +0,03, Holm p < 0,05, madde ΔQWK ≥ −0,03, ΔMAE ≤ +0,01). Karşılaştırma (QWK / MAE; 3 madde ortalaması):

| prosedür | QWK [GA] | MAE | durum |
|---|---|---|---|
| S0n (referans; iç içe P2a) | 0,488 [0,410; 0,551] | 0,591 | referans |
| **S2B (seçildi, ölçekli)** | **0,558 [0,481; 0,620]** | **0,589** | doğrulanmış iyileşme; MAE bedeli yok |
| S2P (yalnız QWK) | 0,593 [0,518; 0,657] | 0,646 | **seçilmedi**: MAE +0,054 (kısıt ≤ +0,01); tahminleri uçlara açarak QWK kazanır |
| **S2sB (seçildi, ölçeksiz)** | 0,534 [0,446; 0,604] | 0,585 | doğrulanmış iyileşme (ölçeksiz kol; GA alt ucu +0,013) |

Madde bazında S2B (QWK [GA] / MAE): sayfa düzeni 0,556 [0,469; 0,620] / 0,468; harf biçimi 0,612 [0,526; 0,682] / 0,588; **düzeltmeler 0,504 [0,418; 0,583] / 0,712 (en zayıf madde)**. Hiçbir madde S0n'in gerisinde değil; yine de düzeltmeler maddesinin MAE'si 0,7'dir, yani tahmin ortalama bir puandan fazla sapar.
Gerekçe: (1) ön-kayıtlı karar kuralını geçen en yüksek QWK'li prosedür S2B'dir (S2P MAE kısıtında elendi); (2) tek tek madde güvenilirliği kural dahilinde; (3) uçlara açma (spread/cuts) yalnız iç CV ile, MAE'yi koruyarak seçildi; (4) ölçeksiz kol yalnız ölçek/tuval bilinmediğinde. S2B ile S2sB arası fark küçük (≈ 0,024 QWK).
**Önemli:** dış katlar Faz 1–3'te görüldü; bu sonuçlar tam bağımsız doğrulama değildir ve gerçek fotoğraf başarısı hakkında bilgi vermez. Tarihsel P2a (0,527) seçim iyimserliği içerir; dürüst referans S0n'dir.

## 2. Eğitim (tüm geliştirme verisi)
- Veri: train+val, 447 kayıt, 227 çocuk, 28 okul (test kümesi yüklenmedi: `phase1.load_inputs` yalnız train+val verir; testte `assert`).
- Prosedür: Faz 5 S2'nin aynısı: aday (model x özellik havuzu) başına iç OOF (4 kat okul gruplu x 2 tohum), son-işlem {none, spread, cuts} yalnız iç OOF'ta öğrenilir, J = QWK − MAE, 1-SE kuralı (en basit seçenek), seçilen aday tüm geliştirme verisinde yeniden uydurulur, son-işlem parametreleri tüm iç OOF'tan. Aday listeleri ve tohumlar sabit; ayar yok.
- **Tek sapma:** B5 havuzu (`a+B1+B5`; 8 px/mm render gerektirir) çıkarıldı, çünkü girdi 4 px/tb görüntüdür. Dış-CV'de ölçülen S2B bu havuzu içeriyordu (seçimlerin ≈ %4'ü). Bu yüzden nihai prosedür ("S2B−B5") **dış-CV'de ayrıca ölçülmedi**; yukarıdaki dış-CV sayıları S2B'nin sayılarıdır ve yaklaşık gösterge olarak okunmalıdır.
- Seçilen yapılar (`final_model_manifest.json`; iç J = QWK − MAE, tüm geliştirme verisi iç OOF):

| kol | madde | model | havuz | son-işlem | iç QWK / MAE |
|---|---|---|---|---|---|
| ölçekli (S2B−B5) | sayfa düzeni | XGBoost | p2 | yok | 0,572 / 0,444 |
| | harf biçimi | OL (C 0,3) | a+B1 | kesimler | 0,649 / 0,560 |
| | düzeltmeler | CatBoost | a | yok | 0,469 / 0,646 |
| ölçeksiz (S2sB) | sayfa düzeni | OL (C 0,3) | sf | yok | 0,543 / 0,470 |
| | harf biçimi | OL (C 0,03) | sfa+B1 | yayılım | 0,632 / 0,558 |
| | düzeltmeler | OL (C 0,03) | sfa+B1 | yayılım | 0,491 / 0,701 |

İç skorlar küçük iç eğitim kümelerinden ve seçilen adaylar üzerinden gelir; seçim iyimserliği içerir, performans kanıtı değildir.
- Artefaktlar (git dışı, `data/handwriting/diagramo_dev/final_model/`): `model_o.pkl`, `model_sf.pkl` (cloudpickle; sha256 manifestte), `reference_dev.csv` (yüzdelik referansı). Kütüphane sürümleri manifestte (sklearn 1.6.1, numpy 2.1.3, pandas 2.2.3, Python 3.12). Yeniden üretim: `python -m src.handwriting.diagramo.final_model inner|fit|summary` (CPU, ≈ 5 dk).

## 3. Model performansı (dış-CV, tablet render'ı; 3 tekrar birleşik; yalnız betimleyici)
| kol | madde | QWK | MAE | tam doğru | ±1 doğru |
|---|---|---|---|---|---|
| S2B | sayfa düzeni | 0,556 | 0,468 | %57,1 | %96,2 |
| | harf biçimi | 0,612 | 0,588 | %49,0 | %92,5 |
| | düzeltmeler | 0,505 | 0,712 | %41,5 | %88,5 |
| S2sB | sayfa düzeni | 0,540 | 0,478 | %56,8 | %95,6 |
| | harf biçimi | 0,606 | 0,557 | %49,7 | %94,7 |
| | düzeltmeler | 0,458 | 0,721 | %40,4 | %89,2 |
(n = 1341 tahmin = 447 kayıt x 3 tekrar; birleşik QWK, tablo 1'deki kat ortalamalarıyla aynı düzeyde.) Rapordaki "tahmin sınıfı için gerçek puan dağılımı" bu tablodan gelir; güven yüzdesi değildir.
**Bunlar bağımsız test performansı değildir.** Nihai modelin bağımsız ölçümü yalnız yeni veri ya da kapalı test kümesiyle mümkündür (kapalı kalmıştır; yeniden kullanım kullanıcı kararı).

## 4. Rapor sistemi
Hat: görüntü → ön işleme (mürekkep maskesi, ölçek kararı) → özellik çıkarımı (eğitim tablolarıyla aynı kod: `geom2.features_v2`, `geom3.extra_features`, `geom5.block_features`) → kalite kapıları → model tahmini → şablon rapor (JSON + Türkçe metin). LLM yok; deterministik; çizim ve konuşma modüllerinden bağımsız (yalnız `src/handwriting/diagramo`). Modüler giriş: `final_report.build_report(yol, görev, ppu)` → sözlük; `render_text(rapor)`; CLI `python -m src.handwriting.diagramo.final_report <görüntü> --task dictation|copy [--ppu N]`.

**Ölçek ve girdi kuralları.** Yalnız DiaGraMo render'ı (1393x813 px, iki seviyeli = 4 px/tb) ölçeği bilinen girdidir → ölçekli kol (S2B−B5; kenar boşluğu özellikleri tablet tuvali gerektirir). Başka görüntüde ölçek yalnız `--ppu` ile verilirse işlenir ve ölçeksiz kol (S2sB) kullanılır; mutlak boyut ölçümleri ve kenar özellikleri o durumda sınırlıdır. **Ölçek yoksa ölçüm ve tahmin üretilmez** (örnek 7). Görev (dikte/kopya) model girdisidir ve kullanıcıdan alınır. Fotoğraf/tarama ön işlemesi (arka plan düzeltmeli Otsu) DiaGraMo'da ve gerçek fotoğrafta **doğrulanmamıştır** ve raporda uyarı olarak belirtilir.
**Kalite kapıları.** < 2 satır, satır aralığı geliştirme verisi aralığı (7,0–21,75 tb) dışında, yetersiz mürekkep → tahmin yok. Satır aralığı ≈ 11 tb dışı, satır dışı mürekkep, belirgin kalın mürekkep, < 3 satır → uyarı.

**JSON şeması `hls-rapor/1`:** `sema`, `olusturma`, `modul`, `girdi` {dosya, boyut_px, gorev, ppu, ppu_kaynagi, tablet_tuvali, on_isleme{yontem, murekkep_pikseli}}, `kalite` {durum: tamam|uyarı|tahmin_yok, kapilar[], uyarilar[]}, `olcumler[]` {ad, etiket, deger, birim, aciklama, tur: "doğrudan ölçüm", olcek_gerektirir, dogrulama, yuzdelik, referans_n, uc}, `hls_tahminleri` {durum, tur: "model tahmini (uzman değerlendirmesi değildir)", kol, surum, model_sha256, ayrim, maddeler[] {madde, ad, kod_kitabi, olcek{bir, bes, ara_degerler}, tahmin_sinif, tahmin_surekli, ham_model_ciktisi, secilen, dis_cv{qwk, mae, dogru_tam, dogru_pm1, n, kaynak}, tahmin_sinifi_icin_dis_cv_gercek_dagilimi, katkilar[]}}, `dikkat_ceken[]`, `genel_degerlendirme`, `sinirlamalar[]` (+ örneklerde `ornek_notu`).
**Metin raporu bölümleri:** kalite durumu; 1 genel değerlendirme (betimleyici); 2 doğrudan ölçümler (değer, referans yüzdeliği, koordinatla doğrulama durumu); 3 HLS model tahminleri (ölçek anlamları, dış-CV başarısı, tahmin sınıfı dağılımı, katkıda bulunan özellikler); 4 dikkat çeken özellikler; 5 sınırlamalar.

**HLS anlamları (doğrulandı: `Codebook.xlsx`, `hls_dictat_c/d/e`, `hls_transcript_c/d/e`).** Sayfa düzeni: 1 = very good layout, 5 = very poor layout. Harf biçimi: 1 = well formed letters, 5 = poorly formed letters. Düzeltmeler: 1 = no additional elements, 5 = additional elements in most words. Kod kitabı yalnız uç değerleri tanımlar; 2–4 tanımsızdır ve raporda böyle belirtilir. HLS okunabilirlik (a) ve çaba (b) maddeleri ve toplam puan tahmin edilmez.
**Modelden ayrım.** Ölçümler görüntüden doğrudan hesaplanır; yalnız satır sayısı, satır aralığı ve yazı kutusu boyutları koordinatlarla doğrulanmıştı (`metadata/coord_validation.csv`: satır sayısı %88 aynı, ±1 %94; satır aralığı MAE ≈ 0,4 tb; kutu fark ≈ 0,6 tb); iskelet uzunluğu koordinat yoluna göre sistematik kısadır (medyan oran 0,67) ve yalnız göreli kullanılır; diğer ölçümler doğrulanmamış olarak işaretlenir. Referans yüzdelikleri geliştirme örneğinden (aynı görev, ≈ 220 yazı), yaş normu ya da sağlıklı akran normu değildir. Tahminler için güven yüzdesi ya da %80 aralık üretilmez.

## 5. Doğrulama
- **Özellik çıkarım tutarlılığı** (`final_model_dogruluk.json`; gerçek doğruluk değil: aynı kodla PNG ve bellek içi render karşılaştırılır; koordinatla gerçek doğruluk yalnız `coord_validation.csv`'deki 6 ölçüm için vardır): rastgele 100 geliştirme kaydı, kayıtlı PNG'den hat ile çıkarılan ölçümler eğitim tablosuyla birebir aynı (100/100; en büyük bağıl fark 3e-13); modelin sınıf tahmini de 100/100 aynı. Render sayılması için boyut (1393x813) **ve** iki seviyeli görüntü (≥ %95 uç gri tonu; gerçek render'larda ≥ %96) gerekir; aynı boyuta getirilmiş foto/tarama ölçeksiz sayılır (doğrulayıcı bulgusu).
- **Testler:** `tests/test_diagramo_final.py` (ön işleme, ölçek kararı, ölçek yoksa tahmin yok, şema, ifade sınırları, kod kitabı yönleri; model dosyası yoksa model testi atlanır).
- **Örnek raporlar** (`docs/el_yazisi_final_ornek_rapor/ornek-1…7`): geliştirme kümesinden, etiketlere bakılmadan özelliklerine göre seçilmiş 5 çocuk (tipik; en yüksek kalın mürekkep; en yüksek taban dalgalanması; en az satır, kopya; en büyük yazı/satır aralığı) + ölçeksiz kol yolu gösterimi (kırpılmış render, `--ppu 4`) + ölçek bilinmeyen görüntü (tahmin üretilmedi). Dosya adları `ornek-N` ile değiştirildi, görüntüler commit'e girmez. **Modelin eğitim verisinde oldukları için bağımsız test performansı değildir.** Tahmin ve açıklama tutarlılığı: ölçek yönü kod kitabı metninden alınır, yüksek puan açıklamaları yalnız uç tanımlarını kullanır.
- Dogrulayici raporu: `docs/dogrulama/2026-12-07-el-yazisi-final-model.md`.

## 6. Sınırlamalar ve yapılmayanlar
Gerçek fotoğraflarda performans doğrulanmadı; tek veri seti ve tek tablet kaynağı; etiket gürültüsü/derecelendirici bilgisi yok; düzeltmeler maddesi zayıf (MAE 0,71); nihai prosedür (B5'siz) dış-CV'de ayrıca ölçülmedi; dış katlar önceden görüldüğü için sayılar iyimser olabilir; kapalı test kümesi açılmadı; GPU (G1/G2), ince ayar, görüntü modelleri çalıştırılmadı; klinik grup/disgrafi sınıflandırması, okunabilirlik ve risk skoru kapsam dışı. Yüzdelik referansı geliştirme örneğidir ve modelin eğitim verisiyle aynıdır.

## 7. Ek notlar
`src/handwriting/diagramo/phase5g.py` (G1/G2 ön-kayıtlı kodu) çalışma ağacında önceden commit edilmemiş küçük bir değişiklik içeriyordu (`gpu_light_check`: kendi GPU önbelleği başkasının kullanımı sayılmaz); bu işle ilgisizdir, G1/G2 çalıştırılmadığından sonuçları etkilemez ve bu işte commit'e alınmadı.
