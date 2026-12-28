#!/usr/bin/python3
"""The list of what is pending, with many, and its buttons: list_test.py BINDIR (needs a display; no bus is asked)."""
import importlib.machinery, importlib.util, os, sys, unittest
from types import SimpleNamespace
from unittest import mock

import cairo

path = os.path.join(sys.argv.pop(1), "lumen-notify")
loader = importlib.machinery.SourceFileLoader("lumen_notify", path)
notify = importlib.util.module_from_spec(importlib.util.spec_from_loader("lumen_notify", loader))
loader.exec_module(notify)
Gtk = notify.Gtk
ON, DOWN = Gtk.StateFlags.PRELIGHT, Gtk.StateFlags.PRELIGHT | Gtk.StateFlags.ACTIVE


class Many(unittest.TestCase):
    def setUp(self):
        for name in ("TrayItem", "dnd"):
            p = mock.patch.object(notify, name, return_value=False if name == "dnd" else mock.Mock())
            p.start()
            self.addCleanup(p.stop)
        self.server = notify.Server(mock.Mock())
        self.closed = []
        self.server.closed = lambda *what: self.closed.append(what)

    def send(self, n, *actions):
        return [self.server.notify(0, "probe", 0, "", "Number %d" % i, "text", list(actions), {}, 0) for i in range(n)]

    def test_all_are_cleared_with_the_list_made_again_once(self):
        sent = self.send(notify.KEPT, "default", "Show")
        self.server.toggle()
        center = self.server.center
        self.addCleanup(center.shut)
        self.assertEqual(len(center.rows.get_children()), notify.KEPT)
        with mock.patch.object(center, "fill", wraps=center.fill) as fill:
            center.clear.clicked()
        self.assertEqual(fill.call_count, 1)
        self.assertEqual((self.server.history, center.rows.get_children()), ({}, []))
        self.assertTrue(center.empty.get_visible())
        self.assertEqual(self.closed, [(nid, notify.DISMISSED) for nid in sent])    # each program is told

    def test_the_list_takes_the_place_of_the_cards_at_once(self):
        sent = self.send(notify.SHOWN + 2)
        with mock.patch.object(notify.Card, "show_at") as moved:
            self.server.toggle()
        self.addCleanup(self.server.center.shut)
        self.assertEqual((moved.call_count, self.server.cards), (0, {}))
        self.assertEqual(self.closed, [(nid, notify.EXPIRED) for nid in sent])
        self.assertEqual(len(self.server.history), len(sent))


class Buttons(unittest.TestCase):
    def look(self, button, state):
        """Its middle's colour then, over the card's."""
        button.set_state_flags(state, True)
        while Gtk.events_pending():
            Gtk.main_iteration()
        a = button.get_allocation()
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, a.width, a.height)
        cr = cairo.Context(surface)
        ground = notify.Gdk.RGBA()
        ground.parse(notify.theme()["bg"])
        notify.Gdk.cairo_set_source_rgba(cr, ground)
        cr.paint()
        button.draw(cr)
        surface.flush()
        at = a.height // 2 * surface.get_stride() + 4 * 12      # beside the text
        return tuple(surface.get_data()[at:at + 3])

    def test_they_look_pressed_over_any_colour(self):
        css = Gtk.CssProvider()
        notify.Server.style(SimpleNamespace(css=css))
        Gtk.StyleContext.add_provider_for_screen(notify.Gdk.Screen.get_default(), css, 900)
        Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
        for kind in ("plain", "action"):
            window, button = Gtk.OffscreenWindow(), Gtk.Button(width_request=120)
            button.add(Gtk.Label(label="Open"))
            window.get_style_context().add_class("notify")
            button.get_style_context().add_class(kind)
            window.add(button)
            window.show_all()
            with self.subTest(kind):
                over, down = self.look(button, ON), self.look(button, DOWN)
                self.assertGreater(max(abs(a - b) for a, b in zip(over, down)), 15, (over, down))
            window.destroy()


unittest.main()
