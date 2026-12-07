# 01. Mevcut durum analizi (2026-12-07)

## Bulgular
- **Kompozisyon özeti kodda yok.** `src/` altında VLM/nesne tespiti yok; `transformers`, `bitsandbytes`, `accelerate` kurulu değil
  (yalnız torch 2.11.0+cu128, torchvision 0.26.0). GPU: RTX 4060 8 GB (boşta ≈0,9 GB kullanımda).
- `docs/rapor_taslagi.md` hedef raporda "Sahne (otomatik; doğruluk: figür %88, mekân %71, n=200)": Figür / Mekân / Nesneler / Eylem satırları;
  değerler **uydurma örnek**. `docs/plan.md` Aşama 6 "Sahne betimleme": VLM + 200 çizim elle etiketleme, durum "başlamadı".
  Bu çalışma Aşama 6'nın öncülü (pilot, 30–50 örnek); 200'lük etiketleme kararı ayrı.
- **Belge tutarsızlıkları** (kod/commit ile karşılaştırıldı):
  - `plan.md` Aşama 3: "rapor entegrasyonu … onay bekliyor" eski; `kararlar.md` ve git (`9ad012e`, `c98169f`) uygulandığını gösteriyor. Bu oturumda düzeltildi.
  - `durum.md` "Sıradaki adım 2: sınıf düzeyi tahmini beklemede" eski; model araştırması tamamlandı. Düzeltildi.
  - Test: `PY -m unittest` bu oturumda yeniden koşulmadı; "238 test" durum.md beyanı.
- Çizim maskesi ve ölçümler (`src/measurements/`, ölçüm sürümü 3) ve `report.build_report` JSON'u (geriye dönük uyumluluk korunacak:
  yeni bölüm yalnız isteğe bağlı, `sinif_tahmini` örneği gibi) yeniden kullanılabilir.

## 26 ölçüm (`metrics.MEASURE_INFO`: 13 kompozisyon + 8 renk + 5 çizgi/yapı) ve kompozisyon özetindeki rolü
| Ölçümler | Kullanım |
|---|---|
| doluluk_orani, kapsayan_kutu_orani, agirlik_merkezi_x/y, 9 bölge doluluğu | Doğrudan, nesnel: "çizim sayfanın ... bölgesinde yoğun, doluluk X". Yerleşimin **sayfa düzeyi** kısmı; figür/nesne bazlı yerleşim için yetmez |
| renk_sayisi, renk_entropisi, sicak_ton_payi, ortalama_doygunluk, koyu_ton_orani | Baskın renk/dağılım için; renk **adı** üretmek için ton bölmesi (12) → ad eşlemesi gerekir (yeni, deterministik, VLM'siz yapılabilir) |
| renklilik*, boyama_orani | Boyama/renk yoğunluğu betimi |
| cizgi_uzunlugu, cizgi_kalinligi, kenar_yogunlugu*, bilesen_sayisi | Karmaşıklık göstergesi (örneklem dengesi için); `bilesen_sayisi` nesne sayısı **değildir** (bağlı çizgi parçası) |
Sayısal ölçümlerin **desteklemediği**: hangi şeyin çizildiği (insan/hayvan/nesne), sahne, eylem. Bunlar kural tabanlı türetilmez (kapsam kuralı); yalnız VLM/dedektörden gelir ve semantik gözlem olarak etiketlenir.
Mevcut normlar 512 x 362 içindir; yüzdelikler kompozisyon JSON'una ancak aynı çözünürlükte aktarılır.

## Yeniden kullanılabilir altyapı
`load_drawing`/`drawing_mask` (kırpma, maske; VLM'ye gidecek görüntü ile ölçüm aynı kaynak), `metrics.measure_image`, `data.load_metadata`
(sınıf, öğrenci), `report.build_report` genişletme deseni, `src.config.PATHS`, `docs/dogrulama` protokolü.
