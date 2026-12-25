# Changelog

All notable changes to NEON//GRID for Arch Linux. Versions follow [Semantic Versioning](https://semver.org):

- **MAJOR** (3.0.0) — something needs your action (renamed files, removed features, new requirements)
- **MINOR** (2.4.0) — new features; `git pull` and log in again
- **PATCH** (2.3.1) — fixes only

Check your version with `./install.sh --version`. Each release is a git tag: `git checkout v2.3.0`
gives you exactly that version, `git checkout main` returns to the latest.

Versions before 2.3.0 were released in the combined Arch Linux + FreeBSD repository (now
archived); the entries below list only what applies to Arch Linux.

---

## [3.1.0] — 2026-12-25
### Added
- **Automatic gaming apps**: `SUPER + CTRL + G` → *Automatic gaming apps* lets you pick apps that
  turn the gaming profile on. It stays on until their last window closes, even on another
  workspace. Fullscreen Steam game and Gamescope detection can be switched off there.
- **Disk usage from the file manager**: in yazi, `g` then `u` opens `ncdu` in the current folder,
  largest items first. Deleting inside `ncdu` is permanent and skips the trash.
- **Trash shortcut**: in yazi, `g` then `t` opens the trash folder. `trash-restore` in a terminal
  puts files back where they were.
- New packages: `ncdu` and `trash-cli`.
### Fixed
- Chrome's tab titles and address bar (and other GTK apps' interface text) used the monospace
  terminal font; the interface font now follows the system sans-serif font, like web pages.

## [3.0.0] — 2026-12-18

- Install the additional packages in the README before upgrading from 2.x.
- Add desktop controls, appearance settings, workspace tools and an expanded welcome tour.
- Render a local Linux hardware report in an interactive offline 3D viewer.
- Add a bidirectional text reader for Foot and improve forecast readability.
- Refresh tour and status bar previews using sample data.

## [2.10.0] — 2026-12-13
### Added
- **Welcome tour**: on the first login a ten-page guided tour explains the essential keys,
  windows and workspaces, every part of the bar, screenshots and recordings, and where to change
  settings. Most pages have a *Try it* button that opens the real thing. `SUPER + F1` reopens it.

## [2.9.0] — 2026-12-13
### Added
- **Workspace names**: `SUPER + F2` (or right-click the workspace icons) gives the current
  workspace a name — pick a suggestion or type your own. The name shows next to the workspace's
  icon on the bar and is remembered across logins; *No name* removes it.

## [2.8.0] — 2026-12-13
### Added
- **Screen recording**: a camera icon on the bar (or `CTRL + Print`) records a region or the whole
  screen, with no sound, system audio or the microphone. While recording, the icon turns red and
  shows the elapsed time; click it to stop. Videos are saved to `~/Videos/Recordings` and the path
  is copied to the clipboard. New package: `wf-recorder`.
- **Prayer times on the bar**: a mosque icon showing the next prayer, its time and the
  hours:minutes left. Click it to use your location automatically or type a city or coordinates; choose the
  calculation method (Muslim World League, Umm al-Qura, Egyptian, Karachi, ISNA) and the Asr
  school. The times are calculated on your machine. At prayer time: a notification, three beeps
  and a flashing chip (no adhan); click the chip to stop the flashing. *Test the alert* in the
  menu shows it on demand.

## [2.7.0] — 2026-12-13
### Added
- **Timers on the bar clock**: right-click the clock for a **countdown** (presets, or type `90`,
  `20m`, `1h30m`, `45s`), an **alarm** (`07:30`, `7:30pm`) or a **stopwatch**. A chip next to the
  clock shows the time left while one runs; when time is up it turns red, a notification appears
  and the alarm sound plays until you click the chip. Timers survive a bar restart or re-login.
  New package: the freedesktop sound theme (for the alarm sound).
## [2.6.0] — 2026-12-12
### Added
- **Print from the file manager**: in yazi, `Ctrl+P` sends the selected files (or the hovered one)
  to the default printer and shows a notification. Needs a printer set up in CUPS; PDFs, images and
  text files print directly.
### Fixed
- **Opening a text file in yazi did nothing** when yazi was started with `SUPER + E`: `$EDITOR` is
  only set in the shell, and yazi's fallback `vi` may not be installed. It now falls back to
  neovim.

## [2.5.1] — 2026-12-11
### Changed
- Changelog tidied; no functional changes.

## [2.5.0] — 2026-12-11
### Added
- **USB guard icon on the bar** (optional — needs the `usbguard` package and service). When a
  new USB device is plugged in and blocked you get a notification and the shield turns amber; click
  it to **trust the device permanently**, allow it until unplugged, or keep it blocked. It shows what
  the device claims to be (storage, keyboard…) and warns when a storage device also acts as a
  keyboard. Trusting always asks for your password. One-time setup:
  `sudo usbguard add-user "$USER" --devices list,listen`, then restart `usbguard`.

## [2.4.0] — 2026-12-11
### Changed
- **The bar clock now shows the date next to the time** (e.g. `Fri 11 Dec  23:07`). Clicking it
  still switches to the long date with the year; hovering still shows the calendar.

## [2.3.0] — 2026-12-09
### Changed
- **Arch Linux now has its own repository** — this one. The combined Arch Linux +
  FreeBSD repository is archived; see *Moving from the combined repo* in the README to switch.
- The installer no longer asks which system you're on when only one is supported.
- README rewritten for Arch Linux: requirements, install steps, status bar, troubleshooting.
- Comments and docs no longer name specific hardware models.

## [2.2.2] — 2026-12-08
### Fixed
- The network icon escapes quotes and backslashes in Wi‑Fi names.

## [2.2.1] — 2026-12-08
### Fixed
- The network icon shows **connecting…** (amber) instead of *offline* while Wi‑Fi is joined but
  has no address yet.

## [2.2.0] — 2026-12-08
### Fixed
- Network speed no longer shows a negative number right after the interface restarts.

## [2.0.1] — 2026-12-08
### Fixed
- Bar icon menus no longer open half off-screen on scaled monitors.
- Right-clicking again closes an open menu instead of opening a second one.

## [2.0.0] — 2026-12-08
### Changed — action needed
- **Everything OS-specific moved into `os/<system>/`**: package list, package installer, system
  setup, `platform.env` and small `bin/` helpers (temperatures, network, power, updates, mixer).
  The shared configs no longer check which OS they run on.
  **After `git pull`, run `./install.sh --links-only` once** to create `~/.config/neongrid/os`.

### Fixed
- **Hiding / arranging bar icons now works reliably.** Changes restart the bar instead of reloading
  it in place, which sometimes kept a hidden icon or dropped another. `SUPER + SHIFT + R` does the same.
- `SUPER + A` falls back to `pulsemixer` / `wiremix` when ncpamixer (AUR) isn't installed.

## [1.5.0] — 2026-12-07
### Added
- Screenshots in the README.
- This changelog, a `VERSION` file, git tags for every release, and `./install.sh --version`.
- README: a **Status bar** section explaining every icon, the hidden-icons drawer and the
  drag & drop arrange window.

### Changed
- **License: GPL-3.0-or-later.**
- Arrange window: unticked *Show* boxes are clearly visible.

## [1.4.0] — 2026-12-07
### Added
- **Media controls** on the bar: ⏮ ⏯ ⏭ buttons + title, for any player (YouTube in a browser,
  VLC, mpv, cmus, Spotify…).
- Fixed-width title that **scrolls in its reading direction** (right-to-left scripts move left → right,
  Latin right → left), pauses at the start and stops while paused. Width: `MEDIA_WIDTH`.
- **Hidden icons**: right-click any icon → *Keep on the bar* / *Move to hidden icons*. Hover the
  **◀ arrow** next to the tray to slide them out.
- **Arrange icons** window: drag & drop to reorder the bar, tick which icons are shown.

### Changed
- Network speeds use a fixed width, so the bar no longer jumps around.
- Network tooltip shows the Wi‑Fi name (via NetworkManager).
- Icons that had their own right-click action (mixer, Do Not Disturb, check updates) keep it as a
  second item in the new right-click menu.
- New requirement: Python GTK 3 bindings.

## [1.3.0] — 2026-12-07
### Added
- Status bar: **now playing**, **free disk space**, **print queue** (hidden when idle),
  **keep-awake** toggle.
- Status bar: **wireless device battery** (mouse, keyboard, headset, controller).

## [1.2.0] — 2026-12-06
### Added
- **Update notifications** on the bar: pending Arch repo + AUR + Flatpak updates
  with a package list in the tooltip, a desktop notification when new ones appear, and click to
  update in a floating terminal.

### Fixed
- Missing CPU, RAM and CPU-temperature icons in the bar.

## [1.1.0] — 2026-12-05
### Added
- `./install.sh --uninstall` — removes the config links and restores your previous configs.
- README rewritten: requirements, step-by-step install, first login, keybinds, customising,
  troubleshooting.

## [1.0.0] — 2026-12-05
### Added
- First release: Hyprland (Lua config) with waybar, wofi, swaync, hyprlock / hypridle, hyprpaper,
  wlogout, foot + zsh + starship and a set of terminal apps; five generated NEON//GRID wallpapers.
- Interactive installer (5 confirmed steps, `--dry-run`, `--yes`, `--links-only`) and the ly login
  screen with NumLock on.
- Gaming: native-resolution XWayland games, VRR in fullscreen, no screen lock during fullscreen video.
- `ALT + Tab` window cycling (also leaves fullscreen), `SUPER + Tab` previous workspace.
- CPU temperature on the bar, yazi opens videos in VLC.
- GPU temperature and Wi‑Fi / Bluetooth / USB tray applets.
