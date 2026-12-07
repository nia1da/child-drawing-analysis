"""Anotasyon arayüzü uçtan uca tarayıcı testi (elle çalıştırılır; kurulu Edge ile, Playwright gerekir).

Çalıştırma: önce `python -m src.composition.annotate --annotator e2e --side dev --port 8771`, sonra
`.venv-vlm/Scripts/python tools/e2e_annotate.py [port]`. Ekran görüntüleri `data/composition/e2e_shots/` (git dışı).
Gerçek anotasyonlara karışmaması için YALNIZ `e2e` anotatörüyle çalışın."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8771"
URL = f"http://127.0.0.1:{PORT}/"
SHOTS = Path(__file__).resolve().parents[1] / "data" / "composition" / "e2e_shots"
SHOTS.mkdir(parents=True, exist_ok=True)
errors, checks = [], []


def check(name, cond, extra=""):
    checks.append((name, bool(cond)))
    print(("OK   " if cond else "HATA ") + name + (f" ({extra})" if extra else ""))


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1500, "height": 900})
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_selector("#nav button")
    page.wait_for_function("document.getElementById('im').naturalWidth > 0")

    check("başlık", "kompozisyon anotasyonu" in page.title().lower())
    check("15 çizim sayacı", page.inner_text("#progtxt").endswith("/ 15"), page.inner_text("#progtxt"))
    check("15 gezinme düğmesi", page.locator("#nav button").count() == 15)
    w = page.evaluate("document.getElementById('im').clientWidth")
    check("çizim büyük gösteriliyor (≥ 600 px genişlik)", w >= 600, f"{w}px")
    form = page.text_content("#form")
    check("bölüm başlıkları", all(t in form for t in ["Figürler", "Nesneler", "Sahne", "Baskın renkler", "Görünür eylem"]))
    check("model tahmini gösterilmiyor", "tahmin" not in page.text_content("body").lower() and "model" not in form.lower())
    page.screenshot(path=str(SHOTS / "1_acilis.png"))

    # figür: çocuk + bölge + belirsiz
    page.click("#figchips >> text=çocuk")
    page.locator("#figs .card .rg button").nth(4).click()                  # merkez
    page.locator("#figs .card .seg button", has_text="belirsiz").click()
    page.fill("#figs .card input[type=text]", "elini tutuyor")
    # nesne: ağaç (bölge üst sol, kesin) ve diğer (metin zorunlu)
    page.click("#objchips >> text=ağaç")
    page.locator("#objs .card").nth(0).locator(".rg button").nth(0).click()
    page.click("#objchips >> text=diğer")
    page.click("#done")                                                     # bölge/metin eksik: tamamlanamamalı
    check("eksik kayıtta uyarı ve çerçeve", "Eksik" in page.inner_text("#msg") and page.locator(".card.bad").count() >= 1, page.inner_text("#msg"))
    page.locator("#objs .card").nth(1).locator("button.del").click()        # 'diğer' satırını sil
    page.locator("#mekan button", has_text="dış mekân").click()
    page.locator("#cevre button", has_text="gökyüzü").click()
    for c in ["mavi", "yeşil", "sarı", "kırmızı", "mor"]:
        page.locator("#renk button", has_text=c).click()
    check("en çok 4 renk", page.locator("#renk button.on").count() == 4, "5. renk reddedildi")
    page.fill("#eylem", "top tutuyor")
    page.check("#gridchk")
    page.screenshot(path=str(SHOTS / "2_doldurulmus_izgara.png"))
    page.uncheck("#gridchk")

    page.click("#save")
    page.wait_for_function("document.getElementById('msg').textContent.includes('kaydedildi')")
    check("taslak kaydedildi", "✓" in page.inner_text("#msg"))
    page.reload()
    page.wait_for_selector("#nav button")
    page.wait_for_function("document.getElementById('im').naturalWidth > 0")
    check("yenilemeden sonra taslak duruyor (nesne, figür, eylem, mekân)",
          page.locator("#objs .card").count() == 1 and page.locator("#figs .card").count() == 1
          and page.input_value("#eylem") == "top tutuyor" and page.locator("#mekan button.on").inner_text() == "dış mekân")
    check("yenilemeden sonra renkler", page.locator("#renk button.on").count() == 4)

    page.click("#done")
    page.wait_for_function("document.getElementById('progtxt').textContent.includes('1 / 15')")
    check("tamamlanınca sayaç 1 / 15", "1 / 15" in page.inner_text("#progtxt"), page.inner_text("#progtxt"))
    check("sonraki çizime geçti", "Çizim 2 / 15" in page.inner_text("#title"))
    page.click("#prev")
    page.wait_for_function("document.getElementById('title').textContent.includes('1 / 15')")
    check("önceki ile 1. çizime döndü, kayıt yüklendi", page.locator("#objs .card").count() == 1 and "tamamlandı" in page.inner_text("#badge"))
    page.keyboard.press("ArrowRight")
    page.wait_for_function("document.getElementById('title').textContent.includes('2 / 15')")
    check("klavye oku (→) ile gezinme", True)
    page.reload()
    page.wait_for_selector("#nav button")
    check("yenilemeden sonra sayaç 1 / 15 ve 1. düğme yeşil", "1 / 15" in page.inner_text("#progtxt") and "done" in (page.locator("#nav button").first.get_attribute("class") or ""))
    page.screenshot(path=str(SHOTS / "3_yenileme_sonrasi.png"))
    check("JS hatası yok", not errors, "; ".join(errors)[:200])
    browser.close()

failed = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(failed)}/{len(checks)} kontrol geçti")
sys.exit(1 if failed else 0)
