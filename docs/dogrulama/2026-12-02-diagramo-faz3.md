# DiaGraMo Faz 3 doğrulama (dogrulayici, 2026-12-02)

Sonuç: **şüpheli (hafif); kritik bulgu yok.** Eski test kümesi, DATA'ya yazma, GPU ve sızıntı denetimleri temiz; belgedeki sayılar OOF'larla birebir uyuşuyor (H0: P2/P4 ↔ Faz 2 maks fark 3e-15). 180 test OK.

## Metodolojik bulgular ve düzeltmeler
1. D1 "sağlandı" etiketi: kestirilen açı hep 0 → ΔQWK = 0 zorunlu; belgede "sınanamadı (ölçüt trivial)" olarak düzeltildi; eğim özelliği değişimi raporu anlamsız olduğundan yapılmadı (not edildi).
2. P2c boş karşılaştırma (`orig_m1` ≈ özgün): "tutarlı eğitim gerekmiyor" çıkarımı geri alındı.
3. F4E dayanıklılık söylemi seçiciydi: ham u2'de üstün (0,263 ↔ 0,109) ama düzeltmeyle avantaj kayboluyor; u4'te F4E 0,276 ↔ P4 0,428; belgeye eklendi.
4. Izgara-hizalı açı iyimserliği ve 0° için ayrı bozulma kontrolünün olmaması: sınırlamalara eklendi.
5. Boru hatları arası satır kümesi eşitliği assert'i `variant_frames`'e eklendi (şu an tüm kümeler eşit).
6. F modelleri dönme gruplarında yok (belgede sınırlama olarak vardı).
7. Nedensellik atıfları (P4 düzeltmeler zayıflığı) ve P2a − P2 sınır geçişi yumuşatıldı.

## Küçük bulgular (uygulandı)
"Maliyetsiz" → "küçük kayıpla"; `comps_per_line` "güvenli" → bayrağı geçmedi; HD1 düzeltmeler maddesinde belirsiz ve tavan düşük tahmin edilmiş olabilir; `dyn_retrace_share` tanımı kaba; mod payı aralığı düzeltildi; ölü kod temizlendi. Açık: `run()`/rapor için sentetik sızıntı testi yok (öneri).
