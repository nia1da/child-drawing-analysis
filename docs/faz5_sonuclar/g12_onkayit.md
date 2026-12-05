# DiaGraMo Faz 5: G1 (donuk gömmeler) ve G2 (ResNet18 ince ayar) ön-kayıt (dış CV'den ÖNCE sabitlendi; 2026-12-05)

Bu belge GPU/CPU çalıştırmalarından ve dış-CV sonuçlarından önce yazıldı; sonuçlara bakılarak aday listesi, seçim kuralı ya da karar ölçütü değiştirilmez. Kod: `src/handwriting/diagramo/phase5g.py`.
Kapsam: yalnız DiaGraMo el yazısı; eski test kümesi kapalı; fotoğraf dayanıklılığı bu turda yok; gerçek fotoğrafta başarı doğrulanmamıştır. Kullanıcı onayı (2026-12-05): G1 ve G2 birlikte, aralarında yeniden onay yok; G3+ için yeni onay gerekir.

## 1. Referanslar
- **S0n** (0,488): birincil karşılaştırma referansı. **S0** (0,527): tarihsel, ayrıca raporlanır.
- **S2B**: mevcut en iyi dengeli model (QWK 0,558 / MAE 0,589; 3 tekrar). **S2P**: QWK odaklı keşifsel referans (0,593 / 0,646). Bu turda dış CV **yalnız tekrar 0** (5 dış kat), bu yüzden S3/S4 sonuçları S2'nin **aynı katlardaki, yalnız tekrar 0** değerleriyle karşılaştırılır (3 tekrarlı S2 ortalaması ile değil).
- Pilot ya da iç-CV sonuçları "doğrulanmış model performansı" olarak sunulmaz.

## 2. G1: donuk gömmeler
- Omurgalar (ImageNet/DINOv2 ağırlıkları, ince ayar yok): EfficientNet-B0, ConvNeXt-T (torchvision), DINOv2-S/14 ve DINOv2-B/14 (`torch.hub`, `facebookresearch/dinov2`).
- Girdi: tablet render'ı (özgün, `geom2.ORIGINAL`), gri → 3 kanal, ImageNet ortalama/std; iki çözünürlük `r640` (374x640; DINOv2 için 378x644) ve `r1024` (598x1024; DINOv2 için 602x1022).
- Gömme varyantları: `g` (global: ortalama + maks havuz; DINOv2'de + CLS) ve `b3` (öznitelik haritasının 3 yatay banda bölünüp bant ortalamaları: satır/bölge bilgisi için ucuz vekil). 4 omurga x 2 çözünürlük x 2 varyant = 16 gömme kümesi.
- Her gömme kümesi için 3 aday kipi (toplam 48 aday, hepsi sabit): `emb` (StandardScaler → PCA 32 → whiten → OL C=0,1; Faz 3 `Bt` ile aynı), `early` (a havuzu + PCA 16 whiten → OL C=0,03), `late` (`emb` ile `OL_tum_C0.03@a` sürekli tahminlerinin eşit ağırlıklı ortalaması). PCA/ölçekleyici yalnız eğitim kısmında uydurulur. Hiperparametre taraması yok.
- İç OOF: S2 ile aynı iç katlar (tekrar 0, dış kat f=0..4, iç tohum 5000+10f+s, s ∈ {0,1}, 4 iç kat). Dosya biçimi S2 ile aynı.

## 3. G2: ResNet18 çok görevli CORN ince ayar
- G0 ile aynı tek yapılandırma (`gpu_ft.py`): ImageNet ResNet18, 640x374 gri, ortak gövde + avg/max havuz + 3x4 CORN başlığı, AdamW (gövde 1e-4, başlık 1e-3, wd 1e-2), OneCycle, 20 epoch, ilk 3 epoch gövde donuk, batch 16, AMP, ±%5 ölçek/±12 px öteleme, çevirme/dönme yok, torch tohumu 0. **Hiperparametre taraması yok, erken durdurma yok.**
- İç OOF: 5 dış-eğitim kümesi x 2 iç tohum x 4 iç kat = **40 fit**. Aynı iç katlar (§2). Dış-eğitim kümesinin tamamında 5 fit (dış test tahmini; puanlanmadan kaydedilir, dış sonuçlara bakılmaz).
- Adaylar: `FT-ft` (ince ayarlı model tek başına), `FT-late` (`OL_tum_C0.03@a` ile eşit ağırlıklı ortalama).
- Kaydedilenler: fit süresi, tepe ayrılan ve ayrılmış GPU belleği, eğitim kaybı eğrisi, her 4 epoch'ta iç doğrulama QWK'si (yalnız izleme; seçimde kullanılmaz), eğitim kaybı–doğrulama QWK ayrışması (aşırı uyum işareti).
- Çok-görevli tek ağ olduğu için üç madde birlikte eğitilir; satır kırpığı/MIL (G5) bu turda yok.

## 4. İç CV kapıları (bilgi amaçlı; dış CV'yi tetiklemez, çünkü seçim zaten iç CV'de yapılır)
Karşılaştırma tabanı `OL_tum_C0.03@a` (aynı iç katlar, aynı son-işlem). Her aday için (kat x madde) 15 çiftte iç QWK farkı:
- **Umutlu** (G1 ve G2 füzyon adayları `early`/`late`/`FT-late`): ortalama ΔQWK(none) ≥ +0,02 **ve** ≥ 10/15 çift pozitif.
- **G2 elenme kuralı** (plan §3): `FT-late` için kat-ortalama ΔQWK ≤ 0 ya da 5 dış-eğitim kümesinin ≤ 2'sinde pozitif ise ince ayar dalı kapanır: G3–G5 önerilmez; bu "ince ayarın hiç işe yaramayacağı" anlamına gelmez, yalnız bu tek yapılandırmada kanıt yoktur.
- Tek başına (`emb`, `FT-ft`) adaylar bilgi içindir; karar için kullanılmaz.

## 5. İç içe dış CV: S3 ve S4 (tekrar 0, 5 dış kat; S2 ile aynı katlar)
- **S3** = S2'nin 60 aday havuzu (10 model x 6 havuz) + 48 G1 adayı. **S4** = S2'nin 60 adayı + 2 FT adayı. (G1 ve G2 adayları birbirine karıştırılmaz.)
- Seçim kuralı S2 ile aynı: aday x son-işlem {none, spread, cuts} için 8 iç skorun J = QWK − λ·MAE ortalaması; en iyi J'nin 1 standart hatası içindeki **en basit** seçenek; sıra: S2 adayları (havuz sırası, model sırası), sonra G adayları (listelenme sırası), sonra son-işlem. Yani G adayı yalnız S2 adaylarına göre açıkça üstünse seçilir.
- λ: P (0), B (1; birincil dengeli), ayrıca Pareto için 0,5 ve 2 (keşifsel). Birincil raporlama metriği 3 HLS maddesinin ortalama QWK'si (özgün 1–5); MAE ve madde bazlı QWK de.
- Son-işlem parametreleri yalnız dış-eğitimdeki iç OOF'tan öğrenilir; dış test bir kez tahmin edilir.

## 6. Dış CV karar kuralı (hepsi **keşifsel**: tek tekrar, dış katlar önceden görüldü)
- Her S3/S4 sonucu aynı etiket (P/B) için **aynı katlardaki S2** ile ve S0n ile okul-küme bootstrap (1000, eşli) %95 GA'sıyla karşılaştırılır.
- "Umutlu (keşifsel)" etiketi için: ΔQWK(S2'ye göre) ≥ +0,03, B kolunda ΔMAE ≤ +0,01, hiçbir maddede ΔQWK < −0,03. Karşılamayanlar "kayda değer fark yok" ya da "keşifsel" olarak raporlanır; elenmez, doğrulanmış denmez. Holm düzeltmesi yok (4 birincil karşılaştırma; hepsi keşifsel).
- Seçim iyimserliği: iç J(seçilen) ile dış sonuç yan yana. G adayı seçildiyse hangisi ve kaç dış kat/maddede seçildiği raporlanır.

## 7. Kaynak ve güvenlik kontrolleri
- Her GPU komutundan önce `gpu_ft.gpu_guard()` (başka python/GPU süreci ya da boş bellek < 5 GB ise başlamaz; KIDO sürecine müdahale yok), fit aralarında hafif boş-bellek denetimi.
- İndirmeler: torchvision EfficientNet-B0 ağırlığı (`download.pytorch.org`), DINOv2 kodu ve ağırlıkları (`torch.hub`, `facebookresearch/dinov2` main; üçüncü taraf kod çalıştırır, kullanıcı planda onayladı; yalnız bu iş için; sürüm/dizin kaydedilir). Veri/ağırlık/gömme Git'e girmez.
- Ortam: GPU işleri `.venv` (torch 2.11.0+cu128), CPU işleri `.venv-hw`. Ortak venv değiştirilmez, paket kurulmaz.
- Dış test kayıtları hiçbir eğitim/PCA/seçim adımına girmez; eski test kümesi (`test_used.json`) açılmaz.

## 8. Bilinen sınırlamalar (önceden)
- n = 447, 5 dış kat; 108 + 2 aday x 3 son-işlem seçeneği; iç skorlar bağımsız değil; ince ayarda kat başına küçük eğitim kümesi (≈ 273 iç-eğitim). 1-SE kuralı seçim iyimserliğini azaltır, kaldırmaz.
- Gömme çıkarımı özgün render üzerindedir; fotoğraf dayanıklılığı ayrı çalışma.
- G1 `b3` yalnız yatay şerit ortalamasıdır; gerçek satır segmentasyonu/MIL bu turda yok (G5 önerisi sonuç raporunda).
