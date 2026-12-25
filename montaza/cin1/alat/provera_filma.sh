#!/bin/bash
# Provera gotovog filma: broj sličica, trajanje, zvuk, bljeskovi (u četiri dela) i kadar iz svakog titla.
cd "$(dirname "$0")/.."; F="$1"; O="$2"
ffprobe -v error -count_packets -show_entries stream=codec_name,width,height,avg_frame_rate,nb_read_packets,start_time,duration,color_space,color_range -of compact=p=0 "$F"
ls -la "$F" | awk '{printf "veličina %.1f MB\n",$5/1e6}'
ffmpeg -nostats -hide_banner -i "$F" -map 0:a -af ebur128=peak=true:framelog=quiet -f null - 2>&1 | grep -E "I:|LRA:|Peak:" | tr -s ' ' | tr '\n' ' ' > "$O.zvuk" &
for q in "0 70" "68 70" "136 70" "204 70"; do set -- $q; python3 alat/bljesak2.py "$F" $1 $2 > "$O.b$1" 2>&1 & done
wait; cat "$O.zvuk"; echo; for q in 0 68 136 204; do echo "od $q s:"; cat "$O.b$q"; done
