#!/usr/bin/env python3
"""车主遗留杂物道具一键重建。
  python3 build_props.py                       全部重建
  python3 build_props.py --car sedan           单车
  python3 build_props.py --car sedan --only tea_tin,perfume   试做（输出到 tmp/）
依赖：Blender 5.x、python3(PIL,numpy,scipy)；首次运行自动下载 xatlas(MIT)、OFL 字体、Poly Haven CC0 模型到 <out>/tmp。
"""
import sys, os, json, subprocess, argparse, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
BL = '/Applications/Blender.app/Contents/MacOS/Blender'
SP = '/private/tmp/claude-501/-Volumes-ORICO----------/86b5241f-810b-41ea-9e89-9944ac3cc626/scratchpad/v2/props'
CARS = ('sedan', 'sport', 'suv')
ap = argparse.ArgumentParser(); ap.add_argument('--car'); ap.add_argument('--only'); ap.add_argument('--out', default=SP); ap.add_argument('--stage', default='all')
ap.add_argument('--size', type=int, default=2048); ap.add_argument('--px', type=int, default=520); ap.add_argument('--spp', type=int, default=40)
IN_BL = 'bpy' in sys.modules or os.path.basename(sys.executable).lower().startswith('blender')
try: import bpy; IN_BL = True
except ImportError: IN_BL = False
a = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if IN_BL else None)
TMP = os.path.join(a.out, 'tmp'); ART = os.path.join(TMP, 'art'); tag = lambda c: c+('_wip' if a.only else '')
dst = lambda c: TMP if a.only else a.out

PH = {'small_lpg_tank': 1, 'dry_branches_medium_01': 1, 'dirty_football': 1, 'rubber_boots': 1}
FONTS = ['mashanzheng/MaShanZheng-Regular.ttf', 'zcoolxiaowei/ZCOOLXiaoWei-Regular.ttf', 'zcoolkuaile/ZCOOLKuaiLe-Regular.ttf', 'notosanssc/NotoSansSC%5Bwght%5D.ttf', 'notoserifsc/NotoSerifSC%5Bwght%5D.ttf',
         'bebasneue/BebasNeue-Regular.ttf', 'playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf', 'pacifico/Pacifico-Regular.ttf', 'anton/Anton-Regular.ttf', 'sharetechmono/ShareTechMono-Regular.ttf', 'longcang/LongCang-Regular.ttf']
def deps():
    def get(u, p):
        if os.path.exists(p) and os.path.getsize(p): return
        os.makedirs(os.path.dirname(p), exist_ok=True); subprocess.run(['curl', '-sfL', '-m', '180', '-A', 'props-fetch/1.0', '-o', p, u], check=True); print('got', p)
    for f in FONTS: get('https://raw.githubusercontent.com/google/fonts/main/ofl/'+f, os.path.join(TMP, 'fonts', f.split('/')[1]))
    get('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/brown_photostudio_02_1k.hdr', os.path.join(TMP, 'ph3d', 'studio.hdr'))
    for n in PH:
        d = os.path.join(TMP, 'ph3d', n)
        if os.path.exists(d+'/ok'): continue
        j = json.loads(subprocess.run(['curl', '-sfL', '-m', '60', '-A', 'props-fetch/1.0', 'https://api.polyhaven.com/files/'+n], check=True, capture_output=True).stdout)['blend']['1k']['blend']
        get(j['url'], f'{d}/{n}.blend'); [get(v['url'], f'{d}/{k}') for k, v in j['include'].items()]; open(d+'/ok', 'w').write('CC0 polyhaven.com/a/'+n)
    subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'props_phfix.py'), TMP+'/ph3d'], check=True, stdout=subprocess.DEVNULL)
    if not os.path.isdir(TMP+'/site/xatlas') and not any(x.startswith('xatlas') for x in (os.listdir(TMP+'/site') if os.path.isdir(TMP+'/site') else [])):
        import glob; py = glob.glob('/Applications/Blender.app/Contents/Resources/*/python/bin/python3.*')[0]; subprocess.run([py, '-m', 'pip', 'install', '--no-deps', '--target', TMP+'/site', 'xatlas'], check=True)
def blender(car, stage):
    cmd = [BL, '-b', '--factory-startup', '--python', os.path.abspath(__file__), '--', '--car', car, '--stage', stage, '--out', a.out, '--size', str(a.size), '--px', str(a.px), '--spp', str(a.spp)]+(['--only', a.only] if a.only else [])
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); bad = False
    for l in p.stdout:
        if any(k in l for k in ('font', 'Ignoring', 'Fra:', 'Saved:', 'Time:', '| Mem', 'Info: Baking')) or not l.strip(): continue
        print(l, end='', flush=True); bad |= 'Traceback' in l
    if p.wait() or bad: sys.exit(f'blender {stage} failed')
def finish(car):
    """边缘扩展 + sRGB 编码 + JPG"""
    import numpy as np, cv2; from PIL import Image; from scipy import ndimage as nd
    t = tag(car); T = np.load(f'{TMP}/{t}_uvtri.npy'); n = np.load(f'{TMP}/{t}_c.npy').shape[0]; m = np.zeros((n, n), np.uint8)
    # 像素中心覆盖：高分辨率定点光栅
    for tri in T: cv2.fillConvexPoly(m, np.round((tri*n-.5)*256).astype(np.int32), 1, cv2.LINE_8, 8)
    core = nd.binary_erosion(m, iterations=1) | ((m > 0) & (nd.uniform_filter(m.astype('f'), 3) < .5))
    ok = core & (np.abs(np.load(f'{TMP}/{t}_c.npy').astype('f')).sum(-1) > 1e-5); ix = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); print(f'miss {1-ok.sum()/core.sum():.3%}')
    for k, q, s in (('c', 88, n), ('orm', 85, n//2), ('n', 85, n//2)):
        x = np.load(f'{TMP}/{t}_{k}.npy').astype('f'); x = x[ix[0], ix[1]]
        if k == 'c': x = np.clip(x, .011, .80); x = np.where(x <= .0031308, x*12.92, 1.055*np.maximum(x, 1e-6)**(1/2.4)-.055)
        if k == 'n': x = x*2-1; x[..., 2] = np.maximum(x[..., 2], .3); x = x/np.linalg.norm(x, axis=-1, keepdims=True)*.5+.5  # 毛发/褶皱处过斜的法线收回
        im = Image.fromarray((np.clip(x[::-1], 0, 1)*255+.5).astype(np.uint8)); im = im.resize((s, s), Image.LANCZOS) if s != n else im
        im.save(f'{dst(car)}/props_{t}_{k}.jpg', quality=q, subsampling=0 if k != 'orm' else 2, optimize=True)
    print('jpg', {k: os.path.getsize(f'{dst(car)}/props_{t}_{k}.jpg')//1024 for k in ('c', 'orm', 'n')}, 'KB')
def sheet(car):
    from PIL import Image, ImageDraw, ImageFont
    t = tag(car); m = json.load(open(f'{dst(car)}/meta_{t}.json'))['items']; f = ImageFont.truetype(f'{TMP}/fonts/NotoSansSC%5Bwght%5D.ttf', 20); n = len(m); c = min(4, n) if n > 6 else min(3, n); P = a.px
    for v in ('a', 'b'):
        W = Image.new('RGB', (c*P, -(-n//c)*(P+30)), '#dddddd'); d = ImageDraw.Draw(W)
        for i, q in enumerate(m):
            x, y = i % c*P, i//c*(P+30); W.paste(Image.open(f'{TMP}/rd/{t}_{q["id"]}_{v}.png').convert('RGB'), (x, y)); d.text((x+8, y+P+1), f'{q["cn"]}  {q["id"]}  {q["tris"]}△', 'black', f)
        W.save(f'{dst(car)}/closeup_{t}_{v}.jpg', quality=90)

def in_blender():
    import numpy as np, importlib
    sys.path.insert(0, TMP+'/site'); import props_lib as L; from mathutils import Matrix
    L.W.update(out=a.out, tmp=TMP, art=ART, ph=TMP+'/ph3d'); car = a.car; t = tag(car); D = dst(car); bl = f'{D}/props_{t}.blend'
    if a.stage == 'build':
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles')
        bpy.context.scene.world = bpy.data.worlds.new('w'); mod = importlib.import_module('props_'+car); items = []
        for fn in mod.ITEMS:
            id = fn.__name__
            if a.only and id not in a.only.split(','): continue
            t0 = time.time(); L.reseed(sum(map(ord, id))); it = fn(); it.id = id
            if it.settled if hasattr(it, 'settled') else True: it.base()
            items.append(it); print(f' geo {id} {time.time()-t0:.1f}s', flush=True)
        out = L.build(items, t, a.size)
        keep = set(out.values()); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o not in keep]
        meta = {'car': car, 'uv': 'uv0', 'textures': [f'props_{t}_{k}.jpg' for k in ('c', 'orm', 'n')], 'items': [dict(id=i.id, cn=i.cn, size=[round(float(x), 4) for x in np.ptp(np.array([v.co for v in out[i.id].data.vertices]), axis=0)], tris=len(out[i.id].data.polygons), place=i.place, note=i.note) for i in items]}
        meta['tris'] = sum(i['tris'] for i in meta['items']); json.dump(meta, open(f'{D}/meta_{t}.json', 'w'), ensure_ascii=False, indent=1); print('TOTAL', len(items), meta['tris'])
        m = bpy.data.materials.new('props_'+car); m.use_nodes = True
        for o in keep: o.data.materials.clear(); o.data.materials.append(m); o.hide_render = False; o.data.uv_layers.active = o.data.uv_layers['uv0']
        [bpy.data.materials.remove(x) for x in list(bpy.data.materials) if x != m]; [bpy.data.images.remove(x) for x in list(bpy.data.images)]
        bpy.ops.wm.save_as_mainfile(filepath=bl, compress=True)
    elif a.stage == 'mat':   # 贴图接入材质后存盘
        bpy.ops.wm.open_mainfile(filepath=bl); nt = bpy.data.materials['props_'+car].node_tree; nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], o.inputs[0]); T = {}
        for k in ('c', 'orm', 'n'):
            n = T[k] = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{D}/props_{t}_{k}.jpg')
            if k != 'c': n.image.colorspace_settings.name = 'Non-Color'
        s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T['orm'].outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], p.inputs['Roughness']); nt.links.new(s.outputs[2], p.inputs['Metallic']); nt.links.new(T['c'].outputs[0], p.inputs['Base Color'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'uv0'; nt.links.new(T['n'].outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], p.inputs['Normal'])
        for i in bpy.data.images: i.filepath = '//'+os.path.basename(i.filepath) if i.filepath else ''
        bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=bl, compress=True, relative_remap=False); render(L, car, t, D)
def render(L, car, t, D):
    import numpy as np, math; from mathutils import Vector
    bpy.ops.preferences.addon_enable(module='cycles'); sc = bpy.context.scene; os.makedirs(TMP+'/rd', exist_ok=True)
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.kernel_optimization_level = 'OFF'; pr.get_devices(); [setattr(d, 'use', d.type == 'METAL') for d in pr.devices]
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.samples = a.spp; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .15
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(TMP+'/ph3d/studio.hdr'); b = nt.nodes.new('ShaderNodeBackground'); b.inputs[1].default_value = 1.
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .35; nt.links.new(e.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], nt.nodes.new('ShaderNodeOutputWorld').inputs[0])
    fm = bpy.data.meshes.new('fl'); fm.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); fl = bpy.data.objects.new('floor', fm); sc.collection.objects.link(fl)
    m = bpy.data.materials.new('f'); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (.23, .225, .215, 1); q.inputs['Roughness'].default_value = .75; fm.materials.append(m)
    ld = bpy.data.lights.new('k', 'AREA'); ld.energy = 26; ld.size = 1.2; lo = bpy.data.objects.new('k', ld); lo.location = (-1.3, -1., 1.9); lo.rotation_euler = (Vector((0, 0, 0))-lo.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(lo)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = .01
    P = [o for o in bpy.data.objects if o.name.startswith('prop__')]; ids = [i['id'] for i in json.load(open(f'{D}/meta_{t}.json'))['items']]; P.sort(key=lambda o: ids.index(o.name[6:]))
    def shoot(path, objs, el, az, res, lens=70, asp=1.):
        V = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs]); c = (V.min(0)+V.max(0))/2
        d = np.array([math.cos(el)*math.sin(az), -math.cos(el)*math.cos(az), math.sin(el)]); r = np.cross(-d, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, -d); cd.lens = lens; tx = 18/lens*.93; ty = tx*asp if asp < 1 else tx
        for _ in range(3):
            q = V-c; f = q@d; dist = max((np.abs(q@r)/tx+f).max(), (np.abs(q@u)/ty+f).max()); 
            pos = c+d*dist; cam.location = pos; cam.rotation_euler = Vector(-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x = res; sc.render.resolution_y = int(res*asp); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    for o in P: o.hide_render = True
    for o in P:
        o.hide_render = False; shoot(f'{TMP}/rd/{t}_{o.name[6:]}_a.png', [o], math.radians(38), math.radians(28), a.px); shoot(f'{TMP}/rd/{t}_{o.name[6:]}_b.png', [o], math.radians(28), math.radians(205), a.px); o.hide_render = True
    if not a.only:  # 总览：按占地面积从大到小成行摆放
        for o in P: o.hide_render = False
        S = {o: (o.dimensions.x, o.dimensions.y) for o in P}; Wd = 1.75; o_ = sorted(P, key=lambda o: -max(o.dimensions)); x = y = 0; h = 0
        for o in o_:
            rot = S[o][1] > S[o][0]*1.6; w_, d_ = S[o][::-1] if rot else S[o]
            if x and x+w_ > Wd: x = 0; y -= h+.05; h = 0
            o.rotation_euler.z = math.pi/2 if rot else 0; o.location = (x+w_/2, y-d_/2, 0); x += w_+.06; h = max(h, d_)
        bpy.context.view_layer.update(); lo.location = (Wd/2-1.3, y/2-1.1, 2.2); ld.energy = 45; shoot(f'{D}/overview_{t}.png', P, math.radians(52), 0, 1000, 60, 1.)
if IN_BL: in_blender()
elif __name__ == '__main__':
    os.makedirs(ART, exist_ok=True)
    if a.stage in ('all', 'deps'): deps()
    if a.stage in ('all', 'art'): subprocess.run([sys.executable, HERE+'/props_art.py', ART, TMP+'/fonts'], check=True)
    for car in ([a.car] if a.car else CARS):
        if a.stage in ('all', 'build'): blender(car, 'build')
        if a.stage in ('all', 'build', 'finish'): finish(car)
        if a.stage in ('all', 'build', 'finish', 'mat'): blender(car, 'mat')
        if a.stage in ('all', 'build', 'finish', 'mat', 'sheet'): sheet(car)
