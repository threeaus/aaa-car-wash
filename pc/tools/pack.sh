#!/bin/zsh
# 构建并打成可上传的包：zsh pc/tools/pack.sh <装有 esbuild@0.21.5 的 node_modules> <输出.zip>
# 外置盘会带出 ._ 文件，所以先构建到本机临时目录再打包
X=${0:A:h:h}; T=$(mktemp -d); node $X/tools/build.mjs $1 $T/dist || exit 1
douyin-interact-bridge-cli pack-pc $T/dist --out $2 --json > $T/pack.json 2> $T/pack.err || cat $T/pack.err
python3 - $T/pack.json <<'P'
import json, sys
d = json.load(open(sys.argv[1])); print('打包', d['ok'], round(d['bytes'] / 1048576, 2), 'MB', d['sha256'][:12], '提醒', sorted({e['rule'] for e in d.get('warnings') or []}))
for e in d.get('errors') or []: print('错误', e['rule'], e.get('file'), e.get('line'), e['message'][:300])
P
echo "产物目录 $T/dist"
