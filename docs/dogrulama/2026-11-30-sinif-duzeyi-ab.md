# Doğrulama: sınıf düzeyi tahmini, Aşama A ve B (2026-11-30)

Sonuç: **GEÇTİ** (dogrulayici). Kapsam: `src/grade/`, `tests/test_grade_level.py`, `docs/sinif_duzeyi_ab.md`, `data/ciktilar/sinif_duzeyi/`.

1. Test sızıntısı: yok. `load_pool` yalnız train + val alır (assert var); `src/grade/` test görseli/etiketi okumaz; `ozellikler.csv` ve `folds.csv` 9 228 satır, test dosyası 0.
2. Model girdisi yalnız `MEASURES` (26); `assert_features` dosya/sınıf/okul/şube/öğrenci/görev/cinsiyet/eğitim/bölme ve `artifact_*` sütunlarını reddeder; `artifact_*` yalnız sondalarda.
3. `folds.csv`: sha256 `aa71e2aa2f3bd99b8bda0ef7b6ff58129c74aa17e824dcd0c76e03fe0add832f` eşleşti; 9 kat sütununda grup birden fazla katta yok; sınıf/şube/okul/öğrenci dosya adından yeniden türetilince aynı.
4. Belgedeki sayılar OOF dosyalarından bağımsız yeniden hesaplandı ve uyuştu (birincil tablo, hep-medyan, seviyeyi bilen medyan 0,825/0,816/0,857, tohum duyarlılığı, protokol tablosu, seviye içi Spearman, A3 ve okul sondası, resmi train→val). B3 ve permütasyon yalnız CSV'den okundu, yeniden çalıştırılmadı. `grade_experiments.csv` 48 satır, tekrar yok.
5. Ön işleme sızıntısı yok: imputer ve scaler yalnız eğitim katında `fit`; taban çizgileri eğitim katı etiketinden.
6. Bootstrap: birim şube, eşleştirilmiş, B = 1000, seed 42; bağımsız uygulama aynı GA'yı verdi.
7. Yazma: yalnız worktree (`docs/`, `src/grade/`, `tests/`, `data/` git dışı); mevcut `src/*.py` değişmedi; ana repoda `git status` boş; Drive'da 2026-11-11'den yeni dosya yok, `.pt` ve `deneyler.csv` değişmedi.
8. Tüm testler: 178 test OK.

Küçük notlar: hep-mod QWK −0,105 (belgede −0,11, yuvarlama); köşe taraması "yazı yok" kanıtı değil (belgede sınırlama olarak yazılı).
