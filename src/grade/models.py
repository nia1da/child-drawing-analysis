"""B2: klasik modeller (sklearn). Hiperparametreler sabit, ayarlanmaz (seçim yanlılığı olmasın).

Girdi yalnız FEATURES (ölçümler). Dosya adı, okul/şube, öğrenci, görev, cinsiyet sütunları girdi olamaz
(`assert_features`). Her model: fit_predict(Xtr, ytr, Xte, seed) -> {"proba": (n,8) ya da None, "pred": median/yuvarlama,
"pred_argmax": ...}.
"""
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from .features import FEATURES
from .metrics import K, argmax_class, median_class

FORBIDDEN = {"dosya", "sinif", "okul", "sube", "ogrenci", "duygu", "cinsiyet", "egitim", "split", "bolum"}
LOG_FEATURES = {"cizgi_uzunlugu", "bilesen_sayisi", "kenar_yogunlugu", "kenar_yogunlugu_cizim"}
HGB = dict(max_iter=150, learning_rate=0.06, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0)


def assert_features(cols):
    bad = set(cols) & FORBIDDEN
    if bad or any(c.startswith("artifact_") for c in cols):
        raise AssertionError(f"Yasaklı model girdisi: {sorted(bad)}")


def _log_columns(cols):
    return [i for i, c in enumerate(cols) if c in LOG_FEATURES]


def _linear_prep(cols):
    idx = _log_columns(cols)

    def log_some(x):
        x = np.array(x, dtype=float, copy=True)
        x[:, idx] = np.log1p(np.clip(x[:, idx], 0, None))
        return x
    # sicak_ton_payi renksiz çizimde tanımsız (NaN): medyanla doldurulur, eksiklik göstergesi eklenir (ağaçlar NaN'ı kendisi işler)
    return make_pipeline(FunctionTransformer(log_some), SimpleImputer(strategy="median", add_indicator=True), StandardScaler())


def _full_proba(model, X):
    """Eğitimde bulunmayan sınıf (çok küçük kat) varsa sütunu 0 ile doldur."""
    p = model.predict_proba(X)
    out = np.zeros((len(X), K))
    out[:, model.classes_ - 1] = p
    return out


def _from_proba(proba):
    return {"proba": proba, "pred": median_class(proba), "pred_argmax": argmax_class(proba)}


def _from_score(score):
    pred = np.clip(np.rint(score), 1, K).astype(int)
    return {"proba": None, "score": score, "pred": pred, "pred_argmax": pred}


def _ordinal_predict(models, consts, X):
    gt = np.ones((len(X), K + 1))  # gt[:, k] = P(y > k); gt[:, 0] = 1, gt[:, 8] = 0
    gt[:, K] = 0
    for k in range(1, K):
        gt[:, k] = consts[k] if k in consts else models[k](X)
    gt = np.minimum.accumulate(gt, axis=1)  # monotonluk
    return _from_proba(gt[:, :-1] - gt[:, 1:])


def fit(name, Xtr, ytr, seed=0, cols=None):
    """Eğitir, `predict(X) -> sonuç sözlüğü` döndürür (permütasyon önemi için yeniden eğitimsiz tahmin)."""
    cols = cols or FEATURES
    assert_features(cols)
    if name == "lojistik":  # 8 sınıf (çok terimli) lojistik regresyon
        prep = _linear_prep(cols)
        m = LogisticRegression(max_iter=2000, C=1.0).fit(prep.fit_transform(Xtr), ytr)
        return lambda X: _from_proba(_full_proba(m, prep.transform(X)))
    if name == "hgb_sinif":  # gradyan artırmalı ağaç, 8 sınıf
        m = HistGradientBoostingClassifier(random_state=seed, **HGB).fit(Xtr, ytr)
        return lambda X: _from_proba(_full_proba(m, X))
    if name == "hgb_regresyon":  # regresyon + yuvarlama
        m = HistGradientBoostingRegressor(random_state=seed, **HGB).fit(Xtr, ytr)
        return lambda X: _from_score(m.predict(X))
    if name == "ridge_regresyon":
        prep = _linear_prep(cols)
        m = Ridge(alpha=1.0).fit(prep.fit_transform(Xtr), ytr)
        return lambda X: _from_score(m.predict(prep.transform(X)))
    if name in ("ordinal_lojistik", "ordinal_hgb"):  # kümülatif: P(y > k), k = 1..7, 7 bağımsız ikili model
        prep = _linear_prep(cols) if name == "ordinal_lojistik" else None
        Z = prep.fit_transform(Xtr) if prep else Xtr
        models, consts = {}, {}
        for k in range(1, K):
            yk = (ytr > k).astype(int)
            if yk.min() == yk.max():
                consts[k] = float(yk[0])
                continue
            if prep:
                m = LogisticRegression(max_iter=2000, C=1.0).fit(Z, yk)
                models[k] = lambda X, m=m: m.predict_proba(prep.transform(X))[:, 1]
            else:
                m = HistGradientBoostingClassifier(random_state=seed, **HGB).fit(Z, yk)
                models[k] = lambda X, m=m: m.predict_proba(X)[:, 1]
        return lambda X: _ordinal_predict(models, consts, X)
    raise ValueError(f"Bilinmeyen model: {name}")


def fit_predict(name, Xtr, ytr, Xte, seed=0, cols=None):
    return fit(name, Xtr, ytr, seed, cols)(Xte)


# Önceden sabit aday kümesi (plan §2.2 v3): seçim yanlılığı notu bu 6 adaya göre
CANDIDATES = ["lojistik", "hgb_sinif", "hgb_regresyon", "ridge_regresyon", "ordinal_lojistik", "ordinal_hgb"]
BASELINES = ["hep_medyan", "hep_mod"]


def baseline_predict(name, ytr, n):
    if name == "hep_medyan":
        return np.full(n, int(np.median(ytr)))
    if name == "hep_mod":
        return np.full(n, int(np.bincount(ytr, minlength=K + 1).argmax()))
    raise ValueError(name)
