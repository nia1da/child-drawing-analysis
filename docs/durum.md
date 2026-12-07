# Durum

Son güncelleme: 2026-12-07 (makale taslağı). Aşamalar: `docs/plan.md`; kararlar: `docs/kararlar.md`.

## Neredeyiz
- **Aşama 1 (ince dilim):** bitti.
- **Aşama 2 (parametreler ve normlar):** bitti. Bütün ölçümler, train normları (ölçüm sürümü 3), maske
  kontrolü, kalite kuralları (soluk renk, küçük grup, küçük çizim) tamam; metin rapor beşinci satırı "Çizgi miktarı" (2026-11-10).
- **Aşama 3 (çizim yaşı ve görev uyumu):** görev uyumu ve mutlu–üzgün ayrışma raporda
  (adım 1–5 bitti, `docs/plan_gorev_uyumu.md`); test metrikleri (adım 6) da bitti. Sınıf düzeyi tahmini: aşağıdaki bölümde (kido-development, 2026-11-30 sonrası).

## Sınıf düzeyi tahmini (kido-development worktree, 2026-11-30)
- Plan v3 onaylandı (`docs/plan_sinif_duzeyi.md`; kararlar `docs/kararlar.md` 2026-11-30). **A ve B (CPU) bitti**: `docs/sinif_duzeyi_ab.md`.
  Bulgular: kenar/kâğıt izi yalnız ilkokul↔ortaokul ayrımını taşıyor (seviye içi yok); klasik ölçümlerle sınıf tahmini zayıf (MAE 1,547 vs hep-medyan 1,733; QWK 0,13); seviyeyi bilen medyan MAE 0,825.
- **C (GPU) bitti (2026-12-02)**: `docs/sinif_duzeyi_c.md`. C2 ham en iyi (MAE 1,07, QWK 0,69; B 1,55, hep-medyan 1,73, seviyeyi bilen medyan [ayrıcalıklı] 0,83). Ordinal > sınıflandırma; iz-nötr girdi MAE'yi 0,08–0,13 artırdı (istenmeyen ipuçlarına olası bağımlılık göstergesi, kanıt değil). Held-out kaybı 2.–3. epoch'tan sonra artıyor, MAE düz.
- **D1 soft voting bitti (2026-12-02, yeni eğitim yok)**: `docs/sinif_duzeyi_d1.md`. D1a (C1+C2) ham MAE 1,063 vs C2 ham 1,068 (ΔMAE −0,004, GA −0,015/+0,007): anlamlı üstünlük yok; nötrde −0,023 (GA 0'ı içermiyor ama −0,03 eşiğinin altında). C2 ham'ın seviyeyi bilen medyana avantajı −0,0215, GA (−0,076; +0,038): sıfırdan ayırt edilemiyor. 3 seed planı (≈2,4 saat asgari) ve komşu-toleranslı ordinal araştırma planı (`docs/plan_komsu_tolerans.md`) hazırlandı (sonradan yapıldı, aşağıya bak).
- **3 seed doğrulaması bitti (2026-12-03)**: `docs/sinif_duzeyi_seed.md` (ham; C1, C2, D1a; tohum 42/1/2). C2 ham MAE 1,070 ± 0,008 (C1 1,147 ± 0,011; D1a 1,059 ± 0,004). Kural 2.2: **C2, C1'in yerine geçer** (ΔMAE −0,077, her tohumda < 0); **D1a, C2'nin yerine geçmez** (−0,011 > −0,03 eşiği). Seviyeli avantaj −0,017, GA (−0,071; +0,043). İz-nötr için ek tohum yok.
- **Komşu toleranslı deney bitti (eğitim 2026-12-02, değerlendirme 2026-12-05)**: `docs/sinif_duzeyi_komsu.md` (3 aday × 5 kat, tohum 42, ön kayıtlı kural `docs/plan_komsu_tolerans.md` bölüm 9; ön kayıt yazar beyanı, commit ile doğrulanamıyor). Hiçbir aday kural 2.2'yi geçmedi: e1s075 ΔMAE +0,011, e1s100 −0,001 (GA −0,019/+0,018), e2 +0,035 (anlamlı kötü). ≥3 sınıflık hata azalmadı (C2 %7,4; e1s100 %7,4; e2 %8,2). **C2 referans model olarak kalır; ek tohum doğrulaması planlanmadı.** Keşifsel: Gauss yumuşatma kalibrasyonu düzeltti (log-loss 2,11 → 1,68, ECE 0,22 → 0,04), MAE/±1/≥3 oranında anlamlı fark yok, QWK küçük ama anlamlı düştü.
- **Sıcaklık ölçekleme bitti (2026-12-05)**: `docs/sinif_duzeyi_sicaklik.md` (plan `docs/plan_sicaklik.md`). C2 ham tohum 42, ordinal (eşik lojiti / T), T yalnız diğer katlardan öğrenildi (çapraz-uydurma). T ≈ 1,63 (kat 1,58–1,65). ECE 0,218 → 0,101, NLL 2,111 → 1,951, Brier 0,862 → 0,808 (GA'lar 0'ın altında, tohum 1 ve 2 tutarlı); MAE/QWK/±1 tasarım gereği aynı. Ordinal ±1 kütlesi ECE 0,160 → 0,027, %80 aralık kapsaması 0,669 → 0,835 (ort. genişlik 3,7 sınıf). Sınıf olasılıkları hâlâ tam kalibre değil (ECE 0,10): raporda aralık + güven bandı önerildi, tek tek olasılık değil.
- **Nihai model kesinleşti ve test çöküş kontrolü yapıldı (2026-12-05)**: `docs/sinif_duzeyi_nihai.md`, protokol `docs/plan_nihai_model.md`. C2 ham, tüm havuzla (9 228) tek eğitim (tohum 42, 8,8 dk), T = 1,6282389 (OOF'tan), checkpoint hash'i manifest'te (`docs/final_model/`). Test (1 632, iyimser, bağımsız genelleme DEĞİL, bir kez kullanıldı): MAE 1,036, QWK 0,713, ±1 0,751, ≥3 hata 0,079; hüküm: kaba pipeline hatası saptanmadı; T aktarımı makul (±1 kütlesi 0,767 / gözlenen 0,751). `predict_grade` API'si hazır (`src/grade/final.py`), kayıtlı sınıf içermez.
- **Sınıf düzeyi model araştırması TAMAMLANDI (2026-12-05, kullanıcı onayıyla).** Nihai checkpoint ve manifest özel Drive model arşivine yedeklendi (SHA-256 doğrulandı; yalnız bu iki dosya). Tohumlar arası MAE SD'si artık deney özetinden (`sonuc_S_ozet.csv`) okunuyor (`final.seed_mae_sd`), koda sabit yazılı değil. CPU–GPU çıkarım farkları ölçüldü (n=500: medyan %99,4 aynı).
- **Rapor entegrasyonu UYGULANDI (2026-12-05, kullanıcı onayıyla):** `report.py` `sinif_tahmini` (isteğe bağlı; CLI `--sinif-tahmini`, varsayılan kapalı), `src/grade/presentation.py`, 238 test geçti; doğrulayıcı ŞÜPHELİ → bulgular düzeltildi (`docs/dogrulama/2026-12-05-rapor-entegrasyonu.md`). Aşama 8 klinisyen turunda aralık/band metninin anlaşılırlığı. Test seti bir daha kullanılmaz; main'e merge yapılmadı.

## Kompozisyon özeti araştırması (kido-development, 2026-12-07)
- **Onaylandı (kullanıcı, 2026-12-07):** protokol sürüm 1 ve başarı eşikleri; hazırlık + yalnız 15 geliştirme çizimi pilotu (35 değerlendirme çizimi kapalı).
- **Tamamlanan:** `docs/arastirma/kompozisyon/` (README'den başla); VLM ortamı `.venv-vlm` (torch 2.11.0+cu128, transformers 5.26.0, bitsandbytes 0.50.2; CUDA çalışıyor); model kartları doğrulandı (06 §1); örneklem sabitlendi (50 = 15 dev + 35 eval, seed 42, yerel `data/composition/sample.json`); yerel anotasyon aracı (`anotasyon_kilavuzu.md`); veri denetimi yanlış alarmı çözüldü (51c8c3c, 96c099b); doğrulayıcı ŞÜPHELİ → düzeltildi (`docs/dogrulama/2026-12-07-kompozisyon-pilot.md`).
- **Ölçülen (dev 15, tek koşu, istem v2; `05_sonuclar.md`):** şema uyumu B1 SmolVLM2 0/15, B2 Qwen3-VL-4B nf4 8/15, C (hibrit) 9/15 (eşik ≥ 0,95: hiçbiri sağlamadı); medyan süre 18,4 / 30,2 / 28,7 sn; tepe VRAM 5,06 / 3,52 / 3,59 GB; yasak sözcük 0. Ölçüm tutarlılığı (insan referansı değil): C'de pikselde desteği olmayan renk beyanı %17, B2'de %39 (C'ye olgular istemde verildi; kısmen yapı gereği). Hiçbir yaklaşım ileri etiketleme için aday değil.
- **Anotasyon aracı yenilendi (2026-12-07):** kullanıcı arayüzde yalnız bir "Okunaklı" kutusu gördüğünü bildirdi; kodda bu ifade yok, 8765'i yalnız bu araç dinliyordu (başka sekme/uygulama olasılığı; kesin neden belirlenemedi). Arayüz baştan yazıldı (`src/composition/annotate_page.html`): büyük çizim, 3×3 ızgara, bölge seçici, hızlı ekleme düğmeleri, önceki/kaydet/sonraki, "Tamamlanan x / 15" sayacı, otomatik taslak kaydı; yalnız dev. Gerçek Edge'de 17/17 uçtan uca kontrol (kalıcılık, sayaç, gezinme, JS hatası yok); sunucu testleri; ana ortam 266, VLM ortamı 26 test OK. `a1` sunucusu 8765'te çalışıyor, anotasyon henüz yok.
- **İnsan referanslı sonuçlar (dev 15, tek anotatör, 2026-12-07; `05_sonuclar.md` §3, `src/composition/evaluate.py`):** kesin-nesne recall B2 0,90 / C 0,97 (eşik ≥ 0,50 sağlandı); halüsinasyon B2 0,47 / C 0,44 (eşik ≤ 0,20 sağlanmadı; anotatör ayrıntı düzeyi bu oranı şişirmiş olabilir); precision 0,42 / 0,46; renk Jaccard A (kural) 0,39 > C 0,31 > B2 0,22 > B1 0,07; B1 SmolVLM2 kullanılamaz (recall 0,05). Hiçbir yaklaşım bütün eşikleri sağlamadı: ileri etiketlemeye aday yok. İkinci anotatör yok: κ ölçülemez; n = 15, GA geniş: ön bulgu.
- **Bekleyen:** karar: şema/istem iyileştirmesi (v3) ve ikinci anotatör (aşağıda).
- **Engeller/riskler:** disk (modeller sırayla; önbellek `data/composition/hf_cache` iş bitince silinir); bitsandbytes nf4 yüklemesi doğrulandı (B2/C koştu); SmolVLM2 yüklemesinde bir kez Windows sayfalama dosyası hatası (os error 1455) görüldü, bellek baskısı geçince tekrarlanmadı. Disk: C: ≈ 13 GB boş.
- **İstem v3 (dev 15, ayarlanmış; `05_sonuclar.md` §3b):** şema uyumu B 12/15, C 14/15 (0,93; eşik 0,95'in hemen altı), sözlük dışı kimlik 0, süre ~22 sn; halüsinasyon oranı değişmedi (B 0,54 / C 0,44), figür sayısı yarıya düştü, B'de recall 0,74. Bağımsız doğrulama yok (v3 dev analizinden türetildi).
- **Kısıtlı kod çözme (dev 15; `05_sonuclar.md` §3c):** lm-format-enforcer ile C + v3 şema uyumu **15/15** (B 14/15; kalan hata 700 belirteç kesilmesi); içerik metrikleri değişmedi (halüsinasyon C 0,44, B 0,53; precision 0,46; recall 0,95). Şema, yasak içerik, VRAM, süre ve recall ölçütleri C'de sağlandı; **halüsinasyon ölçütü (≤ 0,20) sağlanmadı**: ileri etiketlemeye aday yok. Bağımsız doğrulama yok (v3 dev'den ayarlı).
- **Sıradaki kesin adım (kullanıcı kararı):** (1) halüsinasyonun anotatör ayrıntı düzeyinden mi modelden mi geldiğini ayırmak için dev 15'te çizim bazında insan incelemesi (model çıktısı ile anotasyon yan yana; yalnız siz görürsünüz); (2) ikinci anotatör (κ için); (3) Florence-2 (D) yalnız onayla. 35 değerlendirme çizimi kapalı. Qwen3-VL-4B önbelleği (`data/composition/hf_cache`, 8,3 GB) iş bitince silinir.

## Makale taslağı (kido-development, 2026-12-07)
- **Yapıldı (kullanıcı isteği, teslim günü; yeni deney/eğitim yok, kapalı test ve 35 kompozisyon çizimi açılmadı):** `docs/arastirma/kido_paper/`: `paper.md` (İngilizce; özet, giriş ve ilgili çalışmalar, veri, yöntem, protokol, bulgular, ablasyonlar, tartışma ve sınırlamalar, sonuç, kaynaklar), `paper_facts.md` (84 olgu, kaynak dosya eşlemesi; `build_facts.py`), 8 SVG şekil (`make_figures.py`; PNG commit denetiminden geçmediği için SVG), `denetim.md`.
- **Kurallar uygulandı:** OOF ve test ayrı tablolarda; test "bağımsız değil, şubelerin %98,7'si train'de" etiketiyle; kompozisyon bölümü 15 örnekli, istemi ayarlanmış, tek anotatörlü keşifsel pilot; halüsinasyon eşiği (0,44 > 0,20) karşılanmadı ve açıkça yazıldı; Florence-2, ikinci anotatör, 35 örnek, nedensel iz testi "yapılmadı" olarak belirtildi.
- **Denetleyici:** ŞÜPHELİ → 19 madde işlendi, 1 madde (ilgili çalışma kısmı ince) bilinçli açık bırakıldı (`denetim.md`). Referanslar web aramasıyla doğrulandı (tam metin okunmadı; [9] kısmen doğrulanmış; Tebyan kaynağı doğrulanamadığı için çıkarıldı). KIDO'nun coğrafi ayrıntısı doğrulanamadığı için yazılmadı.
- **Bekleyen:** yazarlar/kurum bilgisi, hedef dergi biçimi, gerekirse ilgili çalışma bölümünün genişletilmesi (kaynaklar doğrulanarak), kaynakların tam metin kontrolü. Main'e merge yapılmadı.

## Son biten iş
- **Aşama 2 kapandı** (2026-11-10): metin rapordaki "Detay" yerine "Çizgi miktarı" (toplam çizgi uzunluğu; `docs/plan_cizgi_miktari.md`,
  dogrulayici GEÇTİ, `docs/dogrulama/2026-11-10-cizgi-miktari.md`). Aşama sonu denetimi: uyumlu; belge düzeltmeleri yapıldı.
- **Görev uyumu ve mutlu–üzgün ayrışma** (`docs/plan_gorev_uyumu.md`, tamamlandı 2026-11-10): val normları, rapora bağlama,
  test metrikleri (`docs/plan_test_metrikleri.md`; test AUC 0,889, norm aktarımı makul, ilkokul erkek mutlu→üzgün %28,3).
  Test seti görev uyumu için bir kez kullanıldı (hash `docs/kararlar.md`'de); bir daha bakılmaz.
- **Görüntü modülü taslak olarak donmuş sayılır** (2026-11-10, kullanıcı kararı): ölçümler, normlar, kalite kuralları, görev uyumu
  ve ayrışma tamam. Performans iyileştirmesi uçtan uca ilk sistem görüldükten sonra.

## El yazısı modülü (2026-11-25)
- **DiaGraMo deneyleri (2026-11-27):** DiaGraMo ana veri seti; FD-LEX ve Malaysian pasif/arşiv. 525 kullanılabilir yazma kaydı PNG'ye dönüştürüldü; 43 geometrik özellik (koordinatlarla doğrulandı); HLS üç madde (sayfa düzeni, harf biçimi, düzeltmeler) için okul bazlı bölme ve modeller: Model A (geometrik özellik) test QWK 0,41 / 0,38 / 0,40, Model B (ResNet18 gömme) 0,33 / 0,19 / 0,09; test kümesi **kullanıldı** (kilit). Klinik grup sınıflandırması ertelendi (şehir yoluyla sızıntı). Modeller render ayarlarına duyarlı; gerçek fotoğrafta doğrulama yok. Ayrıntı `docs/el_yazisi_diagramo_deney.md`; kod `src/handwriting/diagramo/`.
- **DiaGraMo araştırması (2026-11-26):** EDA, etiket analizi, koordinat → PNG prototipi ve model fizibilitesi tamam (`docs/el_yazisi_diagramo_eda.md`; kod `src/handwriting/diagramo/`, `tests/test_diagramo.py`); 16 örnek görüntü yerelde. Rolü (FD-LEX için etiketli doğrulama kümesi mi, model eğitimi mi) kullanıcı kararı bekliyor; ilk öneri: kendi geometrik özelliklerimizi HLS maddeleriyle karşılaştırmak.
- **Bilimsel hedef (netleşti):** grafomotor gelişimle ilişkili biçimsel/görsel-mekânsal özellikleri ölçmek, referanslarla karşılaştırmak, uzmana açıklanabilir rapor sunmak; motor beceriyi doğrudan ölçtüğümüzü ve BHK vb. puan ürettiğimizi iddia etmeyiz; okunabilirlik, disgrafi sınıflandırması, risk skoru kapsam dışı. **Yalnız FD-LEX; Malaysian arşiv.**
- **Son iş:** `docs/el_yazisi_bilimsel_temel.md` (özellik–kaynak haritası; BHK madde düzeyi doğrulanamadı), `docs/el_yazisi_pilot_protokolu.md` + `src/handwriting/pilot.py` (20 öğrenci, izin geçidi `permission.json`; çalıştırılmadı),
  `docs/el_yazisi_arastirma_fizibilite.md` (5 soru; v1'de ML yok), `docs/el_yazisi_ornek_rapor.md` (sentetik örnek rapor + işaretli bölgeler), `docs/el_yazisi_gelecek_calisma.md` (transkriptler), öğrenci bazlı bölme donduruldu (hash `docs/kararlar.md`'de).
- **Karar:** ana veri seti **FD-LEX Scriptoria** (kullanım iznine bağlı); Malaysian yardımcı olarak korunur. EDA belgeleri: `docs/fd_lex_dataset_analysis.md`,
  `docs/handwriting_dataset_analysis.md`. Plan: `docs/plan_el_yazisi.md` (taslak v2: denetleyici bulguları işlendi; kullanıcı onayı bekliyor; uygulama başlamadı).
- **Prototip (2026-11-25):** `src/handwriting/` sentetik görüntülerle çalışıyor (`docs/el_yazisi_prototip.md`: ölçek/eğiklik, çizgi-kod kutusu-XXX ayrıştırma, el yazısı maskesi, satır segmentasyonu, bileşen boyutu, hiza, sayfa kullanımı, görselleştirme, 23 test); pre-commit veri denetimi kurulu. Kabul edilen kararlar: 150 dpi, 70/15/15 öğrenci bazlı bölme, kayıpsız çıkarma, izin geçidi. **Henüz yok:** gerçek sayfa pilotu (izin), 100 sayfalık işaretleme, istatistiksel doğrulama, A1 (çıkarma/manifest), A7 (bölme dondurma).
- **Kural:** FD-LEX verisi ve türevleri izin netleşmeden Drive, Colab veya GitHub'a gitmez, yalnız yerel. Notebook çıktıları (öğrenci taramaları, kodlar) commit'ten önce temizlenir.
- **Kapsam dışı:** kelime aralığı, okunabilirlik skoru; `Rating` etiket değil.
- **Açık:** (1) kullanım izni ve lisans (FD-LEX / Mercator-Institut'a sorulacak, kullanıcı); (2) kod kitabı (Rating, AlphabetTask, SLS, Wortschatz); (3) plandaki onay bekleyen kararlar
  (çalışma çözünürlüğü, bölme, elle işaretleme, kabul ölçütleri); (4) belirsiz görev/zaman: 27 öğrenci + tekrar eden sayfanın öğrencisi (tekilleştirince 5 sayfa) = **28**; çözünürlük–sınıf ilişkisi (planda ele alındı, v2).

## Sıradaki adım
0. **El yazısı:** FD-LEX izin yanıtı (`permission.json` kullanıcıdan); izin gelirse 20 öğrencilik pilot (`docs/el_yazisi_pilot_protokolu.md`), gözlenen sorunlara göre düzeltme, sonra plan A1 (kayıpsız çıkarma, manifest), elle işaretleme (A3) ve ölçüm güvenilirliği. Rapor tasarımı ve fizibilite belgeleri uzman/kullanıcı geri bildirimine hazır. A3'e izin gelmeden geçilmez.
1. **İlk uçtan uca dilim** planı (plan modunda): ortak modül JSON sözleşmesi (`modul`, durum, ölçümler, kalite, not), Gradio
   arayüz iskeleti (taslak: görüntü modülünü gösterir), Yazı ve Konuşma modüllerinin ilk ölçümleri. Plan.md'deki aşama sırası
   (arayüz aşama 7'deydi) bu plan onaylanınca güncellenir. Kullanıcı Yazı/Konuşma veri setlerini inceliyor.
2. (Sınıf düzeyi modeli araştırması tamamlandı 2026-12-05; ek iş yok.) Genel dikkat: betimleyici dil (gelişimsel gerilik ima edilmez, ⚠ yok); normlar
   sınıfa göre olduğu için döngüsel doğrulama riski; test setini yeniden kullanmak ayrı karar; yeni model gerekirse okul
   bazında bölme kararı önce; cinsiyet girdi değil.
3. Küçük işler: okul bazında sızıntı ölçümü, aşama 0 veri denetimi notlarını tek belgede toplamak.
4. Aşama 8 / erken klinisyen turunda sorulacaklar: "görev uyumu" adı, ilkokul erkek notu, yığılma notu, iki ⚠'nin tek olgu
   olduğu notu anlaşılıyor mu, küçük çizimde mutlak ölçümler ⚠ alırken oransal olanlar "*" alıyor (fark kafa karıştırıyor mu),
   sınıf düzeyi tahmini satırı işe yarar mı.

## Açık sorular
- **Tam sayfa boyalı çizimde çizgi miktarı ⚠** (doluluk > 0,9, train'de %3,7): iskelet kısa kaldığı için "çizgi azlığı" gibi
  okunabilir. Not ve `olcumler.md` sınırlama 11 var. Karar bekliyor: "kabul edildi, aşama 8'de klinisyene sorulur" mu,
  yoksa "çözülecek" mi (çözülecekse küçük çizim gibi tabloyla sabitlenen bir kural gerekir). Çizgi miktarı mutlak piksel sayısı;
  yükleme arayüzüne görüntü boyutu uyarısı eklenmeli (512 x 362 dışında norm geçersiz).
- **Okul bazında bölme:** kararda "öğrenci ve okul bazında" var, uygulanan öğrenci bazında. Test KIDO'nun resmi
  klasörü olduğu için okul bazında ayrım sadece val için yapılabilir; val değişirse referans modelin epoch seçimi ve
  val tabanlı her şey (sınıflandırıcı normları dahil) yeniden ele alınmalı. Yapılacak mı, ne zaman?
- **Okul bazında sızıntı ölçümü:** bölme değişmese bile aynı okulun train ve val/test'te olmasının etkisi ölçülebilir.
- Aşama 0'daki veri denetimi notları yazılı belge olarak yok.
