#!/usr/bin/env bash
# Re-download Google Font subsets containing every character used in frames/index.html
set -e
cd "$(dirname "$0")/../frames"
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
CN=$(python3 -c "import sys;s=open('index.html',encoding='utf-8').read();print(''.join(sorted({c for c in s if ord(c)>127})))")
LAT=$(python3 -c "print(''.join(chr(i) for i in range(32,127)))")
get(){ css=$(curl -sS -A "$UA" -G "https://fonts.googleapis.com/css2" --data-urlencode "family=$1:wght@$2" --data-urlencode "text=$3"); url=$(echo "$css" | grep -o 'https://[^)]*' | head -1); curl -sS -A "$UA" -o fonts/$4 "$url"; echo "$4 $(stat -c %s fonts/$4)"; }
get "Noto Serif SC" 900 "$CN$LAT" serif900.woff2
get "Noto Serif SC" 500 "$CN$LAT" serif500.woff2
get "Ma Shan Zheng" 400 "$CN" brush.woff2
get "Outfit" 300 "$LAT" outfit300.woff2
get "Outfit" 600 "$LAT" outfit600.woff2
