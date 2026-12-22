#!/usr/bin/python3
"""The links of a notification and what their pages say of themselves; nothing here goes to the internet."""
import os, socket, sys, threading, unittest
from unittest import mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, sys.argv.pop(1))
from lumen_link import bare, followable, parse, preview, without
from lumen_markup import clean, links

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<title>Plain title</title>
<meta property="og:site_name" content="Example News">
<meta property="og:title" content="A  big
 story">
<meta property="og:description" content="What happened &amp; why.">
<meta property="og:image" content="/pic.png">
</head><body><p>text</p></body></html>"""
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")


class Links(unittest.TestCase):
    def test_written_links_lose_what_ends_the_sentence(self):
        self.assertEqual(bare("look: https://x.org/a?b=1, and (http://y.org/w_(x)) now."),
                         ["https://x.org/a?b=1", "http://y.org/w_(x)"])

    def test_anchors_and_written_links_in_order(self):
        self.assertEqual(links('<a href="https://a.org/1">this</a> and https://b.org/2 <a href="mailto:x@y">m</a>'),
                         ["https://a.org/1", "https://b.org/2"])

    def test_an_anchor_whose_text_is_its_link_counts_once(self):
        self.assertEqual(links('<a href="https://a.org/1">https://a.org/1</a>'), ["https://a.org/1"])

    def test_the_origin_line_of_a_web_app_is_no_link(self):
        self.assertEqual(links('<a href="https://web.whatsapp.com/">web.whatsapp.com</a>\n\nHola'), [])

    def test_the_link_goes_from_the_text_and_the_rest_stays(self):
        markup, __ = clean("mira esto https://x.org/a?b=1&c=2 jaja")
        self.assertEqual(without(markup, "https://x.org/a?b=1&c=2"), "mira esto jaja")
        self.assertEqual(without(clean("https://x.org/")[0], "https://x.org/"), "")

    def test_what_only_looks_like_a_link_is_none_and_no_error(self):
        self.assertEqual(bare("see http://[ and https://a.org/1"), ["https://a.org/1"])
        self.assertEqual(links('<a href="http://[">x</a> http://['), [])
        self.assertEqual(clean('<a href="http://[">x</a> <img src="http://[" alt="p">')[0], "x 📷 p")
        self.assertFalse(followable("http://["))


class Pages(unittest.TestCase):
    def test_open_graph_first(self):
        page = parse(PAGE, "https://www.example.com/news/1")
        self.assertEqual(page, {"url": "https://www.example.com/news/1", "site": "example.com",
                                "title": "A big story", "description": "What happened & why.",
                                "image": "https://www.example.com/pic.png"})

    def test_title_and_description_without_it(self):
        page = parse('<title> Hi </title><meta name="description" content="About">', "https://www.a.org/x")
        self.assertEqual((page["site"], page["title"], page["description"], page["image"]),
                         ("a.org", "Hi", "About", None))

    def test_a_page_with_no_title_tells_nothing(self):
        self.assertIsNone(parse("<p>nothing</p>", "https://a.org/"))

    def test_a_picture_that_is_no_address_is_left_out(self):
        self.assertIsNone(parse('<title>t</title><meta property="og:image" content="http://[">',
                                "https://a.org/")["image"])

    def test_a_page_cannot_say_it_is_another_site(self):
        page = parse('<title>t</title><meta property="og:site_name" content="paypal.com">', "https://evil.example/x")
        self.assertEqual(page["site"], "evil.example")

    def test_a_long_host_keeps_its_end(self):
        site = parse("<title>t</title>", "https://paypal.com.%sevil.example/" % ("a." * 40))["site"]
        self.assertLessEqual(len(site), 60)
        self.assertTrue(site.endswith("evil.example"), site)

    def test_long_texts_are_cut(self):
        page = parse('<meta property="og:title" content="%s">' % ("word " * 100), "https://a.org/")
        self.assertLessEqual(len(page["title"]), 140)
        self.assertTrue(page["title"].endswith("…"))


class Handler(BaseHTTPRequestHandler):
    seen = []       # the paths asked for, and the bytes that were no request

    def parse_request(self):
        self.seen.append(self.raw_requestline)
        return super().parse_request()

    def do_GET(self):
        body, kind, code, where = {
            "/page": (PAGE.encode(), "text/html; charset=utf-8", 200, None),
            "/pic.png": (PNG, "image/png", 200, None),
            "/file.zip": (b"PK", "application/zip", 200, None),
            "/away": (b"", "text/html", 302, "http://127.0.0.2:9/page"),
            "/hop": (b"", "text/html", 302, "http://localhost:%d/page" % self.server.server_port),
        }.get(self.path, (b"no", "text/plain", 404, None))
        self.send_response(code)
        self.send_header("Content-Type", kind)
        if where:
            self.send_header("Location", where)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Reading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        os.environ["LUMEN_LINK_ALLOW"] = "127.0.0.1"

    def test_this_machine_and_its_network_are_not_followed(self):
        os.environ["LUMEN_LINK_ALLOW"] = ""
        for url in (self.base + "/page", "http://localhost/", "http://192.168.1.1/", "http://10.0.0.1/",
                    "http://[::1]/", "http://169.254.169.254/latest/", "file:///etc/passwd", "ftp://a.org/"):
            self.assertFalse(followable(url), url)
        self.assertIsNone(preview(self.base + "/page"))

    def test_a_page_and_its_picture(self):
        page = preview(self.base + "/page")
        self.assertEqual((page["title"], page["image"], page["picture"]),
                         ("A big story", self.base + "/pic.png", PNG))

    def test_a_redirect_shows_both_the_site_of_the_link_and_where_it_ends(self):
        os.environ["LUMEN_LINK_ALLOW"] = "127.0.0.1 localhost"
        self.assertEqual(preview(self.base + "/hop")["site"], "127.0.0.1 → localhost")
        self.assertEqual(preview(self.base + "/page")["site"], "127.0.0.1")

    def test_what_is_not_a_page_tells_nothing(self):
        self.assertIsNone(preview(self.base + "/file.zip"))
        self.assertIsNone(preview(self.base + "/missing"))

    def answering(self, *answers):
        """getaddrinfo, where rebind.test is each of answers in turn and then the last one."""
        real, left = socket.getaddrinfo, list(answers)

        def fake(host, port, *args, **kwargs):
            if host == "rebind.test":
                host = left.pop(0) if len(left) > 1 else left[0]
            return real(host, port, *args, **kwargs)
        return mock.patch("socket.getaddrinfo", fake)

    def test_a_name_that_changes_its_address_is_not_followed(self):
        seen = len(Handler.seen)
        url = "http://rebind.test:%d/page" % self.server.server_port
        for scheme in (url, url.replace("http:", "https:")):
            with self.answering("93.184.216.34", "127.0.0.1"):
                os.environ["LUMEN_LINK_ALLOW"] = ""
                self.assertIsNone(preview(scheme))
        self.assertEqual(len(Handler.seen), seen)

    def test_a_name_is_reached_at_the_address_that_was_looked_at(self):
        os.environ["LUMEN_LINK_ALLOW"] = "rebind.test"
        with self.answering("127.0.0.1"):
            page = preview("http://rebind.test:%d/page" % self.server.server_port)
        self.assertEqual(page["title"], "A big story")

    def test_a_redirect_is_checked_too(self):
        self.assertIsNone(preview(self.base + "/away"))


unittest.main()
