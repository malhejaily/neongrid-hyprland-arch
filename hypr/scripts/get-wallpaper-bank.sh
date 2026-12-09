#!/bin/sh
# Download / update JaKooLit's Wallpaper-Bank (~1.1 GB, ~190 images) into ~/Pictures/wallpapers
# Source: https://github.com/JaKooLit/Wallpaper-Bank (images belong to their respective artists)
set -e
D="$HOME/Pictures/wallpapers/Wallpaper-Bank"
mkdir -p "$(dirname "$D")"
if [ -d "$D/.git" ]; then git -C "$D" pull --ff-only; else git clone --depth 1 https://github.com/JaKooLit/Wallpaper-Bank.git "$D"; fi
"$HOME/.config/hypr/scripts/wallpaper.sh" thumbs
notify-send "Wallpaper-Bank ready" "$(find "$D" -type f \( -iname '*.png' -o -iname '*.jp*g' -o -iname '*.webp' \) | wc -l | tr -d ' ') wallpapers — SUPER+W" 2>/dev/null || true
