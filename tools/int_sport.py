"""跑车内饰一键重建
  python3 int_sport.py <车目录 v2/sport> <道具 blend> <字体目录> <node 依赖目录> [preview]
依次：外壳采样 → 软包放样 → 减面 → UI 贴图 → 装配 → 站点检查 → 道具摆放 →（preview）出图"""
import os, subprocess, sys, shutil
T = os.path.dirname(os.path.abspath(__file__)); D, PB, FONTS, NODE = map(os.path.abspath, sys.argv[1:5]); PRE = 'preview' in sys.argv[5:]
W = D+'/int_build'; BL = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender'); EXT = D+'/ext_sport.blend'; OUT = D+'/int_sport.blend'
shutil.rmtree(W, ignore_errors=True); os.makedirs(W+'/uph'); os.makedirs(W+'/uph_lo')
def run(*c):
    r = subprocess.run(c, capture_output=True, text=True); L = r.stdout+r.stderr; print('\n'.join(l for l in L.splitlines() if l.startswith(('LOG', 'total', 'parts')) or 'Error' in l), flush=True)
    if r.returncode or 'Traceback' in L: print(L[-3000:]); sys.exit('失败: '+' '.join(c[-6:]))
def bl(s, *a): run(BL, '-b', '--factory-startup', '--python', f'{T}/{s}', '--', *a)
bl('int_sport_scene.py', 'hf', EXT, W+'/hf.npz')
run(sys.executable, T+'/int_sport_soft.py', W+'/hf.npz', W+'/uph')
run('node', T+'/int_sport_lo.mjs', W+'/uph', W+'/uph_lo', NODE, '.0009')
run(sys.executable, T+'/int_sport_ui.py', FONTS, D+'/ui_sport.png')
bl('int_sport_scene.py', 'build', EXT, W+'/uph_lo', OUT)
bl('int_sport_check.py', D, OUT)
bl('int_sport_props.py', PB, OUT, D)
if PRE:
    bl('int_sport_view.py', D, OUT, D+'/preview_int_', 'stations', 'h=1000', 'spp=64')
    bl('int_sport_view.py', D, OUT, D+'/preview_int_props_', 'stations', 'h=1000', 'spp=64', 'props=1')
