# source pc/tools/test/env.sh：C <产物目录> <脚本> …  跑一个测试（W H DPR 窗口，TAG 图片前缀，MAXT 最多几秒）；图片在 $TMP_DIR/out
# 同一时间最多两个浏览器用显卡，靠 $SLOTS_DIR 排队；几个会话一起测时把它指到同一个目录
T=${${(%):-%x}:A:h}; export TMP_DIR=${TMP_DIR:-${TMPDIR:-/tmp}/carwash-pc}; export SLOTS_DIR=${SLOTS_DIR:-$TMP_DIR/slots}; mkdir -p $TMP_DIR $SLOTS_DIR
C(){ node $T/cap.mjs "$@" 2>&1 | grep -v "status of 404" | awk "!s[\$0]++"; }
