import unittest

from src.composition import annotate


def good():
    return {"tamam": True, "mekan": "dis_mekan", "renkler": ["mavi"],
            "figurler": [{"tur": "insan", "bolge": "merkez", "kesinlik": "kesin"}],
            "nesneler": [{"id": "agac", "bolge": "ust_sol", "kesinlik": "belirsiz"}]}


class ValidateTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(annotate.validate(good()), [])

    def test_unknown_object_and_region(self):
        a = good()
        a["nesneler"][0].update(id="ejderha", bolge="orta")
        self.assertEqual(len(annotate.validate(a)), 2)

    def test_other_needs_text(self):
        a = good()
        a["nesneler"][0].update(id="diger")
        self.assertIn("'diger' için metin gerekli", annotate.validate(a))

    def test_not_completed(self):
        a = good()
        a["tamam"] = False
        self.assertTrue(annotate.validate(a))



class ServerTest(unittest.TestCase):
    """Gerçek HTTP sunucusu (127.0.0.1, boş port, geçici klasör): sayfa, liste, kayıt, kalıcılık, erişim sınırı."""

    def setUp(self):
        import json
        import tempfile
        import threading
        from http.server import ThreadingHTTPServer
        from pathlib import Path
        self.json = json
        self.tmp = tempfile.TemporaryDirectory()
        sample = {"c01": {"taraf": "dev"}, "c02": {"taraf": "dev"}, "c03": {"taraf": "eval"}}
        handler = annotate.make_handler("t1", "dev", sample=sample, out_root=Path(self.tmp.name))
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def call(self, method, path, body=None):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method,
                                     data=None if body is None else self.json.dumps(body).encode("utf-8"))
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")

    def test_page_is_served_with_ui_elements(self):
        status, html = self.call("GET", "/")
        self.assertEqual(status, 200)
        for needle in ("Figürler", "Nesneler", "Baskın renkler", "Önceki", "Sonraki", "Tamamlanan", "id=\"im\""):
            self.assertIn(needle, html)
        self.assertNotIn("Okunaklı", html)

    def test_only_dev_items_listed_and_eval_blocked(self):
        _, body = self.call("GET", "/api/list")
        data = self.json.loads(body)
        self.assertEqual([i["id"] for i in data["items"]], ["c01", "c02"])
        self.assertEqual(data["anotator"], "t1")
        self.assertEqual(self.call("GET", "/api/ann/c03")[0], 404)
        self.assertEqual(self.call("GET", "/img/c03")[0], 404)
        self.assertEqual(self.call("POST", "/api/ann/c03", {"tamam": False})[0], 404)

    def test_draft_complete_and_persistence(self):
        draft = {"tamam": False, "nesneler": [{"id": "agac", "bolge": "", "kesinlik": "kesin"}], "mekan": "belirsiz"}
        self.assertEqual(self.call("POST", "/api/ann/c01", draft)[0], 200)
        self.assertEqual(self.json.loads(self.call("GET", "/api/list")[1])["items"][0]["tamam"], False)
        bad = {"tamam": True, "mekan": "dis_mekan", "renkler": ["mavi"], "figurler": [],
               "nesneler": [{"id": "agac", "bolge": "", "kesinlik": "kesin"}]}
        self.assertEqual(self.call("POST", "/api/ann/c01", bad)[0], 400)
        good = {**bad, "nesneler": [{"id": "agac", "bolge": "ust_sol", "kesinlik": "kesin"}]}
        self.assertEqual(self.call("POST", "/api/ann/c01", good)[0], 200)
        # "sayfa yenileme": yeni istek, kayıt diskten geri okunur
        saved = self.json.loads(self.call("GET", "/api/ann/c01")[1])
        self.assertEqual(saved["nesneler"][0]["bolge"], "ust_sol")
        self.assertTrue(saved["tamam"])
        self.assertEqual(self.json.loads(self.call("GET", "/api/list")[1])["items"][0]["tamam"], True)

    def test_favicon_does_not_404(self):
        self.assertEqual(self.call("GET", "/favicon.ico")[0], 204)

    def test_invalid_json_rejected(self):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/ann/c01", method="POST", data=b"{bozuk")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req)
        self.assertEqual(cm.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
