# DiaGraMo Faz 5: GPU deney planı (taslak; **GPU kullanımı için onay bekliyor**; 2026-12-02)

Bu belge yalnız plan. GPU kullanılmadı, hiçbir görüntü modeli eğitilmedi, GPU ile gömme çıkarılmadı. Kapsam: yalnız DiaGraMo el yazısı modülü. Kısıtlar: eski test kümesi kapalı; dış kat sonuçlarına bakarak ayar yok; seçim iç katlarda; KIDO/çizim modülü ve diğer worktree'lerle kaynak çakışması yok; ana veri salt okunur; veri/ağırlık/geçici çıktı Git'e girmez.

## 1. Donanım ve güvenlik
- **RTX 4060, 8 GB.** Her koşudan önce `nvidia-smi` ile boş bellek ve başka işlem kontrolü; başka bir süreç (ör. KIDO eğitimi) GPU'yu kullanıyorsa koşu **başlamaz**, kullanıcıya sorulur. Tek seferde tek GPU süreci. AMP (fp16), `channels_last`, batch ≤ 16, gradyan birikimi.
- Bellek bütçesi (ön ölçümlerden, doğrulanacak): ConvNeXt-T 448 px/16 ≈ 5 GB; ResNet18/EfficientNet-B0 512 px/16 ≈ 2–3 GB; DINOv2-S/14 518 px donuk ≈ 1–2 GB; DINOv2-B tam fine-tune 8 GB'a sığmaz (yalnız donuk ya da son bloklar).
- CPU: DataLoader işçisi ≤ 4, `torch.set_num_threads(4)`; sistem belleği izlenir. Her fit tamamlanınca `cache/` altına kaydedilir; kesintide tamamlananlar atlanır.
- **Her aşama başında kullanıcı onayı** (G0 smoke test dahil).

## 2. Girdi ve eğitim ayrıntıları (ön-kayıt)
- **Girdi:** tablet render'ı (özgün; `geom2.ORIGINAL`), tuval 1393x813 → 640x374 (ve ikinci çözünürlük 1024x598; satır-kırpığı varyantı: satır bandı kırpıkları 128x1024). Gri → 3 kanal; ImageNet ortalama/std.
- **Artırma (yazı özelliklerini bozmayan):** yalnız render varyantları (kalınlık/çözünürlük: `TRAIN_AUG`), ±5% ölçek, ±12 px öteleme. **Çevirme ve dönme yok** (eğim/hizalama bilgisini bozar).
- **Çıktı:** üç madde için ortak gövde + 3 başlık (**çok görevli**, birincil); ordinal kayıp **CORN** (ve karşılaştırma için sınıf dengeli CE ve MSE-regresyon başlığı); inference sürekli beklenti → aynı kesim/yuvarlama.
- **Optimizasyon:** AdamW, ağırlık azalması 1e-2, kosinüs takvim, 20 epoch (sabit; erken durdurma yok: seçim iç CV ile), taban lr 1e-4 (gövde) / 1e-3 (başlık), katman-kademeli çözme (ilk 3 epoch gövde donuk). Tohum sabit; bir fit = 4 iç katın birinde.
- **Sızıntı:** normalizasyon, ağırlık seçimi vb. yalnız eğitim kısmında; iç/dış katlar `phase5.inner_folds` ve `cv_outer_folds.csv` ile aynı.

## 3. Aşamalar
| aşama | iş | GPU süresi (tahmin; ölç) | kapı |
|---|---|---|---|
| **G0 smoke test** | ResNet18, 1 iç kat fit: süre/bellek/öğrenme eğrisi; veri yükleme darboğazı | ≈ 10–20 dk | süre ≤ 10 dk/fit ve bellek ≤ 6 GB, aksi hâlde çözünürlük/batch küçült |
| **G1 donuk gömme pilotu** | EfficientNet-B0, ConvNeXt-T, DINOv2-S/B (indirme onaylı), 2 çözünürlük, satır-kırpığı havuzu (ortalama/maks) → bir kez çıkar (447 kayıt x birkaç görünüm) → CPU'da PCA+OL ve P2a ile erken füzyon (iç-CV pilot protokolü) | ≈ 20–40 dk toplam | umut: ΔQWK ≥ +0,02 (P2a'ya göre füzyonda), ≥ 7/10 pozitif |
| **G2 ResNet18 fine-tuning pilotu (zorunlu, düşük maliyet)** | 5 dış-eğitim kümesi x iç 4 kat x 1 tohum = 20 fit; çok görevli + CORN; tek başına ve P2a ile geç/erken füzyon | ≈ 20 fit x 4–8 dk ≈ 1,5–2,5 saat | umut: füzyon ΔQWK ≥ +0,02 ve ≥ 4/5 küme pozitif; tek başına ≥ donuk ResNet18 (0,385) bilgi için |
| **G3 alternatif omurga fine-tuning** | EfficientNet-B0, ConvNeXt-T (yalnız G2 umutluysa ya da G1'de bir omurga belirgin üstünse) | G2'nin 1–2x'i | G2 kapısı |
| **G4 DINOv2-S son-blok fine-tuning** | son 2–4 blok + başlık (paket yok; elle donma), düşük lr | ≈ 2 saat | yalnız G1'de DINOv2 umut verirse |
| **G5 satır/bölge ve yüksek çözünürlük** | satır bandı kırpıkları üstünde MIL (ortalama/maks/dikkat havuzu), 1024 px | ≈ 2–3 saat | G2 umutluysa |
| **S3/S4 dış katlar** | seçilen en iyi tek yapılandırma; S4 dış katta 5 kat x 1 tekrar (rep 0), karşılaştırma **keşifsel** ve diğer prosedürlerin **aynı katlardaki** sonuçlarıyla | S4: 5 dış x iç 4 + 5 final ≈ 25 fit ≈ 2–3 saat | iç CV kapısı ≥ +0,03 |

Elenme: G2'de füzyon ΔQWK ≤ 0 ya da ≤ 2/5 pozitif ise fine-tuning dalı kapanır (G3–G5 çalıştırılmaz). **Donuk ResNet18'in zayıflığı (0,385) fine-tuning'i baştan elemez**; ama n = 447 ile aşırı uyum riski yüksek olduğundan G2 tek ön-kayıtlı yapılandırma ile yapılır, hiperparametre taraması yok.

## 4. Onay istekleri (sırayla)
1. G0 smoke test (ResNet18, ≈ 20 dk GPU).
2. G1 (ağırlık indirme: DINOv2 torch.hub, EfficientNet torchvision; ağ erişimi onaylı) ve GPU ile gömme çıkarımı.
3. G2 pilotu.
Her aşamanın sonunda sonuçlar sunulur; G3 ve sonrası için yeni onay.
