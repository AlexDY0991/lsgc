#!/bin/bash
# tools/build.sh <帧目录> <输出.mp4>  配乐母带 + 编码
set -e; cd "$(dirname "$0")/.."; mkdir -p out
python3 tools/score.py out/score.wav
I=$(ffmpeg -hide_banner -nostats -i out/score.wav -af loudnorm=print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' | python3 -c "import json,sys;print(json.load(sys.stdin)['input_i'])")
G=$(python3 -c "print(-14.0-($I)+0.1)")
ffmpeg -hide_banner -loglevel error -y -i out/score.wav -af "volume=${G}dB,aresample=192000,alimiter=limit=0.84:attack=3:release=60:level=false,aresample=48000" -c:a pcm_s16le out/master.wav
[ -n "$1" ] && ffmpeg -hide_banner -loglevel error -y -framerate 24 -i "$1/%05d.jpg" -i out/master.wav -vf "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -profile:v high -preset slow -crf 16 -maxrate 24M -bufsize 48M -g 48 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a aac -b:a 256k -t 29 -movflags +faststart "$2"; true
