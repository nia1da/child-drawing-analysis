# El yazısı analiz raporu (ornek-7) (DiaGraMo üzerinde geliştirilmiş deneysel sistem)

Görüntü: `ornek-7` · görev: kopya · boyut: 700x408 px · ölçek: ölçek bilinmiyor · ön işleme: eşik128 (iki seviyeli görüntü; eğitim render'ıyla aynı)
Kalite durumu: **tahmin_yok**

- ⛔ Fiziksel ölçek (px/tb) bilinmiyor: ölçüm ve model tahmini üretilmedi. Görüntü DiaGraMo tablet render'ı (1393x813) değilse `--ppu` verilmelidir.

## 1. Genel değerlendirme (betimleyici)

Ölçek bilgisi olmadığı için bu görüntüde ölçüm ve HLS tahmini üretilmedi.

## 3. HLS model tahminleri (**uzman değerlendirmesi değildir**)

Bu görüntü için tahmin üretilmedi (bkz. kalite kapıları).

## 4. Dikkat çeken özellikler ve uzmanın inceleyebileceği noktalar

- Dikkat çeken ölçüm ya da tahmin yok.

## 5. Sınırlamalar

- Bu rapor DiaGraMo (Çekçe, tablet, 3.–4. sınıf; geliştirme verisinde 8,2–11,9 yaş) verisi üzerinde geliştirilmiş **deneysel** bir sistemin çıktısıdır; **gerçek el yazısı fotoğraflarında ve başka veri kümelerinde doğrulanmamıştır**.
- HLS tahminleri **uzman değerlendirmesi değildir**; insan derecelendirici puanlarını (1–5) taklit etmeye çalışan bir modelin çıktısıdır. Tanı, disgrafi sınıflaması, gelişim değerlendirmesi, okunabilirlik yargısı ya da risk skoru içermez.
- Modelin dış-CV başarısı orta düzeydedir (QWK ≈ 0,5–0,6) ve tek bir yazı için hata beklenir; tahmin sınıfı için verilen dağılım yalnız geliştirme verisindeki betimleyici bir göstergedir, güven yüzdesi değildir.
- Sonuçlar tablet render'ına aittir (kağıt, kalem, lekeler ve kamera etkileri yok). Fotoğraf ya da tarama girdisinde ölçüm ve tahmin doğruluğu bilinmiyor.
- Referans yüzdelikleri DiaGraMo geliştirme örneğinden (≈ 227 çocuk, 28 okul) hesaplanır; **yaş normu ya da sağlıklı akran normu değildir** ve popülasyonu temsil ettiği doğrulanmamıştır.
- 'tb' (tablet birimi): veri seti README'si birim belirtmiyor (muhtemelen mm; doğrulanmadı). Mutlak boyutlar yalnız ölçek bilindiğinde ve DiaGraMo ile aynı birimde yorumlanabilir.
- Katkıda bulunan özellikler modelin o özelliğe duyarlılığını gösterir; nedensel açıklama değildir. İşaretli ölçümler uzmanın bakacağı yerlerdir, hata ya da bozukluk işareti değildir.
- Derecelendiricilerin sayısı, kimliği ve güvenirliği veri setinde belirtilmemiştir; etiket gürültüsü bilinmiyor.

> Seçim ölçütü: ölçek bilinmeyen yeniden boyutlandırılmış görüntü (tahmin üretilmemeli). Geliştirme kümesinden; model bu kayıt üzerinde eğitildi: bağımsız test performansı değildir.
