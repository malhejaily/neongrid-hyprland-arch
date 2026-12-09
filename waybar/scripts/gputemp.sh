#!/bin/sh
# GPU temperature for waybar. Sensor reading: ~/.config/neongrid/os/bin/gpu-temp
# (Arch only — FreeBSD's amdgpu driver has no sensors, so the bar never offers this item there.)
# Bar shows the first sensor (edge); tooltip lists all. "plain" arg prints just e.g. 52°C
S=$("$HOME/.config/neongrid/os/bin/gpu-temp" 2>/dev/null)
T=$(printf '%s\n' "$S" | awk 'NF{print $2; exit}'); [ -z "$T" ] && T="--"
[ "$1" = plain ] && { echo "${T}°C"; exit 0; }
TIP=$(printf '%s\n' "$S" | awk 'NF{printf "%s: %s°C\\n", $1, $2}')
CLASS=normal
[ "$T" != "--" ] && { [ "$T" -ge 80 ] && CLASS=warning; [ "$T" -ge 95 ] && CLASS=critical; }
printf '{"text":"󰢮  %s°C","tooltip":"GPU temperature\\n%s","class":"%s"}\n' "$T" "${TIP%\\n}" "$CLASS"
