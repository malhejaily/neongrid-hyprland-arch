#!/bin/sh
# NEON//GRID wallpaper picker
#   wallpaper.sh            pick with thumbnails (wofi)
#   wallpaper.sh random     pick a random one
#   wallpaper.sh restore    re-apply last choice (used at login)
#   wallpaper.sh thumbs     pre-generate all thumbnails
#   wallpaper.sh FILE       set a specific image
# Searches (incl. subfolders): ~/.config/hypr/wallpapers and ~/Pictures/wallpapers
# Drop any .png/.jpg/.jpeg/.webp there to add it. get-wallpaper-bank.sh fetches a big collection.
DIRS="$HOME/.config/hypr/wallpapers $HOME/Pictures/wallpapers"
CACHE="$HOME/.cache/neongrid"; THUMBS="$CACHE/thumbs"
CUR="$CACHE/current.png"; STATE="$CACHE/current.name"
mkdir -p "$THUMBS"

list() { for d in $DIRS; do [ -d "$d" ] && find -L "$d" -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' \) -not -path '*/.git/*'; done | sort; }
thumb() { # thumb FILE -> prints thumbnail path, creating it if needed
  n=$(basename "$1"); t="$THUMBS/${n%.*}.png"
  [ "$t" -nt "$1" ] || magick "$1[0]" -thumbnail '320x180^' -gravity center -extent 320x180 "$t" 2>/dev/null
  echo "$t"
}

apply() { # apply FILE
  [ -f "$1" ] || { notify-send "Wallpaper" "Not found: $1"; exit 1; }
  magick "$1[0]" -resize '3840x2160^' "$CUR.tmp.png" && mv "$CUR.tmp.png" "$CUR" || { notify-send "Wallpaper" "Image conversion failed"; exit 1; }
  [ "$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/neongrid/palette" 2>/dev/null)" != Wallpaper ] || python3 -I ~/.config/hypr/scripts/grid.py theme
  basename "$1" > "$STATE"
  pkill -x hyprpaper; sleep 0.3
  hyprpaper >/dev/null 2>&1 &
  [ "$2" = quiet ] || notify-send -i "$CUR" "Wallpaper" "$(basename "$1")"
}

case "$1" in
  restore)
    [ -f "$CUR" ] || { f=$(list | grep -m1 neon-grid || list | head -1); [ -n "$f" ] && magick "$f" -resize '3840x2160^' "$CUR"; }
    hyprpaper >/dev/null 2>&1 & exit 0 ;;
  random)
    apply "$(list | awk 'BEGIN{srand()} {a[NR]=$0} END{print a[int(rand()*NR)+1]}')"; exit 0 ;;
  thumbs)
    list | while IFS= read -r f; do thumb "$f" >/dev/null; done; exit 0 ;;
  "") ;;
  *) apply "$1"; exit 0 ;;
esac

# Build thumbnails on demand
MENU=$(printf 'text:🎲  random\n'; list | while IFS= read -r f; do
  printf 'img:%s:text:%s\n' "$(thumb "$f")" "$(basename "$f")"
done)

CHOICE=$(printf '%s\n' "$MENU" | wofi --dmenu --allow-images --image-size 160 \
  --prompt "▶ WALLPAPER" --width 620 --height 720 --cache-file /dev/null) || exit 0
NAME=${CHOICE##*text:}
case "$NAME" in *random) exec "$0" random ;; esac
apply "$(list | grep -F -m1 "/$NAME")"
