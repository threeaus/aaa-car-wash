"""跑车内饰 · 站点渲染与检查
  blender -b --factory-startup --python int_sport_view.py -- <车目录 v2/sport> <int.blend> <输出前缀> <cams.json|stations> [spp=48] [h=1000] [props=1] [open=doorFL,trunk]
cams.json: [[名字,pos,target,fov,(w,h)],…]；写 stations 则渲染 stations.json 各站，mid 渲染相邻站中点"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import int_sport_mats as MT
D, INT, OUT, CAMS = sys.argv[sys.argv.index('--')+1:][:4]; KW = dict(a.split('=') for a in sys.argv[sys.argv.index('--')+5:]); H = int(KW.get('h', 1000)); W_ = round(H*9/19.5)
meta = json.load(open(D+'/meta.json')); V3 = Vector
def rot(g, deg=None): h = meta['hinge'][g]; T = Matrix.Translation(V3(h['o'])); return T@Matrix.Rotation(math.radians(h['deg'] if deg is None else deg), 4, V3(h['axis']))@T.inverted()
def load(opens=('doorFL', 'trunk')):
    bpy.ops.wm.open_mainfile(filepath=D+'/ext_sport.blend')
    with bpy.data.libraries.load(INT) as (a, b): b.objects = [o for o in a.objects if o.startswith('int__')]
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
    MT.make(D+'/ui_sport.png')
    for o in b.objects:   # 库里带进来的同名材质换成预览材质
        for i, m in enumerate(o.data.materials): o.data.materials[i] = bpy.data.materials[m.name.split('.')[0]]
    ec = dict(paintA=((.75, .17, .02), 0, .28), matte=((.012,)*3, 0, .7), gloss=((.006,)*3, 0, .12), chrome=((.6,)*3, 1, .15), glass=((1, 1, 1), 0, 0), mirror=((.9,)*3, 1, .02))
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        g, m = o.name.split('__')
        if g != 'int':
            c, me, r = ec.get(m, ((.2,)*3, 0, .2)); mt = bpy.data.materials.new('ext_'+m); mt.use_nodes = True; b_ = mt.node_tree.nodes['Principled BSDF']; b_.inputs['Base Color'].default_value = (*c, 1); b_.inputs['Metallic'].default_value = me; b_.inputs['Roughness'].default_value = r; o.data.materials.clear(); o.data.materials.append(mt)
            if m == 'paintA': b_.inputs['Coat Weight'].default_value = 1
            if m in ('glass', 'lampglass', 'lens'): o.hide_render = True
        k = m if g == 'int' else g
        if k in opens and k in ('doorFL', 'trunk'): o.matrix_world = rot(k)
def state(opens):
    for o in bpy.data.objects:
        if o.get('hide'): o.hide_render = o['hide'] not in opens
        if o.type != 'MESH' or '__' not in o.name: continue
        g, m = o.name.split('__')[:2]; k = m if g == 'int' else g
        if k in ('doorFL', 'trunk'): o.matrix_world = rot(k) if k in opens else Matrix()
def lights():
    sc = bpy.context.scene
    def area(loc, to, sx, sy, w, col=(1, 1, 1)): l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = w; l.color = col; o = bpy.data.objects.new('a', l); o.location = loc; o.rotation_euler = (V3(to)-V3(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); o.visible_camera = False
    C = (.93, .97, 1); area((2.7, .55, 2.0), (0, -.25, .55), 1.5, 1.2, 150, C); area((-2.1, .3, 2.3), (0, 0, .6), 1.4, 1.0, 120, C); area((0, -2.9, 2.9), (0, -1.5, .5), 2.0, 1.2, 130, C); area((0, 2.4, 2.4), (0, .2, .7), 1.4, 1., 70, C); area((1.5, 1.3, .7), (1.35, -.5, 1.5), .8, .8, 22, C)
    W = (1, .92, .80); area((0, -.20, 1.105), (0, -.25, .3), .55, .16, 5.5, W)
    for x in (-.30, .30): area((x, -.80, .562), (x, -.9, .2), .22, .08, .9, W)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .46, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55; sc.world = w
def props():
    with bpy.data.libraries.load(D+'/../props/props_sport.blend') as (a, b): b.objects = list(a.objects)
    O = {o.name: o for o in b.objects}
    for p in json.load(open(D+'/props_place.json')):
        o = next(O[k] for k in O if k == p['id'] or k.endswith('__'+p['id']) or k.startswith(p['id'])); bpy.context.scene.collection.objects.link(o); o['hide'] = p.get('hide_when_closed', ''); o.matrix_world = Matrix.LocRotScale(V3(p['pos']), Quaternion(p['quat']), V3([p.get('scale', 1)]*3))
def setup(spp):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); sc.cycles.device = 'GPU'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .35; sc.render.use_persistent_data = True
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); sc.camera = o; c.clip_start = .01; c.sensor_fit = 'VERTICAL'; return o
def shot(cam, name, pos, to, fov, wh=None):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = wh or (W_, H); cam.location = pos; cam.rotation_euler = (V3(to)-V3(pos)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov); sc.render.filepath = OUT+name; bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    load(tuple(KW.get('open', 'doorFL,trunk').split(','))); lights(); cam = setup(int(KW.get('spp', 48)))
    if int(KW.get('props', 0)): props()
    only = KW.get('only', '').split(',') if KW.get('only') else None
    if CAMS in ('stations', 'mid'):
        S = json.load(open(D+'/stations.json'))
        if CAMS == 'stations':
            for s in S:
                if not only or s['id'] in only: state((s['need_open'],)); shot(cam, s['id'], s['pos'], s['target'], s['fov'])
        else:
            for a, b in zip(S, S[1:]):
                pts = [(a['pos'], a['target'])]+[(v['pos'], v['target']) for v in b.get('via', [])]+[(b['pos'], b['target'])]
                for i, (p, q) in enumerate(zip(pts, pts[1:])): state((a['need_open'], b['need_open'])); m = [[(x+y)/2 for x, y in zip(p[k], q[k])] for k in (0, 1)]; shot(cam, f"mid_{a['id']}_{b['id']}_{i}", m[0], m[1], (a['fov']+b['fov'])/2)
    else:
        for n, p, t, f, *wh in json.loads(CAMS): shot(cam, n, p, t, f, wh[0] if wh else None)
