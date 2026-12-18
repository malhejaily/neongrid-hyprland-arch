#!/bin/sh
# Use generated styles only when the source file has not since changed.
app=$1; shift
dir="${XDG_CACHE_HOME:-$HOME/.cache}/neongrid/styles"
if [ "$app" = waybar ] && [ "$dir/bar.jsonc" -nt "$HOME/.config/waybar/config.jsonc" ]; then
  set -- -c "$dir/bar.jsonc" "$@"
fi
case "$app" in
  waybar|swaync|wofi)
    if [ "$dir/$app.css" -nt "$HOME/.config/$app/style.css" ]; then
      exec "$app" --style "$dir/$app.css" "$@"
    fi ;;
  foot)
    if [ "$dir/foot.ini" -nt "$HOME/.config/foot/foot.ini" ]; then
      exec foot -c "$dir/foot.ini" "$@"
    fi ;;
  *) exit 2 ;;
esac
exec "$app" "$@"
