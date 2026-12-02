"""DiaGraMo geliştirme protokolü (plan: `docs/plan_diagramo_gelistirme.md`, Faz 0).

- `integrity_check()`: veri bütünlüğü (sabit bölme hash'i, test kilidi, okul/çocuk ayrıklığı, dosya sayıları, salt okunur kök).
- `baseline_registry()`: korunan baseline dosyalarının sha256'ları (yeniden üretimde üzerine yazılmadığını doğrulamak için).
- `make_outer_folds()`: train+val (geliştirme) çocukları için okul bütünlüğünü koruyan, group/şehir dengesi aranan dış CV katları. **Test çocukları asla girmez.**
- `log_experiment()`: deney kayıt şeması (`{OUT}/experiments_log.csv`).
Komut: `python -m src.handwriting.diagramo.protocol <check|folds|registry>`.
"""
import hashlib
import json
import subprocess
import sys
from datetime import datetime

import numpy as np
import pandas as pd

from .io import DATA, OUT, REPO, find, out_path, pinned, splits_path

from .io import SPLITS_SHA256  # noqa: E402  (docs/kararlar.md, 2026-11-27)
EXPECTED = {"children": {"train": 187, "val": 40, "test": 40}, "schools": {"train": 23, "val": 5, "test": 7}, "records": {"train": 369, "val": 78, "test": 78}, "usable": 525}
OUTER_K, OUTER_SEEDS = 5, (101, 102, 103)  # dış CV: 5 kat x 3 tekrar; iç CV (seçim) ve seed'ler plan §3'e göre dış eğitim kısmında türetilir
BASELINE_FILES = [
    "manifests/splits.csv", "manifests/images.csv", "manifests/features_tablet.csv", "manifests/features_crop.csv", "manifests/svc_inventory.csv",
    "metadata/model_a_development.csv", "metadata/model_b_development.csv", "metadata/model_a_ablation.csv", "metadata/final_test_results.csv",
    "metadata/final_test_predictions.json", "metadata/test_used.json", "metadata/render_randomization_val.csv", "metadata/render_robustness_qwk.csv",
    "metadata/render_robustness_features.csv", "metadata/association_train.csv", "metadata/coord_validation.csv", "metadata/clinical_feature_auc_dev.csv",
    "metadata/label_table.csv", "processed/embeddings_tablet.npz", "processed/embeddings_crop.npz",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def integrity_check():
    """Döner: [(ad, durum 'OK'|'HATA'|'UYARI', ayrıntı)]. Hiçbir şey yazmaz."""
    res = []

    def add(name, ok, detail="", warn=False):
        res.append((name, "OK" if ok else ("UYARI" if warn else "HATA"), detail))

    add("veri kökü var", DATA.exists(), str(DATA))
    add("çıktı kökü veri kökünden ayrı", OUT.resolve() != DATA.resolve(), str(OUT))
    ign = _git("check-ignore", "-q", str(OUT / "x")) == "" and subprocess.run(["git", "check-ignore", "-q", str(OUT / "x")], cwd=REPO).returncode == 0
    add("çıktı kökü git tarafından yok sayılıyor (.gitignore)", ign, str(OUT))
    sp_path = DATA / "manifests" / "splits.csv"
    sp = pd.read_csv(sp_path, encoding="utf-8")
    add("splits.csv sha256 (karar 2026-11-27)", sha256(sp_path) == SPLITS_SHA256, sha256(sp_path)[:16] + "…")
    add("test kilidi var (K1: test kapalı)", (DATA / "metadata" / "test_used.json").exists())
    from . import models
    add("kodda TEST_CLOSED", models.TEST_CLOSED)
    ch = sp.groupby("bolum").pid.nunique().to_dict(); sc = sp.groupby("bolum").school.nunique().to_dict()
    add("çocuk sayıları (187/40/40)", ch == EXPECTED["children"], str(ch))
    add("okul sayıları (23/5/7)", sc == EXPECTED["schools"], str(sc))
    add("çocuk tek bölümde", sp.groupby("pid").bolum.nunique().max() == 1)
    add("okul tek bölümde", sp.groupby("school").bolum.nunique().max() == 1)
    m = pd.read_csv(pinned("manifests/images.csv"), encoding="utf-8")
    m = m.merge(sp[["pid", "bolum"]], on="pid", how="left")
    add("kullanılabilir kayıt 525", len(m) == EXPECTED["usable"] and m.usable.all(), str(len(m)))
    rec = m.bolum.value_counts().to_dict()
    add("kayıt sayıları (369/78/78)", rec == EXPECTED["records"], str(rec))
    add("her kaydın bölümü var", m.bolum.notna().all())
    add("hedefler 1–5 tam sayı", all(m[k].dropna().isin([1, 2, 3, 4, 5]).all() for k in ("layout", "letter", "alter")))
    miss = [n for v in ("tablet", "crop") for n in m.image if not (pinned("processed/images") / v / n).exists()]
    add("tüm PNG'ler var (525 x 2)", not miss, f"eksik: {len(miss)}")
    for v in ("tablet", "crop"):
        ft = pd.read_csv(pinned(f"manifests/features_{v}.csv"), encoding="utf-8")
        add(f"features_{v} satır/ad eşleşmesi", len(ft) == len(m) and set(ft.image) == set(m.image), str(len(ft)))
        z = np.load(pinned(f"processed/embeddings_{v}.npz"), allow_pickle=True)
        add(f"embeddings_{v} adları manifestle aynı sırada", list(z["names"]) == m.image.tolist() and z["emb"].shape == (len(m), 1024), str(z["emb"].shape))
    dev = m[m.bolum.isin(["train", "val"])]
    add("geliştirme kümesi (train+val): 227 çocuk, 28 okul", dev.pid.nunique() == 227 and dev.id_school_ppp.fillna("school_na").nunique() == 28, f"{dev.pid.nunique()} / {dev.id_school_ppp.fillna('school_na').nunique()}")
    add("çocuk başına kayıt (dikte+kopya) ≤ 2", dev.groupby("pid").size().max() <= 2, str(dev.groupby("pid").size().value_counts().to_dict()))
    return res


def baseline_registry(write=True):
    """Korunan baseline dosyalarının sha256'ları (DATA altından; DATA'ya yazılmaz). Dönen sözlük `{OUT}/baseline_registry.json`'a yazılır."""
    files = {}
    for rel in BASELINE_FILES:
        p = DATA / rel
        files[rel] = sha256(p) if p.exists() else None
    reg = dict(tarih=datetime.now().isoformat(timespec="seconds"), veri_koku=str(DATA), kod_commit=_git("rev-parse", "HEAD"), dosyalar=files)
    if write:
        out_path("baseline_registry.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return reg


def registry_unchanged(reg):
    """Kayıtlı hash'ler hâlâ aynı mı (salt okunur veri kökü bozulmadı mı)? Döner: değişen dosya listesi."""
    return [rel for rel, h in reg["dosyalar"].items() if h != (sha256(DATA / rel) if (DATA / rel).exists() else None)]


def dev_children():
    """Geliştirme çocukları (train+val): pid, school, group, city, class. Test çocukları yok."""
    sp = pd.read_csv(splits_path(), encoding="utf-8")
    m = pd.read_csv(pinned("manifests/images.csv"), encoding="utf-8").drop_duplicates("pid")
    ch = sp[sp.bolum.isin(["train", "val"])][["pid", "school", "group", "class"]].merge(m[["pid", "id_city", "site_type_ppp"]], on="pid", how="left")
    ch["city1"] = (ch.id_city == "city1").astype(int)
    return ch.reset_index(drop=True)


def _assign(sch, k, seed, n_candidates):
    """Okulları k kata ata (okul bölünmez); kat başına çocuk payı, group (HD) payı ve city1 payı hedefe yakın olsun. Hedeflere (HLS puanı) bakılmaz."""
    rng = np.random.default_rng(seed)
    V = sch[["n", "hd", "c1"]].values.astype(float)
    tot = V.sum(0)
    best, best_score = None, np.inf
    for _ in range(n_candidates):
        a = rng.integers(0, k, size=len(V))
        s = np.stack([np.bincount(a, weights=V[:, j], minlength=k) for j in range(3)], 1)  # k x 3
        if (s[:, 0] == 0).any():
            continue
        n = s[:, 0]
        score = 4 * np.abs(n / tot[0] - 1 / k).sum() + np.abs(s[:, 1] / n - tot[1] / tot[0]).sum() + np.abs(s[:, 2] / n - tot[2] / tot[0]).sum()
        if score < best_score:
            best, best_score = a, score
    return best, best_score


def make_outer_folds(k=OUTER_K, seeds=OUTER_SEEDS, n_candidates=30000):
    """Dış CV katları: (pid, school, rep, fold). Okul bütünlüğü korunur; group/city1 dengesi aranır. Döner: (katlar, denge tablosu)."""
    ch = dev_children()
    sch = ch.groupby("school").agg(n=("pid", "size"), hd=("group", "sum"), c1=("city1", "sum")).reset_index()
    rows, bal = [], []
    for rep, seed in enumerate(seeds):
        a, score = _assign(sch, k, seed, n_candidates)
        fmap = dict(zip(sch.school, a))
        f = ch.school.map(fmap)
        for i in range(k):
            g = ch[f == i]
            bal.append(dict(rep=rep, fold=i, cocuk=len(g), okul=g.school.nunique(), hd_pay=g.group.mean(), city1_pay=g.city1.mean(), skor=score))
        rows.append(ch[["pid", "school"]].assign(rep=rep, fold=f.values))
    folds = pd.concat(rows, ignore_index=True)
    return folds, pd.DataFrame(bal)


def folds_report(folds, bal, tol=0.20):
    """Denge sağlanamadıysa açıkça belirt: kat HD payı genel orandan > tol sapıyorsa ya da kat çocuk sayısı beklenenin ±%35'i dışındaysa."""
    ch = dev_children()
    hd0, c10 = ch.group.mean(), ch.city1.mean()
    msgs = []
    for (rep, fold), r in bal.set_index(["rep", "fold"]).iterrows():
        if abs(r.hd_pay - hd0) > tol:
            msgs.append(f"tekrar {rep} kat {fold}: HD payı {r.hd_pay:.2f} (genel {hd0:.2f})")
        if abs(r.city1_pay - c10) > tol:
            msgs.append(f"tekrar {rep} kat {fold}: city1 payı {r.city1_pay:.2f} (genel {c10:.2f})")
        if abs(r.cocuk / (len(ch) / OUTER_K) - 1) > 0.35:
            msgs.append(f"tekrar {rep} kat {fold}: çocuk sayısı {int(r.cocuk)} (beklenen ≈ {len(ch) / OUTER_K:.0f})")
    return hd0, c10, msgs


def write_folds():
    folds, bal = make_outer_folds()
    p = out_path("manifests/cv_outer_folds.csv")
    folds.to_csv(p, index=False, encoding="utf-8", lineterminator="\n")
    bal.to_csv(out_path("manifests/cv_outer_balance.csv"), index=False, encoding="utf-8", lineterminator="\n")
    # sızıntı kontrolleri
    sp = pd.read_csv(splits_path(), encoding="utf-8")
    test_pids = set(sp[sp.bolum == "test"].pid)
    assert not (set(folds.pid) & test_pids), "test çocuğu CV katlarına girdi"
    for rep, g in folds.groupby("rep"):
        assert g.groupby("school").fold.nunique().max() == 1, "okul birden çok katta"
        assert g.pid.is_unique and len(g) == 227
    return folds, bal, sha256(p)


LOG_COLUMNS = ["tarih", "deney_id", "faz", "hipotez", "yapilandirma", "hedef", "yol", "metrik", "deger", "ga_lo", "ga_hi", "n_cocuk", "n_okul", "seed", "veri_hash", "kod_commit", "not"]


def log_experiment(**kw):
    """Deney kaydı (ön-kayıt alanı `hipotez` çalıştırmadan önce yazılmalı). `yol`: 'olceksiz' | 'olcekli'. Tanınmayan alan hata verir."""
    bad = set(kw) - set(LOG_COLUMNS)
    if bad:
        raise ValueError(f"tanınmayan alan: {sorted(bad)}")
    row = {c: kw.get(c, "") for c in LOG_COLUMNS}
    row["tarih"] = row["tarih"] or datetime.now().isoformat(timespec="seconds")
    row["kod_commit"] = row["kod_commit"] or _git("rev-parse", "--short", "HEAD")
    p = out_path("experiments_log.csv")
    pd.DataFrame([row]).to_csv(p, mode="a", header=not p.exists(), index=False, encoding="utf-8", lineterminator="\n")
    return row


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        r = integrity_check()
        for n, s, d in r:
            print(f"[{s}] {n} {d}")
        sys.exit(0 if all(s != "HATA" for _, s, _ in r) else 1)
    elif cmd == "registry":
        reg = baseline_registry(); print(json.dumps({k: (v[:12] if v else v) for k, v in reg["dosyalar"].items()}, indent=1))
    elif cmd == "folds":
        folds, bal, h = write_folds(); hd0, c10, msgs = folds_report(folds, bal)
        print("cv_outer_folds.csv sha256", h); print(bal.round(3).to_string(index=False))
        print(f"genel HD payı {hd0:.3f}, city1 payı {c10:.3f}; denge uyarıları: {len(msgs)}"); [print(" -", m) for m in msgs]
    else:
        sys.exit(__doc__)
