#!/usr/bin/env bash
# Usage: bash extract.sh SOURCE NEW_DIRECTORY [scene threshold]
set -euo pipefail
src=${1:?source file}
out=${2:?new output directory}
threshold=${3:-0.30}
[[ -f "$src" && "$threshold" =~ ^0([.][0-9]+)?$ ]] || exit 2
src="$(cd -- "$(dirname -- "$src")" && pwd)/$(basename -- "$src")"
mkdir -p -- "$(dirname -- "$out")"
mkdir -- "$out"
cd -- "$out"
ffprobe -v error -select_streams V:0 -show_entries \
  stream=width,height,avg_frame_rate,r_frame_rate,duration,nb_frames:format=duration,size \
  -of json "$src" > probe.json
cat probe.json
ff=(ffmpeg -nostdin -hide_banner -nostats -i "$src" -map 0:V:0 -an)
case "${src,,}" in
  *.jpg|*.jpeg|*.png|*.bmp|*.tif|*.tiff|*.avif|*.heic|*.webp)
    "${ff[@]}" -v error -frames:v 1 still.png
    exit 0 ;;
esac
# Each row covers one second. Flush even an incomplete last sheet.
"${ff[@]}" -v error -vf 'setpts=PTS-STARTPTS,fps=4:round=up,scale=320:240:force_original_aspect_ratio=decrease,pad=320:240:(ow-iw)/2:(oh-ih)/2,tile=4x4:padding=2' \
  -fps_mode passthrough -q:v 2 sheet-%05d.jpg
# Log presentation times after selection, including for variable frame rate.
"${ff[@]}" -v info -vf "setpts=PTS-STARTPTS,select='gt(scene,$threshold)',showinfo,format=yuvj420p" \
  -fps_mode passthrough -q:v 2 scene-%05d.jpg 2> scenes.log || { tail -20 scenes.log >&2; exit 1; }
awk 'BEGIN {print "image\tseconds"} /Parsed_showinfo_.*pts_time:/ {
  for(i=1;i<=NF;i++) if($i ~ /^pts_time:/) {
    sub(/^pts_time:/,"",$i)
    printf "scene-%05d.jpg\t%s\n", ++n, $i
  }
}' scenes.log > scenes.tsv
