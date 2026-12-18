#!/bin/sh
# NEON//GRID screen recording (wf-recorder). Works on Arch and FreeBSD.
#   record.sh status         waybar JSON: camera icon, or a red chip with the elapsed time
#   record.sh toggle         stop the running recording, or open the menu (bar click, CTRL + Print)
#   record.sh menu           region / screen / sound source / open folder
#   record.sh start region|screen
#   record.sh stop
# Videos go to ~/Videos/Recordings as rec-<date>_<time>.mp4. Sound: none, what the PC plays
# ("system") or the microphone — chosen in the menu, remembered in ~/.local/state/neongrid/record-audio.
command -v wf-recorder >/dev/null || { [ "$1" = status ] && echo; exit 0; }
RUN="${XDG_RUNTIME_DIR:-/tmp}/neongrid-record"          # "pid|start epoch|file" while recording
LOG="${XDG_RUNTIME_DIR:-/tmp}/neongrid-record.log"
PREF="${XDG_STATE_HOME:-$HOME/.local/state}/neongrid/record-audio"
DIR="${XDG_VIDEOS_DIR:-$HOME/Videos}/Recordings"

PID=""; SINCE=""; FILE=""
[ -s "$RUN" ] && IFS='|' read -r PID SINCE FILE < "$RUN"
recording() { [ -n "$PID" ] && [ "$(command ps -o comm= -p "$PID" 2>/dev/null)" = wf-recorder ]; }
profile() { python3 -I "$HOME/.config/hypr/scripts/grid.py" "record-$1"; }
audio() { a=$(cat "$PREF" 2>/dev/null); case "$a" in system|mic|device:*) echo "$a" ;; *) echo none ;; esac; }
say() { command -v notify-send >/dev/null && notify-send -a "Screen recording" "$@"; }

case "$1" in
  status)
    if recording; then
      s=$(( $(date +%s) - SINCE ))
      printf '{"text":"󰑊  %02d:%02d","tooltip":"Recording — click to stop\\n%s","class":"recording"}\n' \
        $((s / 60)) $((s % 60)) "$(basename "$FILE")"
    else
      rm -f "$RUN"
      printf '{"text":"󰕧","tooltip":"Screen recording (CTRL + Print)\\nClick: record a region or the screen\\nSound: %s","class":"idle"}\n' "$(audio)"
    fi ;;

  toggle) if recording; then exec "$0" stop; else exec "$0" menu; fi ;;

  start)
    recording && exit 0
    mkdir -p "$DIR"; F="$DIR/rec-$(date +%Y-%m-%d_%H-%M-%S).mp4"
    case "$2" in
      region) G=$(slurp -b 05080f88 -c ff3860ff -w 2) || exit 0; set -- -g "$G" ;;
      *)      O=$(hyprctl monitors -j 2>/dev/null | jq -r '.[] | select(.focused) | .name')
              if [ -n "$O" ]; then set -- -o "$O"; else set --; fi ;;
    esac
    case "$(audio)" in
      system) SINK=$(pactl get-default-sink 2>/dev/null)
              [ -n "$SINK" ] && set -- "$@" "--audio=$SINK.monitor" ;;
      mic)    set -- "$@" --audio ;;
      device:*) source_name=$(audio); source_name=${source_name#device:}
                if ! pactl list short sources | cut -f2 | grep -Fxq -- "$source_name"; then
                  say "Recording cancelled" "Selected audio source is unavailable"; exit 1
                fi
                set -- "$@" "--audio=$source_name" ;;
    esac
    profile start
    sleep 0.45                                   # let the menu / selection overlay disappear first
    nohup wf-recorder -y -x yuv420p "$@" -f "$F" > "$LOG" 2>&1 &
    recorder=$!
    echo "$recorder|$(date +%s)|$F" > "$RUN"
    profile live
    sleep 1
    [ "$(command ps -o comm= -p "$recorder" 2>/dev/null)" = wf-recorder ] ||
      { rm -f "$RUN"; profile end; say -u critical "Recording failed" "$(tail -n 2 "$LOG")"; exit 1; }
    ;;

  stop)
    recording || { rm -f "$RUN"; profile end; exit 0; }
    kill -INT "$PID"                            # wf-recorder finishes the file on SIGINT
    i=0; while kill -0 "$PID" 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i + 1)); done
    if recording; then exit 1; fi
    rm -f "$RUN"
    profile end
    if [ -s "$FILE" ]; then
      command -v wl-copy >/dev/null && printf '%s' "$FILE" | wl-copy
      say "Recording saved" "$(basename "$FILE")  ($(command du -h "$FILE" | cut -f1))\nPath copied to the clipboard"
    else
      say -u critical "Recording failed" "$(tail -n 2 "$LOG")"
    fi ;;

  menu)
    pkill -x wofi && exit 0                     # a menu is already open: this click closes it
    case "$(audio)" in
      system) SND="󰕾  Sound: system audio  (click to change)"; NEXT=mic ;;
      device:*) SND="Selected device (click to change)"; NEXT=none ;;
      mic)    SND="󰍬  Sound: microphone  (click to change)";   NEXT=none ;;
      *)      SND="󰖁  Sound: none  (click to change)";         NEXT=system ;;
    esac
    REG="󰩭  Record a region"; SCR="󰍹  Record this screen"; OPEN="󰉋  Open recordings folder"
    SEL=$(printf '%s\n%s\n%s\n%s\n' "$REG" "$SCR" "$SND" "$OPEN" |
          wofi --dmenu --prompt "Screen recording" --location top_right --xoffset -14 --yoffset 52 \
               --width 380 --lines 4 --cache-file /dev/null \
               -D single_click=true -D hide_search=true -D hide_scroll=true 2>/dev/null) || exit 0
    case "$SEL" in
      "$REG") exec "$0" start region ;;
      "$SCR") exec "$0" start screen ;;
      "$SND") mkdir -p "$(dirname "$PREF")"; echo "$NEXT" > "$PREF"; exec "$0" menu ;;
      "$OPEN") mkdir -p "$DIR"; exec foot -T yazi -e yazi "$DIR" ;;
    esac ;;
  *) sed -n '2,7p' "$0"; exit 1 ;;
esac
