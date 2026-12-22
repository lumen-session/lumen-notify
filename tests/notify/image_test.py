#!/usr/bin/python3
"""The pictures a notification carries, read by lumen-notify itself: image_test.py BINDIR (needs no display)."""
import importlib.machinery, importlib.util, os, resource, struct, sys, tempfile, unittest, zlib

path = os.path.join(sys.argv.pop(1), "lumen-notify")
loader = importlib.machinery.SourceFileLoader("lumen_notify", path)
notify = importlib.util.module_from_spec(importlib.util.spec_from_loader("lumen_notify", loader))
loader.exec_module(notify)


def png(width, height):
    """A black PNG, made a row at a time: a small file however large the picture."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    z, row = zlib.compressobj(9), bytes(1 + 3 * width)
    data = b"".join([z.compress(row) for _ in range(height)] + [z.flush()])
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", data) + chunk(b"IEND", b""))


def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024       # MB


class Pictures(unittest.TestCase):
    def check_refused(self, picture):
        before = peak()
        self.assertIsNone(picture())
        self.assertLess(peak() - before, 80)

    def test_an_ordinary_one_is_scaled(self):
        small = notify.thumbnail([png(600, 300)])
        self.assertEqual((small.get_width(), small.get_height()), (280, 140))

    def test_bytes_that_would_unpack_huge_are_left_out(self):
        bomb = png(12000, 12000)
        self.check_refused(lambda: notify.thumbnail([bomb]))

    def test_so_are_files_as_thumbnail_and_as_icon(self):
        with tempfile.NamedTemporaryFile(suffix=".png") as f:
            f.write(png(12000, 12000))
            f.flush()
            self.check_refused(lambda: notify.thumbnail([f.name]))
            before = peak()
            notify.picture(f.name, {})          # falls back on an icon of the theme, or none
            self.assertLess(peak() - before, 80)


class Preview(unittest.TestCase):
    def test_the_site_of_a_link_is_cut_at_its_start(self):
        """The end of a host is what says whose it is."""
        box = notify.link_preview({"url": "https://a.org/", "site": "a.org", "title": "t", "description": ""},
                                  lambda: None)
        site = box.get_child().get_children()[0]
        self.assertEqual((site.get_text(), site.get_ellipsize(), site.get_line_wrap()),
                         ("a.org", notify.Pango.EllipsizeMode.START, False))


unittest.main()
