#!/bin/zsh
# 在真的 WebKit（和 iOS 同一套内核）里跑安装包，窗口在屏幕外、不抢焦点。图和中间文件放 OUT，默认系统临时目录
#   wk.sh <dist> boot                              开场多久、卡在哪几段；COLD=1 每次重编着色器（等于头一回打开）
#   wk.sh <dist> life                              切后台、回来、丢画面
#   wk.sh <dist> mem                               连换六次车，网页和显卡进程的内存（现在，峰值）
#   wk.sh <dist> look <车> <颜色> <镜头表> [洗法]   先测开场、补圆边、实时帧率，再拍图；镜头写法同 ../look.mjs
set -e; D="$(cd "$1" && pwd)"; M=$2; shift 2; cd "$(dirname "$0")"; O=${OUT:-${TMPDIR:-/tmp}/xhs-wk}; mkdir -p "$O"; [ "$O/wk" -nt wk.swift ] || swiftc -O -o "$O/wk" wk.swift
P=$((20000 + RANDOM % 20000)); node serve.mjs "$D" $P & S=$!; trap "kill $S" EXIT; sleep 0.5; T="$O/$$"
if [ $M = look ]; then ARC="{\"v\":10,\"car\":\"$1\",\"cars\":$2,\"nu\":0,\"fu\":0,\"got\":[1,5,9],\"rk\":[],\"tr\":[],\"lot\":{}}"; node look.mjs $1 $2 wk "$3" ${4:-0} > $T.js; else cp $M.js $T.js; fi
ARC="${ARC:-{\"v\":10,\"car\":\"sedan\",\"cars\":0,\"nu\":0,\"fu\":0,\"got\":[1,5,9],\"rk\":[],\"tr\":[],\"lot\":{\}\}}" BEAT=1 node inject.mjs > ${T}_in.js
"$O/wk" http://127.0.0.1:$P/ ${T}_in.js $T.js "$O" ${MAXT:-100} ${DPR:-2} 2>&1 | cut -c1-1500; rm -f $T.js ${T}_in.js
