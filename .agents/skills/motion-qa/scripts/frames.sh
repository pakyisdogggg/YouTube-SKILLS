#!/usr/bin/env bash
# Usage: bash frames.sh VIDEO NEW_DIRECTORY [FRAME_NUMBER ...]
set -euo pipefail
video=$(realpath -e -- "${1:?Specify a video}")
out=${2:?Specify a new output directory}
shift 2
mkdir -p -- "$(dirname -- "$out")"
mkdir -- "$out"
ffprobe -v error -show_entries stream=codec_type,width,height,avg_frame_rate,duration -of json "$video" > "$out/streams.json"
ffmpeg -nostdin -hide_banner -nostats -i "$video" -an \
  -vf "freezedetect=n=-50dB:d=0.8,fps=5:start_time=0:round=up,scale=360:-2" \
  -q:v 2 -start_number 0 "$out/sample-%05d.jpg" 2> "$out/ffmpeg.log" || {
    tail -20 "$out/ffmpeg.log" >&2
    exit 1
  }
test -s "$out/sample-00000.jpg"
awk '/lavfi.freezedetect/ {print}' "$out/ffmpeg.log" > "$out/freezes.txt"
cat "$out/streams.json" "$out/freezes.txt"
for frame in "$@"; do
  [[ $frame =~ ^[0-9]+$ ]] || { echo "Invalid frame: $frame" >&2; exit 1; }
  dest="$out/frame-$frame.png"
  ffmpeg -nostdin -v error -i "$video" -vf "select=eq(n\\,$frame)" -frames:v 1 -y "$dest"
  test -s "$dest" || { echo "Missing frame: $frame" >&2; exit 1; }
done
