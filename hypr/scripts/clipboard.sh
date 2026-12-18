#!/bin/sh
# Clipboard history picker (cliphist + wofi)
item=$(cliphist list | wofi --cache-file /dev/null --dmenu --prompt "▶ CLIPBOARD" --width 700 --height 450) || exit 0
[ -n "$item" ] || exit 0
printf '%s\n' "$item" | cliphist decode | wl-copy
