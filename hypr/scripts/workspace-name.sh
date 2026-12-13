#!/bin/sh
# NEON//GRID workspace names — give the current workspace a name; it shows next to its icon on the bar.
#   workspace-name.sh             ask for a name for the current workspace (SUPER + F2)
#   workspace-name.sh set N NAME  name workspace N (empty NAME = remove the name)
#   workspace-name.sh apply       rename the open workspaces from the saved names (after login)
#   workspace-name.sh list        saved names
# Saved in ~/.local/state/neongrid/workspace-names (number|name). Hyprland reads the same file
# (hyprland.lua) so a workspace gets its name back whenever it is created again.
F="${XDG_STATE_HOME:-$HOME/.local/state}/neongrid/workspace-names"
mkdir -p "$(dirname "$F")"; touch "$F"
rename() { hyprctl dispatch "hl.dsp.workspace.rename({workspace = $1, name = \"$2\"})" >/dev/null 2>&1; }

case "$1" in
  list) cat "$F" ;;
  apply)
    OPEN=$(hyprctl workspaces -j 2>/dev/null | jq -r '.[].id')
    while IFS='|' read -r id name; do
      printf '%s\n' "$OPEN" | grep -qx "$id" && rename "$id" "$name"
    done < "$F" ;;
  set)
    ID=$2; case "$ID" in ''|*[!0-9]*) exit 1 ;; esac
    # keep it short and safe to put in the bar's config: no quotes, backslashes, bars or markup
    NAME=$(printf '%s' "$3" | tr -d '"\\|<>&\n' | sed 's/^ *//; s/ *$//' | cut -c1-20)
    case "$NAME" in *[!0-9]*) ;; *) NAME="" ;; esac          # a bare number would clash with workspace numbers
    grep -v "^$ID|" "$F" > "$F.tmp.$$"; [ -n "$NAME" ] && echo "$ID|$NAME" >> "$F.tmp.$$"; mv "$F.tmp.$$" "$F"
    rename "$ID" "${NAME:-$ID}"
    hyprctl reload >/dev/null 2>&1                           # refresh the name rules
    "$HOME/.config/waybar/scripts/bar.sh" apply ;;           # the bar's icon table is keyed by name
  ''|ask)
    ID=$(hyprctl activeworkspace -j 2>/dev/null | jq -r '.id'); [ "${ID:-0}" -gt 0 ] 2>/dev/null || exit 0
    CUR=$(awk -F'|' -v i="$ID" '$1 == i { print $2 }' "$F")
    pkill -x wofi && exit 0
    NONE="󰅖  No name"
    SEL=$( { [ -n "$CUR" ] && echo "$NONE"; printf '%s\n' work web code chat mail music games media files notes; } |
           wofi --dmenu --prompt "Name workspace $ID${CUR:+ ($CUR)} — pick or type" --location top_left --xoffset 14 --yoffset 52 \
                --width 360 --lines 8 --cache-file /dev/null --insensitive --matching contains 2>/dev/null) || exit 0
    [ "$SEL" = "$NONE" ] && SEL=""
    [ -n "$SEL" ] || [ -n "$CUR" ] || exit 0
    exec "$0" set "$ID" "$SEL" ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
