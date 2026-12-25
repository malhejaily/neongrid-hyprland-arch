#!/bin/sh
# NEON//GRID autostart — runs once when Hyprland starts. Shared by Arch and FreeBSD;
# OS-specific services live in ~/.config/neongrid/os/bin/session-start.

# Share the Wayland env with D-Bus activated services (portals, notifications)
dbus-update-activation-environment --all 2>/dev/null ||
  dbus-update-activation-environment WAYLAND_DISPLAY XDG_CURRENT_DESKTOP HYPRLAND_INSTANCE_SIGNATURE 2>/dev/null

# OS services (FreeBSD: PulseAudio; Arch: nothing — PipeWire runs via systemd)
[ -x "$HOME/.config/neongrid/os/bin/session-start" ] && "$HOME/.config/neongrid/os/bin/session-start"

# Dark GTK theme, icons, cursor, fonts
gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'
gsettings set org.gnome.desktop.interface gtk-theme    'Adwaita-dark'
gsettings set org.gnome.desktop.interface icon-theme   'Papirus-Dark'
gsettings set org.gnome.desktop.interface cursor-theme 'Bibata-Modern-Ice'
gsettings set org.gnome.desktop.interface font-name    'Sans 11'   # = fontconfig's sans-serif (Chrome tabs / address bar, GTK apps)
hyprctl setcursor Bibata-Modern-Ice 24 >/dev/null 2>&1

# X11 apps render unscaled (xwayland.force_zero_scaling) — size their text via
# DPI instead. 96 * monitor scale (1.5 -> 144). Override in session.env: XFT_DPI=
SCALE=$(hyprctl monitors -j 2>/dev/null | jq -r '.[0].scale // 1')
printf 'Xft.dpi: %s\nXcursor.size: 24\n' "${XFT_DPI:-$(echo "$SCALE" | awk '{printf "%d", $1*96}')}" | xrdb -merge 2>/dev/null

# Wallpapers: generate the collection once, then restore the last choice
[ -f "$HOME/.config/hypr/wallpapers/neon-grid.png" ] || "$HOME/.config/hypr/scripts/make-wallpapers.sh"
"$HOME/.config/hypr/scripts/wallpaper.sh" restore
"$HOME/.config/hypr/scripts/workspace-name.sh" apply      # names given with SUPER + F2
"$HOME/.config/waybar/scripts/bar.sh" apply --no-reload   # bar layout (hidden icons)
python3 -I "$HOME/.config/hypr/scripts/grid.py" styles
"$HOME/.config/hypr/scripts/styled.sh" waybar &
"$HOME/.config/hypr/scripts/styled.sh" swaync &
hypridle &
python3 -I "$HOME/.config/hypr/scripts/grid.py" clipboard &
python3 -I "$HOME/.config/hypr/scripts/grid.py" watch &
[ -f "${XDG_STATE_HOME:-$HOME/.local/state}/neongrid/capsule-off" ] ||
  python3 -I "$HOME/.config/hypr/scripts/surface.py" listen &

# Tray tools (shown in waybar's tray): Wi-Fi switcher, Bluetooth, USB auto-mount
command -v nm-applet      >/dev/null && nm-applet --indicator &
command -v blueman-applet >/dev/null && blueman-applet &
command -v udiskie        >/dev/null && udiskie --tray &

# Polkit agent (path differs per distro)
for p in /usr/local/libexec/hyprpolkitagent /usr/lib/hyprpolkitagent/hyprpolkitagent \
         /usr/libexec/hyprpolkitagent /usr/lib/hyprpolkitagent; do
  [ -x "$p" ] && [ ! -d "$p" ] && { "$p" & break; }
done

sleep 2 && notify-send -i preferences-desktop-display "NEON//GRID ONLINE" "Welcome back, $(id -un). SUPER + / shows keybinds." &

# Welcome tour on the very first login (afterwards: SUPER + F1)
( sleep 3; python3 -I "$HOME/.config/hypr/scripts/tour.py" --first ) >/dev/null 2>&1 &
