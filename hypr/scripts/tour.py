#!/usr/bin/env python3
"""NEON//GRID — welcome tour: a short guided walk through the desktop, shown on the first login.
Each page explains one area and most have a "Try it" button that opens the real thing.

  tour.py            open the tour (also: SUPER + F1)
  tour.py --first    open it only if it has never been finished or skipped (used by autostart.sh)

Finishing or skipping writes ~/.local/state/neongrid/tour-done, so it does not come back.
Needs Python 3 + GTK 3 bindings (Arch: python-gobject, FreeBSD: py3xx-pygobject)."""
import os
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~")
STATE = os.path.join(os.environ.get("XDG_STATE_HOME", HOME + "/.local/state"), "neongrid")
DONE = os.path.join(STATE, "tour-done")
if "--first" in sys.argv and os.path.exists(DONE):
    sys.exit(0)

import gi  # noqa: E402
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

GLib.set_prgname("neongrid-tour")          # Wayland app-id, used by the Hyprland float rule
HYPR = HOME + "/.config/hypr/scripts"
BAR = HOME + "/.config/waybar/scripts"
OSBIN = HOME + "/.config/neongrid/os/bin"


def unsupported():
    """Bar items this OS does not have (BAR_UNSUPPORTED in the platform file)."""
    try:
        for line in open(HOME + "/.config/neongrid/os/platform.env"):
            if line.startswith("BAR_UNSUPPORTED="):
                return line.split("=", 1)[1].strip().strip('"').split()
    except OSError:
        pass
    return []


SKIP = unsupported()
HAS_WIFI_MENU = os.access(OSBIN + "/wifi-menu", os.X_OK) or bool(shutil.which("nmtui"))
K = '<span color="#00e5ff"><b>{}</b></span>'.format            # a key or a thing to click
H = '<span color="#ff2bd6"><b>{}</b></span>'.format            # a heading inside a page


def rows(*pairs):
    return "\n".join(f"{K(k)}   {v}" for k, v in pairs)


def pages():
    p = []
    p.append(("WELCOME", "\n".join([
        "This is a keyboard-driven desktop: windows arrange themselves side by side,",
        "and almost everything has a key. This tour takes about two minutes.",
        "",
        f"{K('SUPER')} is the Windows key. Press SUPER + X for the control center.",
        "",
        f"Use {K('Next')} to continue. Most pages have a {K('Try it')} button that opens the",
        "real thing so you can see it; close what opens and come back here.",
        "",
        f"You can reopen this tour any time with {K('SUPER + F1')}.",
    ]), None))

    settings = ["python3", "-I", HYPR + "/settings.py"]
    p.append(("WINDOWS  /  SNAP AND SWITCH", "\n".join([
        rows(("SUPER + Y", "hover over a zone, then click to snap"),
             ("SUPER + CTRL + arrows", "place the window on a half screen"),
             ("SUPER + T", "return a snapped window to tiling"),
             ("SUPER + grave", "window picker • the backtick key")),
        "",
        "Use Tab or arrows to select a window, Enter to focus, Esc to close.",
        "The picker starts with layout diagrams. Optional previews capture visible",
        "areas in memory, including overlapping windows. Alt + Tab is unchanged.",
    ]), None))
    p.append(("STATUS, RECORDING AND LANGUAGE", "\n".join([
        rows(("SUPER + SHIFT + I", "show or hide island alerts"),
             ("SUPER + CTRL + M", "mute or unmute the microphone"),
             ("SUPER + CTRL + R", "choose a screen region and audio source"),
             ("CTRL + Print", "open the quick menu or stop a recording")),
        "",
        "Volume and brightness keys show a brief status overlay.",
        "Brightness adjusts the rendered image, not the monitor backlight.",
        "In Settings, choose العربية or English to switch the interface language.",
        "اختر العربية من أعلى نافذة الإعدادات لتغيير لغة الواجهة.",
    ]), ("Recording dashboard", settings + ["recorder"])))
    p.append(("ARABIC TEXT   /   النص العربي", "\n".join([
        rows(("CTRL + SHIFT + J", "open a readable copy of the visible Foot text"),
             ("CTRL + SHIFT + K", "read the selected terminal text")),
        "",
        "Open a new terminal after installation. The reader handles both Arabic",
        "and English in one line. Use Ctrl+C to copy selected text and Esc to close.",
        "انقر على الطقس لعرض الموقع والتوقعات بالعربية من اليمين إلى اليسار.",
        "Click Weather for the hourly report. Language follows Settings.",
    ]), ("Weather", ["python3", "-I", HYPR + "/rtl_view.py", "weather"])))
    p.append(("COMMAND CENTER", "\n".join([
        rows(("SUPER + X", "sensors, media, active audio streams and profiles"),
             ("SUPER + SHIFT + Space", "launch apps, search files or calculate"),
             ("SUPER + CTRL + G", "browse games and available launch options"),
             ("SUPER + CTRL + S", "local security records and update status")),
        "",
        "In Launcher, type = 12 * 8 for arithmetic or / report to find files.",
        "Click a result to open its folder. Quick controls opens the original panel.",
        "Security shows private login details. Keep it closed during screen sharing.",
    ]), ("Command center", settings + ["center"])))
    p.append(("APPEARANCE AND PRIVACY", "\n".join([
        rows(("SUPER + SHIFT + F5", "appearance, bar position and desktop widgets"),
             ("SUPER + CTRL + W", "preview and apply wallpapers"),
             ("SUPER + ALT + V", "load local history and star favorites")),
        "",
        "Preview lasts 15 seconds. Apply saves the style. Load previous then",
        "Apply to go back. Software dimming does not change monitor power.",
        "Expiry is optional. It deletes unstarred items 24 hours after detection.",
        "Stars do not prevent a manual wipe or eviction by cliphist.",
        "Changed configuration files are copied locally on a 15-minute check.",
    ]), ("Appearance", settings + ["style"])))
    p.append(("SETTINGS AND PERFORMANCE", "\n".join([
        rows(("SUPER + F12", "manage desktop profiles, sound and media"),
             ("SUPER + SHIFT + G", "live graphs, Steam and Faugus")),
        "",
        "Search Shortcuts by action or key. Health checks for missing tools",
        "and direct shortcut targets and reports available compositor errors.",
        "",
        "Performance and Command collect up to 60 samples while visible.",
        "Download and upload graphs use independent scales.",
    ]), ("Settings", settings)))
    p.append(("SESSION HEALTH", "\n".join([
        f"Open {K('SUPER + F12')} and choose {H('Health')}.",
        "",
        "Check the clipboard and profile watchers after signing in.",
        "The profile watcher checks selected windows and fullscreen games.",
        "It periodically rechecks them and can fall back to polling.",
        "",
        "Recording requests quiet notifications before capture starts.",
        "Focus or presentation mode keeps them quiet after recording stops.",
        "Optional tools are listed separately. Missing tools limit those features.",
    ]), ("Check session health", settings + ["checks"])))

    p.append(("ROLL BACK A CHANGE", "\n".join([
        f"Open {K('SUPER + F12')} and choose {H('Recovery')}.",
        "",
        "Select the newest phase first. Review the listed files before restoring.",
        "A later edit blocks restoration. Preserve your edit before continuing.",
        "The confirmation dialog defaults to Cancel.",
        "",
        "Only compatible snapshots stored on this computer appear here.",
        "Reapply changes in oldest-first order.",
        "Sign out and back in when you are finished.",
    ]), ("Review snapshots", settings + ["recovery"])))
    grid = ["python3", "-I", HYPR + "/grid.py"]
    p.append(("NEW  /  CONTROL CENTER", "\n".join([
        rows(("SUPER + X", "open controls, profiles and sound"),
             ("SUPER + I", "choose a network"),
             ("SUPER + F7", "select the default audio output"),
             ("SUPER + F6", "hardware dashboard • 3D anatomy on Linux"),
             ("SUPER + F8", "edit your saved notes in Nano")),
        "",
        "Click the diamond in Waybar to open the same panel.",
        "AUDIO IN and CAM show detected capture activity when available.",
        "Press Esc to close the panel.",
    ]), ("Control center", settings + ["center"])))
    p.append(("NEW  /  LIGHT AND COLOR", "\n".join([
        rows(("SUPER + F5", "match your wallpaper or choose a palette"),
             ("SUPER + F9", "toggle warm screen colors"),
             ("SUPER + F10", "toggle moving lights over your wallpaper")),
        "",
        "The accent follows the bar and notification styles after a fresh login.",
        "Open a new terminal or launcher with its shortcut to see the new color.",
        "Ambient lights pause for games, focus, presentations and recordings.",
        "Turn off the warm filter before color-sensitive work.",
    ]), ("Choose an accent", grid + ["palette"])))
    p.append(("NEW  /  REOPEN APPS", "\n".join([
        f"{K('SUPER + F11')}   Save current apps or review your saved plan.",
        "",
        "Save one entry per supported app per workspace, on desks 1 to 10.",
        "Review the list and reopen a single missing app or all listed entries.",
        "",
        "Supported apps include Foot, Chrome, Steam, btop, cmus, Yazi and notes.",
        "Custom terminal titles may be recognized as a plain terminal.",
        "The plan contains no browser URLs, document names or shell commands.",
        "Apps can reuse an existing window. Unsaved work is not recovered.",
    ]), ("Workspace plan", grid + ["sessions"])))
    p.append(("NEW  /  GET AROUND", "\n".join([
        rows(("SUPER + D", "see window layouts and switch desks"),
             ("SUPER + Z", "magnify the desktop or return to normal"),
             ("SUPER + SHIFT + P", "pin a floating window across workspaces"),
             ("SUPER + CTRL + Space", "cycle configured keyboard layouts"),
             ("SUPER + F5", "choose a desktop accent")),
        "",
        "Wallpaper follows your selection in SUPER + W.",
        "Day / night changes the accent at 06:00 and 18:00 local time.",
        "Your lock screen shows temperatures and the next available prayer.",
    ]), ("Workspace overview", grid + ["overview"])))
    p.append(("NEW  /  FOCUS AND GAMING", "\n".join([
        rows(("SUPER + F3", "pause notification banners"),
             ("SUPER + F4", "presentation mode also pauses clipboard history"),
             ("SUPER + G", "toggle manual gaming mode")),
        "",
        "Gaming disables blur and animations and requests quiet notifications.",
        "SUPER + CTRL + G → Automatic gaming apps. Select apps and save.",
        "Gaming stays on while any selected window is open, even in the background.",
        "Disable the fullscreen option to trigger only for selected apps.",
        "Turn Auto gaming off in the control center to use only the manual key.",
        "Recording also requests quiet notifications. Close sensitive windows",
        "before sharing your screen. These modes do not hide window contents.",
    ]), ("Profile controls", settings + ["center"])))
    p.append(("NEW  /  PRIVACY", "\n".join([
        rows(("SUPER + SHIFT + V", "pause or resume clipboard history"),
             ("SUPER + CTRL + V", "clear history after confirmation"),
             ("SUPER + SHIFT + E", "confirm before logging out")),
        "",
        "PRIVATE means the session watcher skips new copies. Existing entries",
        "remain available. Clear history does not clear the current clipboard.",
        "After installing the upgrade, sign out and back in to start the watcher.",
        "",
    ]), None))

    p.append(("THE FIVE KEYS YOU NEED", "\n".join([
        rows(("SUPER + Return", "open a terminal"),
             ("SUPER + Space", "launch an app — type its name"),
             ("SUPER + Q", "close the window"),
             ("SUPER + E", "file manager"),
             ("SUPER + /", "show every shortcut")),
        "",
        "If you remember only one, remember the last: the cheat-sheet lists all the rest.",
    ]), ("Show all shortcuts", [HYPR + "/keybinds.sh"])))

    p.append(("WINDOWS", "\n".join([
        "New windows split the screen automatically. You never have to place them.",
        "",
        rows(("SUPER + arrows", "move between windows"),
             ("SUPER + SHIFT + arrows", "swap two windows"),
             ("SUPER + F", "fullscreen"),
             ("SUPER + T", "make a window float (and back)"),
             ("SUPER + drag", "left button moves a window, right button resizes"),
             ("ALT + Tab", "cycle windows — also the way out of a fullscreen app")),
    ]), None))

    p.append(("WORKSPACES", "\n".join([
        "Workspaces are separate desks. The icons at the left of the bar show them.",
        "",
        rows(("SUPER + 1 … 0", "go to a workspace"),
             ("SUPER + SHIFT + 1 … 0", "send the window there"),
             ("SUPER + Tab", "back to the previous one"),
             ("SUPER + S", "scratchpad: a hidden desk that drops over any workspace"),
             ("SUPER + F2", "give this workspace a name; it shows on the bar")),
    ]), ("Name this workspace", [HYPR + "/workspace-name.sh"])))

    centre = [
        f"{H('Clock')}   click: full date · hover: calendar · {K('right-click')}: countdown, alarm, stopwatch.",
        "A green chip appears next to the clock while a timer runs; it turns red and rings",
        "when time is up. Click it to stop the sound.",
        "",
        f"{H('Weather')}   click for a forecast with Arabic text support.",
        "",
        f"{H('Prayer times')}   the mosque icon. Click it once to choose your location; it then",
        "shows the next prayer, its time and the time left. At prayer time it beeps and flashes.",
        "",
        f"{H('Now playing')}   previous / play-pause / next for whatever is playing.",
    ]
    p.append(("THE BAR — CENTRE", "\n".join(centre), ("Open the timer menu", [BAR + "/timer.sh", "menu"])))

    right = [
        f"{H('System')}   CPU, memory, disk and temperatures. They turn amber, then red, when high.",
        f"{H('Network')}   speed up and down" + (f"; click for Wi-Fi networks ({K('SUPER + I')})." if HAS_WIFI_MENU else "."),
        f"{H('Volume')}   scroll to change, click to mute, right-click for the mixer.",
        f"{H('Camera')}   screen recording — region or whole screen, with or without sound.",
        "It turns red with a timer while recording; click it again to stop.",
        f"{H('Updates')}   pink when updates are waiting; click to install them.",
        f"{H('Cup')}   keep-awake: stops the screen from locking during a film or a talk.",
        f"{H('Bell')}   notifications; {K('SUPER + N')} opens the list.",
    ]
    if "custom/usbguard" not in SKIP and shutil.which("usbguard"):
        right.append(f"{H('Shield')}   USB guard: a new USB device is blocked until you click here and trust it.")
    right.append(f"{H('Power')}   lock, log out, restart, shut down ({K('SUPER + Escape')}).")
    p.append(("THE BAR — RIGHT SIDE", "\n".join(right), ("Open the recording menu", [HYPR + "/record.sh", "menu"])))

    p.append(("TOO MANY ICONS?", "\n".join([
        f"{K('Right-click')} any icon on the bar → {K('Move to hidden icons')}.",
        f"Hidden icons wait behind the {K('◀')} arrow next to the tray: hover it and they slide out.",
        "Right-click a hidden icon to bring it back.",
        "",
        f"To change the order, right-click the {K('◀')} arrow → {K('Arrange icons')} and drag the rows.",
        "",
        "Some icons only appear when they have something to say: the timer, the print",
        "queue, a device battery.",
    ]), ("Arrange the icons", [BAR + "/bar.sh", "arrange"])))

    p.append(("SCREENSHOTS AND RECORDINGS", "\n".join([
        rows(("Print", "select an area, then draw on it and save"),
             ("SHIFT + Print", "the whole screen, saved at once"),
             ("CTRL + Print", "record the screen; press again to stop"),
             ("SUPER + V", "clipboard history")),
        "",
        "Screenshots go to  ~/Pictures/Screenshots  and to the clipboard.",
        "Recordings go to  ~/Videos/Recordings ; the file's path is copied to the clipboard.",
    ]), None))

    p.append(("LOOK, LOCK AND POWER", "\n".join([
        rows(("SUPER + W", "choose a wallpaper"),
             ("SUPER + SHIFT + W", "a random one"),
             ("SUPER + L", "lock the screen now"),
             ("SUPER + Escape", "power menu")),
        "",
        "The screen locks by itself after a few idle minutes; the cup icon on the bar",
        "pauses that.",
    ]), ("Choose a wallpaper", [HYPR + "/wallpaper.sh"])))

    p.append(("MAKE IT YOURS", "\n".join([
        f"{H('Apps on keys')}   {K('SUPER + B')} system monitor · {K('M')} music · {K('C')} calendar · {K('R')} news · {K('A')} mixer.",
        "",
        f"{H('Weather location')}   put a city name in  ~/.config/waybar/weather.location",
        "(empty = detected automatically).",
        "",
        f"{H('Two graphics cards or a 4K screen?')}   see  ~/.config/hypr/session.env",
        "",
        f"{H('After changing a config file')}   {K('SUPER + SHIFT + R')} reloads everything.",
        "",
        "The README in the dotfiles folder explains every part in detail.",
        "",
        f"That's the tour. Reopen it any time with {K('SUPER + F1')}.",
    ]), None))
    return p


CSS = b"""
window { background: #05080f; color: #c8f7ff; }
.title  { color: #00e5ff; font-weight: bold; font-size: 17px; }
.step   { color: #5c7a8a; }
.body   { font-size: 13px; }
button { background: #0a101c; color: #c8f7ff; border: 1px solid rgba(0, 229, 255, 0.35); border-radius: 8px; padding: 5px 16px; }
button:hover { border-color: #00e5ff; color: #ffffff; }
button:disabled { color: #33414d; border-color: rgba(0, 229, 255, 0.12); }
button.try  { border-color: #39ff88; color: #39ff88; }
button.next { border-color: #ff2bd6; color: #ff2bd6; }
button.skip { border-color: transparent; color: #5c7a8a; }
progressbar trough { background: #0a101c; min-height: 4px; border: none; }
progressbar progress { background: linear-gradient(90deg, #00e5ff, #ff2bd6); min-height: 4px; border: none; }
"""


class Tour(Gtk.Window):
    def __init__(self):
        super().__init__(title="NEON//GRID tour")
        self.set_default_size(700, 470)
        self.set_border_width(18)
        self.pages = pages()
        self.i = 0
        for a in sys.argv[1:]:               # --page=N: open on page N (for checking the pages)
            if a.startswith("--page="):
                self.i = max(0, min(len(self.pages) - 1, int(a.split("=", 1)[1]) - 1))

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(box)
        head = Gtk.Box(spacing=10)
        self.title = Gtk.Label(xalign=0)
        self.title.get_style_context().add_class("title")
        self.step = Gtk.Label(xalign=1)
        self.step.get_style_context().add_class("step")
        head.pack_start(self.title, True, True, 0)
        head.pack_end(self.step, False, False, 0)
        box.pack_start(head, False, False, 0)
        self.bar = Gtk.ProgressBar()
        box.pack_start(self.bar, False, False, 0)

        self.body = Gtk.Label(xalign=0, yalign=0, wrap=True, use_markup=True)
        self.body.set_line_wrap(True)
        self.body.get_style_context().add_class("body")
        box.pack_start(self.body, True, True, 6)

        self.try_btn = Gtk.Button()
        self.try_btn.get_style_context().add_class("try")
        self.try_btn.set_halign(Gtk.Align.START)
        self.try_btn.connect("clicked", self.on_try)
        box.pack_start(self.try_btn, False, False, 0)

        nav = Gtk.Box(spacing=8)
        self.skip = Gtk.Button(label="Skip the tour")
        self.skip.get_style_context().add_class("skip")
        self.skip.connect("clicked", lambda *_: self.finish())
        self.back = Gtk.Button(label="◀  Back")
        self.back.connect("clicked", lambda *_: self.go(-1))
        self.next = Gtk.Button()
        self.next.get_style_context().add_class("next")
        self.next.connect("clicked", lambda *_: self.go(1))
        nav.pack_start(self.skip, False, False, 0)
        nav.pack_end(self.next, False, False, 0)
        nav.pack_end(self.back, False, False, 0)
        box.pack_end(nav, False, False, 0)

        self.connect("key-press-event", self.on_key)
        self.connect("destroy", Gtk.main_quit)
        self.show_page()

    def show_page(self):
        title, body, action = self.pages[self.i]
        n = len(self.pages)
        self.title.set_text("▶ " + title)
        self.step.set_text(f"{self.i + 1} / {n}")
        self.bar.set_fraction((self.i + 1) / n)
        self.body.set_markup(body)
        self.action = action
        if action and os.access(action[1][0], os.X_OK):
            self.try_btn.set_label("▶  Try it: " + action[0])
            self.try_btn.show()
        else:
            self.try_btn.hide()
        self.back.set_sensitive(self.i > 0)
        self.next.set_label("Finish  ✓" if self.i == n - 1 else "Next  ▶")
        self.skip.set_visible(self.i < n - 1)
        self.next.grab_focus()

    def go(self, d):
        if self.i + d >= len(self.pages):
            return self.finish()
        self.i = max(0, self.i + d)
        self.show_page()

    def on_try(self, *_):
        if self.action:
            subprocess.Popen(self.action[1], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)

    def on_key(self, _w, ev):
        if ev.keyval in (Gdk.KEY_Right, Gdk.KEY_Return, Gdk.KEY_space):
            self.go(1)
        elif ev.keyval in (Gdk.KEY_Left, Gdk.KEY_BackSpace):
            self.go(-1)
        elif ev.keyval == Gdk.KEY_Escape:
            self.finish()
        else:
            return False
        return True

    def finish(self):
        os.makedirs(STATE, exist_ok=True)
        open(DONE, "w").write("done\n")
        self.destroy()


def main():
    prov = Gtk.CssProvider()
    prov.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    win = Tour()
    win.show_all()
    win.show_page()                      # show_all() re-shows widgets the page had hidden
    Gtk.main()


if __name__ == "__main__":
    main()
