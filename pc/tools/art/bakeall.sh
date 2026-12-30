#!/bin/zsh
# 烘光照：zsh pc/tools/art/bakeall.sh <输出目录> env|room|sedan|sport|suv …   之后用 encode.py 转成游戏用的图
A=${0:A:h}; R=$A/../../../source; B=/Applications/Blender.app/Contents/MacOS/Blender; O=$1; shift; mkdir -p $O
for j in "$@"; do case $j in
  env|room) $B -b --python $A/bake_pc.py -- $j $R/pc/room_uv.blend $O 1 2>&1 | grep -E "LOG|rror" ;;
  sedan|sport|suv) $B -b --python $A/bake_pc.py -- floor $R/pc/room_uv.blend $O 1 $j $R/v2/ext_$j.blend $R/pc/wheels.json 2>&1 | grep -E "LOG|rror" ;;
esac; done
