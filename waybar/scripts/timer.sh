#!/bin/sh
# NEON//GRID timers for the bar clock — countdown, alarm and stopwatch. Works on Arch and FreeBSD.
#   timer.sh status              waybar JSON (empty when nothing is running); also rings due timers
#   timer.sh menu                menu under the clock (right-click the clock, or click the timer chip)
#   timer.sh click               timer chip clicked: silence a ringing timer, otherwise open the menu
#   timer.sh countdown 10m       start a countdown: 90 (minutes), 45s, 20m, 1h30m
#   timer.sh alarm 07:30         ring at that time (24 h clock; 7:30pm also works), today or tomorrow
#   timer.sh stopwatch           start the stopwatch, or stop it and show the result
#   timer.sh cancel all          drop everything          timer.sh dismiss   silence a ringing timer
# Timers are kept in ~/.local/state/neongrid/timers (id|kind|epoch|label), so they survive a bar
# restart or a re-login. They ring from the bar: no bar (or a suspended PC) = they ring late.
D="${XDG_STATE_HOME:-$HOME/.local/state}/neongrid"; F="$D/timers"; RANG="$D/timers-rang"
mkdir -p "$D"; touch "$F" "$RANG"
NOW=$(date +%s)

clock_of() { # epoch -> HH:MM
  case "$(uname)" in FreeBSD) date -r "$1" '+%H:%M' ;; *) date -d "@$1" '+%H:%M' ;; esac
}
fmt() { # seconds -> M:SS or H:MM:SS
  s=$1; [ "$s" -lt 0 ] && s=0
  if [ "$s" -ge 3600 ]; then printf '%d:%02d:%02d' $((s / 3600)) $((s % 3600 / 60)) $((s % 60))
  else printf '%02d:%02d' $((s / 60)) $((s % 60)); fi
}
words() { # seconds -> "10 min", "1 h 30 min", "45 s"
  s=$1; o=""
  [ $((s / 3600)) -gt 0 ] && o="$((s / 3600)) h"
  [ $((s % 3600 / 60)) -gt 0 ] && o="$o $((s % 3600 / 60)) min"
  [ $((s % 60)) -gt 0 ] && o="$o $((s % 60)) s"
  printf '%s' "${o# }"
}
seconds_of() { # "90" (minutes) | 45s | 20m | 1h30m | "5 min" | "1 hour" -> seconds; fails on anything else
  printf '%s\n' "$1" | tr 'A-Z' 'a-z' | tr -d ' ' |
    sed -e 's/hours\{0,1\}/h/g' -e 's/hrs\{0,1\}/h/g' -e 's/minutes\{0,1\}/m/g' -e 's/mins\{0,1\}/m/g' \
        -e 's/seconds\{0,1\}/s/g' -e 's/secs\{0,1\}/s/g' |
    awk '{ s = $0; t = 0
           if (s ~ /^[0-9]+$/) { t = s * 60; s = "" }
           while (match(s, /^[0-9]+[hms]/)) {
             n = substr(s, 1, RLENGTH - 1); u = substr(s, RLENGTH, 1)
             t += n * (u == "h" ? 3600 : u == "m" ? 60 : 1); s = substr(s, RLENGTH + 1) }
           if (s != "" || t < 1 || t > 359999) exit 1
           print t }'
}
hhmm_of() { # 7 | 730 | 07:30 | 7.30 | 7:30pm -> "H M" (24 h); fails on anything else
  printf '%s\n' "$1" | tr 'A-Z' 'a-z' | tr -d ' ' |
    awk '{ s = $0; ap = ""
           if (s ~ /(am|pm)$/) { ap = substr(s, length(s) - 1); s = substr(s, 1, length(s) - 2) }
           gsub(/[.h]/, ":", s)
           if (s ~ /^[0-9][0-9]?$/) { h = s; m = 0 }
           else if (s ~ /^[0-9][0-9]?:[0-9][0-9]$/) { split(s, a, ":"); h = a[1]; m = a[2] }
           else if (s ~ /^[0-9][0-9][0-9][0-9]?$/) { h = substr(s, 1, length(s) - 2); m = substr(s, length(s) - 1) }
           else exit 1
           h += 0; m += 0
           if (ap != "") { if (h < 1 || h > 12) exit 1; if (ap == "pm" && h < 12) h += 12; if (ap == "am" && h == 12) h = 0 }
           if (h > 23 || m > 59) exit 1
           print h, m }'
}
say() { command -v notify-send >/dev/null && notify-send -a Timer -i alarm-symbolic "$@"; }
ring() { # alarm sound, up to 6 times, until the timer is dismissed (silent if no sound theme is installed)
  for s in /usr/share/sounds /usr/local/share/sounds; do
    [ -f "$s/freedesktop/stereo/alarm-clock-elapsed.oga" ] && SND="$s/freedesktop/stereo/alarm-clock-elapsed.oga"
  done
  [ -n "$SND" ] && command -v paplay >/dev/null || return 0
  ( i=0; while [ $i -lt 6 ] && [ -s "$RANG" ]; do
      paplay "$SND" & echo $! > "$D/.ring-pid"; wait; i=$((i + 1))
    done; rm -f "$D/.ring-pid" ) >/dev/null 2>&1 &
}
drop() { grep -v "^$1|" "$F" > "$F.tmp.$$"; mv "$F.tmp.$$" "$F"; }   # drop ID
add()  { echo "$NOW$$|$1|$2|$3" >> "$F"; }                           # add KIND EPOCH LABEL

case "$1" in
  status)
    [ -s "$F" ] || [ -s "$RANG" ] || { echo; exit 0; }
    # Ring what is due. The lock makes sure one timer rings once, even with a bar on every monitor.
    while IFS='|' read -r id kind when label; do
      [ "$kind" != sw ] && [ "$when" -le "$NOW" ] || continue
      mkdir "$D/.ring-$id" 2>/dev/null || continue
      drop "$id"; echo "$id|$kind|$when|$label" >> "$RANG"
      say -u critical "⏰  Time's up" "$label"; ring
      rmdir "$D/.ring-$id"
    done < "$F"
    # A ringing timer nobody dismissed clears itself after 10 minutes
    if [ -s "$RANG" ]; then
      awk -F'|' -v n="$NOW" 'n - $3 < 600' "$RANG" > "$RANG.tmp.$$"; mv "$RANG.tmp.$$" "$RANG"
    fi
    if [ -s "$RANG" ]; then
      TIP=$(awk -F'|' '{ printf "%s — finished\\n", $4 }' "$RANG")
      printf '{"text":"󰂚  Time%ss up","tooltip":"%sClick: dismiss","class":"done"}\n' "'" "$TIP"
      exit 0
    fi
    [ -s "$F" ] || { echo; exit 0; }
    TEXT=""; TIP=""; CLASS=running; N=0; NEXT=""
    # soonest countdown / alarm first, then the stopwatch
    SORTED=$(sort -t'|' -k3,3n "$F")
    while IFS='|' read -r id kind when label; do
      case "$kind" in
        sw) TEXT="${TEXT:+$TEXT   }󰔛  $(fmt $((NOW - when)))"
            TIP="${TIP}Stopwatch  $(fmt $((NOW - when)))\\n" ;;
        *)  left=$((when - NOW)); N=$((N + 1))
            TIP="${TIP}${label}  —  $(fmt "$left") left\\n"
            [ -n "$NEXT" ] && continue
            if [ "$kind" = al ] && [ "$left" -ge 3600 ]; then NEXT="󰀠  $(clock_of "$when")"
            elif [ "$kind" = al ]; then NEXT="󰀠  $(fmt "$left")"
            else NEXT="󱎫  $(fmt "$left")"; fi
            [ "$left" -le 10 ] && CLASS=soon ;;
      esac
    done <<EOF
$SORTED
EOF
    [ "$N" -gt 1 ] && NEXT="$NEXT  +$((N - 1))"
    TEXT="${NEXT}${NEXT:+${TEXT:+   }}${TEXT}"
    printf '{"text":"%s","tooltip":"%sClick: timer menu","class":"%s"}\n' "$TEXT" "$TIP" "$CLASS"
    ;;

  countdown)
    S=$(seconds_of "$2") || { say "Countdown" "Didn't understand \"$2\". Try 90, 20m, 1h30m or 45s."; exit 1; }
    add cd $((NOW + S)) "$(words "$S") countdown (ends $(clock_of $((NOW + S))))"
    ;;
  alarm)
    HM=$(hhmm_of "$2") || { say "Alarm" "Didn't understand \"$2\". Try 07:30, 1930 or 7:30pm."; exit 1; }
    set -- $HM $(date '+%H %M %S')
    H=${3#0}; M=${4#0}; S=${5#0}
    LEFT=$(( ($1 * 3600 + $2 * 60) - (H * 3600 + M * 60 + S) )); [ "$LEFT" -le 0 ] && LEFT=$((LEFT + 86400))
    add al $((NOW + LEFT)) "Alarm $(printf '%02d:%02d' "$1" "$2")"
    say "Alarm set" "$(printf '%02d:%02d' "$1" "$2") — in $(words $((LEFT / 60 * 60 + (LEFT < 60 ? LEFT : 0))))"
    ;;
  stopwatch)
    SW=$(awk -F'|' '$2 == "sw" { print $1 "|" $3; exit }' "$F")
    if [ -n "$SW" ]; then drop "${SW%|*}"; say "Stopwatch stopped" "$(fmt $((NOW - ${SW#*|})))"
    else add sw "$NOW" Stopwatch; fi
    ;;
  cancel)
    if [ "$2" = all ]; then : > "$F"; : > "$RANG"; else drop "$2"; fi ;;
  dismiss)
    : > "$RANG"      # the ring loop stops at the next round; cut the sound that is playing now
    P=$(cat "$D/.ring-pid" 2>/dev/null)
    [ -n "$P" ] && [ "$(command ps -o comm= -p "$P" 2>/dev/null)" = paplay ] && kill "$P" 2>/dev/null
    exit 0 ;;
  click)
    if [ -s "$RANG" ]; then exec "$0" dismiss; else exec "$0" menu; fi ;;

  menu)
    pkill -x wofi && exit 0      # a menu is already open: this click closes it
    pick() { # pick PROMPT LINES [extra wofi args] < choices — menu under the clock
      p=$1; l=$2; shift 2
      wofi --dmenu --prompt "$p" --location top --yoffset 52 --width 360 --lines "$l" \
           --cache-file /dev/null --insensitive --matching contains -D hide_scroll=true "$@" 2>/dev/null
    }
    DIS=""; [ -s "$RANG" ] && DIS="󰂚  Dismiss — $(awk -F'|' 'NR == 1 { print $4 }' "$RANG")"
    SWT=$(awk -F'|' '$2 == "sw" { print $3; exit }' "$F")
    if [ -n "$SWT" ]; then SW="󰔛  Stop stopwatch ($(fmt $((NOW - SWT))))"; else SW="󰔛  Start stopwatch"; fi
    CD="󱎫  Countdown…"; AL="󰀠  Alarm…"; ALL="󰅖  Cancel all"
    CANCELS=$(awk -F'|' '$2 != "sw" { print "󰅖  Cancel: " $4 }' "$F")
    [ "$(printf '%s\n' "$CANCELS" | grep -c .)" -gt 1 ] || ALL=""
    LIST=$(printf '%s\n%s\n%s\n%s\n%s\n%s\n' "$DIS" "$CD" "$AL" "$SW" "$CANCELS" "$ALL" | grep .)
    SEL=$(printf '%s\n' "$LIST" | pick "Timer" "$(printf '%s\n' "$LIST" | grep -c .)" -D single_click=true -D hide_search=true) || exit 0
    case "$SEL" in
      "") ;;
      "$DIS") "$0" dismiss ;;
      "$SW")  "$0" stopwatch ;;
      "$ALL") "$0" cancel all ;;
      "$CD")
        V=$(printf '%s\n' "1 min" "3 min" "5 min" "10 min" "15 min" "25 min" "30 min" "45 min" "1 hour" |
            pick "Pick, or type 90 / 20m / 1h30m / 45s" 9) || exit 0
        [ -n "$V" ] && "$0" countdown "$V" ;;
      "$AL")
        V=$(printf '' | pick "Alarm at — type e.g. 07:30 or 7:30pm" 1) || exit 0
        [ -n "$V" ] && "$0" alarm "$V" ;;
      "󰅖  Cancel: "*)
        ID=$(awk -F'|' -v l="${SEL#󰅖  Cancel: }" '$4 == l { print $1; exit }' "$F")
        [ -n "$ID" ] && drop "$ID" ;;
    esac
    ;;
  *) sed -n '2,9p' "$0"; exit 1 ;;
esac
