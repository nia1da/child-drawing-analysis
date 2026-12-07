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


def make_handler(annotator, side):
    sample = {k: v for k, v in load_sample().items() if side == "all" or v["taraf"] == side}
    out_dir = LOCAL / "annotations" / annotator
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
                return self.send(PAGE, "text/html; charset=utf-8")
            if self.path == "/api/list":
                done = {p.stem for p in out_dir.glob("c*.json") if json.load(open(p, encoding="utf-8")).get("tamam")}
                return self.send(json.dumps({"lex": LEX, "items": [{"id": k, "tamam": k in done} for k in sample]}))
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
            ann = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
            errs = validate(ann) if ann.get("tamam") else []
            if errs:
                return self.send(json.dumps({"hata": errs}), code=400)
            ann["anotator"] = annotator
            (out_dir / f"{m.group(1)}.json").write_text(json.dumps(ann, ensure_ascii=False, indent=1), encoding="utf-8")
            self.send('{"ok": true}')

    return Handler


PAGE = r"""<!doctype html><html lang="tr"><meta charset="utf-8"><title>Kompozisyon anotasyonu</title>
<style>body{font:14px system-ui;margin:0;display:flex;height:100vh}#l{flex:1;background:#eee;display:flex;align-items:center;justify-content:center}
#l img{max-width:100%;max-height:100vh}#r{width:520px;overflow:auto;padding:10px;border-left:1px solid #aaa}
fieldset{margin:6px 0}.row{display:flex;gap:4px;margin:3px 0;flex-wrap:wrap}select,input{font:inherit}button{font:inherit;padding:2px 8px}
.nav button.done{background:#cfc}.nav{display:flex;flex-wrap:wrap;gap:2px}.nav button.cur{outline:2px solid #06c}#msg{color:#b00}</style>
<div id=l><img id=im></div><div id=r><div class=nav id=nav></div><b id=title></b>
<p style="font-size:12px;color:#555">Yalnız görünenleri işaretleyin; yorum, duygu ya da niyet yazmayın. Emin değilseniz "belirsiz".</p>
<fieldset><legend>Figürler (insan / hayvan)</legend><div id=fig></div><button onclick="addFig()">+ figür</button></fieldset>
<fieldset><legend>Nesneler</legend><div id=obj></div><button onclick="addObj()">+ nesne</button></fieldset>
<fieldset><legend>Sahne</legend>Mekân: <select id=mekan></select><div id=cevre></div></fieldset>
<fieldset><legend>Baskın renkler</legend><div id=renk></div></fieldset>
<fieldset><legend>Görünür eylem (yok olabilir)</legend><input id=eylem style="width:98%"></fieldset>
<fieldset><legend>Not (isteğe bağlı)</legend><input id=not style="width:98%"></fieldset>
<button onclick="save(false)">Taslak kaydet</button> <button onclick="save(true)"><b>Tamamla ve kaydet</b></button> <span id=msg></span></div>
<script>
let L,items,cur=null;const $=id=>document.getElementById(id);
const sel=(opts,v,cls)=>{const s=document.createElement('select');s.className=cls;opts.forEach(o=>{const e=document.createElement('option');e.value=o.v??o;e.textContent=o.t??o;s.appendChild(e)});if(v)s.value=v;return s};
function rowEl(kind,d){const r=document.createElement('div');r.className='row '+kind;
 if(kind=='fig'){r.append(sel(L.figur_turleri,d.tur,'tur'),sel(L.insan_alt.concat(L.hayvan_alt),d.alt,'alt'))}
 else{r.append(sel(L.nesneler.map(n=>({v:n.id,t:n.tr})),d.id,'oid'));const t=document.createElement('input');t.placeholder="diğer ise yazın";t.className='metin';t.value=d.metin||'';r.append(t)}
 r.append(sel(L.bolgeler,d.bolge,'bolge'),sel(L.kesinlik,d.kesinlik,'kes'));
 if(kind=='fig'){const e=document.createElement('input');e.placeholder='görünür eylem';e.className='feylem';e.value=d.eylem||'';r.append(e)}
 const x=document.createElement('button');x.textContent='×';x.onclick=()=>r.remove();r.append(x);return r}
const addFig=(d={})=>$('fig').append(rowEl('fig',d)),addObj=(d={})=>$('obj').append(rowEl('obj',d));
function checks(box,opts,vals){box.innerHTML='';opts.forEach(o=>{const l=document.createElement('label');l.innerHTML=`<input type=checkbox value="${o}" ${vals.includes(o)?'checked':''}> ${o} `;box.append(l)})}
const vals=box=>[...box.querySelectorAll('input:checked')].map(i=>i.value);
function collect(tamam){return{tamam,figurler:[...document.querySelectorAll('.row.fig')].map(r=>({tur:r.querySelector('.tur').value,alt:r.querySelector('.alt').value,bolge:r.querySelector('.bolge').value,kesinlik:r.querySelector('.kes').value,eylem:r.querySelector('.feylem').value})),
 nesneler:[...document.querySelectorAll('.row.obj')].map(r=>({id:r.querySelector('.oid').value,metin:r.querySelector('.metin').value,bolge:r.querySelector('.bolge').value,kesinlik:r.querySelector('.kes').value})),
 mekan:$('mekan').value,cevre:vals($('cevre')),renkler:vals($('renk')),eylem:$('eylem').value,not:$('not').value}}
async function load(id){cur=id;$('title').textContent='Çizim '+id;$('msg').textContent='';$('im').src='/img/'+id;
 const a=await (await fetch('/api/ann/'+id)).json();$('fig').innerHTML='';$('obj').innerHTML='';(a.figurler||[]).forEach(addFig);(a.nesneler||[]).forEach(addObj);
 $('mekan').value=a.mekan||'belirsiz';checks($('cevre'),L.cevre_ogeleri,a.cevre||[]);checks($('renk'),L.renkler,a.renkler||[]);$('eylem').value=a.eylem||'';$('not').value=a.not||'';nav()}
function nav(){$('nav').innerHTML='';items.forEach(i=>{const b=document.createElement('button');b.textContent=i.id.slice(1);b.className=(i.tamam?'done ':'')+(i.id==cur?'cur':'');b.onclick=()=>load(i.id);$('nav').append(b)})}
async function save(tamam){const r=await fetch('/api/ann/'+cur,{method:'POST',body:JSON.stringify(collect(tamam))});const j=await r.json();
 if(r.ok){$('msg').textContent='kaydedildi';items.find(i=>i.id==cur).tamam=tamam;nav()}else $('msg').textContent='Hata: '+j.hata.join('; ')}
(async()=>{const j=await (await fetch('/api/list')).json();L=j.lex;items=j.items;$('mekan').replaceWith(Object.assign(sel(L.mekan,'belirsiz'),{id:'mekan'}));load((items.find(i=>!i.tamam)||items[0]).id)})();
</script></html>"""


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
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(a.annotator, a.side))
    print(f"Anotasyon aracı: http://127.0.0.1:{a.port}/  (anotatör {a.annotator}, taraf {a.side}); durdurmak için Ctrl+C")
    srv.serve_forever()


if __name__ == "__main__":
    main()
