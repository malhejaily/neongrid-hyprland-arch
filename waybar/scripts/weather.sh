#!/bin/sh
# Waybar weather via wttr.in (no API key). Location: ~/.config/waybar/weather.location
# (e.g. "Paris" or "London"); empty = auto-detect from your IP address.
umask 077
LOC=$(cat "$HOME/.config/waybar/weather.location" 2>/dev/null | tr -d '\r\n' | jq -sRr @uri)
CACHE="${XDG_RUNTIME_DIR:-/tmp}/waybar-weather-$(id -u).json"
if DATA=$(curl -gsf --max-time 10 "https://wttr.in/${LOC}?format=j1") &&
   printf '%s' "$DATA" | jq -e '.current_condition[0].temp_C and .nearest_area[0] and .weather[0]' >/dev/null 2>&1; then
  TMP=$(mktemp "$CACHE.XXXXXX") || exit 1
  printf '%s' "$DATA" > "$TMP" && mv -f "$TMP" "$CACHE" || { rm -f "$TMP"; exit 1; }
else
  [ "$1" = refresh ] && exit 1
  DATA=$(cat "$CACHE" 2>/dev/null)
fi
[ -z "$DATA" ] && { echo '{"text":"󰖪  --","tooltip":"Weather unavailable (offline?)","class":"offline"}'; exit 0; }

printf '%s' "$DATA" | jq -c '
  def rtl_safe: "\u2068" + (tostring | @html) + "\u2069";
  def icon(c; d): (c|tonumber) as $c |
    if   (d | test("sand|dust|haze"; "i")) then "󰖝"
    elif $c == 113 then "󰖙"
    elif $c == 116 then "󰖕"
    elif ([119,122] | index($c)) then "󰖐"
    elif ([143,248,260] | index($c)) then "󰖑"
    elif ([200,386,389,392,395] | index($c)) then "󰖓"
    elif ([179,182,185,227,230,317,320,323,326,329,332,335,338,350,362,365,368,371,374,377] | index($c)) then "󰖘"
    elif ([176,263,266,281,284,293,296,299,302,305,308,311,314,353,356,359] | index($c)) then "󰖗"
    else "󰖐" end;
  .current_condition[0] as $n | .nearest_area[0] as $a |
  {
    text: "\(icon($n.weatherCode; $n.weatherDesc[0].value))  \($n.temp_C)°C",
    tooltip: (
      "<b>\($a.areaName[0].value | rtl_safe), \($a.country[0].value | rtl_safe)</b>\n" +
      "\($n.weatherDesc[0].value | rtl_safe)\n" +
      "Feels like \($n.FeelsLikeC)°C · Humidity \($n.humidity)% · Wind \($n.windspeedKmph) km/h\n\n" +
      ([.weather[] | "\(.date)   \(icon(.hourly[4].weatherCode; .hourly[4].weatherDesc[0].value))  \(.mintempC)° / \(.maxtempC)°C"] | join("\n"))
    ),
    class: "weather"
  }'
