#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="perihelion.app/Contents"
mkdir -p .build
"$app/MacOS/perihelion" --render 3840 2160 60 | \
ffmpeg -nostats -loglevel warning -y \
    -f rawvideo -pix_fmt bgra -s 3840x2160 -framerate 60 -i - \
    -i "$app/Resources/Breu.wav" \
    -vf 'scale=in_range=full:out_range=limited:out_color_matrix=bt709,format=nv12' \
    -c:v hevc_videotoolbox -b:v 62M -tag:v hvc1 -g 120 \
    -color_primaries bt709 -colorspace bt709 -color_trc bt709 \
    -c:a aac_at -b:a 320k -ar 48000 -movflags +faststart \
    -metadata title='perihelion · Breu' .build/perihelion.mp4
mv .build/perihelion.mp4 'perihelion-breu.mp4'
