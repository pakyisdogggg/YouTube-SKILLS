#!/usr/bin/env bash
set -euo pipefail
file=$(realpath -e -- "${1:?Usage: check.sh video [silent]}")
ffprobe -v error -count_packets -show_entries stream=index,codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,nb_frames,nb_read_packets,duration,sample_rate,channels:format=duration,size -of json "$file"
maps=(-map 0:V:0)
if [[ ${2:-} == silent ]]; then maps+=(-map '0:a?'); else maps+=(-map 0:a); fi
ffmpeg -nostdin -v error -xerror -abort_on empty_output_stream -i "$file" "${maps[@]}" -f null -
