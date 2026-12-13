#!/bin/sh
# NEON//GRID prayer times for the bar. Works on Arch and FreeBSD.
#   prayer.sh status        waybar JSON: next prayer, its time and the time left (icon only until a location is set)
#   prayer.sh menu          location (automatic or typed), method, Asr school, alert on/off
#   prayer.sh click         flashing chip: dismiss; otherwise open the menu
#   prayer.sh locate [PLACE]    no PLACE = from your IP address; PLACE = a city, or "LAT,LON"
#   prayer.sh times         today's times as text
#   prayer.sh test          show the alert now (notification, beeps, flashing chip)
# Times are calculated on this machine from the coordinates (no network needed once the location
# is set). Setting the location needs the network once: automatic detection asks wttr.in (the
# weather icon's service), a typed city is looked up with Open-Meteo's geocoder; typed
# coordinates need no network at all.
# At prayer time: a notification, three beeps and a flashing chip (no adhan).
# Settings (not tracked by git): ~/.local/state/neongrid/prayer.conf
D="${XDG_STATE_HOME:-$HOME/.local/state}/neongrid"; CONF="$D/prayer.conf"
FLASH="$D/prayer-flash"; DONE="$D/prayer-alerted"
mkdir -p "$D"
get() { sed -n "s/^$1=//p" "$CONF" 2>/dev/null | head -n 1; }
put() { { grep -v "^$1=" "$CONF" 2>/dev/null; echo "$1=$2"; } > "$CONF.tmp.$$"; mv "$CONF.tmp.$$" "$CONF"; }
say() { command -v notify-send >/dev/null && notify-send -a "Prayer times" "$@"; }

method_name() {
  case "$1" in
    makkah) echo "Umm al-Qura" ;; egypt) echo "Egyptian" ;; karachi) echo "Karachi" ;;
    isna) echo "ISNA (North America)" ;; *) echo "Muslim World League" ;;
  esac
}

# ptimes [DAY_OFFSET] -> "Name HH:MM minutes-since-midnight" per line (Fajr, Sunrise, Dhuhr, Asr,
# Maghrib, Isha). Standard astronomical method (sun position by Julian date, one refinement pass).
ptimes() {
  Z=$(date +%z)
  date '+%Y %m %d' | awk -v off="${1:-0}" -v LAT="$(get LAT)" -v LON="$(get LON)" -v Z="$Z" \
                         -v METHOD="$(get METHOD)" -v ASR="$(get ASR)" '
    function fix(a, b)  { a = a - b * int(a / b); return a < 0 ? a + b : a }
    function dsin(d)    { return sin(d * R) }
    function dcos(d)    { return cos(d * R) }
    function dtan(d)    { return sin(d * R) / cos(d * R) }
    function dasin(x)   { return atan2(x, sqrt(1 - x * x)) / R }
    function dacos(x)   { return atan2(sqrt(1 - x * x), x) / R }
    function abs(x)     { return x < 0 ? -x : x }
    function julian(y, m, d,   A, B) {
      if (m <= 2) { y -= 1; m += 12 }
      A = int(y / 100); B = 2 - A + int(A / 4)
      return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + B - 1524.5
    }
    function sun(jd,   Dn, g, q, L, e, RA) {            # sets DECL (degrees) and EQT (hours)
      Dn = jd - 2451545.0
      g = fix(357.529 + 0.98560028 * Dn, 360); q = fix(280.459 + 0.98564736 * Dn, 360)
      L = fix(q + 1.915 * dsin(g) + 0.020 * dsin(2 * g), 360)
      e = 23.439 - 0.00000036 * Dn
      RA = atan2(dcos(e) * dsin(L), dcos(L)) / R / 15
      EQT = q / 15 - fix(RA, 24); DECL = dasin(dsin(e) * dsin(L))
    }
    function midday(t)  { sun(JD + t); return fix(12 - EQT, 24) }
    function at_angle(a, t, before,   d, n, x) {        # time the sun is a degrees below the horizon
      sun(JD + t); d = DECL; n = fix(12 - EQT, 24)
      x = (-dsin(a) - dsin(d) * dsin(LAT)) / (dcos(d) * dcos(LAT))
      if (x > 1 || x < -1) return -1                    # never happens at this latitude today
      return n + (before ? -1 : 1) * dacos(x) / 15
    }
    function asr(f, t,   d) { sun(JD + t); d = DECL; return at_angle(-atan2(1, f + dtan(abs(LAT - d))) / R, t, 0) }
    function out(name, t,   m) {
      if (t < 0) { print name, "--:--", -1; return }
      m = int(fix(t + TZ - LON / 15, 24) * 60 + 0.5) % 1440
      printf "%s %02d:%02d %d\n", name, int(m / 60), m % 60, m
    }
    { R = atan2(0, -1) / 180
      TZ = (substr(Z, 1, 1) == "-" ? -1 : 1) * (substr(Z, 2, 2) + substr(Z, 4, 2) / 60)
      FA = 18; IA = 17; IMIN = 0                        # Muslim World League
      if (METHOD == "makkah")  { FA = 18.5; IMIN = 90 }
      if (METHOD == "egypt")   { FA = 19.5; IA = 17.5 }
      if (METHOD == "karachi") { FA = 18;   IA = 18 }
      if (METHOD == "isna")    { FA = 15;   IA = 15 }
      JD = julian($1 + 0, $2 + 0, $3 + off) - LON / (15 * 24)
      mg = at_angle(0.833, 18 / 24, 0)
      out("Fajr", at_angle(FA, 5 / 24, 1)); out("Sunrise", at_angle(0.833, 6 / 24, 1))
      out("Dhuhr", midday(12 / 24));        out("Asr", asr(ASR == "hanafi" ? 2 : 1, 13 / 24))
      out("Maghrib", mg)
      out("Isha", IMIN ? (mg < 0 ? -1 : mg + IMIN / 60) : at_angle(IA, 18 / 24, 0))
    }'
}
span() { # minutes -> "1 h 05 min" / "12 min"
  if [ "$1" -ge 60 ]; then printf '%d h %02d min' $(($1 / 60)) $(($1 % 60)); else printf '%d min' "$1"; fi
}
beep() { # three short beeps (silent if no sound theme is installed)
  for s in /usr/share/sounds /usr/local/share/sounds; do
    [ -f "$s/freedesktop/stereo/bell.oga" ] && SND="$s/freedesktop/stereo/bell.oga"
  done
  [ -n "$SND" ] && command -v paplay >/dev/null || return 0
  ( for i in 1 2 3; do paplay "$SND"; sleep 0.45; done ) >/dev/null 2>&1 &
}

case "$1" in
  status)
    [ -n "$(get LAT)" ] || { echo '{"text":"󱠧","tooltip":"Prayer times\\nClick: choose a location","class":"unset"}'; exit 0; }
    set -- $(date '+%H %M %Y-%m-%d'); NOWM=$(( ${1#0} * 60 + ${2#0} )); TODAY=$3; NOW=$(date +%s)
    T=$(ptimes); NEXT=""; NEXTT=""; LEFT=0; ROWS=""
    while read -r name hm m; do
      [ "$name" = Sunrise ] || [ "$m" -lt 0 ] || {
        # due in the last 5 minutes and not announced yet (the lock: one alert, even with two bars)
        if [ $((NOWM - m)) -ge 0 ] && [ $((NOWM - m)) -lt 5 ] && [ "$(cat "$DONE" 2>/dev/null)" != "$TODAY $name" ] &&
           mkdir "$D/.prayer-lock" 2>/dev/null; then
          echo "$TODAY $name" > "$DONE"
          if [ "$(get ALERT)" != off ]; then
            echo "$((NOW + 180))|$name|$hm" > "$FLASH"; say -t 60000 "󱠧  $name" "It is time for $name ($hm)"; beep
          fi
          rmdir "$D/.prayer-lock"
        fi
        [ -z "$NEXT" ] && [ "$m" -gt "$NOWM" ] && { NEXT=$name; NEXTT=$hm; LEFT=$((m - NOWM)); }
      }
      ROWS="$ROWS$name|$hm
"
    done <<EOF
$T
EOF
    if [ -z "$NEXT" ]; then      # after Isha: tomorrow's Fajr
      set -- $(ptimes 1 | head -n 1); NEXT=$1; NEXTT=$2; LEFT=$((1440 - NOWM + $3))
    fi
    TIP=$(printf '%s' "$ROWS" | awk -F'|' -v n="$NEXT" 'NF { printf "%s%-8s %s\\n", ($1 == n ? "▶ " : "  "), $1, $2 }')
    NAME=$(get NAME | sed 's/&/\&amp;/g; s/</\&lt;/g; s/"/\\"/g')
    TIP="<b>${NAME}</b>\\n<tt>${TIP}</tt>${NEXT} in $(span "$LEFT")\\n$(method_name "$(get METHOD)") · Asr $([ "$(get ASR)" = hanafi ] && echo Hanafi || echo standard)\\nClick: settings"
    if [ -s "$FLASH" ] && IFS='|' read -r until fname fhm < "$FLASH" && [ "$NOW" -lt "$until" ]; then
      printf '{"text":"󱠧  %s now","tooltip":"%s","class":"now"}\n' "$fname" "$TIP"
    else
      rm -f "$FLASH"
      # next prayer, its time, and the hours:minutes left
      printf '{"text":"󱠧  %s %s  󰔟 %d:%02d","tooltip":"%s","class":"%s"}\n' "$NEXT" "$NEXTT" \
        $((LEFT / 60)) $((LEFT % 60)) "$TIP" "$([ "$LEFT" -le 30 ] && echo soon || echo idle)"
    fi ;;

  times) [ -n "$(get LAT)" ] || { echo "no location set — run: prayer.sh locate [PLACE]"; exit 1; }
         echo "$(get NAME) — $(method_name "$(get METHOD)")"; ptimes | awk '{ printf "%-8s %s\n", $1, $2 }' ;;

  locate)
    P=$2
    if printf '%s' "$P" | grep -Eq '^ *-?[0-9]+(\.[0-9]+)? *, *-?[0-9]+(\.[0-9]+)? *$'; then
      LAT=$(printf '%s' "$P" | cut -d, -f1 | tr -d ' '); LON=$(printf '%s' "$P" | cut -d, -f2 | tr -d ' ')
      NAME="$LAT, $LON"; COUNTRY=""
    elif [ -z "$P" ]; then       # automatic: wttr.in places you by your IP address (city level)
      J=$(curl -sf --max-time 12 "https://wttr.in/?format=j1") ||
        { say -u critical "Prayer times" "Couldn't detect the location (offline?). Type a city or coordinates instead."; exit 1; }
      set -- $(printf '%s' "$J" | jq -r '.nearest_area[0] | "\(.latitude) \(.longitude)"')
      LAT=$1; LON=$2
      COUNTRY=$(printf '%s' "$J" | jq -r '.nearest_area[0].country[0].value')
      NAME=$(printf '%s' "$J" | jq -r '.nearest_area[0] | "\(.areaName[0].value), \(.country[0].value)"' | tr -d '"<>|\\\n' )
    else                         # a typed place: Open-Meteo's geocoder ("lat|lon|name, region, country" per match)
      Q=$(jq -rn --arg s "$P" '$s | @uri')
      R=$(curl -sf --max-time 12 "https://geocoding-api.open-meteo.com/v1/search?name=${Q}&count=6&language=en&format=json" |
          jq -r '.results[]? | "\(.latitude)|\(.longitude)|\([.name, .admin1, .country] | map(select(. != null and . != "")) | reduce .[] as $x ([]; if index($x) then . else . + [$x] end) | join(", "))|\(.country // "")"')
      [ -n "$R" ] || { say -u critical "Prayer times" "Couldn't find \"$P\" (unknown place, or offline). You can also type coordinates: 51.5,-0.12"; exit 1; }
      ROW=$(printf '%s\n' "$R" | head -n 1)
      if [ -n "$PRAYER_PICK" ] && [ "$(printf '%s\n' "$R" | grep -c .)" -gt 1 ]; then   # from the menu: choose among the matches
        C=$(printf '%s\n' "$R" | cut -d'|' -f3 | wofi --dmenu --prompt "Which one?" --location top --yoffset 52 --width 420 \
              --lines 6 --cache-file /dev/null -D single_click=true -D hide_search=true -D hide_scroll=true 2>/dev/null) || exit 0
        ROW=$(printf '%s\n' "$R" | awk -F'|' -v c="$C" '$3 == c { print; exit }'); [ -n "$ROW" ] || exit 0
      fi
      LAT=${ROW%%|*}; ROW=${ROW#*|}; LON=${ROW%%|*}; ROW=${ROW#*|}
      NAME=$(printf '%s' "${ROW%|*}" | tr -d '"<>|\\\n' ); COUNTRY=${ROW##*|}
    fi
    printf '%s %s\n' "$LAT" "$LON" | awk '$1 !~ /^-?[0-9.]+$/ || $2 !~ /^-?[0-9.]+$/ || $1 < -90 || $1 > 90 || $2 < -180 || $2 > 180 { exit 1 }' ||
      { say -u critical "Prayer times" "No such place: \"$P\""; exit 1; }
    put LAT "$LAT"; put LON "$LON"; put NAME "$NAME"
    if [ -z "$(get METHOD)" ]; then   # first time: the method commonly used in that country
      case "$COUNTRY" in
        "Saudi Arabia") put METHOD makkah ;; Egypt|Sudan|Libya|Syria|Lebanon|Iraq) put METHOD egypt ;;
        Pakistan|India|Bangladesh|Afghanistan) put METHOD karachi ;;
        "United States of America"|"United States"|Canada) put METHOD isna ;; *) put METHOD mwl ;;
      esac
    fi
    say "Prayer times set" "$NAME\n$(ptimes | awk '$1 != "Sunrise" { printf "%s %s   ", $1, $2 }')" ;;

  click)
    if [ -s "$FLASH" ]; then rm -f "$FLASH"; pkill -RTMIN+10 waybar; else exec "$0" menu; fi ;;

  test)   # show what happens at prayer time, using the next prayer's name
    [ -n "$(get LAT)" ] || exit 1
    N=$(ptimes | awk -v n="$(date '+%H %M' | awk '{ print $1 * 60 + $2 }')" '$1 != "Sunrise" && $3 > n { print $1, $2; exit }')
    [ -n "$N" ] || N=$(ptimes 1 | awk 'NR == 1 { print $1, $2 }')      # after Isha: tomorrow's Fajr
    set -- $N
    echo "$(( $(date +%s) + 180 ))|$1|$2" > "$FLASH"
    say -t 60000 "󱠧  $1" "It is time for $1 ($2)  — this is a test"; beep; pkill -RTMIN+10 waybar ;;

  menu)
    pkill -x wofi && exit 0      # a menu is already open: this click closes it
    pick() { p=$1; l=$2; shift 2
      wofi --dmenu --prompt "$p" --location top --yoffset 52 --width 420 --lines "$l" \
           --cache-file /dev/null --insensitive -D hide_scroll=true "$@" 2>/dev/null; }
    AUTO="󰍎  Use my location (automatic, from the IP address)"; TYPE="󰍉  Type a location…"
    case "$(get METHOD)" in makkah) NM=egypt ;; egypt) NM=karachi ;; karachi) NM=isna ;; isna) NM=mwl ;; *) NM=makkah ;; esac
    METH="󰃭  Method: $(method_name "$(get METHOD)")  (click to change)"
    if [ "$(get ASR)" = hanafi ]; then ASRL="󰖛  Asr: Hanafi  (click to change)"; else ASRL="󰖛  Asr: standard  (click to change)"; fi
    if [ "$(get ALERT)" = off ]; then AL="󰂛  Alert at prayer time: off"; else AL="󰂚  Alert at prayer time: on"; fi
    OFF="󰅖  Turn off prayer times"; TST="󰐊  Test the alert"
    if [ -n "$(get LAT)" ]; then LIST=$(printf '%s\n' "$AUTO" "$TYPE" "$METH" "$ASRL" "$AL" "$TST" "$OFF"); P="$(get NAME)"
    else LIST=$(printf '%s\n' "$AUTO" "$TYPE"); P="Prayer times — choose a location"; fi
    SEL=$(printf '%s\n' "$LIST" | pick "$P" "$(printf '%s\n' "$LIST" | grep -c .)" -D single_click=true -D hide_search=true) || exit 0
    case "$SEL" in
      "$AUTO") exec "$0" locate ;;
      "$TYPE") V=$(printf '' | pick "City (e.g. London) or coordinates (51.5,-0.12)" 1) || exit 0
               [ -n "$V" ] && PRAYER_PICK=1 exec "$0" locate "$V" ;;
      "$METH") put METHOD "$NM"; exec "$0" menu ;;
      "$ASRL") if [ "$(get ASR)" = hanafi ]; then put ASR standard; else put ASR hanafi; fi; exec "$0" menu ;;
      "$AL")   if [ "$(get ALERT)" = off ]; then put ALERT on; else put ALERT off; fi; exec "$0" menu ;;
      "$TST")  exec "$0" test ;;
      "$OFF")  rm -f "$CONF" "$FLASH" "$DONE" ;;
    esac ;;
  *) sed -n '2,10p' "$0"; exit 1 ;;
esac
