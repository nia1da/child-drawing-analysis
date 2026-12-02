# DiaGraMo: gerçek fotoğraf ön sondası, fizibilite ve protokol taslağı (Faz 2 sonu, 2026-11-30)

Durum: **taslak; uygulanmadı.** Çekim fiziksel emek ister ve K3 kapsamında kullanıcı onayı gerekir. Bu belge sondanın neyi ölçebileceğini, neyi ölçemeyeceğini, gereksinimleri ve Faz 2 bulgularının sondayı nasıl şekillendirdiğini yazar.

## 1. Amaç ve sınır
- **Ölçülecek:** (a) aynı yazının render'ı ile fotoğrafı arasında özellik kararlılığı (özellik başına Spearman / ICC), (b) model tahminlerinin render ile fotoğraf arasında uyumu (QWK, within-one). 
- **Ölçülemeyecek:** fotoğraftan tahminin uzman puanına doğruluğu (fotoğraflanan sayfaların yeni uzman puanı yok; HLS etiketleri render edilen kayda ait). Bu yüzden sonuç "aktarım doğruluğu" değil **"render → fotoğraf tutarlılığı"** olarak raporlanır. Gerçek doğruluk için etiketli gerçek fotoğraf gerekir (kapsam dışı).

## 2. Faz 2 bulgularının sondaya etkisi
Faz 2 simülasyonu (gerçek fotoğraf yerine geçmez) şunu gösterdi: **genel dönme (2,5°) tek başına QWK'yi 0,50 → 0,15–0,20'ye düşürüyor; dönme düzeltmesi ("deskew") bunu 0,37–0,45'e geri getiriyor.** Gürültü/bulanıklık ve çözünürlük kaybı çok daha az zarar veriyor (artırmalı modellerde 0,43–0,47). Bu yüzden sondanın **birincil sorusu geometri düzeltmesi**: sayfa köşe işaretleri ile homografi (perspektif + dönme) düzeltmesi, sonra binarizasyon. Çekimde bilerek eğik/açılı örnekler de alınmalı.

## 3. Örnek ve materyal
- **Kayıtlar:** geliştirme kümesinden (train+val) 30 kayıt; sabit seed ile, görev ailesi (dikte/kopya), üç HLS maddesinin dağılımı ve okul çeşitliliğine göre tabakalı. Test çocukları kullanılmaz. Kayıt listesi `data/handwriting/diagramo_dev/` altında (git dışı).
- **Basım:** render (özgün kalınlık/çözünürlük) A3 yatay sayfada 1:1 (yazı genişliği ortancası 299 mm, en büyük 342 mm: A4'e 1:1 sığmaz; A4 kullanılacaksa bilinen küçültme oranı kaydedilir ve ölçekli özellikler oranla düzeltilir). Her sayfaya **dört köşe işareti ve 100 mm ölçek çubuğu** basılır (rektifikasyon ve piksel/mm tahmini için). Kimlik/okul bilgisi sayfaya basılmaz (yalnız anonim kod).
- **Kayıt koşulları (her sayfa için 4 çekim):** (1) dik, iyi ışık; (2) ≈ 10–20° eğik açı; (3) zayıf/düzensiz ışık; (4) düşük çözünürlük (telefon "düşük" mod ya da küçültme). İki farklı kalem değil, aynı basılı sayfa.
- **Toplam:** 30 sayfa x 4 koşul = 120 fotoğraf. Dikte/kopya x 15.

## 4. İşleme hattı (sondada denenecek; kod henüz yok)
Köşe işaretlerinden homografi → düzeltilmiş sayfa → gri → yerel eşikleme + temizleme → dönme düzeltmesi (`geom2.deskew`) → v2 özellikleri (ölçeksiz alt küme birincil; ölçekli özellikler ölçek çubuğundan hesaplanan piksel/mm ile). Hat, render ↔ fotoğraf farkının kaynağını ayrıştırmak için her adımda ara çıktı saklar.

## 5. Ölçütler ve karar kuralları (önceden)
- Özellik kararlılığı: 23 ölçeksiz özellik için render ↔ dik fotoğraf Spearman; ≥ 0,9 olan özellik sayısı ve medyan ρ. Hedef: Faz 2'de simüle edilen foto benzeri (u1/u4) değerlere yakınlık (medyan ρ ≈ 0,9) ve eğik koşulda belirgin düşmeme.
- Tahmin uyumu: render tahmini ile fotoğraf tahmini arasında QWK ve within-one (P4 ölçeksiz birincil yol; P3 ölçekli yol karşılaştırma). Sonuç iki sınıfa ayrılır: (i) QWK ≥ 0,7 ve within-one ≥ 0,9 → "tutarlı"; (ii) aksi hâlde hangi koşulda ve hangi özellikte bozulduğu raporlanır.
- 30 sayfa ile özellik başına ρ'nun %95 GA'sı yaklaşık ±0,15 (0,9 civarında ±0,06); ince farklar ayırt edilemez, yalnız büyük sapmalar. Faz 1'de A'nın QWK GA'sı ±0,08 olduğundan tahmin uyumu için ΔQWK ≥ 0,1'den küçük farklar yorumlanmaz.

## 6. Gizlilik ve etik
Basılan ve fotoğraflanan yazılar gerçek çocuklara ait: **yalnız yerel**; fotoğraflar telefon bulut yedeklemesine (Google Fotoğraflar vb.) gitmemeli (çekimden önce yedeklemeyi kapatın ya da çekimi yedeksiz cihazda yapın); Drive, Colab, GitHub'a yüklenmez; `data/` git dışı; basılı kâğıtlar çalışma sonunda imha edilir. CC BY 4.0 veri setinin kullanımı için atıf gerekir (`docs/el_yazisi_diagramo_eda.md`).

## 7. Kullanıcıdan gereken
1. Onay ve basım/çekim imkânı (A3 yazıcı ya da küçültme oranı kararı).
2. Çekim cihazı ve bulut yedeklemenin kapalı olduğunun teyidi.
3. (İsteğe bağlı) ikinci cihazla çapraz çekim.
