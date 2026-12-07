"""Commit denetimi: sentetik ihlaller yakalanıyor, temiz içerik geçiyor."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from check_no_student_data import scan_text  # noqa: E402


class TestScan(unittest.TestCase):
    def test_student_codes(self):
        for code in ["0K51AB12", "1H92CD05", "0K52HI0", "0k93ab12x"[:8], "1K93ZZ"]:
            self.assertTrue(scan_text("docs/x.md", f"öğrenci {code} sayfa 3"), code)

    def test_embedded_images_and_user_line(self):
        self.assertTrue(scan_text("n.ipynb", '"image/png": "iVBOR"'))
        self.assertTrue(scan_text("n.md", "![](data:image/png;base64,AAAA)"))
        self.assertTrue(scan_text("cover.txt", "Benutzer: someone"))

    def test_notebook_any_image_key_blocked(self):
        # .ipynb'de eski katı kural: yük kısa/boş olsa da MIME anahtarı ihlal
        self.assertTrue(scan_text("n.ipynb", '"image/png": ""'))
        self.assertTrue(scan_text("n.ipynb", '"image/jpeg"'))

    def test_embedded_payload_blocked_in_any_file(self):
        self.assertTrue(scan_text("out.json", '"image/png": "iVBORw0KGgoAAAANSUhEUg"'))
        self.assertTrue(scan_text("out.json", '"image/jpeg": "/9j/4AAQSkZJRgABAQ"'))
        self.assertTrue(scan_text("out.json", '"image/png": [\n  "iVBORw0KGgoAAAANSUhEUg=="\n]'))
        self.assertTrue(scan_text("page.html", '<img src="data:image/png;base64,iVBORw0KGgo">'))
        self.assertTrue(scan_text("x.py", 'IMG = "data:image/jpeg;base64,/9j/4AAQ"'))

    def test_plain_mime_constants_pass_outside_notebooks(self):
        self.assertEqual(scan_text("src/server.py", 'return self.send(buf.getvalue(), "image/png")'), [])
        self.assertEqual(scan_text("src/server.py", 'HEADERS = {"Content-Type": "image/jpeg"}'), [])
        self.assertEqual(scan_text("docs/x.md", 'MIME türü "image/png" olarak gönderilir'), [])

    def test_student_data_still_blocked_next_to_mime(self):
        self.assertTrue(scan_text("src/server.py", '"image/png"  # 0K51AB12'))
        self.assertTrue(scan_text("src/server.py", '"image/png"\nBenutzer: x'))

    def test_evasion_variants_blocked(self):
        # doğrulayıcı bulguları (2026-12-07): boşluk, kısa ilk eleman, URL-güvenli base64, anahtardan bağımsız yük, büyük harf, ek MIME
        for text in ['"image/png": " iVBORw0KGgoAAAANSUhEUgAAAAUA"', '"image/png": [\n"\\n",\n"iVBORw0KGgo"]',
                     '"image/png",\n"iVBORw0KGgoAAAA"', '"image/png": "iVBOR-_Zz0123"', 'blob = "iVBORw0KGgoAAAANSUhEUg"',
                     'x = "/9j/4AAQSkZJRgABAQAA"', "gif = 'R0lGODlhAQABAIAA'", "DATA:IMAGE/PNG;BASE64,AAAA", "data:image/webp;base64,AAAA",
                     "data:image/svg+xml;base64,AAAA", "Benutzer : someone"]:
            self.assertTrue(scan_text("out.json", text), text)

    def test_binary_extensions(self):
        import check_no_student_data as c
        for ext in (".gif", ".webp", ".bmp", ".heic"):
            self.assertTrue(ext in c.BINARY_EXT)

    def test_no_false_positive_on_plain_code_and_text(self):
        self.assertEqual(scan_text("src/a.py", 'MIME = "image/png"\nname = "iVBOR"\nx = 12345678'), [])
        self.assertEqual(scan_text("docs/a.md", "Content-Type: image/jpeg ile gönderilir; data URI kullanılmaz."), [])

    def test_data_folder_path(self):
        self.assertTrue(scan_text("data/handwriting/fd_lex/manifests/pages.csv", "x"))

    def test_clean_text_passes(self):
        txt = "Harf boyutu 2,8 mm; 150 dpi; sha256 ac410b6f5e6cc578e0f7f78e9650c57e3be39a43bdcea7fda275e36007be98c1; 3. sınıf 8H"
        self.assertEqual(scan_text("docs/plan.md", txt), [])


if __name__ == "__main__":
    unittest.main()
