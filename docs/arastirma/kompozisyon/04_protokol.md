# 04. Deney protokolü (deneyden ÖNCE yazıldı; yazar beyanı, sürüm 1, 2026-12-07)

Bu protokol commit'lendikten sonra değişirse yeni sürüm numarası ve gerekçe `kararlar.md`'ye eklenir; sonuç görüldükten sonra ölçüt değiştirilmez.
Pilot çalışmadır (30–50 çizim): sonuçlar KIDO'ya ve bu örnekleme özgü; güven aralığı geniş; genelleme iddiası yok.

## 1. Araştırma soruları ve hipotezler
- **RQ1** Yerel, 8 GB'a sığan VLM'ler KIDO çizimlerindeki görünür figür/nesneleri hangi doğrulukla ve hangi halüsinasyon oranıyla betimler?
  H1: Halüsinasyon oranı doğal fotoğraf yazınındakinden yüksek, tanıma sınıf düzeyiyle artar (düşük sınıfta soyut çizim). *Yönlü hipotez; ters çıkabilir.*
- **RQ2** Deterministik ölçümler (renk adı, bölge yerleşimi, doluluk) VLM'nin renk ve yerleşim beyanlarını düzeltebilir/denetleyebilir mi (hibrit C vs B)?
  H2: C'de renk ve sayfa-bölgesi doğruluğu B'den yüksek; nesne F1 aynı kalır (ölçümler semantik taşımaz).
- **RQ3** Model, tanımadığı unsurda tahminden kaçınabilir mi (belirsiz listesi, "bilmiyorum" istemi)?
  H3: Kaçınma izni halüsinasyonu azaltır, recall'u biraz düşürür.
- **RQ4** Açık sözlüklü dedektör/grounding (D) yerleşim doğruluğunu ve atlamayı iyileştirir mi? H4: yerleşimi iyileştirir, çizimde yanlış pozitif artar.
- **RQ5** Hesaplama: tepe VRAM ≤ 7 GB ve çizim başına süre pratikte uygun mu (klinisyen akışı için ≤ 30 sn)?

## 2. Yaklaşımlar
- **A (taban):** 26 ölçümden kural tabanlı **sayfa düzeyi** betim (doluluk, bölge yoğunluğu, baskın renk tonu). Semantik alanlar boş (`semantik` = {}); nesne metrikleri A için tanımsız, yalnız renk/yerleşim (sayfa) karşılaştırılır.
- **B:** VLM tek başına, görüntü + sabit istem → şemaya uygun JSON. Adaylar: Qwen3-VL-4B (4-bit), SmolVLM2-2.2B; (Qwen2.5-VL-3B lisans teyidi sonrası).
- **C (hibrit):** B'ye ek olarak deterministik ölçümler (renk dağılımı, bölge doluluğu) istemde olgu olarak verilir ya da çıktı sonrası **tutarlılık denetimi** yapılır (VLM'nin "baskın kırmızı" beyanı ton bölmesiyle çelişirse işaret). VLM semantiği ile ölçüm ayrı alanda kalır.
- **D:** Florence-2-large (`<OD>`/grounding) ± Qwen3-VL kelime listesi → kutu → 3 x 3 hücre. Yalnız RQ4 için, B/C sonuçlarından sonra gerekçeli.
- İstem sürümleri `prompts/` altında sürümlenir; her istem değişikliği yeni kimlik. **Kısıt:** istem "çocuk", "duygu", "psikolojik", "yorumla" içermez; "yalnız görünenleri yaz; emin değilsen `belirsiz`'e koy" der. Beklenen yasak sözcük listesi çıktı denetiminde de aranır (varsa şema ihlali sayılır).
- Görüntü girdisi: `load_drawing` çıktısı (ölçümle aynı kırpma). **KIDO `Texts/` (çocuğun açıklaması) VLM'ye verilmez** (sızıntı).

## 3. Örneklem
- Havuz: yalnız KIDO **train** bölümü (test kapalı; val'e dokunulmaz: sınıf modelinin havuzunda ama bu iş modeli kullanmaz, yine de test/val dışı tutmak sade). Öğrenci başına en fazla 1 çizim, seed 42.
- N = 50: **15 geliştirme (istem ayarı), 35 değerlendirme** (ayrık öğrenci ve okul). Geliştirme örnekleri sonuç tablosuna girmez.
- Tabakalama: sınıf düzeyi (1–8; ≥ 4 çizim/düzey hedefi, kalan serbest), görev (mutlu/üzgün dengeli; yalnız denge için, analiz değişkeni değil), karmaşıklık (`cizgi_uzunlugu` terzilleri 3 x), cinsiyet dengeli. Seçim betiği ve seed kayıtlı; seçilen dosya kimlikleri **Git'e girmez** (yalnız yerelde/Drive'da).
- Çocuk görüntüleri, öğrenci kimlikleri, örnek bazlı çıktılar Git'e girmez; repoya yalnız toplu tablolar.

## 4. Referans anotasyonu
- Anotatör 1: kullanıcı (ya da belirlediği uzman); Anotatör 2: ikinci kişi, en az 20 değerlendirme çizimi (mümkünse 35). Anotatörler model çıktısını görmeden, çizim açıklama metni olmadan etiketler.
- Şema (çizim başına): figür listesi (tür: insan/hayvan, bölge), nesne listesi (kapalı sözlük + serbest, her biri `kesin`/`belirsiz`), mekân (iç/dış/belirsiz), görünür eylem (serbest, `yok` olabilir), baskın renkler (listeden), her öğe için 3 x 3 bölge.
- Nesne ad eşleşmesi önceden sabit eş anlamlı sözlükle (sözlük anotasyondan önce dondurulur; ev ve bina gibi yakın kategorilerin ayrı mı birleşik mi sayılacağı sözlükte açıkça yazılır), kategori düzeyinde (ör. "ağaç", "güneş").
- Uyum: nesne varlığı için Cohen κ (kategori başına varlık/yokluk), bölge için ağırlıklandırılmamış κ; κ < 0,6 ise o alan "referans güvenilmez" notuyla raporlanır. Uyuşmazlık: üçüncü karar yok; uyuşmazlık öğeleri `belirsiz` sayılır.

## 5. Metrikler (değerlendirme 35 çizim üzerinde)
Eşleşme: model öğesi, referanstaki aynı kategori ve (nesne için) bölge ile eşleşirse TP; kategori eşleşip bölge farklıysa **nesne TP** ama yerleşim hatası.
- Nesne P/R/F1 (mikro ve çizim bazlı bootstrap %95 GA, çizim yeniden örneklenir).
- **Halüsinasyon oranı** = referansta *kesin yok* olan (hiçbir anotatör işaretlemedi) model nesneleri / model nesneleri.
- **Atlama oranı** = referans `kesin` nesnelerden bulunmayanlar / referans `kesin` nesneler.
- **Belirsiz referans:** `belirsiz` etiketli öğeyi model bulursa ne TP ne FP (nötr, ayrı sayılır); bulamazsa ne FN. P/R yalnız `kesin` öğelerle; belirsiz alt kümede ayrı rapor.
- **Renk doğruluğu:** baskın renk kümesi, anotatör listesi ile Jaccard; ayrıca deterministik ton bölmesiyle uyum.
- **Yerleşim doğruluğu:** eşleşen öğelerde bölge tam eşleşme ve komşu-hücre toleranslı (±1) eşleşme.
- **Kaçınma:** model `belirsiz`'e koyduğu öğe sayısı/çizim; `belirsiz`'in referansta da belirsiz/yok olan kısmı (isabetli kaçınma) ve referansta kesin olan kısmı (gereksiz kaçınma).
- **Şema uyumu:** `jsonschema` ile geçerli çıktı oranı (ilk deneme; onarım denemesi ayrı sayılır, en çok 1).
- **Maliyet:** `torch.cuda.max_memory_allocated`, çizim başına süre (medyan, IQR), ısınma hariç.
- **Yasak içerik denetimi:** psikolojik/duygu sözcüğü içeren çıktı sayısı (hedef 0).
- Model "güven" skoru raporlanmaz/kullanılmaz; belirsizlik yalnız `belirsiz` listesiyle ifade edilir.

## 6. Başarı ölçütleri (ileri çalışmaya geçiş; hepsi yazar belirlemesi)
Bir yaklaşım ileri etiketleme (Aşama 6, 200 çizim) için aday olur, **yalnız** şunların hepsini sağlarsa: şema uyumu ≥ 0,95; halüsinasyon ≤ 0,20; kesin-nesne recall ≥ 0,50; yasak içerik 0; tepe VRAM ≤ 7 GB; medyan ≤ 30 sn. Sağlanmazsa sonuç "bu yöntem klinik rapora girmez; yalnız araştırma notu" olarak yazılır.
Hibrit katkı iddiası (C > B) için: renk ya da yerleşim doğruluğunda farkın bootstrap GA'sı 0'ı dışlamalı; aksi halde "kanıtlanamadı".

## 7. Deney sırası (öncelik)
1. (Onay sonrası) örneklem seçimi + anotasyon şeması dondurma + sözlük + istem v1 (kod yazmadan önce commit).
2. A (CPU, dakikalar) → ölçüm düzeyinde taban.
3. B: Qwen3-VL-4B 4-bit, SmolVLM2; 15 geliştirme çizimde istem ayarı, ardından istem dondurulup 35'te tek koşu.
4. C, sonra gerekçe varsa D.
5. Seed/yapılandırma/model revizyonu/komut `docs/arastirma/kompozisyon/deney_kaydi.md`'ye (ve çıktı konumu Drive) yazılır; deney öncesi protokol commit'i.
Yerel GPU; Colab'a veri taşınmaz (çocuk çizimi, izin kuralı gereği Drive'a gitmeyen çıktı ayrımı kullanıcı kararı).

## 8. Kapsam dışı (değişmez)
Sınıf düzeyi modeli/kalibrasyonu, dondurulmuş duygu modeli, kapalı test seti, harici/bulut API, el yazısı ve konuşma modülleri, rapor API'si (yeni alan yalnız isteğe bağlı ve varsayılan kapalı).
