#!/bin/bash
# tools/multi.sh <outdir> <samples> <scale> t1 t2 ...  并行出静帧（3 进程）
O=$1; N=$2; S=$3; shift 3; W=$(python3 -c "print(int(1920*$S))"); H=$(python3 -c "print(int(1080*$S))"); mkdir -p $O; cd "$(dirname "$0")/.."
for k in 0 1 2; do J=$(python3 - $k $N "$@" <<'P'
import sys,json
k=int(sys.argv[1]);n=int(sys.argv[2]);ts=sys.argv[3:]
print(json.dumps([["%06.2f"%float(t),{"t":float(t),"n":n}] for i,t in enumerate(ts) if i%3==k]))
P
); [ "$J" != "[]" ] && timeout 100 node tools/shots.cjs "index.html?scale=$S" $O "$J" $W $H & done; wait
