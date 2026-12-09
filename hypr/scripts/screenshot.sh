#!/bin/sh
# screenshot.sh area|full — area opens the swappy annotator, full saves straight to disk
DIR="${XDG_PICTURES_DIR:-$HOME/Pictures}/Screenshots"; mkdir -p "$DIR"
F="$DIR/$(date +%Y-%m-%d_%H-%M-%S).png"
case "$1" in
  full) grim "$F" && wl-copy < "$F" && notify-send -i "$F" "Screenshot saved" "$F" ;;
  *)    G=$(slurp -b 05080f88 -c 00e5ffff -w 2) || exit 0
        grim -g "$G" - | swappy -f - -o "$F" ;;
esac
