#!/bin/bash
# tools/master.sh  合成配乐并做响度母带（−14 LUFS）→ out/master.wav
set -e; cd "$(dirname "$0")/.."; mkdir -p out; python3 tools/score.py out/score.wav
I=$(ffmpeg -hide_banner -nostats -i out/score.wav -af loudnorm=print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' | python3 -c "import json,sys;print(json.load(sys.stdin)['input_i'])"); G=$(python3 -c "print(-14.0-($I)+${1:--0.1})")
ffmpeg -hide_banner -loglevel error -y -i out/score.wav -af "volume=${G}dB,aresample=192000,alimiter=limit=0.84:attack=3:release=60:level=false,aresample=48000" -c:a pcm_s16le out/master.wav
ffmpeg -hide_banner -nostats -i out/master.wav -af ebur128=peak=true -f null - 2>&1 | grep -A12 Summary | grep -E "I:|LRA:|Peak:"
