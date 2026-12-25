# NEON//GRID — Hyprland dotfiles for Arch Linux

A sci-fi themed, keyboard-first [Hyprland](https://hyprland.org) desktop: neon cyan/magenta look,
a full status bar, and a set of terminal apps for everyday use. One installer sets it all up on
**Arch Linux**.

[![version](https://img.shields.io/github/v/tag/malhejaily/neongrid-hyprland-arch?label=version&color=ff2bd6)](CHANGELOG.md)
[![license](https://img.shields.io/badge/license-GPL--3.0-00e5ff)](LICENSE)
![Arch Linux](https://img.shields.io/badge/Arch%20Linux-supported-1793d1)

![Control Center shortcuts in the welcome tour](docs/screenshot.jpg)

*Preview of the Super + F1 tour, rendered from its shortcut list. The bar previews below use sample values.*

> 🐡 **On FreeBSD?** Use the FreeBSD edition:
> [neongrid-hyprland-freebsd](https://github.com/malhejaily/neongrid-hyprland-freebsd).

> Coming from the old combined repo (`hyperland-Arch-FreeBSD-Dotfiles`)? See
> [Moving from the combined repo](#moving-from-the-combined-repo).

---

## Contents
- [Desktop controls](#desktop-controls)
- [Hardware anatomy](#hardware-anatomy)
- [What you get](#what-you-get)
- [Requirements](#requirements)
- [Install (step by step)](#install-step-by-step)
- [First login](#first-login)
- [Keybinds](#keybinds)
- [Status bar](#status-bar)
- [Make it yours](#make-it-yours)
- [Update / uninstall](#update--uninstall)
- [Versions & changelog](#versions--changelog)
- [Troubleshooting](#troubleshooting)
- [Repository layout](#repository-layout)
- [License](#license)

---

## Desktop controls

Press **Super + F1** for the guided tour. Use **Super + X** to change audio output,
switch profiles or open settings. **Super + /** lists the full keyboard map.

| Shortcut | Action |
| --- | --- |
| Super + D | Find a workspace |
| Super + Shift + Space | Launch an app, find a file or calculate a result |
| Super + F3 / F4 | Toggle focus or presentation mode |
| Super + Shift + F5 | Adjust the desktop appearance |
| Super + F6 | Open the hardware dashboard |
| Super + F12 | Open settings, health checks and local recovery |
| Super + Ctrl + S | Review security indicators |
| Super + Shift + V | Pause or resume clipboard history |
| Super + Ctrl + Space | Cycle configured keyboard layouts |

In Foot, use **Ctrl + Shift + J** for visible text or **Ctrl + Shift + K** for a selection.
The reader handles mixed Arabic and English. Click the weather icon for a forecast
with right-to-left text support. Change the settings interface language separately in **Super + F12**.

Recovery lists compatible local snapshots when available. Keep a backup of your
configuration before upgrading. Service indicators alone cannot verify firewall rules.

## Hardware anatomy

Choose **Super + F6 → 3D anatomy** to generate a fresh report on the computer
you are using. Drag to rotate, scroll to zoom, choose **Exploded** to separate
the parts, or double-click a component to inspect it. Press **Esc** to return.

![Exploded desktop assembly rendered by the offline 3D viewer](docs/hardware.png)

To use the viewer independently, run this command from the checkout on Linux.

```sh
python3 -I hypr/scripts/hardware.py
```

The [HTML template](hypr/scripts/hardware.html) opens in demo mode by itself.
The Python launcher reads local Linux device information and opens a private
copy in your default browser. Add `--no-open` to print the output path instead.

- The report lists available CPU, memory, board, graphics, fixed storage, PCI
  network and display details. Detection depends on hardware and driver support.
- The desktop model illustrates component placement. Laptop layouts, fan counts,
  dimensions and hidden components can differ. Unknown parts remain labeled.
- The viewer works offline and omits serial numbers, usernames, network addresses
  and disk contents. Device models can still identify a machine. Keep
  `~/.cache/neongrid/hardware.html` private and delete it when finished.

**Upgrading from 2.x** — Install the additional dependencies before signing back in.
A browser registered with `xdg-open` is needed to launch the viewer.

```sh
sudo pacman -S --needed gtk3 gtk-layer-shell python-cairo pciutils xdg-utils noto-fonts nano
```

## What you get

| Piece | Tool |
|---|---|
| Window manager | **Hyprland** (Lua config: `hypr/hyprland.lua`) — tiling, animations, blur, scratchpad |
| Login screen | **ly** (terminal-style login manager), NumLock on at boot |
| Status bar | **waybar** — workspaces, date + clock + calendar, **countdown / alarm / stopwatch**, weather, **prayer times**, now playing with ⏮ ⏯ ⏭ buttons and a scrolling title, CPU, RAM, free disk, temperatures, network, volume, print queue, **pending updates**, **screen recording**, keep-awake toggle, tray, notifications, power. Icons can be hidden behind an arrow and reordered by drag & drop |
| App launcher, clipboard, cheat-sheet | **wofi** |
| Notifications | **swaync** |
| Lock, idle, wallpaper | **hyprlock** (locks after 10 min idle), **hypridle**, **hyprpaper** + wallpaper picker with thumbnails |
| Power menu | **wlogout** — lock, logout, reboot, shutdown |
| Terminal & shell | **foot** + **zsh** (autosuggestions, syntax highlighting) + **starship** prompt + fzf + zoxide |
| Everyday terminal apps | yazi (files), neovim, btop (system monitor), cmus (music), newsboat (RSS), calcurse (calendar), audio mixer, lazygit, fastfetch, cava |
| Screenshots | grim + slurp + swappy (draw on them before saving) |
| Arch extras | Wi‑Fi / Bluetooth / USB applets in the tray, wireless mouse / keyboard / headset battery, GPU temperature (AMD / NVIDIA), AUR + Flatpak updates |

Five sci-fi wallpapers are generated on install. Optionally the installer downloads ~150 more
from [JaKooLit/Wallpaper-Bank](https://github.com/JaKooLit/Wallpaper-Bank).

---

## Requirements

| | |
|---|---|
| System | Up-to-date Arch Linux (any kernel) |
| GPU | AMD or Intel work out of the box. NVIDIA needs its own driver setup first ([Hyprland wiki](https://wiki.hyprland.org/Nvidia/)) |
| Hyprland | 0.56 or newer (uses the Lua config) |
| Account | A normal user with `sudo` rights |
| Network | Internet connection (packages are downloaded) |

> 💡 Already using another desktop (KDE, GNOME…)? That's fine — Hyprland is added as an extra
> session. The installer only replaces your login manager if you say yes.

---

## Install (step by step)

### 1. Get the files

```sh
sudo pacman -S --needed git
git clone https://github.com/malhejaily/neongrid-hyprland-arch.git ~/dotfiles
cd ~/dotfiles
```

### 2. (Optional) Preview first
See every command the installer would run, without changing anything:
```sh
./install.sh --dry-run --yes
```

### 3. Run the installer
Run it as **your normal user** (not root) — it asks for your password when it needs it.
```sh
./install.sh
```

It shows the NEON//GRID banner and asks **yes/no before each step** (Enter = yes):

| Step | What happens |
|---|---|
| 1/5 Packages | pacman packages + AUR extras (offers to build `yay` if you have no AUR helper) |
| 2/5 System setup | `os/arch/setup.sh`: enables the **ly** login screen, NetworkManager and Bluetooth; offers to disable another login manager (SDDM, GDM…) |
| 3/5 Link configs | Links each config folder into `~/.config` — **your existing configs are kept** as `*.bak-<date>` |
| 4/5 Session & extras | Adds “Hyprland (NEON//GRID)” to the login screen, generates wallpapers, NumLock on, offers zsh as your shell |
| 5/5 Wallpaper-Bank | Optional ~1 GB wallpaper download (skip with `n`) |

Installer options:

| Option | What it does |
|---|---|
| `--dry-run` | Show what would run, change nothing |
| `--yes` | Answer yes to every step (no questions) |
| `--links-only` | Only link the configs (packages already installed) |
| `--uninstall` | Remove the links and restore your previous configs |
| `--version` | Show the installed version |

### 4. Reboot
```sh
sudo reboot
```
At the **ly** login screen, choose **Hyprland (NEON//GRID)** (use ←/→ to change session),
type your password, and press Enter.

---

## First login

0. A **welcome tour** opens by itself on your first login: ten short pages on the keys, the bar
   and where things are saved, most with a *Try it* button. Reopen it any time with **`SUPER + F1`**.
1. Press **`SUPER + /`** — a cheat-sheet of every shortcut. (`SUPER` is the Windows key.)
2. Press **`SUPER + Return`** to open a terminal, **`SUPER + Space`** to launch apps.
3. Press **`SUPER + W`** to choose a wallpaper.
4. Wi‑Fi, Bluetooth and USB drives: use the icons in the **tray** on the right of the bar.
5. Check your machine-specific settings — see [Make it yours](#make-it-yours) (multi-GPU
   machines and 4K screens in particular).

---

## Keybinds

`SUPER` = Windows key. Full list on screen with **`SUPER + /`** (source: [`hypr/keybinds.txt`](hypr/keybinds.txt)).

| Apps | | Windows | |
|---|---|---|---|
| `SUPER + Return` | Terminal | `SUPER + Q` | Close window |
| `SUPER + Space` | App launcher | `SUPER + F` | Fullscreen |
| `SUPER + E` | File manager (yazi; `Ctrl+P` prints, `g` `u` disk usage, `g` `t` trash) | `SUPER + T` | Float / tile |
| `SUPER + B` | System monitor | `SUPER + ←↑→↓` | Move focus |
| `SUPER + M` | Music (cmus) | `SUPER + SHIFT + ←↑→↓` | Swap windows |
| `SUPER + V` | Clipboard history | `SUPER + mouse drag` | Move (left) / resize (right) |
| `SUPER + N` | Notifications | `ALT + Tab` | Cycle windows (also leaves fullscreen) |
| `SUPER + A` | Audio mixer | | |

| Workspaces | | System | |
|---|---|---|---|
| `SUPER + 1…0` | Go to workspace | `SUPER + L` | Lock screen |
| `SUPER + SHIFT + 1…0` | Move window there | `SUPER + Escape` | Power menu |
| `SUPER + Tab` | Previous workspace | `SUPER + SHIFT + R` | Reload config + restart the bar |
| `SUPER + S` | Scratchpad | `Print` | Screenshot an area (annotate) |
| `SUPER + scroll` | Cycle workspaces | `SHIFT + Print` | Screenshot full screen |

Screenshots are saved in `~/Pictures/Screenshots` and copied to the clipboard.

**Name a workspace:** press `SUPER + F2` (or right-click the workspace icons) and pick or type a
name such as `work` or `web`. It appears next to that workspace's icon on the bar and is
remembered across logins. Choose *No name* to remove it.

---

## Status bar

![Bar centre: clock, weather and media controls](docs/bar-center.png)
![Bar preview with resource indicators, volume, notifications and power](docs/bar-right.png)

| Icon | Shows | Click | Right-click |
|---|---|---|---|
| 󰣇 Launcher | — | App launcher | Keybind cheat-sheet |
| Clock | Date and time (calendar on hover) | Switch to date | **Timer menu**: countdown, alarm, stopwatch |
| Timer | Only while a timer runs: time left, alarm time or stopwatch; turns red and rings when time is up | Dismiss when ringing, otherwise the timer menu | Timer menu |
| Weather | Temperature (forecast on hover) | Full forecast in a terminal | Icon menu |
| Prayer times | Its own mosque icon: next prayer, its time and the hours:minutes left (all of today's times on hover) | Settings: **use my location** or **type a city / coordinates**, calculation method, Asr school, alert on/off. Flashing at prayer time: click to stop | Icon menu |
| ⏮ ⏯ ⏭ + title | Now playing in any app (YouTube, VLC, cmus…); long titles scroll in their reading direction | Buttons control playback; scroll on the title = next / previous | Icon menu |
| CPU / RAM | Usage % (amber / red when high) | btop | Icon menu |
| Disk | Free space on `/` | Disk overview (duf) | Icon menu |
| CPU / GPU temp | Temperature (amber / red when hot) | — | Icon menu |
| Network | Fixed-width ↓ / ↑ speed, Wi‑Fi name on hover | — (use the tray's network applet) | Icon menu |
| Volume | Volume % | Mute | Menu → open mixer |
| Device battery | Wireless mouse / keyboard / headset battery (lowest shown) | — | Icon menu |
| Print queue | Jobs printing (hidden when idle) | Printer settings | Icon menu |
| Screen recording | Camera; red with the elapsed time while recording | **Record a region or the screen** (choose the sound: none, system audio, microphone); click again to stop | Icon menu |
| USB guard | Shield; turns amber with a count when a new USB device is blocked (optional, needs `usbguard`) | **Trust permanently / allow until unplugged** (asks for your password) | Icon menu |
| Updates | Pending updates (✓ when up to date) | Update everything | Menu → check now |
| Keep awake | ☕ glows when the screen won't lock | Toggle | Icon menu |
| **◀ arrow** | Your hidden icons — **hover** to slide them out | — | Show / hide list + **Arrange icons** |
| Tray | Apps running in the background | App menus | App menus |
| Notifications / Power | Notification centre, power menu | Open | DND (via menu) |

### Hide icons you rarely need
**Right-click an icon** → *Move to hidden icons ◀* (one click). It moves behind the **◀ arrow**
next to the tray; **hover the arrow** and hidden icons slide out. Right-click a hidden icon →
*Keep on the bar* to bring it back. Icons that already had a right-click action (mixer,
Do Not Disturb, check for updates…) keep it in that menu. Right-click again (or press `Esc`) to
close a menu without choosing.

### Arrange icons (drag & drop)
Right-click the **◀ arrow** → **Arrange icons (drag & drop)…**

- Drag rows by the ⠿ handle — top of the list = left on the bar.
- Tick **Show** to keep an icon on the bar, untick to hide it behind the arrow.
- **Apply** saves, **Reset to default** restores the original order with everything shown.

### Update notifications
The updates icon checks every 30 minutes (Arch repos + AUR + Flatpak), lists the packages on
hover and sends a desktop notification when new updates appear. Click it to update in a
floating terminal.

---

## Make it yours

All configs live in `~/dotfiles` and are **linked** into `~/.config`, so edit them in either
place. Press `SUPER + SHIFT + R` after a change: it reloads Hyprland and restarts the bar.

| I want to… | Edit |
|---|---|
| Change keybinds, gaps, animations, window rules | `hypr/hyprland.lua` (and `hypr/keybinds.txt` for the cheat-sheet) |
| Set my monitor resolution / scale | `hypr/hyprland.lua` → the `hl.monitor` line (default: best mode, auto scale) |
| Change keyboard layout | `hypr/hyprland.lua` → `kb_layout = "us"` (e.g. `"us,de"`) |
| Hide or reorder bar icons | Right-click an icon, or right-click the **◀ arrow** → *Arrange icons* ([above](#status-bar)) |
| Change bar modules or colours | `waybar/config.jsonc`, `waybar/style.css` |
| Change what's specific to Arch Linux | `os/arch/` — `bin/` helpers, `platform.env` (`BAR_UNSUPPORTED` hides bar items this system can't show), package list |
| Set my weather city | `echo "London" > ~/.config/waybar/weather.location` (empty = detect from IP) |
| Change the lock timeout | `hypr/hypridle.conf` (`timeout = 600` seconds) |
| Add my own wallpapers | Put images in `~/Pictures/wallpapers/` (subfolders are fine) and press `SUPER + W` |

### Machine-specific settings (session.env)
`~/.config/hypr/session.env` is created on first install and is **not tracked by git**, so your
settings survive updates. Uncomment what you need, then log out and back in:

```sh
# Two GPUs (e.g. laptop iGPU + dGPU, or desktop CPU graphics + graphics card):
# use the card your monitor is plugged into. Find it with: ls -l /dev/dri/by-path
export AQ_DRM_DEVICES=/dev/dri/card1

# 4K / scaled monitor: make Steam's window the right size (match your scale)
export STEAM_FORCE_DESKTOPUI_SCALING=1.5

# Text size of older X11 apps (default: 96 × your monitor scale)
XFT_DPI=144

# Width of the scrolling song/video title (characters, default 24).
# Also raise "min-length"/"max-length" of custom/media in waybar/config.jsonc (width + 3).
export MEDIA_WIDTH=40
```

### Your bar layout
Icon order and hidden icons are saved per user in `~/.local/state/neongrid/` (`waybar-order`,
`waybar-hidden`) — not in this repo, so `git pull` never overwrites them. The bar is rebuilt from
them at login by `waybar/scripts/bar.sh apply` (run it yourself after editing those files).

### Shell aliases to know
The zsh config swaps some classic commands for modern ones: `ls`→`eza`, `cat`→`bat`,
`du`→`dust`, `df`→`duf`, `ps`→`procs`, `top`→`btop`, `vim`→`nvim`.
The original is always available with `command`, e.g. `command ps aux`.

---

## Update / uninstall

**Update**
```sh
cd ~/dotfiles && git pull
```
Configs are links, so changes apply right away (press `SUPER + SHIFT + R`). Read the
[changelog](CHANGELOG.md) entry first if the **major** version changed. If the package list
changed, run `./install.sh` again and answer yes to step 1 only.

**Uninstall** — remove the links and put your old configs back:
```sh
cd ~/dotfiles && ./install.sh --uninstall
```
Installed packages stay; remove them with `sudo pacman -Rs …` if you want.

### Moving from the combined repo
The old `hyperland-Arch-FreeBSD-Dotfiles` repo is archived (read-only); this repo continues it
for Arch Linux only, from version 2.3.0. To switch, clone this repo and re-link — your bar layout,
`session.env` and wallpapers are kept:
```sh
mv ~/dotfiles ~/dotfiles-old
git clone https://github.com/malhejaily/neongrid-hyprland-arch.git ~/dotfiles
cd ~/dotfiles && ./install.sh --links-only
rm -rf ~/dotfiles-old          # once everything works
```

---

## Versions & changelog

Every release has a version number (`MAJOR.MINOR.PATCH`) and a matching git tag. What changed in
each version — and what to expect when you update — is in **[CHANGELOG.md](CHANGELOG.md)**.

| Version change | Meaning | What you do |
|---|---|---|
| **PATCH** (2.3.0 → 2.3.1) | Fixes only | `git pull` |
| **MINOR** (2.3 → 2.4) | New features, nothing breaks | `git pull`, then log out and in |
| **MAJOR** (2.x → 3.0) | Something needs your action | Read the changelog entry first |

```sh
cd ~/dotfiles
./install.sh --version          # the version you have
git fetch --tags && git tag     # all released versions
git checkout v2.3.0             # use a specific version …
git checkout main               # … or go back to the latest
```

To hear about new versions, click **Watch → Custom → Releases** on the GitHub page.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Black screen or Hyprland won't start on a PC with two GPUs | Set `AQ_DRM_DEVICES` in `~/.config/hypr/session.env` to the card your monitor uses ([above](#machine-specific-settings-sessionenv)) |
| “Hyprland (NEON//GRID)” missing at login | Run `./install.sh` and answer yes to step 4; make sure ly is enabled: `systemctl status ly@tty2` |
| Games or Steam look tiny on a 4K screen | Set `STEAM_FORCE_DESKTOPUI_SCALING` in `session.env`; games already render at native resolution |
| Weather shows `--` | No internet yet, or set your city in `~/.config/waybar/weather.location` |
| Updates icon shows `?` | The check failed (usually no internet yet); right-click it → check now |
| GPU temperature shows `--` | Only AMD (amdgpu) and NVIDIA (`nvidia-smi`) are read |
| A config error banner appears at the top | Check it with `Hyprland --verify-config`; your last edit to `hypr/hyprland.lua` is usually the cause |
| See logs | `journalctl --user -b`; Hyprland: `hyprctl rollinglog` |

### Arch notes
- Audio is PipeWire (`pipewire-pulse`); `SUPER + A` opens ncpamixer, or pulsemixer / wiremix if
  ncpamixer (AUR) isn't installed.
- The power menu uses `systemctl`. Suspend works if your GPU resumes correctly — add a suspend
  button in `wlogout/layout` if you want one.
- CPU temperature comes from `/sys/class/hwmon` (k10temp / coretemp).

---

## Repository layout

```
install.sh              interactive installer
VERSION, CHANGELOG.md   current version and what changed in each release
docs/                   screenshots used in this README
os/arch/           everything specific to Arch Linux:
  packages.txt            package list
  install-packages.sh     installs that list
  setup.sh                system setup: login screen, services
  platform.env            bar items this system can't provide, session folder
  bin/                    small helpers used by the bar, power menu and autostart
                        install.sh links it to ~/.config/neongrid/os; the configs below
                        only call ~/.config/neongrid/os/bin/…
hypr/                   Hyprland config, lock/idle, scripts (wallpapers, screenshots, power…)
waybar/ wofi/ swaync/   bar, launcher, notifications (+ waybar scripts)
wlogout/ foot/ zsh/ starship/ yazi/ btop/ cava/ fastfetch/   app configs
bin/ session/           Hyprland launcher + login-screen entry
```

---

## License

**GPL-3.0-or-later** — see [LICENSE](LICENSE). You may use, change and share these dotfiles; if you
share a modified version, it must stay under the GPL and include its source.

Wallpapers downloaded by `get-wallpaper-bank.sh` belong to their respective artists and are not
part of this repository.
