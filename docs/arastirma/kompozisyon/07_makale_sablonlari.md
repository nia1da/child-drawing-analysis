# 07. Makale tablo ve hata analizi şablonları

**Boş şablonlar.** Hücreler yalnız anotasyon ve ilgili koşu tamamlanınca doldurulur; "–" = henüz ölçülmedi. Pilot n küçük: oranlar için Wilson aralığı ya da "betimsel, GA yok" notu; literatür sayıları bu tablolara girmez.

## T1. Hesaplama ve çıktı güvenilirliği (anotasyon gerektirmez; dolu değerler `05_sonuclar.md` §1'de, makale tablosuna oradan aktarılır)
| Yaklaşım | Model | Nicemleme | Şema uyumu | Tepe VRAM (GB) | Süre medyan (sn) | Yükleme (sn) |
|---|---|---|---|---|---|---|

## T2. Ortak alanlarda karşılaştırma (anotasyon sonrası; dev 15, sonra eval 35)
| Alan / metrik | A (kural) | B1 | B2 | C |
|---|---|---|---|---|
| Renk Jaccard (insan listesi) | – | – | – | – |
| Dolu bölge Jaccard (insan) | – | – | – | – |
| Dolu bölge Jaccard (ölçüm) | – | – | – | – |
Semantik alanlar (nesne/figür/sahne/eylem) A için "tanımsız".

## T3. Nesne düzeyi (yalnız B/C; yalnız `kesin` referans öğeler)
| Metrik | B1 | B2 | C |
|---|---|---|---|
| Precision / Recall / F1 | – | – | – |
| Halüsinasyon oranı (model nesnesi, referansta kesin yok) | – | – | – |
| Atlama oranı | – | – | – |
| `belirsiz` referans: bulundu / bulunamadı (nötr) | – | – | – |
| Kaçınma: isabetli / gereksiz | – | – | – |
| Yerleşim doğruluğu (tam / ±1 hücre) | – | – | – |

## T4. Hibrit katkı (C − B2, aynı model, aynı çizimler)
| Ölçüt | Fark | Çizim bazlı bootstrap %95 GA | Yorum |
|---|---|---|---|
| Renk Jaccard | – | – | GA 0'ı dışlamıyorsa "kanıtlanamadı" |
| Yerleşim doğruluğu | – | – | |
| Nesne F1 | – | – | beklenti (H2): fark yok |
| Ölçümle çelişen beyan (post-hoc işaret) sayısı | – | – | |

## E1. Hata analizi şablonu (her yanlış pozitif / negatif için bir satır; kimlik yok, yalnız kategori)
| Hata türü | Sayı | Sınıf düzeyi dağılımı | Karmaşıklık terzili | Örnek açıklaması (kimliksiz) |
|---|---|---|---|---|
| Halüsinasyon: kategori | – | | | |
| Halüsinasyon: renk | – | | | |
| Atlama: küçük/soluk öğe | – | | | |
| Atlama: soyut/şematik figür | – | | | |
| Yerleşim hatası (komşu / uzak hücre) | – | | | |
| Şema ihlali türü (renk>4, alan adı, enum, zorunlu alan, JSON yok) | – | | | |
| Gereksiz kaçınma | – | | | |

Not: örnek bazlı satırlar yerelde kalır; makaleye yalnız toplu sayılar ve kimliksiz betimler girer.
