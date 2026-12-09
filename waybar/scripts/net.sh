#!/bin/sh
# Network: interface, IP, live down/up rate. Readings: ~/.config/neongrid/os/bin/net-info
STATE="${XDG_RUNTIME_DIR:-/tmp}/waybar-net-$(id -u)"
{ read -r IF; read -r RX; read -r TX; read -r IP; read -r SSID; } <<IN
$("$HOME/.config/neongrid/os/bin/net-info" 2>/dev/null)
IN
# JSON-escape values that come from the network (names may contain " or \)
jesc() { printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'; }
SSID=$(jesc "$SSID"); IF=$(jesc "$IF")
[ -z "$IF" ] && { echo '{"text":"󰤭  offline","class":"offline","tooltip":"No default route"}'; exit 0; }
# Joined a network but no address / route yet (DHCP still running)
if [ -z "$IP" ]; then
  printf '{"text":"󰤩  connecting…","class":"connecting","tooltip":"%s %s\\nWaiting for an IP address (DHCP)"}\n' "$IF" "${SSID:+($SSID)}"
  exit 0
fi

NOW=$(date +%s)
if [ -f "$STATE" ]; then read -r PT PRX PTX < "$STATE"; else PT=$NOW PRX=$RX PTX=$TX; fi
echo "$NOW $RX $TX" > "$STATE"
DT=$((NOW - PT)); [ $DT -le 0 ] && DT=1
# Fixed width: always 4 characters (e.g. "  0B", " 87K", "999K", "1.4M", " 12M", "1.1G") so the
# chip never changes size and doesn't push the other modules around
hr() { awk -v b="$1" 'BEGIN{
  if (b < 1000)            printf "%3dB", b
  else if (b < 1000*1024)  printf "%3dK", (b < 1024 ? 1 : b/1024)
  else if (b < 9.95*1048576)  printf "%.1fM", b/1048576
  else if (b < 1000*1048576)  printf "%3dM", b/1048576
  else                     printf "%.1fG", b/1073741824 }'; }
D=$(( (RX - PRX) / DT )); U=$(( (TX - PTX) / DT ))
[ $D -lt 0 ] && D=0; [ $U -lt 0 ] && U=0          # counters reset (interface restarted)
DN=$(hr $D); UP=$(hr $U)

case "$IF" in wlan*|wl*) ICON="󰖩" ;; *) ICON="󰈀" ;; esac
HINT=""; [ -x "$HOME/.config/neongrid/os/bin/wifi-menu" ] && HINT="\\nClick: Wi-Fi networks"
printf '{"text":"%s  %s 󰁅 %s 󰁝","tooltip":"%s %s\\nIP %s%s","class":"online"}\n' \
  "$ICON" "$DN" "$UP" "$IF" "${SSID:+($SSID)}" "$IP" "$HINT"
