"""Yerel anotasyon aracı (stdlib http.server; dış ağ yok, yalnız 127.0.0.1).

Çalıştırma: python -m src.composition.annotate --annotator a1 [--side dev|eval|all] [--port 8765]
Anotatör model çıktısını görmez (araç yalnız görüntü ve sözlük gösterir). Çizimler indekslerle (c01...) sunulur; öğrenci kimliği
ekranda yok. Kayıt: data/composition/annotations/<anotator>/<indeks>.json (git'e girmez, tek yazar = insan; AI üretimi referans olarak kullanılmaz).
"""
import argparse
import io
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .paths import LOCAL, image_file, kido_data

LEX = json.load(open(__file__.replace("annotate.py", "lexicon.json"), encoding="utf-8"))
ANNOTATOR = re.compile(r"^[a-z0-9_]{1,16}$")
INDEX = re.compile(r"^c\d{2}$")


def load_sample():
    d = json.load(open(LOCAL / "sample.json", encoding="utf-8"))
    return {f"c{i + 1:02d}": c for i, c in enumerate(d["cizimler"])}


def validate(ann):
    """Anotasyon şemasını sözlüğe göre denetler; hata listesi döner."""
    errs = []
    for f in ann.get("figurler", []):
        if f.get("tur") not in LEX["figur_turleri"]:
            errs.append(f"figür türü: {f.get('tur')}")
        if f.get("bolge") not in LEX["bolgeler"]:
            errs.append("figür bölgesi")
        if f.get("kesinlik") not in LEX["kesinlik"]:
            errs.append("figür kesinliği")
    ids = {n["id"] for n in LEX["nesneler"]}
    for n in ann.get("nesneler", []):
        if n.get("id") not in ids:
            errs.append(f"nesne: {n.get('id')}")
        if n.get("id") == "diger" and not n.get("metin"):
            errs.append("'diger' için metin gerekli")
        if n.get("bolge") not in LEX["bolgeler"]:
            errs.append("nesne bölgesi")
        if n.get("kesinlik") not in LEX["kesinlik"]:
            errs.append("nesne kesinliği")
    if ann.get("mekan") not in LEX["mekan"]:
        errs.append("mekân")
    if any(r not in LEX["renkler"] for r in ann.get("renkler", [])):
        errs.append("renk")
    if any(c not in LEX["cevre_ogeleri"] for c in ann.get("cevre", [])):
        errs.append("çevre ögesi")
    alts = set(LEX["insan_alt"] + LEX["hayvan_alt"])
    for f in ann.get("figurler", []):
        if f.get("alt") not in (None, "") and f["alt"] not in alts:
            errs.append("figür alt türü")
    if not ann.get("tamam"):
        errs.append("'tamam' işaretlenmemiş")
    return errs


def make_handler(annotator, side, sample=None, out_root=None):
    """sample/out_root yalnız testler için (varsayılan: gerçek örneklem ve data/composition/annotations)."""
    sample = {k: v for k, v in (load_sample() if sample is None else sample).items() if side == "all" or v["taraf"] == side}
    out_dir = (out_root or LOCAL / "annotations") / annotator
    out_dir.mkdir(parents=True, exist_ok=True)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, body, ctype="application/json", code=200):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/":
                return self.send(PAGE_FILE.read_text(encoding="utf-8"), "text/html; charset=utf-8")
            if self.path == "/favicon.ico":  # tarayıcı ister; boş yanıt (konsolda 404 hatası olmasın)
                self.send_response(204)
                self.end_headers()
                return
            if self.path == "/api/list":
                done = {p.stem for p in out_dir.glob("c*.json") if json.load(open(p, encoding="utf-8")).get("tamam")}
                return self.send(json.dumps({"lex": LEX, "anotator": annotator, "side": side,
                                             "items": [{"id": k, "tamam": k in done} for k in sample]}))
            m = re.match(r"^/api/ann/(c\d{2})$", self.path)
            if m and m.group(1) in sample:
                p = out_dir / f"{m.group(1)}.json"
                return self.send(p.read_text(encoding="utf-8") if p.exists() else "{}")
            m = re.match(r"^/img/(c\d{2})$", self.path)
            if m and m.group(1) in sample:
                from src.measurements.mask import load_drawing
                buf = io.BytesIO()
                load_drawing(image_file(sample[m.group(1)], kido_data())).save(buf, "PNG")  # ölçümlerle aynı kırpma
                return self.send(buf.getvalue(), "image/png")
            self.send("{}", code=404)

        def do_POST(self):
            m = re.match(r"^/api/ann/(c\d{2})$", self.path)
            if not (m and m.group(1) in sample):
                return self.send("{}", code=404)
            try:
                ann = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
                if not isinstance(ann, dict):
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                return self.send(json.dumps({"hata": ["geçersiz istek"]}), code=400)
            errs = validate(ann) if ann.get("tamam") else []
            if errs:
                return self.send(json.dumps({"hata": errs}), code=400)
            ann["anotator"] = annotator
            target = out_dir / f"{m.group(1)}.json"
            tmp = target.with_suffix(".tmp")  # yarım yazılmış dosya kalmasın: önce geçici dosya, sonra değiştir
            tmp.write_text(json.dumps(ann, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(target)
            self.send('{"ok": true}')

    return Handler


PAGE_FILE = Path(__file__).with_name("annotate_page.html")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--annotator", required=True)
    ap.add_argument("--side", default="dev", choices=["dev", "eval", "all"])
    ap.add_argument("--allow-eval", action="store_true", help="35 değerlendirme çizimini açar (protokol: yalnız kullanıcı kararıyla)")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args(argv)
    if a.side != "dev" and not a.allow_eval:
        sys.exit("--side eval/all için --allow-eval gerekir (değerlendirme çizimleri pilot aşamasında kapalı)")
    if not ANNOTATOR.match(a.annotator):
        sys.exit("anotatör adı: küçük harf/rakam/_ (en çok 16)")
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(a.annotator, a.side))
    except OSError as e:
        sys.exit(f"Port {a.port} kullanılamıyor ({e}). Başka bir süreç kullanıyor olabilir; --port 8770 gibi başka bir port verin.")
    print(f"Anotasyon aracı: http://127.0.0.1:{a.port}/  (anotatör {a.annotator}, taraf {a.side}); durdurmak için Ctrl+C")
    srv.serve_forever()


if __name__ == "__main__":
    main()
