# 03. Aday modeller ve RTX 4060 (8 GB) fizibilitesi

Hiçbiri indirilmedi/koşulmadı. Lisans ve parametre sayıları arama özetinden; **sürüm (revizyon hash'i) deney öncesi sabitlenecek**.
VRAM değerleri parametre sayısından **kaba hesap** (bf16 = 2 bayt/parametre, 4-bit ≈ 0,5–0,6 bayt + etkinleştirme/KV önbelleği); ölçüm pilotta.
Veri çocuk çizimi olduğu için yalnız yerel çıkarım; harici API yok.

| Aday | Boyut | Lisans (teyit gerek) | 8 GB uygunluğu (hesap) | Rol | Not |
|---|---|---|---|---|---|
| Qwen3-VL-4B-Instruct ([HF](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct)) | ≈4,4 B | Apache 2.0 (kaynaklar tutarlı) | bf16 ≈ 9 GB: **sığmaz**; 4-bit/8-bit ≈ 3–5 GB uygun | B, C, D(grounding) | Öncelik 1; kaynaklarda VRAM 2,6–9 GB arası çelişki (bağlam/çalışma zamanı) → ölçülecek |
| Qwen2.5-VL-3B-Instruct ([HF](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct)) | ≈3–4 B | **qwen-research** (kısıtlı; araştırma için uygun olabilir, teyit) | bf16 ≈ 6–8 GB sınırda; 4-bit rahat | B (yedek) | Lisans nedeniyle ikincil. 7B: lisans etiketi belirsiz (tartışmalı), 4-bit ≈ 5–6 GB olası |
| SmolVLM2-2.2B | 2,2 B (256M–2,2B ailesi) | Apache 2.0 | bf16 ≈ 4,5 GB uygun | B hafif taban | Hızlı; ayrıntı/grounding zayıf beklenir (hipotez) |
| Florence-2-large | ≈0,77 B | MIT | ≈1,5–2 GB, çok rahat | D (nesne tespiti, ayrıntılı betim, `<OD>`, `<CAPTION_TO_PHRASE_GROUNDING>`) | Sabit görev komutları, serbest sohbet yok; çizimde genelleme bilinmiyor |
| Moondream 2 | ≈2 B | Apache 2.0 | uygun | B/D (point/detect) | Sürüm değişkenliği yüksek, sabitleme şart |
| PaliGemma 2 (3B) | 3B/10B/28B | Gemma lisansı | 3B uygun | opsiyonel D | Gemma kullanım politikası; düşük öncelik |
| OWLv2 / Grounding DINO / YOLO-World | 0,1–0,4 B | Apache/değişken (teyit) | çok rahat | D yalnız metin istemiyle kutu; kelime listesi VLM çıktısından | Çizimde kutu kalitesi bilinmiyor; kaymada düşüş literatürde |

## Genelleme sınırı
Modeller doğal fotoğraf/belge ağırlıklı eğitildi. Çocuk çizimlerinde: soyut/şematik figürler, kâğıt/tarama gürültüsü, yarı boyanmış alanlar, Türkçe yazı içeren (KIDO'da etiket yazısı olabilir) sayfalar beklenen zorluklar.
Bunlar **hipotez**; pilot ölçer. İnce ayar önceliği yok (aşağıda "gelecek": yeterli etiket olursa küçük LoRA, ayrı onay).

## Çıkarım ayarı kuralı
Aynı görüntü için sıcaklık 0 (deterministik), sabit seed, `max_new_tokens` sabit, 4-bit ise nf4 (bitsandbytes) ve yapılandırma kayıtlı.
Kurulum (`transformers`, `bitsandbytes`, `accelerate`, `jsonschema`) `requirements.txt`'e yalnız pilot onayından sonra eklenir (Colab sürüm sabitleme kuralı; Windows'ta bitsandbytes CUDA desteği ön kontrol gerektirir: **risk**).
