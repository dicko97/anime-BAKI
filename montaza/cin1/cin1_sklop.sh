#!/bin/bash
# Sklapanje čina: slika (role/sve.mkv) + miks.wav + titl.ass.
#   cin1_sklop.sh glavni   1080p sa blagim zrnom filma, u četiri dela odjednom
#   cin1_sklop.sh strana   720p bez zrna, za stranicu (CRF=27.5 da stane u 32 MB)
set -e
cd "$(dirname "$0")"
# scene su zapisane po bt601 računici; ovde se prevode u bt709, da boje u plejeru budu iste kao na crtežu
BOJA="scale=in_color_matrix=bt601:in_range=tv:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic"
OZN="-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"
deo(){ # početak trajanje broj_dela
  ffmpeg -v error -y -ss $1 -t $2 -i role/sve.mkv \
    -f lavfi -i "color=c=black:s=1280x720:r=12,format=yuv420p,lutyuv=y=128:u=128:v=128,noise=c0s=4:c0f=t,scale=1920:1080:flags=bicubic,fps=24" \
    -filter_complex "[0:v]$BOJA,format=yuv420p[a];[a][1:v]blend=c0_mode=grainmerge:c1_mode=normal:c2_mode=normal:shortest=1,setpts=PTS+$1/TB,ass=titl.ass,setpts=PTS-$1/TB,format=yuv420p[v]" \
    -map "[v]" -an -c:v libx264 -preset medium -crf 25 -tune animation -profile:v high -threads 1 $OZN -t $2 zv/deo$3.mkv
}
spoji(){ # ime zvuk izlaz
  printf "file '$1%d.mkv'\n" 1 2 3 4 > zv/$1.txt
  ffmpeg -v error -y -f concat -safe 0 -i zv/$1.txt -i $2 -map 0:v -map 1:a -c copy $OZN -movflags +faststart $3
}
sva4(){ # funkcija: četiri dela odjednom, granice su na rezovima
  $1 0 64 1 & A=$!; $1 64 69 2 & B=$!; $1 133 68 3 & C=$!; $1 201 73 4 & D=$!
  wait $A; wait $B; wait $C; wait $D
}
mali(){ # početak trajanje broj_dela: 720p bez zrna
  ffmpeg -v error -y -ss $1 -t $2 -i role/sve.mkv -vf "$BOJA,format=yuv420p,setpts=PTS+$1/TB,ass=titl.ass,setpts=PTS-$1/TB,scale=1280:720:flags=lanczos+accurate_rnd,format=yuv420p" \
    -an -c:v libx264 -preset slow -crf ${CRF:-27.5} -maxrate 3500k -bufsize 7000k -tune animation -threads 1 $OZN -t $2 zv/mali$3.mkv
}
zvuk(){ python3 alat/vrhovi.py miks.wav zv/zvuk_$1.m4a $2; }                      # vrh ispod -1 dB i posle sažimanja
glavni(){ zvuk glavni 256k; sva4 deo; spoji deo zv/zvuk_glavni.m4a cin1_bozicno_vece.mp4; }
strana(){ zvuk strana 112k; sva4 mali; spoji mali zv/zvuk_strana.m4a cin1_strana.mp4; }
case "$1" in
  glavni|strana) $1;;
  spoji) spoji deo zv/zvuk_glavni.m4a cin1_bozicno_vece.mp4;;
  mali) sva4 mali; spoji mali zv/zvuk_strana.m4a cin1_strana.mp4;;
  *) glavni; strana;;
esac
