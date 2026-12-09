#!/usr/bin/env python3
"""NEON//GRID — "Arrange bar icons": drag & drop to reorder waybar icons, tick Show to keep
them on the bar (unticked = hidden behind the ◀ arrow). Started by `bar.sh arrange`.
Needs Python 3 + GTK 3 bindings (Arch: python-gobject, FreeBSD: py3xx-pygobject)."""
import os
import subprocess
import sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

GLib.set_prgname("neongrid-arrange")      # Wayland app-id, used by the Hyprland float rule

BAR = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.config/waybar/scripts/bar.sh")
STATE_DIR = os.path.join(os.environ.get("XDG_STATE_HOME", os.path.expanduser("~/.local/state")), "neongrid")
HIDDEN = os.path.join(STATE_DIR, "waybar-hidden")
ORDER = os.path.join(STATE_DIR, "waybar-order")

CSS = b"""
window { background: #05080f; color: #c8f7ff; }
.title  { color: #00e5ff; font-weight: bold; font-size: 15px; }
.hint   { color: #5c7a8a; }
.section { color: #ff2bd6; font-weight: bold; margin-top: 6px; }
treeview { background: rgba(10, 16, 28, 0.95); color: #c8f7ff; }
treeview:selected { background: rgba(0, 229, 255, 0.25); color: #ffffff; }
treeview header button { background: #0a101c; color: #8a5cff; border: none; }
button { background: #0a101c; color: #c8f7ff; border: 1px solid rgba(0, 229, 255, 0.35); border-radius: 8px; padding: 4px 14px; }
button:hover { border-color: #00e5ff; color: #ffffff; }
button.apply { border-color: #ff2bd6; color: #ff2bd6; }
check { border: 1px solid #5c7a8a; background: #0a101c; }
check:checked { border-color: #00e5ff; background: #00e5ff; color: #05080f; }
"""


def read_modules():
    out = subprocess.run([BAR, "list"], capture_output=True, text=True, check=True).stdout
    mods = []
    for line in out.splitlines():
        parts = line.split("|")
        if len(parts) == 4:
            mods.append({"id": parts[0], "label": parts[1], "section": parts[2], "hidden": parts[3] == "1"})
    return mods


class Arrange(Gtk.Window):
    def __init__(self):
        super().__init__(title="Arrange bar icons")
        self.set_default_size(440, 780)
        self.set_border_width(14)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add(box)
        t = Gtk.Label(label="▶ ARRANGE BAR ICONS", xalign=0)
        t.get_style_context().add_class("title")
        h = Gtk.Label(xalign=0, wrap=True,
                      label="Drag a row to move the icon (top = left on the bar).\n"
                            "Untick Show to hide it behind the ◀ arrow next to the tray.")
        h.get_style_context().add_class("hint")
        box.pack_start(t, False, False, 0)
        box.pack_start(h, False, False, 0)

        self.stores = {}
        for section, title in (("center", "Centre of the bar (after the clock)"), ("right", "Right side")):
            lab = Gtk.Label(label=title, xalign=0)
            lab.get_style_context().add_class("section")
            box.pack_start(lab, False, False, 0)
            store = Gtk.ListStore(str, str, bool)        # module id, label, shown
            view = Gtk.TreeView(model=store, reorderable=True, headers_visible=True)
            view.set_enable_search(False)                 # no type-to-search popup
            grip = Gtk.CellRendererText(text="⠿")
            view.append_column(Gtk.TreeViewColumn("", grip))
            view.append_column(Gtk.TreeViewColumn("Icon", Gtk.CellRendererText(), text=1))
            tog = Gtk.CellRendererToggle()
            tog.connect("toggled", self.on_toggle, store)
            col = Gtk.TreeViewColumn("Show", tog, active=2)
            col.set_alignment(0.5)
            view.append_column(col)
            view.get_column(1).set_expand(True)
            if section == "right":
                sw = Gtk.ScrolledWindow(vexpand=True)
                sw.add(view)
                box.pack_start(sw, True, True, 0)
            else:
                box.pack_start(view, False, False, 0)
            self.stores[section] = store
        self.load(read_modules())

        btns = Gtk.Box(spacing=8)
        reset = Gtk.Button(label="Reset to default")
        reset.connect("clicked", self.on_reset)
        cancel = Gtk.Button(label="Cancel")
        cancel.connect("clicked", lambda *_: self.close())
        apply = Gtk.Button(label="Apply")
        apply.get_style_context().add_class("apply")
        apply.connect("clicked", self.on_apply)
        btns.pack_start(reset, False, False, 0)
        btns.pack_end(apply, False, False, 0)
        btns.pack_end(cancel, False, False, 0)
        box.pack_start(btns, False, False, 0)

        self.connect("key-press-event", self.on_key)

    def load(self, mods):
        for store in self.stores.values():
            store.clear()
        for m in mods:
            if m["section"] in self.stores:
                self.stores[m["section"]].append([m["id"], m["label"], not m["hidden"]])

    def on_toggle(self, _cell, path, store):
        store[path][2] = not store[path][2]

    def on_reset(self, *_):
        for f in (ORDER, HIDDEN):
            try:
                os.remove(f)
            except FileNotFoundError:
                pass
        self.load(read_modules())

    def on_apply(self, *_):
        os.makedirs(STATE_DIR, exist_ok=True)
        order, hidden = [], []
        for section in ("center", "right"):
            for row in self.stores[section]:
                order.append(row[0])
                if not row[2]:
                    hidden.append(row[0])
        with open(ORDER, "w") as f:
            f.write("\n".join(order) + "\n")
        with open(HIDDEN, "w") as f:
            f.write("".join(m + "\n" for m in hidden))
        subprocess.run([BAR, "apply"], check=False)
        self.close()

    def on_key(self, _w, ev):
        if ev.keyval == Gdk.KEY_Escape:
            self.close()


def main():
    settings = Gtk.Settings.get_default()
    if settings:
        settings.set_property("gtk-application-prefer-dark-theme", True)
    prov = Gtk.CssProvider()
    prov.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    win = Arrange()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
