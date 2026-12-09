#!/bin/sh
# Show the keybind cheat-sheet in wofi
wofi --dmenu --prompt "▶ KEYBINDS" --width 760 --height 600 --cache-file /dev/null < "$HOME/.config/hypr/keybinds.txt" >/dev/null
