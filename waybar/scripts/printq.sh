#!/bin/sh
# Print queue for waybar (CUPS). Hidden when nothing is printing;
# shows the number of jobs, tooltip lists them. Works on Arch and FreeBSD.
command -v lpstat >/dev/null || { echo; exit 0; }
JOBS=$(LC_ALL=C lpstat -o 2>/dev/null)
[ -z "$JOBS" ] && { echo; exit 0; }
N=$(printf '%s\n' "$JOBS" | grep -c .)
# "Printer-123 user 4096 Mon 07 Dec ..." -> "Printer-123  4 KB"
LIST=$(printf '%s\n' "$JOBS" | head -10 | awk '{printf "%s  %d KB\\n", $1, $3/1024}' | sed 's/"/\\"/g')
printf '{"text":"󰐪  %s","tooltip":"Printing: %s job%s\\n%s\\nClick: open printer settings","class":"printing"}\n' \
  "$N" "$N" "$( [ "$N" = 1 ] || echo s)" "${LIST%\\n}"
