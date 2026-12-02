# Doğrulama: DiaGraMo Faz 5 S1/S2/S1s/S2s dış CV ve G0 (2026-12-02)

**Karar: GEÇTİ** (belgede düzeltilmesi gereken 7 küçük ifade var; sayısal sonuçlar ve sızıntı denetimi temiz).
Kod ve belge değiştirilmedi. Bağımsız hesap betikleri oturum kapsamındaki geçici klasördeydi. Ortam `.venv-hw`.

## 1. Sızıntı ve yalıtım (temiz)
- 1125 `s12_in_*` dosyasının (900 özgün + 225 ölçeksiz) hepsinde görüntü kümesi, o dış katın dış-eğitim kümesiyle birebir aynı. Dış test görüntüsü yok (sapma 0).
- İç katlar okul gruplu: (hedef, tohum, okul) başına birden fazla iç kat yok (0 ihlal). Dış katlarda eğitim ve test okulları ayrık (3 tekrar x 5 kat).
- `s12_out`/`oof_s12_*`: her dış katın görüntüleri o katın test görüntüleriyle birebir aynı; tüm tekrarlarda 447 kayıt.
- Eski test kümesi: kayıtlar yalnız train+val (369+78); test çocuğu X'te ve artırma satırlarında 0. Eski kilit `test_used.json` (ana veri kökü, 27 Kasım) değişmedi; ana veri kökünde 1 Aralık'tan sonra değişen dosya yok. `diagramo_dev` kopyasında kilit dosyası yok (dev çıktı klasörü), test kapalı.
- sf kolu: artırma satırları (2682 = 447 x 6 varyant) yalnız `aug.image.isin(dış-eğitim görüntüleri)` ile alınıyor; her (tekrar, kat) için test görüntüsü ve test okulu bu satırlarda yok (denetlendi).
- (2) Tekil: 64 368 satırda her (rep, hedef, image, pipeline) tam 1 kez; her pipeline 4023 satır (3 x 3 x 447), 16 pipeline.
- Kodda: son-işlem parametreleri yalnız iç OOF'tan (iç skor için çapraz uydurma; final için iki tohumun OOF birleşimi); seçim `select` yalnız iç skorlarla; dış test yalnız final tahminde kullanılıyor.

## 2. Bağımsız yeniden hesap (kendi kodum: sklearn quadratic kappa, yuvarla ve 1–5'e kırp, tekrarlar üzerinde ortalama)
`s12_sonuc.md` §1 tablosu birebir yeniden üretildi (3 ondalıkta fark yok): S0n 0,488/0,591; S1B 0,542/0,594; S1P 0,565/0,673; S2B 0,558/0,589; S2P 0,593/0,646; S1sB 0,505/0,623; S1sP 0,537/0,666; S2sB 0,534/0,585; S2sP 0,563/0,646. Madde bazlı QWK'ler de aynı (örn. S2B 0,556/0,612/0,504; S2P 0,607/0,630/0,542). Pareto (S2 λ=0,5: 0,573/0,606; λ=2: 0,530/0,583) doğru.
Okul bootstrap'ını (1000, kendi tohumum) yeniden yaptım: ΔQWK, GA, ΔMAE, en kötü madde farkı ve Holm sonrası karar 8 prosedürün hepsinde belgedekiyle aynı (üç "doğrulanmış": S1B, S2B, S2sB; S1P/S2P/S1sP/S2sP MAE kısıtıyla, S1sB QWK ve MAE ile keşifsel). Holm p küçük prosedürlerde 0,008 (belge) ve 0,008 (benim); S1sP için belge 0,010, benim 0,008 (bootstrap tohum farkı, karar aynı). Kural koddaki gibi uygulanmış (`d_qwk>=0.03 & holm<0.05 & min madde>=-0.03 & d_mae<=0.01`).

## 3. Belge iddiaları (seçim sayımları)
Doğrulananlar (S2B, 4023 satır): havuz a+B1 2159, p2 811, a 714, p2+B1 184, a+B1+B5 155; B1 içeren havuzlar %62; B5 %3,9; B2–B4 içeren havuz 0. Son-işlem none %50,4 / cuts %27,0 / spread %22,6. S2P spread %92,8. Model ailesi S2B'de dağınık.
İç J: S2P 0,582 (dış 0,593), S2B −0,004 (belgeyle aynı).

## 4. Ön-kayıt uyumu
- 1-SE kuralı (en iyi J'nin standart hatası, SE = sd/sqrt(8)), J = QWK − λ·MAE, λ ∈ {0, 1, 0,5, 2}, aday listeleri (10 model; ölçeksiz 5; havuz 2/6/2/3), son-işlem sırası none<spread<cuts, spread k ∈ [1,2], cuts için 15 kayıt kuralı, 4 iç kat x 2 tohum: ön-kayıttaki ve koddaki tanımlar aynı. Bağ kırma sırası (havuz, model, son-işlem) kodda uygulanıyor.
- Zaman damgaları: `phase5.py` 18:22, `geom5.py` 18:29, `gpu_ft.py` 18:31, `phase5s.py` 18:52:07, `s12_onkayit.md` 18:52:13; ilk dış çıktı (`s12_out_o`) 19:53, `oof_s12_o` 19:54, `oof_s12_sf` 20:20, `s12_sonuc.md` 20:25. Koda ve ön-kayda dış sonuçtan sonra dokunulmamış görünüyor (dosya zamanı kanıtı; git'e işlenmemiş olduğu için başka kanıt yok).
- Not: aşama A (iç OOF) 18:39:57'de, ön-kayıt ve `phase5s.py`'nin son kaydından ~12 dk önce başladı. Aşama A yalnız iç OOF ürettiği için dış bilgi sızmaz; ama ilk 12 dakikadaki dosyalar kodun daha eski sürümüyle üretilmiş olabilir (doğrulanamaz; 900/225 dosyanın kümesi son aday listesiyle tutarlı).

## 5. G0 (`gpu_ft.py`, `g0_result.json`)
- CORN kaybı standartla uyumlu (kural k, y>k−1 alt kümesinde y>k hedefi); beklenti 1 + Σ kümülatif sigmoid çarpımı doğru. Kayıp, kural başına ortalama yerine toplam eleman sayısına bölünüyor (küçük fark, sorun değil).
- Dış test kaydı yüklenmiyor: yalnız dış-eğitimin (fold_r0≠0) iç katı (273 eğitim, 92 doğrulama); eski test kümesi yok; görüntüler salt okunur `DATA`'dan.
- JSON değerleri belgeyle tutarlı: 97,9 sn; QWK3 0,302 (0,215/0,396/0,296); MAE 0,703; doğrulama eğrisi 0,16–0,34.

## 6. Bulgular (önem sırasıyla) ve belgede düzeltilecek ifadeler
1. **(Orta) S0'a karşı tablo seçici.** Belge yalnız S2B (+0,031) ve S2P (+0,066) için tarihsel S0 (0,527) ile fark veriyor. S1B (0,542, +0,015) ve S2sB (0,534, +0,007) S0'a göre <+0,03; üç "doğrulanmış" etiketten ikisi S0 karşısında geçmezdi. S0 seçim iyimserliği içerdiğinden S0n birincil referans doğru, ama bu bilgi de yazılmalı.
2. **(Orta) İç-dış iyimserlik cümlesi eksik.** "Belirgin ek iyimserlik görünmüyor" S2B için tam doğru değil: iç J −0,004, dış J (QWK−MAE) 0,558−0,589 = −0,031 (fark 0,027). Diğer B kollarında iç J dış J'ye yakın ya da kötümser (S1B iç −0,068/dış −0,052; S2sB −0,050/−0,051).
3. **(Orta) "B kolunda MAE S0n ile aynı kalıyor" S1sB için yanlış** (ΔMAE +0,032, ΔQWK yalnız +0,017). Doğrusu: S1B, S2B, S2sB için aynı.
4. **(Küçük) Model ailesi "dağınık, aile farkı küçük"**: S2sB/S2sP'de OL_tum_C0.03 satırların %65–67'si (2602/4023 ve 2690/4023); ayrıca S12'de aile ablasyonu yok, "aile farkı küçük" pilottan çıkarım. "Kazanç B1'den geliyor" için de nicel destek S1→S2 farkı: S1B→S2B +0,016, S1P→S2P +0,028; kazancın büyük kısmı S1'de zaten (aday seti + son-işlem). Cümle buna göre yumuşatılmalı.
5. **(Küçük) Seçim sayımı yorumu.** 4023 "satır" 45 bağımsız olmayan karardan (3 tekrar x 5 kat x 3 hedef) türüyor, kat büyüklüğüyle ağırlıklı. Örn. S2B'de a+B1 45 kararın 24'ü (%53). Belgeye "45 karar" bilgisi eklenmeli.
6. **(Küçük) Ön-kayıt: MLPmt dışlaması açıklanmamış.** Pilotta MLPmt@a "umut" (+0,021, 9/10) ve OLc@a (+0,029) idi; OLc alındı, MLPmt ne adaylarda ne gerekçede. Buna karşılık pilotta "elendi" etiketli RF_tum/OL_tum_C0.03/RF_secilen/ETg_l2_m0.6/RFg_l5_m0.3 aday listesinde (son-işlem ve bağ kırma gerekçesiyle savunulabilir; belgede yazılmalı). Ayrıca ızgara noktalarının (RFg_l5_m0.3, ETg_l2_m0.6) neden seçildiği yazılmamış. Aday listesi tüm kayıtlar üzerindeki iç-CV pilotlarından seçildi; dış katlar bu anlamda da bağımsız değil (belge genel uyarıyı veriyor, bu mekanizmayı açıkça anmıyor).
7. **(Küçük) G0 ifadeleri.** "Eğitim kaybı 0,58 → 0,19": ilk epoch 0,69 (0,58 ikinci epoch). "Tepe bellek 1,14 GB": 1139 MiB (= 1,11 GiB) ve `max_memory_allocated`, `nvidia-smi`/ayrılmış bellek değil; ≤6 GB kapısı için ayrılmış bellek ya da nvidia-smi ile teyit edilmeli. "CPU'da veri yükleme darboğazı yok" ölçülmüş değil (yükleme süresi JSON'a yazılmadı, yalnız konsola). G0 tek kat/tek tohum, bu nedenle belgedeki "performans kanıtı değil" uyarısı yerinde.
8. **(Bilgi) Holm p alt sınırı.** p = 1/1001 çözünürlük tabanı, Holm 0,008 bir alt sınırdır ("p ≤ 0,008" yazılmalı). "Doğrulanmış" kuralı nokta tahminine (≥ +0,03) dayanıyor; S2sB için GA alt ucu 0,013 (<0,03).

## 7. Testler
`tests.test_diagramo_phase5s`: 5 test OK (1 atlandı: 1-SE, λ ve CORN yardımcıları). Tüm proje unittest/`--quick` (KIDO modülü) bu değişiklik kapsamında çalıştırılmadı.
