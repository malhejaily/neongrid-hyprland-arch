#!/bin/sh
# Battery of wireless devices (mouse, keyboard, headset, controller) for waybar.
# Readings: ~/.config/neongrid/os/bin/dev-battery ("capacity|name|status" lines; Arch only).
# Shows the lowest one; tooltip lists all. Prints nothing (module hidden) when none report.
LOW=101; TIP=""; ICON="󰍽"
OUT=$("$HOME/.config/neongrid/os/bin/dev-battery" 2>/dev/null)
while IFS='|' read -r c name st; do
  [ -n "$c" ] || continue
  [ "$st" = Charging ] && st=" (charging)" || st=""
  TIP="${TIP}${name}: ${c}%${st}\\n"
  if [ "$c" -lt "$LOW" ]; then
    LOW=$c
    case "$(printf '%s' "$name" | tr 'A-Z' 'a-z')" in
      *keyboard*|*keys*|*mx\ k*) ICON="󰌌" ;;
      *headset*|*head*|*arctis*|*cloud*) ICON="󰋋" ;;
      *controller*|*pad*|*dualsense*|*xbox*) ICON="󰊴" ;;
      *) ICON="󰍽" ;;
    esac
  fi
done <<IN
$OUT
IN
[ "$LOW" = 101 ] && { echo; exit 0; }
CLASS=normal; [ "$LOW" -le 20 ] && CLASS=warning; [ "$LOW" -le 10 ] && CLASS=critical
printf '{"text":"%s  %s%%","tooltip":"Device batteries\\n%s","class":"%s"}\n' "$ICON" "$LOW" "${TIP%\\n}" "$CLASS"
