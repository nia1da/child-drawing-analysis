# DiaGraMo el yazısı, Faz 4 hazırlığı: gerçek fotoğraf sondası (ön-kayıt, 2026-12-02)

> **ASKIYA ALINDI (2026-12-02, kullanıcı kararı).** Birincil hedef HLS tahmin performansını en üste çıkarmak (bkz. `docs/plan_diagramo_faz5.md`). Fotoğraf dayanıklılığı, ölçek bağımsızlığı ve uygulama entegrasyonu sonraki aşamaya ertelendi. Bu belge ve `sheet.py`, `photo.py` korunuyor; hiçbir fotoğraf çekilmedi, hiçbir Faz 4 ölçümü koşulmadı. Aşağıdaki plan (120 fotoğraflık deney) da iptal edildi; sonraki aşamada yalnız kontrollü yükleme + otomatik ön işleme (kalite denetimi, red, perspektif/dönme, arka plan temizliği, sentetik bozulmalarda aday karşılaştırması) ve küçük işlevsellik kontrolü yeniden değerlendirilecek. **Gerçek fotoğraflarda model başarısı doğrulanmamıştır.**


Durum: **hazırlık**. Fotoğraf çekilmedi; nihai model seçilmedi. Bu belge ölçümlerden ÖNCE yazıldı. Kapsam: yalnız el yazısı (DiaGraMo) modülü.
Bağlayıcı kurallar: eski test kümesi kapalı; GPU yok; ana veri salt okunur; commit/push yok; gerçek çocuk verisi yalnız yerel; distilasyon planda **yok** (kullanıcı kararı, 2026-12-02).

## 1. Adaylar ve roller
| rol | aday | özet |
|---|---|---|
| karşılaştırma tabanı | **P0** | Faz 1 A_fixed: v1 özellikleri, artırma yok |
| aday | **P2a** | v2 özellikleri (ölçekli + ölçeksiz) + 5 yerel yoğunluk özelliği, artırma yok |
| aday | **P4a** | v2 ölçeksiz 23 özellik + 5 yerel yoğunluk, render artırma |
| aday | **F4E** | P4 özellikleri + dondurulmuş ResNet18 gömmesi (PCA16), erken füzyon, render artırma |
| referans | P2, P4 | Faz 2/3 yolları (gerektiğinde) |
Hiçbiri "nihai" değildir; **seçim, gerçek fotoğraf sonuçlarından sonra ve kullanıcı onayıyla** yapılır. Tüm adaylar aynı fotoğraf maskesinden (aynı ön işleme) beslenir; eğitim dağılımı Faz 3 ile aynıdır, yalnız sonda kayıtlarının çocukları eğitimden çıkarılır (§6).

## 2. P4a fiziksel ölçek ve kalınlık bağımsızlığı (fotoğraftan ÖNCE, tablet renderları üzerinde)
Soru: P4a'nın girdileri, yazının fiziksel boyutuna (piksel/mm) ve kalem kalınlığına bağlı mı? **Yerel yoğunluk özellikleri** (kalem yarıçapının 8 katı pencere) ve 23 ölçeksiz özellik sınanır.
Deney (`phase4 p4a_check`, geliştirme kümesinden sabit tohumla 90 kayıt, CPU):
- **Kalınlık:** `line_px` ∈ {1, 2, 4, 5, 7} (ppu 4; referans 3 = 0,75 mm). Eğitim artırması 2–5'i içerir; 1 ve 7 **dışa uzanım**.
- **Kör ölçek** (algoritma ölçeği bilmiyor, ppu = 4 varsayılır): maske s ∈ {0,5; 0,7; 1,4; 2,0} ile yeniden boyutlanır. Orta: 0,7 ve 1,4; uç: 0,5 ve 2,0. Eğitim artırması ppu 3–5 (0,75–1,25x) içerir.
- Karşılaştırılan yollar: P2, P2a, P4, P4a (aynı eğitim, tüm geliştirme kümesi; ölçülen şey **değişmezlik**, doğruluk değil, bu yüzden örneklem içi eğitim sorun değil).
Ölçüler: (i) özellik başına özgün ↔ varyant Spearman ve medyan oran; (ii) tahmin değişmezliği: özgün tahminle varyant tahmini arasında QWK (üç hedef ortalaması, yuvarlanmış 1–5) ve ortalama |Δ| (sürekli).
**Hipotez HS1 ("P4a ölçek ve kalınlıktan bağımsız")**: kalınlık 2, 4, 5 ve ölçek 0,7 ile 1,4 koşullarının hepsinde değişmezlik QWK ≥ 0,80 ve ort. |Δ| ≤ 0,25. Sağlanmazsa bağımsızlık iddia edilmez; hangi koşulda bozulduğu raporlanır. Dışa uzanım ve uç ölçekler **ayrı raporlanır**, kriter dışıdır.
Ek: beş yerel yoğunluk özelliği için ρ ≥ 0,90 ve |medyan oran − 1| ≤ 0,10 (özellik düzeyi).

## 3. Dönme düzeltmesi ve doğal yazı eğimi
Temel gözlem: görüntü düzleminde **kamera dönmesi ile yazarın doğal satır eğimi ayırt edilemez** (profil tabanlı düzeltme ikisini de siler). Sondada kâğıt çerçevesi (işaretler) referans alınır.
Üç geometri modu aynı fotoğraflarda karşılaştırılır (`photo.py`): **A** işaret homografisi (profil düzeltmesi YOK) · **B** A + profil dönme düzeltmesi (m1) · **C** yalnız işaret kutusuna ölçekleme + m1 (dönme/perspektif düzeltilmez; kâğıt çerçevesi bilinmeyen yola yakın).
Doğal eğim denetimleri (önceden):
- **N1 (geliştirme verisi, fotoğrafsız):** 447 kayıtta özgün ile m1 sonrası `slope_med_deg`, `slope_abs_med_deg` farkı ve m1 açısı ile doğal eğim ilişkisi (Faz 3 tabloları).
- **N2 (sonda):** her fotoğraf için `slope_med_deg` ve `slope_abs_med_deg`'in render referansından sapması, mod ve koşul bazında. Ölçüt: A modunda dik çekimde medyan |Δ slope_med_deg| ≤ 0,5°; B'nin A'dan daha fazla sapması "profil düzeltmesi doğal eğimi bozuyor" kanıtı sayılır.
- **N3 (sonda):** sondada bilerek doğal eğimi yüksek iki sayfa (örneklemde en büyük |slope_med_deg|) bulunur; B/C modunda bu sayfaların eğim özelliği ve tahminleri ayrıca raporlanır.
- Çıkarım kuralı: işaretsiz gerçek (dağıtım) fotoğrafında kâğıt kenarı/çizgi gibi bir referans olmadan profil düzeltmesi tek seçenektir; N2/N3'te B/C zarar gösterirse bu bir **dağıtım riski** olarak raporlanır (çözüm bu fazda değil).

## 4. Pilot (önce) ve kapsamlı deney (pilot geçerse)
**Pilot:** 6 sayfa (3 kopya + 3 dikte; en yüksek |doğal eğim| iki sayfa dahil) x 4 koşul = **24 fotoğraf**. Amaç teknik fizibilite (işaret bulma, rektifikasyon, ölçek, maske); adaylar sıralanmaz. Kapılar (hepsi önceden):
- **G1** işaret bulma ≥ 22/24.
- **G2** kontrol noktası sapması (homografiye girmeyen noktalar): medyan ≤ 0,5 mm, en büyük ≤ 1,5 mm (A modu).
- **G3** ölçek çubuğu hatası: medyan |hata| ≤ %1,5.
- **G4** maske F1 (render referansına göre, 2 px toleranslı): medyan ≥ 0,85 (c1), ≥ 0,75 (c2, c3), ≥ 0,60 (c4).
- **G5** felaket denetimi: aynı sayfa için render ve foto tahminleri arasında herhangi bir hedefte ≥ 3 düzey fark olan (aday x fotoğraf) payı ≤ %10.
- **G6** N2 ölçütü (A modu, dik çekim).
Hepsi sağlanırsa **30 sayfa x 4 koşul = 120 fotoğraf**. Sağlanmazsa pilot protokolü düzeltilip (ör. kalem kalınlığı, ışık, mesafe) yinelenir; düzeltme gerekçesiyle kaydedilir.
**Kapsamlı deney (30 x 4):** tüm adaylar, üç mod, aynı fotoğraflar. Ölçüler (aday x koşul x mod): render↔foto tahmin uyumu (QWK, ±1 içinde oran, MAE, Spearman; sayfa kümeli bootstrap GA, 1000 çekim); özellik kararlılığı (23 ölçeksiz özellik için Spearman); maske F1; kör ölçek (0,7 ve 1,4) altında tahmin değişimi. Ek (açıklayıcı): render ve foto tahminlerinin uzman etiketine QWK'si; **doğruluk iddiası değildir** (n = 30, etiketler render edilen kayda ait).
Karar kuralı (aday sıralamasını belirlemez, "kullanılabilirlik" sınıflar): uyum QWK ≥ 0,70 ve ±1 içinde ≥ %90 → "tutarlı" (c1–c3 için); aksi hâlde nerede bozulduğu raporlanır. Adaylar arası fark ΔQWK < 0,10 ise yorumlanmaz (30 sayfada GA geniş). Nihai model seçimi bu sonuçlar ve kullanıcı onayı sonrası.

## 5. Veri kullanım izni (kontrol sonucu)
- Veri seti **CC BY 4.0** (Zenodo DOI 10.5281/zenodo.18299326, v2): paylaşım ve **uyarlama** serbest, atıf zorunlu. Kayıtların bir kopyasını basmak ve fotoğraflamak "uyarlama/işleme" kapsamındadır; lisans yeniden üretimi (basım) kısıtlamaz.
- Kısıt kaynağı lisans değil, **etik/gizlilik**: katılımcılar çocuk; etik kurul PSU-752/Brno/2020. Basılan sayfalarda kimlik/okul/kod yok (yalnız anonim sayfa kodu); kodlu manifest yalnız yerelde.
- Proje kararı: ham/türetilmiş veri yalnız yerel (Drive/Colab/GitHub'a yok); telefon bulut yedeği kapalı; basılı kâğıtlar çalışma sonunda imha.
- **Doğrulanmayan:** veri setinin etik onayının basılı yeniden üretimi ayrıca kapsayıp kapsamadığı README'den okunamıyor. Lisans izin veriyor; kurumsal (okul/etik kurul) yorum için **kullanıcı onayı** gerekir (talimat belgesinde onay kutusu).

## 6. Metodolojik sınırlamalar (önceden)
1. **Basılı render fotoğrafı ≠ doğal kâğıt yazısı.** Mürekkep (siyah lazer baskı) tablet izini 0,75 mm sabit kalınlıkta, basınçsız, pürüzsüz ve kâğıda gömülü olmadan çoğaltır; gerçek kalem kalınlık/basınç değişimi, kâğıt dokusu, satır çizgileri, silinti/kazıma, kalem rengi, parmak gölgesi ve el yazısı üzerindeki doğal kâğıt kenarı yoktur. Sonda yalnızca **geometri düzeltme + eşikleme + özellik hattının fotoğraf bozulmalarına dayanıklılığını** ölçer; "gerçek el yazısı fotoğrafında doğruluk" ölçmez.
2. Etiketli gerçek fotoğraf yok: tahmin uyumu (render↔foto) doğruluk değildir.
3. 30 sayfa/120 fotoğraf: GA geniş; ince farklar yorumlanmaz. Çoklu karşılaştırma düzeltmesi yok (aday x mod x koşul).
4. Fotoğraflar tek çekim kişi/cihaz ile; cihaz çeşitliliği yok (isteğe bağlı ikinci cihaz).
5. İşaretli sayfa dağıtımda yok: A modu üst sınırdır; işaretsiz yol için B/C/ölçek-kör sonuçları daha gerçekçidir.
6. Sentetik simülatör (`photo.simulate_photo`) yalnız kod denemesi; sonuçları kanıt sayılmaz.
7. Sonda kayıtlarının çocukları (30 sayfa) eğitimden çıkarılır; aynı okuldan başka çocuklar eğitimde kalır (okul kümelemesi tam ayrılmaz, uyum ölçümü için kabul).
8. Peer referans tabloları değişmedi: "bu veri setindeki yazılar" referansı; yaş/sınıf normu ya da klinik değerlendirme değil.

## 7. Dosyalar (hepsi git dışı yerel, `data/handwriting/diagramo_dev/phase4/`)
`manifest.csv` (kod ↔ kayıt eşlemesi; **paylaşılmaz**), `print/` (A3 ve A4 PDF; pilot ve tam), `photos/` (kullanıcının çektikleri), `ink/` (maske görselleri), sonuç tabloları. Kullanıcıya verilen ayrı belge: `docs/foto_sonda_kullanici_talimatlari.md` (fiziksel işlemler).
