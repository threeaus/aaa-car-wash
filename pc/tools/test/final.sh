#!/bin/zsh
# 上传前的最后一遍：zsh pc/tools/test/final.sh <产物目录> <安装包.zip> <截图目录>
# 官方模拟器里用真实鼠标走一遍，再跑官方无头自检（它没有显卡，走软件渲染保底档）。约一分钟
source ${0:A:h}/env.sh; D=$1; Z=$2; O=$3; L=$TMP_DIR/sim.log; mkdir -p $O; rm -f $L
douyin-interact-bridge-cli preview-pc $Z --no-open --port 0 > $L 2>&1 & S=$!
for i in {1..60}; do sleep .25; grep -q 'game.zip' $L && break; done; U=$(grep -oE 'http://[^ ]+game\.zip' $L | head -1)
TAG=h_ W=1920 H=1080 MAXT=110 C $D $T/host.mjs "$U" | grep -v -E "dy-perf|TMG|policy|pc-first" | cut -c1-240; kill $S
douyin-interact-bridge-cli preview-pc $Z --json --no-open --port 0 --selftest-browser auto --evidence $O --dpr 1 > $O/self.json 2> $O/self.err; echo "官方自检退出码 $?"
