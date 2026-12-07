# Denetleyici raporu ve işlenen düzeltmeler (2026-12-07)

Denetleyici (`denetleyici` alt ajanı, yalnız okuma) hükmü: **ŞÜPHELİ (düzeltilebilir)**. Sayılar kaynaklarla uyumlu; kompozisyon pilotu dürüst sunulmuş; yapılmamış işler sonuç gibi sunulmamış. Bulgular ve yapılanlar:

| # | Bulgu | Yapılan |
|---|---|---|
| 1 | "Her sayı paper_facts'e bağlı" iddiası yanlıştı (seviye karışma oranı, seviye içi Spearman, ±2, permütasyon önemi, 3 seed topluluğu, tutarlılık, hata türleri bağlı değildi) | Cümle "çoğu sayı" olarak yumuşatıldı; eksik olgular `build_facts.py`'ye eklendi (yeniden hesaplanabilenler `recomputed`, diğerleri `documented`) |
| 2 | 6.8: "kural A her VLM'den iyi" aşırı iddia (GA yok) | "Sayısal olarak yüksek; GA hesaplanmadı, n = 15" |
| 3 | Özet/sonuç: ham girdi tarama izlerini de içerir; adil karşılaştırma iz-nötr CNN ↔ ordinal HGB | 7. bölüme iz-nötr satırı (−0,363; −0,442…−0,291), özet ve sonuç metni düzeltildi |
| 4 | 6.6: "trace features carry scanning-batch information" nedensel okuma | "consistent with …; hypothesis, not tested causally" |
| 5 | 6.4: Gauss yumuşatmanın benimsenmeme gerekçesi kaynakla uyumsuz | Kalibrasyonun ön kayıtlı ölçüt olmadığı yazıldı |
| 6 | 5.4: "tüm adaylar" B aşamasındaki klasik varyantları saymıyordu | "sekiz klasik model varyantı" eklendi |
| 7 | Özet: "barely improve" 6.1 ile çelişiyor | "modestly improve (ΔMAE −0,19; GA 0'ı dışlıyor)" |
| 8 | Kompozisyon pilotuna orantısız ağırlık riski | Katkılar bölümünde birincil katkının sınıf düzeyi, pilotun ikincil/keşifsel olduğu belirtildi (bölüm yapısı korundu: kullanıcı kapsamı istedi) |
| 9 | [9] "V" işareti, açıklamasıyla çelişiyordu | "Partially verified" |
| 10 | [15] Tebyan yalnız arama özetinden; "ages 4–11" iddiası doğrulanmamış | Cümle ve referans makaleden çıkarıldı |
| 11 | [1] "79,03%" doğrulama notu | Referans notuna "dergi kaydından alındı, tam metin okunmadı" yazıldı |
| 12 | İkinci anotatör protokolden sapma olarak yazılmamıştı; anotatör uzmanlığı | 5.6'ya sapma ve "klinik uzmanlık varsayılmaz" eklendi |
| 13 | Okul/şube örtüşmesi: "farklı okullarda" ayrıntısı dayanaksız; okul örtüşmesi %100 | Dayanak (`plan_sinif_duzeyi.md` §1) ve "train–test okul örtüşmesi %100" eklendi |
| 14 | "One locality" doğrulanmadı | "unverified … no geographic claim" |
| 15 | Fig. 6 "pre-registered" etiketi | "pre-specified (author-defined)" |
| 16 | Fig. 7 OOF ve test aynı panelde, eksen 0,5'ten | OOF ve test ayrı paneller, eksen 0'dan, test için gözlenen ±1 çizgisi |
| 17 | Fig. 8 güven aralığı yok | Halüsinasyon ve recall için %95 GA çubukları; şema için "no CI" notu |
| 18 | Fig. 3 D1a'yı benimsenmiş gösteriyor | Başlığa "D1a not adopted" |
| 19 | `sinif_duzeyi_sicaklik.md` seed 1/2 T sırası ters | Kaynak belge düzeltildi (1,65 ve 1,62) |
| 20 | İlgili çalışma ince (DAP/Goodenough–Harris, shortcut learning literatürü yok) | **Yapılmadı**: doğrulanmamış kaynak eklenmedi; sınırlama olarak kalır |

Açık kalan: ilgili çalışma bölümü ince (madde 20); [1] ve [15] dışındaki kaynaklar için doğrulama yalnız web arama kaydı düzeyindedir (tam metinler okunmadı); e2 ΔMAE kaynak belgede +0,035, CSV'de +0,034 (yuvarlama; makale CSV'yi izler).
