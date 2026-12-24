#!/bin/bash
# tools/build.sh <渲染目录>  → out/ 下的母版和分享版，并质检
set -e; cd "$(dirname "$0")/.."; M=out/年兽买新袄_1080p母版.mp4; S=out/年兽买新袄_1080p分享版.mp4; T=out/_tmp_$$.mp4
python3 tools/film.py "$1" "$T" --wav out/master.wav --h 1080 --crf 16 | tail -1; mv "$T" "$M"
ffmpeg -loglevel error -y -i "$M" -c:v libx264 -profile:v high -preset medium -crf 23 -maxrate 9M -bufsize 18M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a copy -movflags +faststart "$T"; mv "$T" "$S"
ls -la "$M" "$S"; python3 tools/qa.py "$M" out/qa
