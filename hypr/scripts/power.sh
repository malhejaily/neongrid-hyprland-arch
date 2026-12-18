#!/bin/sh
# power.sh lock|logout|suspend|reboot|shutdown — reboot/shutdown: ~/.config/neongrid/os/bin/power
case "$1" in
  lock)     pidof hyprlock || hyprlock ;;
  logout)   python3 -I ~/.config/hypr/scripts/grid.py logout ;;
  suspend)  notify-send "Suspend disabled" "Sleep is turned off on this machine" ;;
  reboot|shutdown) exec "$HOME/.config/neongrid/os/bin/power" "$1" ;;
esac
