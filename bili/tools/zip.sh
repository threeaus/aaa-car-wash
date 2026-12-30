#!/bin/bash
# 用法 zip.sh <输出.zip>：压缩 dist 内容（不含外层目录与 ._ 文件）
set -e; D="$(cd "$(dirname "$0")/../dist" && pwd)"; O="$1"; T="$(mktemp -d)"; rsync -a --exclude '._*' --exclude .DS_Store "$D/" "$T/d/"
(cd "$T/d" && find . -type f | sed 's|^\./||' | sort | zip -X -9 -q "$T/o.zip" -@); cp -X "$T/o.zip" "$O"; stat -f '%z 字节' "$O"
