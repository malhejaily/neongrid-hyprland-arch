#!/bin/sh
# CPU temperature for waybar/hyprlock. Sensor reading: ~/.config/neongrid/os/bin/cpu-temp
# "plain" arg prints just e.g. 48°C
T=$("$HOME/.config/neongrid/os/bin/cpu-temp" 2>/dev/null)
[ -z "$T" ] && T="--"
[ "$1" = plain ] && { echo "${T}°C"; exit 0; }
CLASS=normal
[ "$T" != "--" ] && { [ "$T" -ge 70 ] && CLASS=warning; [ "$T" -ge 85 ] && CLASS=critical; }
printf '{"text":"  %s°C","tooltip":"CPU temperature","class":"%s"}\n' "$T" "$CLASS"
