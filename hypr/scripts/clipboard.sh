#!/bin/sh
# Clipboard history picker (cliphist + wofi)
cliphist list | wofi --dmenu --prompt "▶ CLIPBOARD" --width 700 --height 450 | cliphist decode | wl-copy
