# 02. Literatür ve ilgili çalışmalar

Not: Aşağıdakiler web araması özetlerinden; tam metinler okunmadı. Çocuk çizimleri üzerinde VLM betimleme doğruluğunu
insan anotasyonuyla ölçen **hakemli** bir kıyas bulunamadı (arama sınırlı; yokluğu kanıt değildir). Bu bir boşluk ve katkı olasılığıdır.

| Çalışma | Konu | Bu çalışma için anlamı | Doğrulama |
|---|---|---|---|
| Li ve ark. 2023, POPE, [arXiv 2305.10355](https://arxiv.org/abs/2305.10355) | LVLM nesne halüsinasyonu, evet/hayır yoklama | Halüsinasyon ölçümü ve yoklama (varlık sorgusu) yöntemi; doğal fotoğraf | arama özeti |
| Halüsinasyon anketi, [arXiv 2404.18930](https://arxiv.org/pdf/2404.18930), [2507.19024](https://arxiv.org/pdf/2507.19024) | Değerlendirme/azaltma yöntemleri | Metrik tasarımı | arama özeti |
| Long ve ark. 2024, Nat. Commun., [s41467-023-44529-9](https://www.nature.com/articles/s41467-023-44529-9) | 2–10 yaş, 48 kategori, >37 000 çizim; yaşla kategori tanınırlığı | Çocuk çizimi tanınırlığı yaşla artar → sınıfa göre dengeli örneklem gerekçesi; VLM değerlendirmesi yok | arama özeti |
| Sketch tanıma kıyası, CogSci 2023 ([mukherjee_cogsci_2023.pdf](https://cogtoolslab.github.io/pdf/mukherjee_cogsci_2023.pdf)) | 2048 kavram eskizi, 12 görü modeli | Genel eskizde model tanıma ölçülebilir; çocuk çizimi değil | arama özeti |
| Karşılaştırmalı çizim tanıma, [arXiv 2505.10583](https://arxiv.org/html/2505.10583v1) | Çizim tanıma karmaşıklığı VLM'lerde | İlgili; ayrıntı okunmadı | yalnız başlık |
| Açık sözlüklü dedektör sağlamlığı, [arXiv 2405.14874](https://arxiv.org/html/2405.14874v4) | OWL-ViT, YOLO-World, Grounding DINO; COCO-O/C | Dağılım kaymasında düşüş beklentisi; çizim değil | arama özeti |
| PsyDraw, [arXiv 2412.14769](https://arxiv.org/html/2412.14769v1) | HTP çizimleriyle MLLM ruh sağlığı taraması | **Kapsam dışı yön** (psikolojik çıkarım); sadece konunun varlığı için anılır, izlenmez | arama özeti |
| Çocuk çizimi VLM karşılaştırması (preprint, [preprints.org 202609.2177](https://www.preprints.org/manuscript/202609.2177)) | 5 VLM, 315 çizim, duygu/tema | Kaynak doğrulanamadı; duygu odaklı, kapsam dışı | yalnız snippet, **güvenilirliği belirsiz** |

## Boşluk
Çocuk çizimlerinde (özellikle düşük beceri/soyut çizimde) nesne düzeyi VLM doğruluğu, halüsinasyon ve tahminden kaçınma, deterministik ölçümlerle hibrit etkisi.
Çıkarım: beklenti olarak doğal fotoğraf eğitimli modellerin tanıma doğruluğu çizimde düşer (Long ve ark. çocukların kendi çizimlerinin tanınırlığının yaşla arttığını gösterir); bunu KIDO'da **ölçmek** pilotun işi, varsaymak değil.
