# Doğrulama: C2 sıcaklık ölçekleme (2026-12-05)

Sonuç: **GEÇTİ** (tek tur). Bağımsız yeniden hesap (kendi kodu) belgedeki sayılarla birebir uyuştu; 193 test geçti.

Doğrulananlar: ordinal yöntem `cnn.to_proba` (c2) ile aynı, T=1 yeniden üretim farkı 8e-8; medyan sınıfın T ile değişmemesinin gerekçesi doğru (z işareti T>0 ile korunur), bu yüzden MAE/QWK/±1 aynı;
çapraz-uydurmada dış katın T'si yalnız diğer katlardan öğreniliyor, tablolarda tüm-OOF T kullanılmıyor, kat ataması `kat_sube_s42` ile %100 örtüşüyor, test seti okunmuyor;
ECE 0,218 → 0,101, NLL 2,111 → 1,951, Brier 0,862 → 0,808, ±1 kütlesi ECE 0,160 → 0,027, %80 aralık kapsaması 0,669 → 0,835, bant sayıları ve tohum 1/2 sonuçları yeniden üretildi.
Bootstrap GA'ları bağımsız yeniden hesaplanmadı (CSV değerleri makul ve tutarlı).

Bulgular (hepsi düzeltildi): kalıntı aşırı güven küçümsenmişti (0,08–0,24 olarak düzeltildi); "tam doğruluk 0,291" medyan tabanlıydı, argmax doğruluğu 0,289 → 0,280 (notlandı);
%80 kapsamanın "muhafazakâr" okunması ve yüksek bantın "kalibre" denmesi yumuşatıldı; e1s100 ile karşılaştırma cümlesi eklendi; düşük bant metni betimleyici dile çevrildi; `durum.md` bayat "henüz planlanmadı" satırı düzeltildi.
Not: `plan_sicaklik.md` ölçütlerinin "sonuçlardan önce yazıldı" beyanı commit ile doğrulanamaz (yazar beyanı, belgede belirtildi).
