#!/bin/bash
# 越野车内饰一键重建：int_suv.sh <SP 工作根目录>
# 读 $SP/v2/suv/{ext_suv.blend,meta.json}、$SP/v2/props/props_suv.*、$SP/node（meshoptimizer）、$SP/font/sc.ttf
# 写 $SP/v2/suv/{int_suv.blend,stations.json,props_place.json,ui_suv.png,preview_int_*.png}
set -eo pipefail
export SP="${1:-$SP}" PYTHONDONTWRITEBYTECODE=1;[ -d "$SP/v2/suv" ]||{ echo "用法: int_suv.sh <SP>";exit 1;}
T="$(cd "$(dirname "$0")" && pwd)";V="$SP/v2/suv";W="$V/iw";B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}";mkdir -p "$W"
bl(){ "$B" -b --factory-startup --python "$@" 2>&1 | grep "LOG\|Error\|Traceback" | { grep -v "LOG st_\|LOG mid_"||true;};}
cd "$T"
python3 uph_suv.py "$W/uph";node uph_lo.mjs "$W/uph" "$W/uph_lo" "$SP/node"|tail -1;cp "$W/uph_raw/uph.json" "$W/uph_lo/"
python3 int_suv_ui.py "$V/ui_suv.png" "$SP/font/sc.ttf"
bl int_suv.py -- "$W/uph_lo" "$V/int_suv.blend";rm -f "$V/int_suv.blend1"
bl int_suv_props.py -- "$V" "$V/int_suv.blend" "$V/../props/props_suv.blend"
v(){ bl int_suv_view.py -- "$V" "$V/int_suv.blend" "$@";}
v "$W/r" json;v "$W/r" chk|grep "TURN\|bad";v "$W/r" cov|grep 覆盖;DRAG=12 v "$W/r" cov|grep 覆盖
[ -n "$NOPREVIEW" ]&&exit
rm -rf "$W/f";W=440 SPP=48 v "$W/f/clean" st;PROPS=1 W=440 SPP=48 v "$W/f/props" st;PROPS=1 W=220 SPP=16 v "$W/f/mid" mid
python3 - "$W/f" "$V" <<'P'
import sys,glob,os,shutil
from PIL import Image
F,V=sys.argv[1:]
for f in glob.glob(V+'/preview_int_*.png'): os.remove(f)
for f in sorted(glob.glob(F+'/props/st_*.png')): shutil.copy(f,V+'/preview_int_'+os.path.basename(f)[3:])
for k,n in(('clean',8),('props',8),('mid',10)):
    L=[Image.open(f).convert('RGB').resize((220,477)) for f in sorted(glob.glob(f'{F}/{k}/*.png'))];S=Image.new('RGB',(220*n,477*((len(L)+n-1)//n)))
    for i,m in enumerate(L): S.paste(m,(i%n*220,i//n*477))
    S.save(f'{V}/preview_int_sheet_{k}.png')
P
