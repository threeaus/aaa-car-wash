"""预览材质：用节点复现运行时的分缝/双针线/菱格/皮纹/碳纹，只用于自查与贴图标定，不进交付"""
import bpy, math
MATN = ['leatherA', 'leatherB', 'suede', 'wood', 'carbon', 'plastic', 'rubber', 'chrome', 'piano', 'carpet', 'piping', 'headliner', 'screen', 'gauge', 'belt', 'decal']
ACC = (.60, .72, .015); THR = (.74, .88, .05)
COL = dict(leatherA=ACC, leatherB=(.016, .017, .019), suede=(.026, .027, .030), wood=(.1, .04, .01), carbon=(.012, .012, .013), plastic=(.018, .018, .020), rubber=(.012, .012, .012), chrome=(.62, .63, .66), piano=(.004, .004, .005), carpet=(.022, .023, .026), piping=(.50, .60, .015), headliner=(.028, .029, .032), screen=(.003,)*3, gauge=(.003,)*3, belt=(.40, .50, .012), decal=(.006,)*3)
RO = dict(leatherA=.45, leatherB=.46, suede=.92, wood=.1, carbon=.30, plastic=.55, rubber=.8, chrome=.24, piano=.08, carpet=.95, piping=.5, headliner=.95, screen=.08, gauge=.08, belt=.7, decal=.3)
class G:
    """节点表达式小工具"""
    def __init__(s, nt): s.nt = nt
    def m(s, op, *a):
        n = s.nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate(a): s.put(n.inputs[i], x)
        return n.outputs[0]
    def put(s, i, x):
        if hasattr(x, 'links') or hasattr(x, 'is_linked'): s.nt.links.new(x, i)
        else: i.default_value = x
    def add(s, a, b): return s.m('ADD', a, b)
    def mul(s, a, b): return s.m('MULTIPLY', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def gau(s, d, w, c=0.): q = s.m('DIVIDE', s.sub(d, c), w); return s.m('EXPONENT', s.mul(s.mul(q, q), -1.))
    def step(s, a, b, x):
        n = s.nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; s.put(n.inputs['Value'], x); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; return n.outputs['Result']
def sew(g, q, e, q3):
    """返回 (高度米, 线遮罩, 遮蔽)"""
    SPT = .0068; H = 0.; TH = 0.; AO = 0.
    def stitch(d, along, off, w=.00065):
        a = g.mul(g.m('ABSOLUTE', g.sub(g.m('FRACT', g.m('DIVIDE', along, SPT)), .5)), SPT); a = g.m('MAXIMUM', g.sub(a, .0021), 0.); r = g.sub(d, off); return g.step(w*1.35, w*.55, g.m('SQRT', g.add(g.mul(a, a), g.mul(r, r))))
    for d, s in ((e[0], q[1]), (e[1], q[0])):
        d = g.m('ABSOLUTE', d); t = stitch(d, s, .0050); H = g.add(g.add(H, g.mul(g.gau(d, .0019), -.0021)), g.add(g.mul(g.gau(d, .0014, .005), -.00042), g.mul(t, .0005))); TH = g.m('MAXIMUM', TH, t); AO = g.m('MAXIMUM', AO, g.gau(d, .0013))
    S = .072; u = g.m('DIVIDE', g.add(q[0], q[1]), S); v = g.m('DIVIDE', g.sub(q[0], q[1]), S); pr = g.m('ABSOLUTE', g.mul(g.m('SINE', g.mul(u, math.pi)), g.m('SINE', g.mul(v, math.pi)))); m = g.m('MINIMUM', g.mul(q3, 1.3), 1.); H = g.add(H, g.mul(g.mul(g.m('SQRT', g.add(pr, .012)), .0088), m))
    for f, al in ((u, g.sub(q[0], q[1])), (v, g.add(q[0], q[1]))):
        d = g.mul(g.m('ABSOLUTE', g.sub(g.m('FRACT', g.add(f, .5)), .5)), S*.7071); t = g.mul(stitch(d, g.mul(al, .7071), 0.), g.step(.25, .6, q3)); TH = g.m('MAXIMUM', TH, t); H = g.add(H, g.mul(t, .0005)); AO = g.m('MAXIMUM', AO, g.mul(g.gau(d, .0018), g.mul(m, .7)))
    return H, TH, AO
def make(ui=None, dirt=False):
    R = []
    for n in MATN:
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree
        for x in [x for x in nt.nodes if x.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL')]: nt.nodes.remove(x)
        b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*COL[n], 1); b.inputs['Roughness'].default_value = RO[n]; b.inputs['Metallic'].default_value = 1. if n == 'chrome' else 0.
        g = G(nt); L = nt.links; tc = nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']
        def attr(k): a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = k; s = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(a.outputs['Vector'], s.inputs[0]); return s.outputs, a.outputs['Vector']
        def bump(h, dist=1., nin=None):
            u = nt.nodes.new('ShaderNodeBump'); u.inputs['Distance'].default_value = dist; u.inputs['Strength'].default_value = 1.; L.new(h, u.inputs['Height'])
            if nin: L.new(nin, u.inputs['Normal'])
            return u.outputs['Normal']
        def mix(f, a, c):
            x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; g.put(x.inputs[0], f)
            for i, v in ((6, a), (7, c)):
                if isinstance(v, tuple): x.inputs[i].default_value = (*v, 1)
                else: L.new(v, x.inputs[i])
            return x.outputs[2]
        if n in ('leatherA', 'leatherB', 'suede'):
            q, qv = attr('quilt'); e, _ = attr('seam'); H, T, A = sew(g, q, e, q[2]); N = bump(H)
            if n != 'suede':
                w = nt.nodes.new('ShaderNodeTexVoronoi'); w.feature = 'DISTANCE_TO_EDGE'; w.inputs['Scale'].default_value = 420; L.new(tc, w.inputs['Vector']); N = bump(g.mul(g.m('MINIMUM', w.outputs[0], .25), .0012), 1., N)
            else:
                w = nt.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 26; w.inputs['Detail'].default_value = 5; L.new(tc, w.inputs['Vector']); f = g.step(.35, .65, w.outputs[0]); b.inputs['Sheen Weight'].default_value = .5; b.inputs['Sheen Roughness'].default_value = .4; b.inputs['Sheen Tint'].default_value = (.5, .5, .55, 1)
            base = COL[n] if n != 'suede' else mix(f, tuple(c*.75 for c in COL[n]), tuple(c*1.35 for c in COL[n])); dk = mix(g.mul(A, .75), base, (.002,)*3); L.new(mix(T, dk, THR if n != 'leatherA' else (.02, .02, .022)), b.inputs['Base Color']); L.new(N, b.inputs['Normal'])
        elif n == 'carbon':
            # 2x2 斜纹：按主轴投影
            s = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(tc, s.inputs[0]); nn = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['True Normal'], nn.inputs[0]); x, y, z = s.outputs; ax, ay, az = [g.m('ABSOLUTE', o) for o in nn.outputs]
            kx = g.mul(g.m('GREATER_THAN', ax, ay), g.m('GREATER_THAN', ax, az)); ky = g.mul(g.sub(1., kx), g.m('GREATER_THAN', ay, az)); kz = g.sub(g.sub(1., kx), ky)
            P = g.add(g.mul(g.add(kz, ky), x), g.mul(kx, y)); Q = g.add(g.mul(kz, y), g.mul(g.add(kx, ky), z)); c = .0034; iu, iv = g.m('FLOOR', g.m('DIVIDE', P, c)), g.m('FLOOR', g.m('DIVIDE', Q, c)); w = g.m('LESS_THAN', g.m('FLOORED_MODULO', g.add(iu, iv), 4.), 1.5)
            fu, fv = g.m('FRACT', g.m('DIVIDE', P, c)), g.m('FRACT', g.m('DIVIDE', Q, c)); h = g.add(g.mul(w, g.m('SINE', g.mul(fv, math.pi))), g.mul(g.sub(1., w), g.m('SINE', g.mul(fu, math.pi)))); L.new(mix(w, (.006,)*3, (.035, .036, .038)), b.inputs['Base Color']); L.new(bump(g.mul(h, .0004)), b.inputs['Normal']); b.inputs['Roughness'].default_value = .38; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .04
        elif n in ('carpet', 'headliner', 'plastic'):
            w = nt.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = {'carpet': 700, 'headliner': 900, 'plastic': 1500}[n]; w.inputs['Detail'].default_value = 2; L.new(tc, w.inputs['Vector']); L.new(bump(g.mul(w.outputs[0], {'carpet': .006, 'headliner': .001, 'plastic': .0006}[n])), b.inputs['Normal'])
            if n == 'carpet': L.new(mix(g.step(.3, .7, w.outputs[0]), tuple(c*.35 for c in COL[n]), tuple(c*1.7 for c in COL[n])), b.inputs['Base Color'])
        elif n in ('screen', 'gauge', 'decal') and ui:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ui, check_existing=True); q, v = attr('quilt'); L.new(v, t.inputs['Vector']); L.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.3 if n != 'decal' else .9
        elif n == 'belt':
            s = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(tc, s.inputs[0]); w = g.m('SINE', g.mul(g.add(s.outputs[2], s.outputs[1]), 2200.)); L.new(bump(g.mul(w, .0002)), b.inputs['Normal'])
        R.append(m)
    return R
