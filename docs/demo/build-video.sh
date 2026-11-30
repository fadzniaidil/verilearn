#!/usr/bin/env bash
# Turns record-walkthrough.mjs output into the shareable MP4.
#   build-video.sh <take-dir> <out.mp4>
# Speeds the AI-verification wait (marks.json "wait") up 6x, upscales to
# 1920x1080 with lanczos, and encodes H.264 for broad playback.
set -euo pipefail
take="$1"
out="$2"
read -r ws we < <(python3 -c "import json,sys;w=json.load(open(sys.argv[1]))['wait'];print(w['start'],w['end'])" "$take/marks.json")

ffmpeg -y -loglevel error -i "$take/raw.webm" -filter_complex "
  [0:v]trim=0:${ws},setpts=PTS-STARTPTS[a];
  [0:v]trim=${ws}:${we},setpts=(PTS-STARTPTS)/6[b];
  [0:v]trim=start=${we},setpts=PTS-STARTPTS[c];
  [a][b][c]concat=n=3:v=1,fps=30,scale=1920:1080:flags=lanczos,format=yuv420p[v]" \
  -map "[v]" -c:v libx264 -preset slow -crf 18 -movflags +faststart "$out"
