#!/bin/sh
# Generate the NEON//GRID wallpaper collection with ImageMagick 7 (magick).
#   make-wallpapers.sh            create any that are missing
#   make-wallpapers.sh --force    regenerate all
#   W=2560 H=1440 make-wallpapers.sh   custom size (default 3840x2160)
set -e
W=${W:-3840}; H=${H:-2160}
OUT="$HOME/.config/hypr/wallpapers"; mkdir -p "$OUT"
FORCE=0; [ "$1" = "--force" ] && FORCE=1
T=$(mktemp -d); export T; trap 'rm -rf "$T"' EXIT
CX=$((W / 2)); CY=$((H / 2))

need() { [ $FORCE = 1 ] || [ ! -f "$OUT/$1.png" ]; }
vignette() { magick "$1" \( -size ${W}x${H} radial-gradient:'none-#000000cc' \) -compose Over -composite "$2"; }
stars() { # stars N MAXY SEED COLOR -> draw file
  awk -v w=$W -v h=$2 -v n=$1 -v s=$3 'BEGIN{srand(s); for(i=0;i<n;i++){x=int(rand()*w); y=int(rand()*h); r=(rand()<0.06)?2:((rand()<0.25)?1:0); if(r) printf "circle %d,%d %d,%d ",x,y,x+r,y; else printf "point %d,%d ",x,y}}'
}
perspective_grid() { # HZ COLOR STROKE -> file $T/grid.png (with glow)
  G=""; i=-48; while [ $i -le 48 ]; do G="$G line $CX,$1 $((CX + i * W / 20)),$H"; i=$((i + 1)); done
  k=1; while [ $k -le 22 ]; do y=$(($1 + (H - $1) * k * k / 484)); G="$G line 0,$y $W,$y"; k=$((k + 1)); done
  magick -size ${W}x${H} xc:none -stroke "$2" -strokewidth $3 -draw "$G" "$T/g0.png"
  magick "$T/g0.png" \( +clone -blur 0x14 \) -compose Screen -composite "$T/grid.png"
}

# 1) neon-grid — synthwave sun over magenta grid
if need neon-grid; then
  HZ=$((H * 58 / 100)); SR=$((H * 21 / 100)); SD=$((SR * 2))
  magick -size ${W}x${HZ} gradient:'#020010-#2a0a4a' -fill '#9fefff' -draw "$(stars 420 $((HZ*85/100)) 42)" "$T/sky.png"
  magick -size ${SD}x${SD} gradient:'#ffd000-#ff2bd6' \
    \( -size ${SD}x${SD} xc:black -fill white -draw "circle $SR,$SR $SR,0" -fill black \
       -draw "rectangle 0,$((SD*62/100)) $SD,$((SD*64/100))" -draw "rectangle 0,$((SD*70/100)) $SD,$((SD*73/100))" \
       -draw "rectangle 0,$((SD*78/100)) $SD,$((SD*82/100))" -draw "rectangle 0,$((SD*86/100)) $SD,$((SD*91/100))" \) \
    -alpha off -compose CopyOpacity -composite \( +clone -background '#ff2bd6' -shadow 100x40+0+0 \) +swap \
    -background none -layers merge +repage "$T/sun.png"
  magick -size ${W}x$((H - HZ)) gradient:'#12002a-#020008' "$T/ground.png"
  perspective_grid $HZ '#ff2bd6' 3
  magick "$T/sky.png" "$T/ground.png" -append \
    "$T/sun.png" -geometry +$((CX - SR - 80))+$((HZ - SR - SR*55/100 - 80)) -compose Over -composite \
    "$T/ground.png" -geometry +0+$HZ -compose Over -composite \
    "$T/grid.png" -compose Screen -composite \
    -stroke '#00e5ff' -strokewidth 4 -draw "line 0,$HZ $W,$HZ" "$T/a.png"
  vignette "$T/a.png" "$OUT/neon-grid.png"; echo "made neon-grid"
fi

# 2) tron-grid — cyan grid, wireframe mountains, horizon glow
if need tron-grid; then
  HZ=$((H * 55 / 100))
  magick -size ${W}x${H} gradient:'#000208-#00121f' -fill '#7af3ff' -draw "$(stars 300 $((HZ*80/100)) 7)" "$T/bg.png"
  M=$(awk -v w=$W -v hz=$HZ -v h=$H 'BEGIN{srand(3); x=0; y=hz; s=""; while(x<w){nx=x+80+int(rand()*260); ny=hz-int(rand()*h*0.17); s=s sprintf("line %d,%d %d,%d ",x,y,nx,ny); x=nx; y=ny; if(rand()<0.5){nx=x+80+int(rand()*200); s=s sprintf("line %d,%d %d,%d ",x,y,nx,hz); x=nx; y=hz}} print s}')
  magick -size ${W}x${H} xc:none -stroke '#00e5ff' -strokewidth 3 -draw "$M" "$T/m0.png"
  magick "$T/m0.png" \( +clone -blur 0x10 \) -compose Screen -composite "$T/mtn.png"
  perspective_grid $HZ '#00e5ff' 2
  magick -size ${W}x${H} xc:none -stroke '#00e5ff' -strokewidth 40 -draw "line 0,$HZ $W,$HZ" -blur 0x60 "$T/hglow.png"
  magick "$T/bg.png" "$T/mtn.png" -compose Screen -composite \
    -fill '#000208' -draw "rectangle 0,$HZ $W,$H" \
    "$T/grid.png" -compose Screen -composite \
    "$T/hglow.png" -compose Screen -composite \
    -stroke '#bffaff' -strokewidth 4 -draw "line 0,$HZ $W,$HZ" "$T/a.png"
  vignette "$T/a.png" "$OUT/tron-grid.png"; echo "made tron-grid"
fi

# 3) ringed-planet — nebula, starfield, planet with glowing ring
if need ringed-planet; then
  PR=$((H * 26 / 100)); PD=$((PR * 2)); PX=$((W * 62 / 100)); PY=$((H * 52 / 100))
  w8=$((W / 8)); h8=$((H / 8))
  magick -size ${w8}x${h8} xc:'#020008' \
    -fill '#5a2ccf' -draw "circle $((w8*25/100)),$((h8*30/100)) $((w8*25/100 + h8*45/100)),$((h8*30/100))" \
    -fill '#b0108f' -draw "circle $((w8*80/100)),$((h8*75/100)) $((w8*80/100 + h8*40/100)),$((h8*75/100))" \
    -fill '#006a88' -draw "circle $((w8*30/100)),$((h8*85/100)) $((w8*30/100 + h8*25/100)),$((h8*85/100))" \
    -blur 0x$((h8 / 5)) -resize ${W}x${H}! -level 0%,160% \
    -fill '#d8f9ff' -draw "$(stars 900 $H 11)" "$T/bg.png"
  magick -size ${PD}x${PD} radial-gradient:'#2bd9ff-#0a0630' -roll -$((PR/3))-$((PR/3)) \
    \( -size ${PD}x${PD} xc:black -fill white -draw "circle $PR,$PR $PR,0" \) -alpha off -compose CopyOpacity -composite "$T/p0.png"
  magick "$T/p0.png" \( +clone -background '#00e5ff' -shadow 80x30+0+0 \) +swap -background none -compose Over -layers merge +repage "$T/planet.png"
  RX=$((PR * 19 / 10)); RY=$((PR * 4 / 10))
  magick -size ${W}x${H} xc:none -fill none -stroke '#ff2bd6' -strokewidth 10 -draw "ellipse $PX,$PY $RX,$RY 0,360" \
    -stroke '#ffb000' -strokewidth 3 -draw "ellipse $PX,$PY $((RX+40)),$((RY+10)) 0,360" -distort SRT "$PX,$PY 1 -14 $PX,$PY" "$T/r0.png"
  magick "$T/r0.png" \( +clone -blur 0x12 \) -compose Screen -composite "$T/ring.png"
  magick "$T/bg.png" "$T/planet.png" -geometry +$((PX - PR - 90))+$((PY - PR - 90)) -compose Over -composite \
    "$T/ring.png" -compose Screen -composite "$T/a.png"
  vignette "$T/a.png" "$OUT/ringed-planet.png"; echo "made ringed-planet"
fi

# 4) neon-city — skyline silhouette with lit windows under a magenta sky
if need neon-city; then
  magick -size ${W}x${H} gradient:'#05010f-#ff2bd6' -sigmoidal-contrast 6x70% -fill '#ffe9ff' -draw "$(stars 200 $((H/2)) 5)" "$T/sky.png"
  awk -v w=$W -v h=$H 'BEGIN{srand(9); x=-20; b=""; win="";
    while(x<w){bw=90+int(rand()*220); bh=int(h*(0.18+rand()*0.42)); if(rand()<0.15) bh=int(h*0.68); top=h-bh;
      b=b sprintf("rectangle %d,%d %d,%d ",x,top,x+bw,h);
      for(yy=top+30; yy<h-20; yy+=34) for(xx=x+14; xx<x+bw-20; xx+=26) {r=rand(); if(r<0.17) win=win sprintf("rectangle %d,%d %d,%d ",xx,yy,xx+10,yy+14); else if(r<0.22) cyan=cyan sprintf("rectangle %d,%d %d,%d ",xx,yy,xx+10,yy+14)}
      x+=bw+int(rand()*16)}
    print b > "/dev/stderr"; cf = ENVIRON["T"] "/cyan.txt"; print cyan > cf; print win}' > "$T/win.txt" 2> "$T/bld.txt"
  magick "$T/sky.png" -fill '#07020f' -draw "@$T/bld.txt" "$T/city.png"
  magick -size ${W}x${H} xc:none -fill '#ffd166' -draw "@$T/win.txt" -fill '#00e5ff' -draw "@$T/cyan.txt" "$T/w0.png"
  magick "$T/w0.png" \( +clone -blur 0x6 \) -compose Screen -composite "$T/windows.png"
  magick "$T/city.png" "$T/windows.png" -compose Screen -composite "$T/a.png"
  vignette "$T/a.png" "$OUT/neon-city.png"; echo "made neon-city"
fi

# 5) circuit — glowing PCB traces on near-black
if need circuit; then
  awk -v w=$W -v h=$H 'BEGIN{srand(21); for(t=0;t<170;t++){x=int(rand()*w/40)*40; y=int(rand()*h/40)*40; d=int(rand()*4);
      for(s=0;s<6+int(rand()*8);s++){l=40*(2+int(rand()*8)); nx=x; ny=y;
        if(d==0) nx=x+l; else if(d==1) ny=y+l; else if(d==2) nx=x-l; else ny=y-l;
        printf "line %d,%d %d,%d ",x,y,nx,ny; x=nx; y=ny; if(rand()<0.5) d=(d+(rand()<0.5?1:3))%4}
      printf "circle %d,%d %d,%d ",x,y,x+7,y}}' > "$T/c1.txt"
  awk -v w=$W -v h=$H 'BEGIN{srand(77); for(t=0;t<90;t++){x=int(rand()*w/40)*40; y=int(rand()*h/40)*40; d=int(rand()*4);
      for(s=0;s<5+int(rand()*6);s++){l=40*(2+int(rand()*6)); nx=x; ny=y;
        if(d==0) nx=x+l; else if(d==1) ny=y+l; else if(d==2) nx=x-l; else ny=y-l;
        printf "line %d,%d %d,%d ",x,y,nx,ny; x=nx; y=ny; if(rand()<0.5) d=(d+(rand()<0.5?1:3))%4}
      printf "circle %d,%d %d,%d ",x,y,x+7,y}}' > "$T/c2.txt"
  magick -size ${W}x${H} xc:none -fill none -stroke '#00e5ffaa' -strokewidth 3 -draw "@$T/c1.txt" \
    -stroke '#8a5cffcc' -strokewidth 3 -draw "@$T/c2.txt" "$T/c0.png"
  magick "$T/c0.png" \( +clone -blur 0x10 \) -compose Screen -composite "$T/traces.png"
  magick -size ${W}x${H} radial-gradient:'#0b1630-#02040a' "$T/traces.png" -compose Screen -composite \
    -font DejaVu-Sans-Mono -pointsize $((H/22)) -fill '#00e5ff' -gravity center -annotate +0+0 'NEON//GRID' "$T/a.png" 2>/dev/null || \
  magick -size ${W}x${H} radial-gradient:'#0b1630-#02040a' "$T/traces.png" -compose Screen -composite "$T/a.png"
  vignette "$T/a.png" "$OUT/circuit.png"; echo "made circuit"
fi
