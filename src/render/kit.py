# 도구: 곡선, 면, 재질. 좌표는 웹에서 쓰던 것과 같이 y가 위, z가 앞이다(ROOT가 돌려 준다)
import bpy, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion

def lin(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (a,)
def mixc(a, b, t):
    A, B = lin(a), lin(b); return tuple(x + (y - x) * t for x, y in zip(A, B))

COL = None
def link(ob, parent=None, m=None):
    (COL or bpy.context.scene.collection).objects.link(ob)
    if parent: ob.parent = parent
    if m is not None: ob.matrix_basis = m
    return ob
def group(name, parent, m=None):
    return link(bpy.data.objects.new(name, None), parent, m)
def rot3(x=0, y=0, z=0):  # three.js의 XYZ 순서
    return Matrix.Rotation(x, 4, 'X') @ Matrix.Rotation(y, 4, 'Y') @ Matrix.Rotation(z, 4, 'Z')
def trs(p=(0, 0, 0), r=None, s=(1, 1, 1)):
    if not hasattr(s, '__len__'): s = (s, s, s)
    return Matrix.Translation(p) @ (r or Matrix()) @ Matrix.Diagonal((*s, 1))
def face_to(p, d):  # three.js lookAt: z축이 d를 향한다
    z = Vector(d).normalized(); x = Vector((0, 1, 0)).cross(z)
    x = x.normalized() if x.length > 1e-6 else Vector((1, 0, 0)); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = p; return m
def along(z):
    return Vector((0, 0, 1)).rotation_difference(Vector(z)).to_matrix().to_4x4()

# ── 곡선 ──
def curve3(pts, k=600):
    P = np.array(pts, float); n = len(P); E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = E[i:i+4]; d = [max(np.linalg.norm(b - a) ** .5, 1e-4) for a, b in ((p0, p1), (p1, p2), (p2, p3))]
        t1 = ((p1 - p0) / d[0] - (p2 - p0) / (d[0] + d[1]) + (p2 - p1) / d[1]) * d[1]
        t2 = ((p2 - p1) / d[1] - (p3 - p1) / (d[1] + d[2]) + (p3 - p2) / d[2]) * d[1]
        u = np.linspace(0, 1, k // (n - 1), endpoint=i == n - 2)[:, None]
        out.append(p1 + t1 * u + (-3 * p1 + 3 * p2 - 2 * t1 - t2) * u * u + (2 * p1 - 2 * p2 + t1 + t2) * u ** 3)
    D = np.vstack(out); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))])
    return D, L
def pick(cv, t):
    D, L = cv; s = np.atleast_1d(t) * L[-1]
    return np.stack([np.interp(s, L, D[:, i]) for i in range(3)], 1)
def spline2(pts, k):
    P = np.array(pts, float); n = len(P); out = []
    for q in np.linspace(0, 1, k + 1):
        p = (n - 1) * q; i = min(int(p), n - 1); w = p - i
        a, b, c, d = P[max(i - 1, 0)], P[i], P[min(i + 1, n - 1)], P[min(i + 2, n - 1)]
        v0, v1 = (c - a) * .5, (d - b) * .5
        out.append((2 * b - 2 * c + v0 + v1) * w ** 3 + (-3 * b + 3 * c - 2 * v0 - v1) * w * w + v0 * w + b)
    return np.array(out)

# ── 면 ──
def build(name, V, F, mat, parent, uv=None, m=None, col=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F).tolist() if not isinstance(F, list) else F)
    me.shade_smooth()
    vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi)
    if uv is not None: me.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uv, float)[vi].ravel())
    if col is not None: me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.asarray(col, float).ravel())
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), parent, m)
def grid(n, m, flip=False):
    a = (np.arange(n)[:, None] * (m + 1) + np.arange(m)[None, :]).ravel(); b = a + m + 1
    f = np.stack([a, a + 1, b + 1, b], 1); return f[:, ::-1] if flip else f
def lathe(name, pts, mat, parent, k=90, seg=160, m=None, sz=1.0):
    P = spline2(pts, k); a = np.linspace(0, 2 * math.pi, seg + 1)
    V = np.stack([P[:, None, 0] * np.sin(a), np.repeat(P[:, 1:2], seg + 1, 1), P[:, None, 0] * np.cos(a) * sz], -1).reshape(-1, 3)
    uv = np.stack(np.meshgrid(np.linspace(0, 1, k + 1), a / (2 * math.pi), indexing='ij'), -1).reshape(-1, 2)[:, ::-1]
    return build(name, V, grid(k, seg), mat, parent, uv, m)
def frames(C):
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    t = np.abs(T[0]); e = np.eye(3)[np.argmin(t)]; n = np.cross(T[0], e); n = np.cross(T[0], n / np.linalg.norm(n)); N = [n]
    for i in range(1, len(C)):
        v = np.cross(T[i - 1], T[i]); s = np.linalg.norm(v); n = N[-1]
        if s > 1e-9:
            v /= s; th = math.acos(np.clip(T[i - 1] @ T[i], -1, 1)); n = n * math.cos(th) + np.cross(v, n) * math.sin(th) + v * (v @ n) * (1 - math.cos(th))
        N.append(n)
    N = np.array(N); return T, N, np.cross(T, N)
def sweep(name, pts, radius, mat, parent, n=72, k=28, caps=True, m=None):
    cv = pts if isinstance(pts, tuple) and len(pts) == 2 and hasattr(pts[1], 'ndim') and pts[1].ndim == 1 else curve3(pts)
    t = np.linspace(0, 1, n + 1); C = pick(cv, t); T, N, B = frames(C)
    r = np.array([radius(x) for x in t]) if callable(radius) else np.full(n + 1, radius)
    if caps:  # 끝을 둥글게 닫는다
        q = 7; h = np.linspace(0, math.pi / 2, q)[1:]
        C = np.vstack([C[0] - T[0] * r[0] * np.sin(h[::-1])[:, None], C, C[-1] + T[-1] * r[-1] * np.sin(h)[:, None]])
        N = np.vstack([np.repeat(N[:1], q - 1, 0), N, np.repeat(N[-1:], q - 1, 0)]); B = np.vstack([np.repeat(B[:1], q - 1, 0), B, np.repeat(B[-1:], q - 1, 0)])
        r = np.concatenate([r[0] * np.maximum(np.cos(h[::-1]), 1e-3), r, r[-1] * np.maximum(np.cos(h), 1e-3)]); t = np.concatenate([np.zeros(q - 1), t, np.ones(q - 1)])
    a = np.linspace(0, 2 * math.pi, k + 1); V = C[:, None] + r[:, None, None] * (N[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None])
    uv = np.stack(np.meshgrid(t, a / (2 * math.pi), indexing='ij'), -1)
    return build(name, V.reshape(-1, 3), grid(len(C) - 1, k), mat, parent, uv.reshape(-1, 2), m)
def ball(name, r, mat, p, parent, s=(1, 1, 1), n=48, k=72, m=None, col=None):
    th = np.linspace(0, math.pi, n + 1)[:, None]; ph = np.linspace(0, 2 * math.pi, k + 1)[None]
    D = np.stack([np.sin(th) * np.sin(ph), np.cos(th) * np.ones_like(ph), np.sin(th) * np.cos(ph)], -1).reshape(-1, 3)
    uv = np.stack(np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, k + 1), indexing='ij'), -1).reshape(-1, 2)[:, ::-1]
    return build(name, D * r, grid(n, k), mat, parent, uv, (m if m is not None else trs(p, None, s)), col(D) if col else None)
def ring(name, R, r, mat, parent, m=None, n=160, k=20):
    a = np.linspace(0, 2 * math.pi, n + 1)[:, None]; b = np.linspace(0, 2 * math.pi, k + 1)[None]
    V = np.stack([(R + r * np.cos(b)) * np.cos(a), (R + r * np.cos(b)) * np.sin(a), r * np.sin(b) * np.ones_like(a)], -1).reshape(-1, 3)
    return build(name, V, grid(n, k, True), mat, parent, None, m)
def band(name, pts, ups, width, thick, mat, parent, n=80, m=None):
    # 납작한 끈. ups는 끈 앞면이 향하는 쪽
    cv = curve3(pts); t = np.linspace(0, 1, n + 1); C = pick(cv, t); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    U = np.stack([np.interp(t, np.linspace(0, 1, len(ups)), np.array(ups, float)[:, i]) for i in range(3)], 1)
    S = np.cross(T, U); S /= np.linalg.norm(S, axis=1)[:, None]; U = np.cross(S, T)
    w = np.array([width(x) for x in t]) if callable(width) else np.full(n + 1, width)
    k = 28; a = np.linspace(0, 2 * math.pi, k + 1); sq = lambda x: np.sign(x) * np.abs(x) ** .35
    V = C[:, None] + S[:, None] * (w[:, None] * .5 * sq(np.cos(a)))[..., None] + U[:, None] * (thick * .5 * np.sin(a) * np.ones((n + 1, 1)))[..., None]
    V = V.reshape(-1, 3); F = grid(n, k).tolist(); V = np.vstack([V, C[:1], C[-1:]]); c0 = len(V) - 2
    F += [[c0, j + 1, j] for j in range(k)] + [[c0 + 1, n * (k + 1) + j, n * (k + 1) + j + 1] for j in range(k)]
    uv = np.vstack([np.stack(np.meshgrid(t, a / (2 * math.pi), indexing='ij'), -1).reshape(-1, 2), [[0, 0], [1, 0]]])
    ob = build(name, V, F, mat, parent, uv, m); return ob, (cv, C, T, U, S)

# ── 재질 ──
MATS = {}
def principled(name, color, rough=.6, fresh=False, **o):
    if name in MATS and not fresh: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color if isinstance(color, tuple) else lin(color); b.inputs['Roughness'].default_value = rough
    for k, v in o.items():
        key = {'sheen': 'Sheen Weight', 'sheen_r': 'Sheen Roughness', 'sheen_c': 'Sheen Tint', 'sss': 'Subsurface Weight', 'sss_r': 'Subsurface Radius', 'sss_s': 'Subsurface Scale', 'coat': 'Coat Weight', 'coat_r': 'Coat Roughness', 'spec': 'Specular IOR Level', 'metal': 'Metallic', 'glass': 'Transmission Weight', 'ior': 'IOR', 'emit': 'Emission Strength', 'emit_c': 'Emission Color'}.get(k)
        if key: b.inputs[key].default_value = lin(v) if isinstance(v, str) else v
    MATS[name] = m; return m
def nodes(m): return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']
def bump(m, scale=60, strength=.2, dist=.01, kind='noise', detail=3, stretch=None, coord='Object'):
    N, L, b = nodes(m); tc = N.new('ShaderNodeTexCoord'); src = tc.outputs[coord]
    if stretch: mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L.new(src, mp.inputs[0]); src = mp.outputs[0]
    if kind == 'noise': t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; h = t.outputs['Fac']
    else: t = N.new('ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = scale; h = t.outputs['Distance']
    L.new(src, t.inputs['Vector']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = dist
    L.new(h, bp.inputs['Height'])
    old = b.inputs['Normal'].links
    if old: L.new(old[0].from_socket, bp.inputs['Normal'])
    L.new(bp.outputs[0], b.inputs['Normal']); return m
def tint(m, scale=3, amount=.12, stretch=None, dark='#000000', detail=4, coord='Object', lo=.35, hi=.7):  # 얼룩덜룩한 색 차이
    N, L, b = nodes(m); tc = N.new('ShaderNodeTexCoord'); src = tc.outputs[coord]
    if stretch: mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L.new(src, mp.inputs[0]); src = mp.outputs[0]
    t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; L.new(src, t.inputs['Vector'])
    r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; r.inputs[4].default_value = amount; L.new(t.outputs['Fac'], r.inputs[0])
    x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[7].default_value = lin(dark); L.new(r.outputs[0], x.inputs[0])
    link0 = b.inputs['Base Color'].links
    if link0: L.new(link0[0].from_socket, x.inputs[6])
    else: x.inputs[6].default_value = b.inputs['Base Color'].default_value
    L.new(x.outputs[2], b.inputs['Base Color']); return m
def image(name, arr):  # arr: (h, w, 3) sRGB 0..1
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False); px = np.ones((h, w, 4), np.float32); px[..., :3] = arr[::-1]; im.pixels.foreach_set(px.ravel()); im.pack(); return im
def textured(m, im, closest=False):
    N, L, b = nodes(m); t = N.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Closest' if closest else 'Cubic'; L.new(t.outputs[0], b.inputs['Base Color']); return m
def attr_color(m, name='col'):
    N, L, b = nodes(m); a = N.new('ShaderNodeAttribute'); a.attribute_name = name; L.new(a.outputs['Color'], b.inputs['Base Color']); return m
