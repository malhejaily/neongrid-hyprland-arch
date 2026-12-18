#!/bin/sh
# NEON//GRID bar layout manager — which icons stay on the bar and which go behind the ◀ arrow.
#   bar.sh apply            rebuild the bar layout from your choices and restart waybar
#   bar.sh menu MODULE      right-click menu of one icon: keep on bar / move to hidden (+ its own action)
#   bar.sh manage           list every icon; pick one to show or hide it, or open "Arrange icons"
#   bar.sh arrange          drag & drop window to reorder icons and choose which are shown
#   bar.sh list             module|label|section|hidden(0/1), in the current order (used by arrange)
# Your choices (not tracked by git), one module name per line in ~/.local/state/neongrid/:
#   waybar-hidden  icons behind the ◀ arrow      waybar-order  icon order (left to right)
# The layout is written to ~/.cache/neongrid/waybar-layout.json, which waybar/config.jsonc includes.
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/neongrid/waybar-hidden"
ORDER="${XDG_STATE_HOME:-$HOME/.local/state}/neongrid/waybar-order"
LAYOUT="${XDG_CACHE_HOME:-$HOME/.cache}/neongrid/waybar-layout.json"
mkdir -p "$(dirname "$STATE")" "$(dirname "$LAYOUT")"; touch "$STATE"

# Hover the ◀ arrow (it sits just left of the tray) to slide the hidden icons out.
# Hideable icons, in bar order: module|label|where it lives when shown|extra menu item|its command
MODULES='custom/weather|Weather|center||
custom/prayer|Prayer times|center|󱠧  Prayer time settings…|~/.config/waybar/scripts/prayer.sh menu
group/media|Now playing|center||
cpu|CPU usage|right||
memory|RAM usage|right||
disk|Disk space|right||
custom/cputemp|CPU temperature|right||
custom/gputemp|GPU temperature|right||
custom/net|Network speed|right||
pulseaudio|Volume|right|󰕾  Open audio mixer|foot -T mixer -e ~/.config/neongrid/os/bin/mixer
custom/devbattery|Device battery|right||
custom/printq|Print queue|right||
custom/record|Screen recording|right||
custom/usbguard|USB guard|right||
custom/updates|Updates|right|󰑐  Check for updates now|pkill -RTMIN+8 waybar
idle_inhibitor|Keep awake|right||
tray|Tray (Wi-Fi, Bluetooth, USB)|right||
custom/notifications|Notifications|right|󰂛  Toggle Do Not Disturb|swaync-client -d -sw'

# Workspace icons (number|icon) — a workspace named with SUPER + F2 shows "icon  name"
WS_ICONS='1|
2|󰈹
3|
4|󰝚
5|󰭹'
WS_URGENT=''; WS_DEFAULT=''
WS_NAMES="${XDG_STATE_HOME:-$HOME/.local/state}/neongrid/workspace-names"      # id|name per line

# Drop items this OS can't provide (BAR_UNSUPPORTED in ~/.config/neongrid/os/platform.env),
# so they are never on the bar, in the hidden drawer, or offered in the menus.
BAR_UNSUPPORTED=""
[ -f "$HOME/.config/neongrid/os/platform.env" ] && . "$HOME/.config/neongrid/os/platform.env"
for m in $BAR_UNSUPPORTED; do
  MODULES=$(printf '%s\n' "$MODULES" | awk -F'|' -v m="$m" '$1 != m')
done

# Restart waybar so it rebuilds the bar from the new layout. (Its SIGUSR2 in-place reload
# rebuilds the modules wrongly — shows a hidden icon, drops another — and leaks scripts.)
# Hyprland starts the new waybar, so this also works when called from a waybar click.
restart_waybar() {
  hyprctl dispatch 'hl.dsp.exec_cmd("pkill -x waybar; i=0; while pgrep -x waybar >/dev/null && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; ~/.config/hypr/scripts/styled.sh waybar")' >/dev/null 2>&1 ||
    { pkill -x waybar; sleep 0.5; ~/.config/hypr/scripts/styled.sh waybar >/dev/null 2>&1 & }
}

# MODULES lines in the user's saved order; icons not in the order file keep their default spot at the end
ordered() {
  { [ -s "$ORDER" ] && while IFS= read -r m; do printf '%s\n' "$MODULES" | awk -F'|' -v m="$m" '$1 == m'; done < "$ORDER"
    printf '%s\n' "$MODULES"; } | awk -F'|' 'NF && !seen[$1]++'
}
is_hidden() { grep -qxF "$1" "$STATE"; }
field() { printf '%s\n' "$MODULES" | awk -F'|' -v m="$1" -v f="$2" '$1 == m { print $f; exit }'; }
toggle() {
  if is_hidden "$1"; then grep -vxF "$1" "$STATE" > "$STATE.tmp"; mv "$STATE.tmp" "$STATE"
  else echo "$1" >> "$STATE"; fi
  "$0" apply
}
jlist() { awk 'BEGIN{ORS=""} {printf "%s\"%s\"", (NR > 1 ? ", " : ""), $0}'; }

pick() { # pick PROMPT LINES < choices — small wofi menu near the mouse pointer
  # A menu is already open: this click closes it (otherwise menus pile up on top of each other)
  pkill -x wofi && exit 0
  set -- "$1" "$2" "$(hyprctl cursorpos 2>/dev/null | tr -d ' ')"
  X=${3%,*}; [ -n "$X" ] || X=1200
  # Keep the 320px menu inside the monitor under the pointer (logical size = pixels / scale)
  EDGE=$(hyprctl monitors -j 2>/dev/null | jq -r --argjson x "$X" \
    '[.[] | select(.x <= $x and $x < .x + (.width / .scale)) | .x + (.width / .scale)][0] // empty | floor')
  X=$((X - 160)); [ -n "$EDGE" ] && [ $X -gt $((EDGE - 334)) ] && X=$((EDGE - 334)); [ $X -lt 0 ] && X=0
  wofi --dmenu --prompt "$1" --location top_left --xoffset "$X" --yoffset 52 \
       --width 320 --lines "$2" --cache-file /dev/null --insensitive \
       -D single_click=true -D hide_search=true -D hide_scroll=true 2>/dev/null
}

case "$1" in
  apply)
    ORD=$(ordered)
    VIS_C=$(printf '%s\n' "$ORD" | awk -F'|' '$3 == "center" {print $1}' | grep -vxFf "$STATE")
    VIS_R=$(printf '%s\n' "$ORD" | awk -F'|' '$3 == "right"  {print $1}' | grep -vxFf "$STATE")
    HID=$(printf '%s\n' "$ORD" | cut -d'|' -f1 | grep -xFf "$STATE")
    # The ◀ drawer goes just left of the tray (Wi-Fi, Bluetooth…), or before the power button
    RIGHT=$(printf '%s\n' "$VIS_R" | awk 'BEGIN{p=0} $0 == "tray" && !p {print "group/hidden"; p=1} NF {print} END{if (!p) print "group/hidden"}')
    {
      echo '{'
      printf '  "modules-center": [%s],\n' "$( { echo clock; echo custom/timer; printf '%s\n' "$VIS_C"; } | grep . | jlist)"
      printf '  "modules-right": [%s],\n' "$( { printf '%s\n' "$RIGHT"; echo custom/power; } | grep . | jlist)"
      # Workspaces: icons are looked up by workspace NAME, so a named workspace gets its own entry
      echo '  "hyprland/workspaces": {'
      echo '    "format": "{icon}",'
      printf '    "format-icons": {'
      printf '%s\n' "$WS_ICONS" | awk -F'|' '{ printf "\"%s\": \"%s\", ", $1, $2 }'
      [ -s "$WS_NAMES" ] && awk -F'|' -v icons="$WS_ICONS" -v def="$WS_DEFAULT" '
        BEGIN { n = split(icons, a, "\n"); for (i = 1; i <= n; i++) { split(a[i], kv, "|"); ic[kv[1]] = kv[2] } }
        $1 ~ /^[0-9]+$/ && $2 != "" { gsub(/["\\]/, "", $2); i = (($1 in ic) ? ic[$1] : def); printf "\"%s\": \"%s%s\", ", $2, (i == "" ? "" : i "  "), $2 }' "$WS_NAMES"
      printf '"urgent": "%s", "default": "%s"},\n' "$WS_URGENT" "$WS_DEFAULT"
      echo '    "persistent-workspaces": { "*": 5 },'
      echo '    "on-click-right": "~/.config/hypr/scripts/workspace-name.sh",'
      echo "    \"on-scroll-up\": \"hyprctl dispatch 'hl.dsp.focus({workspace = \\\"e+1\\\"})'\","
      echo "    \"on-scroll-down\": \"hyprctl dispatch 'hl.dsp.focus({workspace = \\\"e-1\\\"})'\""
      echo '  },'
      echo '  "group/hidden": {'
      echo '    "orientation": "inherit",'
      echo '    "drawer": { "transition-duration": 350, "click-to-reveal": false, "transition-left-to-right": false, "children-class": "hidden-icon" },'
      printf '    "modules": [%s]\n' "$( { echo custom/reveal; printf '%s\n' "$HID"; } | grep . | jlist)"
      echo '  }'
      echo '}'
    } > "$LAYOUT"
    [ "$2" = --no-reload ] || restart_waybar
    ;;
  menu)
    M=$2; LABEL=$(field "$M" 2); [ -n "$LABEL" ] || exit 1
    if is_hidden "$M"; then OPT="󰈈  Keep on the bar"; else OPT="󰈉  Move to hidden icons ◀"; fi
    EXTRA=$(field "$M" 4); CMD=$(field "$M" 5)
    # Volume: "Sound output…" when this OS has an output switcher (os/<os>/bin/audio-output)
    OUT=""; [ "$M" = pulseaudio ] && [ -x "$HOME/.config/neongrid/os/bin/audio-output" ] && OUT="󰓃  Sound output…"
    # Network: "Wi-Fi networks…" when this OS has a Wi-Fi menu (os/<os>/bin/wifi-menu)
    [ "$M" = custom/net ] && [ -x "$HOME/.config/neongrid/os/bin/wifi-menu" ] && OUT="󰖩  Wi-Fi networks…"
    SEL=$(printf '%s\n%s\n%s\n' "$OUT" "$EXTRA" "$OPT" | grep . | pick "$LABEL" "$(printf '%s\n%s\n%s\n' "$OUT" "$EXTRA" "$OPT" | grep -c .)")
    case "$SEL" in
      "$OPT") toggle "$M" ;;
      "") ;;
      "$OUT") case "$M" in
                pulseaudio) "$HOME/.config/neongrid/os/bin/audio-output" & ;;
                custom/net) "$HOME/.config/neongrid/os/bin/wifi-menu" & ;;
              esac ;;
      "$EXTRA") sh -c "$CMD" & ;;
    esac
    ;;
  list)
    ordered | while IFS='|' read -r m label sect _; do
      printf '%s|%s|%s|%s\n' "$m" "$label" "$sect" "$(is_hidden "$m" && echo 1 || echo 0)"
    done ;;
  arrange)
    exec python3 -I "$(dirname "$0")/arrange.py" "$0" ;;
  manage)
    ARR="󰓡  Arrange icons (drag & drop)…"
    SEL=$( { echo "$ARR"; ordered | while IFS='|' read -r m label _; do
            if is_hidden "$m"; then echo "󰈉  $label  (hidden)"; else echo "󰈈  $label"; fi
          done; } | pick "Show / hide icons" 16) || exit 0
    [ "$SEL" = "$ARR" ] && exec "$0" arrange
    NAME=$(printf '%s' "$SEL" | sed -e 's/^[^ ]*  //' -e 's/  (hidden)$//')
    M=$(printf '%s\n' "$MODULES" | awk -F'|' -v l="$NAME" '$2 == l { print $1; exit }')
    [ -n "$M" ] && toggle "$M"
    ;;
  *) sed -n '2,10p' "$0"; exit 1 ;;
esac
