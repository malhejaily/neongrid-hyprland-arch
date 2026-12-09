#!/bin/sh
# Install NEON//GRID's Arch packages (os/arch/packages.txt): pacman, then the "# AUR:" line
# through yay/paru (offers to build yay-bin if neither exists). Run as your user; uses sudo.
# DRY=1 only prints the commands.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
run() { if [ "${DRY:-0}" = 1 ]; then echo "  [dry-run] $*"; else "$@"; fi; }
run sudo pacman -S --needed $(grep -v '^#' "$HERE/packages.txt")

AUR=$(sed -n 's/^# AUR: *//p' "$HERE/packages.txt")
[ -n "$AUR" ] || exit 0
echo ":: AUR packages: $AUR"
HELPER=$(command -v yay || command -v paru || true)
if [ -z "$HELPER" ]; then
  printf "No AUR helper found. Build and install yay-bin? [Y/n] "; read -r a </dev/tty || a=n
  case "$a" in [nN]*) echo "skipping AUR packages"; exit 0 ;; esac
  run sudo pacman -S --needed base-devel git
  TMP=$(mktemp -d)
  run git clone --depth 1 https://aur.archlinux.org/yay-bin.git "$TMP/yay-bin"
  [ "${DRY:-0}" = 1 ] || (cd "$TMP/yay-bin" && makepkg -si --noconfirm)
  rm -rf "$TMP"; HELPER=yay
fi
run "$HELPER" -S --needed $AUR
