#!/bin/sh
# Media controls for waybar — any MPRIS player (Chrome/YouTube, Firefox, VLC, mpv, cmus, Spotify…)
#   media.sh title    now-playing title in a fixed-width, scrolling window; artist in tooltip
#   media.sh prev | toggle | next    control buttons
# Each mode follows playerctl, so the bar updates instantly. Everything hides when nothing plays.
# Title width: MEDIA_WIDTH in ~/.config/hypr/session.env (default 24 characters); longer titles scroll.
W=${MEDIA_WIDTH:-${MEDIA_MAX:-24}}
export LC_ALL=C.UTF-8   # character-aware awk for non-Latin titles (Arabic, Hebrew, CJK…)
esc() { sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }
json() { printf '{"text":"%s","tooltip":"%s","class":"%s"}\n' "$1" "$2" "$3"; }

button() { # button ICON-PLAYING ICON-PAUSED TOOLTIP
  playerctl --follow status 2>/dev/null | while read -r st; do
    case "$st" in
      Playing) json "$1" "$3" playing ;;
      Paused|Stopped) json "$2" "$3" paused ;;
      *) echo ;;
    esac
  done
}

case "$1" in
  prev)   button "󰒮" "󰒮" "Previous" ;;
  next)   button "󰒭" "󰒭" "Next" ;;
  toggle) button "󰏤" "󰐊" "Play / pause" ;;
  title)
    # Follow the player into a state file; a ticker loop scrolls the title in a fixed-width window.
    # Moving the window forward through the text makes Latin titles scroll right→left and
    # Arabic/Hebrew titles left→right (each in its own reading direction). Paused = no scrolling.
    F="${XDG_RUNTIME_DIR:-/tmp}/waybar-media-$(id -u)-$$"
    trap 'pkill -P $$ 2>/dev/null; rm -f "$F" "$F.tmp"; exit 0' EXIT INT TERM HUP PIPE
    : > "$F"
    playerctl --follow metadata --format '{{status}}	{{playerName}}	{{title}}	{{artist}}' 2>/dev/null |
      while IFS= read -r l; do printf '%s\n' "$l" > "$F.tmp" && mv -f "$F.tmp" "$F"; done &
    i=0; last=""; prev=""
    while :; do
      l=$(cat "$F" 2>/dev/null)
      [ "$l" != "$last" ] && { i=0; last=$l; }
      IFS='	' read -r st pl ti ar <<EOT
$l
EOT
      if [ -z "$st" ]; then
        out=""
      else
        case "$pl" in
          chromium|chrome|google-chrome) ic="󰊯" ;;
          firefox) ic="󰈹" ;;
          vlc) ic="󰕼" ;;
          spotify) ic="󰓇" ;;
          *) ic="󰝚" ;;
        esac
        [ -n "$ti" ] || ti="$ar"
        [ "$st" = Playing ] || i=0
        win=$(T="$ti" awk -v w="$W" -v i="$i" 'BEGIN{
          t = ENVIRON["T"]; n = length(t)
          if (n <= w) { s = t; while (length(s) < w) s = s " "; print s; exit }
          loop = t "   •   "; L = length(loop); hold = 6          # pause ~2 s at the start
          j = i % (L + hold); o = (j < hold) ? 0 : j - hold
          print substr(loop loop, o + 1, w) }' | esc)
        tip="$(printf '%s' "$ti" | esc)"
        [ -n "$ar" ] && tip="$tip\\n$(printf '%s' "$ar" | esc)"
        tip="$tip\\n\\n$pl — $st\\nClick: play/pause   Scroll: next / previous"
        cls=playing; [ "$st" = Playing ] || cls=paused
        out=$(json "$ic  $win" "$tip" "$cls")
      fi
      [ "$out" != "$prev" ] && { printf '%s\n' "$out"; prev=$out; }
      i=$((i + 1))
      sleep 0.35
    done ;;
  *) echo "usage: $0 title|prev|toggle|next" >&2; exit 1 ;;
esac
