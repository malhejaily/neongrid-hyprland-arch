#!/bin/sh
# Pending updates for waybar. OS part: ~/.config/neongrid/os/bin/updates-list and upgrade
# (Arch: repos + AUR, FreeBSD: pkg incl. base system); Flatpak is checked here on both.
#   updates.sh           JSON for waybar (checks every 30 min, right-click = check now)
#   updates.sh upgrade   run the upgrade in a terminal (waybar left-click)
# Sends a notification when new updates appear.
OSBIN="$HOME/.config/neongrid/os/bin"
STATE="${XDG_CACHE_HOME:-$HOME/.cache}/neongrid/updates.count"
refresh_bar() { pkill -RTMIN+8 waybar 2>/dev/null; }

if [ "$1" = upgrade ]; then
  printf '\033[1;35m==> NEON//GRID system update\033[0m\n\n'
  "$OSBIN/upgrade"
  if command -v flatpak >/dev/null; then printf '\n\033[1;35m==> Flatpak\033[0m\n'; flatpak update; fi
  refresh_bar
  printf '\n\033[1;36mDone — press Enter to close.\033[0m'; read -r _
  exit 0
fi

# "SOURCE|package ..." lines (retry a few times: at login the network may not be up yet)
ERR=0
for try in 1 2 3 4; do
  LIST=$("$OSBIN/updates-list" 2>/dev/null) && break
  [ $try = 4 ] && ERR=1 || sleep 30
done
command -v flatpak >/dev/null &&
  LIST=$(printf '%s\n' "$LIST"; timeout 60 flatpak remote-ls --updates --columns=application 2>/dev/null | grep . | sed 's/^/Flatpak|/')
LIST=$(printf '%s\n' "$LIST" | grep '|')
N=$(printf '%s\n' "$LIST" | grep -c .)

# Notify only when the number goes up
mkdir -p "$(dirname "$STATE")"
OLD=$(cat "$STATE" 2>/dev/null || echo 0)
if [ $ERR = 0 ]; then
  echo "$N" > "$STATE"
  [ "$N" -gt "$OLD" ] && notify-send -a "Updates" -i system-software-update \
    "$N update$( [ "$N" = 1 ] || echo s) available" "Click the 󰚰 icon in the bar to update." 2>/dev/null
fi

# Per-source counts, e.g. "pkg: 3   Flatpak: 0"
SRC=$(printf '%s\n' "$LIST" | awk -F'|' 'NF{c[$1]++} END{for (s in c) printf "%s: %d   ", s, c[s]}')
[ -z "$SRC" ] && SRC="nothing pending"
# Tooltip (Pango markup: escape & < >), max 20 package lines
esc() { sed -e 's/ -> / → /' -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' -e 's/"/\\"/g'; }
TOP=$(printf '%s\n' "$LIST" | cut -d'|' -f2- | grep . | head -20 | esc | awk '{printf "%s\\n", $0}')
[ "$N" -gt 20 ] && TOP="${TOP}… and $((N - 20)) more\\n"

if [ $ERR = 1 ]; then
  TEXT="󰚰 ?"; CLASS=error; TIP="Couldn't check for updates (offline?)\\nRight-click to try again"
elif [ "$N" = 0 ]; then
  TEXT="󰄬"; CLASS=updated; TIP="System is up to date\\n\\nRight-click: check again"
else
  TEXT="󰚰 $N"; CLASS=pending
  TIP="<b>$N updates available</b>\\n${SRC% }\\n\\n${TOP}\\nClick: update now   Right-click: check again"
fi
printf '{"text":"%s","tooltip":"%s","class":"%s"}\n' "$TEXT" "$TIP" "$CLASS"
