"""Renders every flower asset with Blender (pip install bpy).
usage: python render_rose.py OUTDIR what [args]   what = head T SIZE SAMPLES | leaf SIZE SAMPLES | stem SIZE SAMPLES | petals SIZE SAMPLES
"""
import bpy, math, random, sys, json
from mathutils import Vector, noise

OUT = sys.argv[1]; WHAT = sys.argv[2]

def lin(h):
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i+2], 16) / 255) for i in (0, 2, 4))

def mix(a, b, t): return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def material(name, rough, sheen, trans, sheen_tint, spec=0.25, bump=0.12, scale=14):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    p = N.new('ShaderNodeBsdfPrincipled')
    col = N.new('ShaderNodeAttribute'); col.attribute_name = 'col'
    uv = N.new('ShaderNodeAttribute'); uv.attribute_name = 'puv'
    # fine veins running base -> tip, plus soft mottling
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, 1.3, 1)
    L.new(uv.outputs['Vector'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 7
    L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    rng = N.new('ShaderNodeMapRange')
    rng.inputs['From Min'].default_value = 0.3; rng.inputs['From Max'].default_value = 0.7
    rng.inputs['To Min'].default_value = 0.72; rng.inputs['To Max'].default_value = 1.18
    L.new(nz.outputs['Fac'], rng.inputs['Value'])
    mul = N.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'
    L.new(col.outputs['Color'], mul.inputs[0]); L.new(rng.outputs['Result'], mul.inputs['Scale'])
    L.new(mul.outputs['Vector'], p.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.05
    L.new(nz.outputs['Fac'], bp.inputs['Height'])
    # velvet grain
    tc = N.new('ShaderNodeTexCoord')
    gr = N.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 38; gr.inputs['Detail'].default_value = 2
    L.new(tc.outputs['Object'], gr.inputs['Vector'])
    bp2 = N.new('ShaderNodeBump'); bp2.inputs['Strength'].default_value = bump * 0.9; bp2.inputs['Distance'].default_value = 0.02
    L.new(gr.outputs['Fac'], bp2.inputs['Height']); L.new(bp.outputs['Normal'], bp2.inputs['Normal'])
    L.new(bp2.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Specular IOR Level'].default_value = spec
    p.inputs['Sheen Weight'].default_value = sheen
    p.inputs['Sheen Roughness'].default_value = 0.35
    p.inputs['Sheen Tint'].default_value = (*sheen_tint, 1)
    tr = N.new('ShaderNodeBsdfTranslucent')
    L.new(mul.outputs['Vector'], tr.inputs['Color'])
    ms = N.new('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = trans
    L.new(p.outputs['BSDF'], ms.inputs[1]); L.new(tr.outputs['BSDF'], ms.inputs[2])
    L.new(ms.outputs['Shader'], out.inputs['Surface'])
    return m

def grid(name, nu, nv, fn, mat, thick=0.0):
    """fn(u in -1..1, v in 0..1) -> (position, colour)"""
    verts, cols, uvs = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u = -1 + 2 * i / nu; v = j / nv
            p, c = fn(u, v); verts.append(p); cols.append(c); uvs.append((u * 0.5 + 0.5, v, 0))
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    ca = me.attributes.new('col', 'FLOAT_COLOR', 'POINT')
    for k, c in enumerate(cols): ca.data[k].color = (*c, 1)
    ua = me.attributes.new('puv', 'FLOAT_VECTOR', 'POINT')
    for k, c in enumerate(uvs): ua.data[k].vector = c
    for poly in me.polygons: poly.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if thick:
        md = ob.modifiers.new('solid', 'SOLIDIFY'); md.thickness = thick; md.offset = 0
    return ob

def light(loc, energy, color, size):
    d = bpy.data.lights.new('L', 'AREA'); d.energy = energy; d.color = color; d.size = size
    o = bpy.data.objects.new('L', d); o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.collection.objects.link(o)

def setup(cam_loc, target, ortho, w, h, samples, path):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('c'); cam.type = 'PERSP'
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co)
    d = Vector(cam_loc) - Vector(target)
    cam.lens = 135
    dist = ortho * cam.lens / cam.sensor_width
    co.location = Vector(target) + d.normalized() * dist
    co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.09, 0.025, 0.035, 1); bg.inputs['Strength'].default_value = 1.0
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.film_transparent = True
    sc.render.resolution_x = w; sc.render.resolution_y = h
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = path

# ------------------------------------------------------------------ rose head
DEEP = lin('24030d'); ROSE = lin('650c27'); BRIGHT = lin('8c1634'); EDGE = lin('b04a62'); BLACK = lin('120106')

def rose(t):
    mat = material('petal', rough=0.52, sheen=0.35, trans=0.16, sheen_tint=lin('e07a90'), spec=0.18, bump=0.18, scale=17)
    N = 46
    rnd = random.Random(11)
    GA = math.radians(137.508)
    for i in range(N):
        s = i / (N - 1)                      # 0 centre .. 1 outermost
        jit = [rnd.uniform(-1, 1) for _ in range(8)]
        op = smooth((t - (1 - s) * 0.46) / 0.54)     # outer petals open first
        theta0 = i * GA + jit[0] * 0.12 + (1 - op) * (1 - s) * 1.2
        # open shape
        L_o = lerp(0.62, 1.62, s ** 0.8) * (1 + jit[1] * 0.06)
        half_o = lerp(1.9, 0.92, smooth(s * 1.15)) * (1 + jit[2] * 0.08)   # angular half width
        phi_base_o = lerp(8, 82, s ** 1.25) + jit[3] * 5                   # degrees from vertical
        phi_mid_o = lerp(-4, 34, s ** 1.6) + jit[4] * 5
        phi_tip_o = lerp(-38, 112, smooth((s - 0.22) / 0.78) ) + jit[5] * 9
        # closed bud shape
        L_c = lerp(0.58, 1.22, s ** 0.8)
        half_c = lerp(2.0, 1.35, s)
        phi_base_c = lerp(6, 58, s)
        phi_mid_c = lerp(-6, 4, s)
        phi_tip_c = lerp(-45, -34, s)
        Lp = lerp(L_c, L_o, op); half = lerp(half_c, half_o, op)
        pb = lerp(phi_base_c, phi_base_o, op); pm = lerp(phi_mid_c, phi_mid_o, op); pt = lerp(phi_tip_c, phi_tip_o, op)
        r0 = 0.03 + 0.17 * s
        z0 = 0.20 * (1 - s) ** 1.2
        steps = 60
        prof = [(r0, z0)]
        for k in range(1, steps + 1):
            v = (k - 0.5) / steps
            if v < 0.5: ph = lerp(pb, pm, smooth(v / 0.5))
            else:       ph = lerp(pm, pt, ((v - 0.5) / 0.5) ** 2.0)
            r, z = prof[-1]
            r += math.sin(math.radians(ph)) * Lp / steps
            z += math.cos(math.radians(ph)) * Lp / steps
            prof.append((max(r, 0.015 + 0.05 * s), z))
        notch = rnd.uniform(0.02, 0.07); seed = rnd.uniform(0, 50)
        outer = smooth((s - 0.4) / 0.6)
        shade = 1 + jit[6] * 0.10

        def fn(u, v, prof=prof, half=half, theta0=theta0, s=s, notch=notch, seed=seed,
               outer=outer, op=op, shade=shade, jit=jit):
            au = abs(u)
            # rounded, slightly heart-shaped outline
            vmax = 1 - 0.15 * au ** 2.6 - 0.24 * au ** 9 - notch * math.exp(-(u * 7) ** 2) * outer
            vv = v * vmax
            f = vv * steps; k = min(int(f), steps - 1); a = f - k
            r = lerp(prof[k][0], prof[k+1][0], a); z = lerp(prof[k][1], prof[k+1][1], a)
            w = (0.22 + 0.78 * math.sin(min(vv * 1.25, 1.0) * math.pi / 2)) * (1 - 0.10 * smooth((vv - 0.75) / 0.25))
            th = theta0 + u * half * w
            edge = smooth((vv - 0.55) / 0.45)
            n = noise.noise(Vector((u * 2.1 + seed, vv * 2.3, 0.3)))
            n2 = noise.noise(Vector((u * 6.0 + seed, vv * 3.0, 4.1)))
            r += n * 0.075 * vv + n2 * 0.022 * edge
            r += noise.noise(Vector((u * 15 + seed, vv * 5.0, 2.2))) * 0.007 * edge
            z += noise.noise(Vector((u * 11 + seed, vv * 7.0, 6.6))) * 0.012 * edge
            z += noise.noise(Vector((u * 3.0 + seed, vv * 2.0, 9.0))) * 0.075 * edge
            # side margins roll back on the outer petals, hug on inner ones
            r += (0.17 * outer * op - 0.02) * au ** 3 * vv ** 2
            z -= 0.20 * outer * op * au ** 2 * vv ** 2
            roll = outer * op * smooth((au - 0.3) / 0.6) * smooth((vv - 0.62) / 0.38)
            z -= 0.20 * roll; r -= 0.10 * roll
            point = outer * op * math.exp(-(u * 3.2) ** 2) * smooth((vv - 0.82) / 0.18)
            r += 0.09 * point
            r += u * 0.035 * vv + jit[7] * 0.015   # spiral overlap
            pos = (r * math.cos(th), r * math.sin(th), z)
            c = mix(BLACK, DEEP, smooth(vv / 0.25))
            c = mix(c, ROSE, smooth((vv - 0.2) / 0.5))
            c = mix(c, BRIGHT, smooth((vv - 0.55) / 0.4) * (0.35 + 0.4 * max(0, n)))
            rim = max(smooth((vv - 0.935) / 0.065), smooth((au - 0.93) / 0.07) * smooth((vv - 0.5) / 0.4))
            c = mix(c, EDGE, rim * 0.5)
            m1 = noise.noise(Vector((u * 4 + seed, vv * 5, 12.0)))
            vein = noise.noise(Vector((u * 17 + seed, vv * 1.6, 3.0)))
            k2 = shade * (1 + 0.16 * m1 + 0.13 * vein * (1 - 0.5 * rim)) * lerp(0.50, 1.05, smooth(s * 1.5))
            return pos, tuple(x * k2 for x in c)

        grid('p%d' % i, 76, 68, fn, mat, thick=0.007)
    # sepals
    green = material('sepal', rough=0.6, sheen=0.2, trans=0.1, sheen_tint=lin('8aa070'))
    for i in range(5):
        th = i * 2 * math.pi / 5 + 0.4
        spread = lerp(18, 112, smooth(t * 1.6))
        def fn(u, v, th=th, spread=spread):
            ph = math.radians(lerp(min(spread, 70), spread, v))
            length = 1.5
            r = 0.12 + math.sin(ph) * v * length - 0.12 * v ** 4
            z = -0.12 + math.cos(ph) * v * length * 0.9 - 0.1 * v - 0.22 * v ** 3 + 0.05 * math.sin(v * 9 + th * 3) * v
            w = 0.19 * math.sin(math.pi * min(0.15 + v * 0.85, 1)) ** 0.8 * (1 - v ** 2.4) * (1 + 0.12 * math.sin(v * 31) * v)
            px, py = -math.sin(th), math.cos(th)
            c = mix(lin('1c2a12'), lin('45552a'), v)
            return (r * math.cos(th) + px * u * w, r * math.sin(th) + py * u * w, z - 0.04 * (1 - abs(u))), c
        grid('s%d' % i, 14, 70, fn, green, thick=0.012)

def head(t, size, samples):
    reset(); rose(t)
    for o in list(bpy.context.collection.objects):
        o.rotation_euler.z = math.radians(8)
    # camera looks down into the bloom from the front
    elev = math.radians(lerp(30, 60, smooth(t)))
    cam = (0, -math.cos(elev) * 10, math.sin(elev) * 10)
    light((-4.2, -1.8, 4.2), 360, (1.0, 0.86, 0.80), 2.6)
    light((4.5, -3.0, 1.8), 60, (0.85, 0.62, 0.75), 4)
    light((2.0, 4.5, 3.0), 330, (1.0, 0.52, 0.50), 2.0)
    light((0.0, -1.0, 6.0), 60, (1.0, 0.92, 0.85), 1.2)
    setup(cam, (0, 0, 0.45), 4.25, size, size, samples, f'{OUT}/head_{int(round(t*1000)):04d}.png')
    bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------ leaf
def leaf(size, samples):
    reset()
    mat = material('leaf', rough=0.58, sheen=0.1, trans=0.1, sheen_tint=lin('9ab08a'), spec=0.18, bump=0.18, scale=4)
    def fn(u, v):
        au = abs(u)
        w = 0.70 * (math.sin(math.pi * v ** 0.78) ** 0.85) * (1 - 0.25 * v ** 3) + 0.012
        tooth = 1 + (0.045 * ((v * 30) % 1) - 0.025) * smooth(au * 3 - 2) * (1 if 0.08 < v < 0.95 else 0)
        x = u * w * tooth
        y = v * 2.6 - 1.3 + au * 0.10 * w * (1 if au > 0.9 else 0.6)
        # side veins
        d = ((v - au * 0.17) * 7.5) % 1
        vein = math.exp(-((d - 0.5) * 9) ** 2) * (1 - au ** 3)
        mid = math.exp(-(u * 22) ** 2)
        z = au ** 1.5 * 0.22 * w - vein * 0.022 - mid * 0.045 + 0.20 * math.sin(v * math.pi) - 0.25 * v ** 3
        z += noise.noise(Vector((u * 3, v * 5, 1.0))) * 0.045
        c = mix(lin('14260f'), lin('2f4a1c'), clamp(0.5 + noise.noise(Vector((u * 2, v * 3, 7))) + 0.2 * (1 - au)))
        c = mix(c, lin('5d7a34'), max(vein * 0.55, mid * 0.75))
        c = mix(c, lin('4a1a1c'), smooth((au - 0.86) / 0.14) * 0.6)
        return (x, y, z), c
    grid('leaf', 90, 170, fn, mat, thick=0.008)
    light((-3.5, 1.5, 4.0), 250, (1.0, 0.9, 0.82), 2.0)
    light((3.5, -2.0, 2.5), 90, (0.8, 0.75, 0.9), 3)
    light((1.0, 3.5, 1.0), 120, (1.0, 0.6, 0.55), 2)
    setup((0, -0.9, 10), (0, 0, 0.05), 2.75, int(size * 0.64), size, samples, f'{OUT}/leaf.png')
    bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------ stem
def tube(points, radii, mat, col, sides=20):
    n = len(points) - 1
    def fn(u, v):
        f = v * n; k = min(int(f), n - 1); a = f - k
        p = points[k].lerp(points[k+1], a); r = lerp(radii[k], radii[k+1], a)
        t = (points[k+1] - points[k]).normalized()
        e1 = t.orthogonal().normalized() if abs(t.z) < 0.99 else Vector((1, 0, 0))
        e1 = (Vector((1, 0, 0)) - t * t.x).normalized(); e2 = t.cross(e1)
        ang = u * math.pi
        pos = p + (e1 * math.cos(ang) + e2 * math.sin(ang)) * r
        c = mix(col[0], col[1], clamp(0.5 + 1.2 * noise.noise(Vector((u * 3, v * 14, 2)))))
        return tuple(pos), c
    grid('tube', sides, n * 2, fn, mat)

def stem(size, samples):
    reset()
    mat = material('stem', rough=0.45, sheen=0.2, trans=0.0, sheen_tint=lin('9ab08a'), spec=0.35, bump=0.3, scale=5)
    col = (lin('1b2b12'), lin('3b4a21'))
    path = lambda v: Vector((0.16 * math.sin(v * 3.4) - 0.06, 0, v * 6 - 3))
    pts = [path(i / 60) for i in range(61)]
    tube(pts, [lerp(0.085, 0.11, i / 60) for i in range(61)], mat, col, 24)
    for v, side in ((0.16, 1), (0.37, -1), (0.52, 1), (0.77, -1)):
        b = path(v); d = Vector((side, -0.1, -0.15)).normalized()
        tp = [b + d * (0.02 + 0.27 * k / 8) + Vector((0, 0, -0.07 * (k / 8) ** 2)) for k in range(9)]
        tube(tp, [0.065 * (1 - k / 8) ** 1.4 + 0.003 for k in range(9)], mat, (lin('3a2414'), lin('6a3524')), 10)
    light((-4, -4, 2), 330, (1.0, 0.88, 0.8), 2.5)
    light((4, -2, 0), 80, (0.8, 0.7, 0.9), 3)
    light((2, 4, 2), 260, (1.0, 0.6, 0.55), 2)
    setup((0, -10, 0), (0, 0, 0), 6.0, int(size * 0.2), size, samples, f'{OUT}/stem.png')
    bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------ loose petals (sprites)
def petals(size, samples):
    mats = [('petal_a', '5d0f24', 'a62343'), ('petal_b', '380511', '7c1530'), ('petal_c', '9c4f60', 'd7a0aa'),
            ('petal_d', '75172d', 'b83a52')]
    for idx, (name, c0, c1) in enumerate(mats):
        reset()
        m = material('petal', rough=0.5, sheen=0.35, trans=0.2, sheen_tint=lin('e8a0b0'), spec=0.2, bump=0.2, scale=15)
        rnd = random.Random(idx + 3); cup = rnd.uniform(0.25, 0.5); sd = rnd.uniform(0, 30)
        def fn(u, v):
            vmax = 1 - 0.22 * abs(u) ** 2.4 - 0.05 * math.exp(-(u * 6) ** 2)
            vv = v * vmax
            w = 0.1 + 0.9 * math.sin(min(vv * 1.12, 1) * math.pi / 2) ** 1.2 * (1 - 0.12 * smooth((vv - .7) / .3))
            x = u * w * 0.95; y = vv * 1.9 - 0.9
            z = cup * (u * u * w + (vv - 0.5) ** 2) + noise.noise(Vector((u * 2 + sd, vv * 2, 0))) * 0.18
            c = mix(lin(c0), lin(c1), smooth(vv))
            c = mix(lin('240309') if idx != 2 else lin('7a3444'), c, smooth(vv / 0.35))
            return (x, y, z), c
        grid(name, 50, 50, fn, m, thick=0.008)
        light((-3, 2, 4), 260, (1.0, 0.88, 0.82), 2)
        light((3, -2, 3), 110, (0.9, 0.7, 0.85), 3)
        setup((rnd.uniform(-3, 3), rnd.uniform(-4, 1), 8), (0, 0, 0.1), 2.35, size, size, samples, f'{OUT}/{name}.png')
        bpy.ops.render.render(write_still=True)

if WHAT == 'head':
    head(float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
else:
    {'leaf': leaf, 'stem': stem, 'petals': petals}[WHAT](int(sys.argv[3]), int(sys.argv[4]))
