# 행정이. 둥근 덩어리를 부드럽게 이어 붙여 빚고, 광택 없는 점토 재질을 입힌다
import bpy, math, numpy as np, openvdb
from mathutils import Matrix, Vector
from kit import *
import kit

C = dict(skin='#f8d0b2', red='#c0584c', blue='#6686b5', yellow='#f2d6a0', white='#faf0e1', wool='#efdfcb', horn='#d2a67a', horn2='#a06c44', pink='#e5a8aa', green='#8fb096', ink='#3b2a30', gold='#dfb66e', cushion='#b54e44', nose='#e8937b', blush='#ea7f6c', mouth='#742c2a', tongue='#e28a7e')
STRIPES = ['yellow', 'yellow', 'red', 'white', 'blue', 'pink', 'green', 'yellow', 'red', 'white', 'blue', 'pink']
POSES = {
    'rest': dict(l=[(-.36, .84, 0), (-.8, .5, .16), (-.7, .16, .54), (-.245, .17, .82)]),
    'write': dict(l=[(-.36, .84, 0), (-.86, .5, .2), (-.9, .12, .8), (-.6, -.02, 1.34)], r=[(.36, .84, 0), (.92, .52, .22), (.96, .2, .86), (.4, .06, 1.42)]),
    'ouch': dict(l=[(-.36, .84, 0), (-.88, .56, .18), (-.78, .34, .62), (-.34, .5, .86)]),
}
for p in POSES.values(): p.setdefault('r', [(-x, y, z) for x, y, z in p['l']])
HEAD = np.array([.86, .77, .79])
MOOD = dict(smile=(0, 0), listen=(.05, .06), ouch=(-.1, .1), write=(.32, .16), vow=(0, -.02))  # 기울기, 고개

# ── 빚기: 거리 함수를 부드럽게 합쳐 면을 얻는다 ──
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * h * k / 6
def smax(a, b, k): return -smin(-a, -b, k)
def ell(P, c, r, R=None):
    q = P - np.asarray(c, np.float32)
    if R is not None: q = q @ np.asarray(R, np.float32)
    r = np.asarray(r, np.float32) * np.ones(3, np.float32); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def rod(P, a, b, ra, rb=None):
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32); ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); rb = ra if rb is None else rb
    return np.linalg.norm(P - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def line(P, pts):  # 꺾은선까지의 거리
    d = None
    for a, b in zip(pts, pts[1:]): x = rod(P, a, b, 0.); d = x if d is None else np.minimum(d, x)
    return d
def sculpt(f, lo, hi, h, it=2):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1; ax = [(lo[i] + h * np.arange(n[i])).astype(np.float32) for i in range(3)]; A = np.empty(n, np.float32)
    for i in range(0, n[0], 12):
        X = np.stack(np.meshgrid(ax[0][i:i + 12], ax[1], ax[2], indexing='ij'), -1); A[i:i + 12] = f(X.reshape(-1, 3)).reshape(X.shape[:3])
    g = openvdb.FloatGrid(3.); g.copyFromArray(A); V, Q = g.convertToQuads(isovalue=0.); P = (V * h + lo).astype(np.float32); G = None
    for j in range(it + 1):  # 격자 자국이 남지 않게 진짜 면 위로 옮긴다
        e = h * .4; G = np.stack([(f(P + np.eye(3, dtype=np.float32)[i] * e) - f(P - np.eye(3, dtype=np.float32)[i] * e)) / (2 * e) for i in range(3)], 1); l2 = np.maximum((G * G).sum(1), .05)
        if j < it: P = P - np.clip(f(P), -h, h)[:, None] * G / l2[:, None]
    N = G / np.linalg.norm(G, axis=1)[:, None]; Q = Q.astype(int); T = P[Q]; fn = np.cross(T[:, 2] - T[:, 0], T[:, 3] - T[:, 1])
    if ((fn * N[Q].mean(1)).sum(1) < 0).mean() > .5: Q = Q[:, ::-1]
    return P, Q, N
KEEP = {}
def solid(name, key, make, mat, parent, m=None):  # make() -> 점, 면, 법선[, 점마다 값]. key가 같으면 한 번만 빚는다
    if key is None or key not in KEEP:
        P, Q, N, *A = make(); me = bpy.data.meshes.new(name); me.from_pydata(P.astype(float).tolist(), [], Q.tolist()); me.shade_smooth(); me.normals_split_custom_set_from_vertices(N.astype(float).tolist())
        for k, v in (A[0] if A else {}).items():
            v = np.asarray(v, np.float32)
            if v.ndim == 2: me.color_attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', v.ravel())
            else: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v)
        me.materials.append(mat)
        if key is None: return link(bpy.data.objects.new(name, me), parent, m)
        me.use_fake_user = True; KEEP[key] = me
    return link(bpy.data.objects.new(name, KEEP[key]), parent, m)

# ── 재질: 광택 없는 점토에 아주 고운 알갱이 ──
def grainy(m, amount=1., scale=165):
    N, L, b = nodes(m); tc = N.new('ShaderNodeTexCoord'); t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 2; t.inputs['Roughness'].default_value = .6; L.new(tc.outputs['Object'], t.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .36 * amount; bp.inputs['Distance'].default_value = .0042; L.new(t.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = .3; r.inputs[2].default_value = .7; r.inputs[3].default_value = 1 - .055 * amount; r.inputs[4].default_value = 1 + .055 * amount; L.new(t.outputs['Fac'], r.inputs[0])
    h = N.new('ShaderNodeHueSaturation'); L.new(r.outputs[0], h.inputs['Value']); old = b.inputs['Base Color'].links
    if old: L.new(old[0].from_socket, h.inputs['Color'])
    else: h.inputs['Color'].default_value = b.inputs['Base Color'].default_value
    L.new(h.outputs[0], b.inputs['Base Color']); return m
def clay(name, color=None, rough=.82, sheen=.28, sss=.16, sss_s=.05, grain=1., spec=.22, prep=None, **o):
    if name in MATS: return MATS[name]
    c = C.get(color, color) or '#ffffff'; m = principled(name, c, rough, sheen=sheen, sheen_r=.5, sheen_c=mixc(c, '#ffffff', .6), sss=sss, sss_r=(1, .55, .4), sss_s=sss_s, spec=spec, **o)
    if prep: prep(m)
    return grainy(m, grain) if grain else m

# ── 모양 도구 ──
def blob(name, r, mat, parent, p=(0, 0, 0), m=None, n=56, k=84):  # 크기를 점에 바로 넣어 알갱이가 늘어나지 않는다
    r = np.asarray(r, float) * np.ones(3); th = np.linspace(0, math.pi, n + 1)[:, None]; ph = np.linspace(0, 2 * math.pi, k + 1)[None]
    D = np.stack([np.sin(th) * np.sin(ph), np.cos(th) * np.ones_like(ph), np.sin(th) * np.cos(ph)], -1).reshape(-1, 3)
    return build(name, D * r, grid(n, k), mat, parent, None, (m if m is not None else Matrix()) @ Matrix.Translation(p))
def strap(name, pts, ups, width, thick, mat, parent, n=110, k=40, e=.55, m=None):  # 모서리와 끝이 둥근 도톰한 띠
    cv = curve3(pts); t = .5 - .5 * np.cos(np.linspace(0, math.pi, n + 1)); C0 = pick(cv, t); T = np.gradient(C0, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]; T[0], T[-1] = T[1], T[-2]
    U = np.stack([np.interp(t, np.linspace(0, 1, len(ups)), np.array(ups, float)[:, i]) for i in range(3)], 1); S = np.cross(T, U); S /= np.linalg.norm(S, axis=1)[:, None]; U = np.cross(S, T)
    L = cv[1][-1]; w = np.array([width(x) for x in t]) if callable(width) else np.full(n + 1, width); s = np.clip(np.minimum(t, 1 - t) * L / (w * .42), 0, 1); q = np.maximum(np.sqrt(1 - (1 - s) ** 2), 1e-3)
    a = np.linspace(0, 2 * math.pi, k + 1); sq = lambda x, p: np.sign(x) * np.abs(x) ** p
    V = C0[:, None] + S[:, None] * ((w * q)[:, None] * .5 * sq(np.cos(a), e))[..., None] + U[:, None] * ((thick * q ** .6)[:, None] * .5 * sq(np.sin(a), .8))[..., None]
    return build(name, V.reshape(-1, 3), grid(n, k), mat, parent, None, m), (t, C0, T, U, S)

# ── 행정이 ──
def make(parent, *k, **o):
    kit.COL = bpy.data.collections.get('KID') or bpy.data.collections.new('KID')
    if kit.COL.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(kit.COL)
    try: return _make(parent, *k, **o)
    finally: kit.COL = None

def _make(parent, mood='smile', bow=0, yaw=0, pitch=0, hop=0, shake=0, breath=0, blink=False, drops=0, ph=None, lean=None, nod=None, cushion=True):
    K = group('kid', parent, trs((0, 0, -.45))); ln, nd = MOOD[mood]; ln = ln if lean is None else lean; nd = nd if nod is None else nod
    red, white, yellow, blue, gold = clay('red', 'red'), clay('white', 'white', sss=.25), clay('yellow', 'yellow'), clay('blue', 'blue'), clay('gold', 'gold', .7)
    if cushion: seat(K, gold)
    # ── 바지: 꿇어앉은 두 무릎. 무릎 사이와 허리께에 부드러운 주름
    def pants():
        def f(P):
            d = smin(ell(P, (0, .58, -.18), (.92, .42, .74)), smin(ell(P, (-.47, .55, .3), (.51, .34, .62)), ell(P, (.47, .55, .3), (.51, .34, .62)), .07), .16)
            for s in (-1, 1):
                for pts, w, h in (([(s * .2, .82, .74), (s * .42, .66, .93), (s * .66, .6, .84)], .05, .022), ([(s * .3, .92, .5), (s * .62, .76, .7), (s * .9, .68, .52)], .06, .02), ([(s * .12, .56, .9), (s * .3, .44, .97)], .045, .016)): d = d + h * np.exp(-(line(P, pts) / w) ** 2)
            return d
        return sculpt(f, (-1.08, .12, -1.02), (1.08, 1.1, 1.02), .017)
    solid('pants', 'pants', pants, blue, K)
    # ── 윗몸
    up = group('up', K, Matrix.Translation((0, .68 + hop, -.12 + bow * .12)) @ rot3(ln + bow * 1.02, 0, shake) @ Matrix.Diagonal((1 - breath * .4, 1 + breath, 1 - breath * .4, 1)))
    RAD = [(.001, -.12), (.62, -.1), (.7, .04), (.66, .3), (.54, .62), (.4, .88), (.27, 1.02), (.001, 1.06)]
    lathe('torso', RAD, yellow, up, 80, 140, sz=.84)
    def at(y):
        for a, b in zip(RAD, RAD[1:]):
            if y <= b[1]: return a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        return .2
    def body(ang, y, lift): r = at(y) + lift; return (math.sin(ang) * r, y, math.cos(ang) * r * .84)
    # 깃은 오른쪽으로 여민다(우임): 입은 사람의 왼쪽 자락이 위로 덮여, 보는 쪽에서 y자 모양이 된다
    for i, (A, end) in enumerate((([(1.5, .99, .05), (.8, .93, .055), (.25, .74, .055), (-.2, .5, .045)], .8), ([(-1.5, .99, .05), (-.8, .93, .045), (-.25, .74, .03), (.0, .6, .012)], .93))):
        _, (t, C0, T, U, S) = strap(f'git{i}', [body(*x) for x in A], [(math.sin(a), .35, math.cos(a)) for a, *_ in A], .2, .12, red, up, 160)
        j = [int(np.argmin(np.abs(t - x))) for x in np.linspace(0, end, 9)]; V = S * np.sign(S[:, 1].mean()); strap(f'dongjeong{i}', (C0 + V * .07 + U * .048)[j], U[j], .088, .06, white, up, 120)
    # 고름: 도톰한 고리 하나와 두 가닥
    kn = Vector(body(-.25, .575, .11)); out = Vector((math.sin(-.28), .05, math.cos(.28))).normalized(); A = lambda *v: tuple(kn + Vector(v))
    strap('tail1', [A(0, 0, .0), A(-.045, -.14, .07), A(-.07, -.3, .1), A(-.05, -.46, .13)], [out, (.1, .25, 1), (.05, .3, 1), (.05, .35, 1)], lambda t: .115 + .05 * t, .062, red, up)
    strap('tail2', [A(.01, 0, .0), A(.09, -.11, .055), A(.16, -.25, .075), A(.2, -.38, .095)], [out, (.25, .25, 1), (.25, .3, 1), (.25, .35, 1)], lambda t: .115 + .05 * t, .062, red, up)
    strap('loop', [A(.0, .02, .03), A(.1, .1, .06), A(.22, .135, .075), A(.33, .1, .065), A(.37, .02, .055), A(.325, -.055, .06), A(.21, -.08, .075), A(.1, -.05, .07), A(.0, -.01, .05)], [(0, .5, 1), (-.2, 1, .8), (0, 1, .6), (.6, .8, .5), (1, .1, .5), (.6, -.8, .5), (0, -1, .7), (-.1, -.8, .9), (0, -.4, 1)], .12, .06, red, up, 160)
    blob('knot', (.098, .09, .075), red, up, kn + out * .045)
    # ── 색동 소매
    if 'sleeve' not in MATS:
        arr = np.zeros((4, 12 * 128, 3)); srgb = lambda h: [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        for i, c in enumerate(STRIPES): arr[:, i * 128:(i + 1) * 128] = srgb(C[c])
        im = image('stripes', arr); clay('sleeve', None, prep=lambda m: textured(m, im, True))
    skin = clay('skin', 'skin', .62, .3, .3, .08, .6, .3)
    wool = clay('wool', 'wool', .92, .14, .1, .035)
    wh = 1. if mood == 'write' else 0.; oh = 1. if mood == 'ouch' else 0.; ph = ph or 0; sx, sz, slide = math.sin(ph) * .05 * wh, math.cos(ph * 2) * .02 * wh, math.sin(ph * .5) * .1 * wh
    for side in 'lr':
        p = np.array(POSES['rest'][side], float); p += (np.array(POSES['write'][side]) - p) * wh; p += (np.array(POSES['ouch'][side]) - p) * oh
        if side == 'r': p[3] += (sx + slide, 0, sz); p[2][0] += slide * .5
        cv0 = curve3(p); D0 = pick(cv0, np.linspace(0, .93, 400)); cv = (D0, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(D0, axis=0), axis=1))])); f = lambda t: .2 + .1 * math.sin(min(1, t * 1.12) * math.pi * .62) - .035 * max(0, (t - .8) / .2) ** 2
        seam = lambda t: f(t) * (1 - .05 * math.exp(-(((t * 12 + .5) % 1 - .5) / .13) ** 2) + .022 * math.sin(((t * 12) % 1) * math.pi))
        sweep(f'sleeve_{side}', cv, seam, MATS['sleeve'], up, 360, 72, False)
        end = pick(cv, 1)[0]; d = pick(cv, 1)[0] - pick(cv, .985)[0]; d /= np.linalg.norm(d); M = along(d)
        ring(f'cuff_{side}', .198, .088, wool, up, Matrix.Translation(end + d * .015) @ M, 120, 48); blob('plug', (.2, .2, .05), wool, up, m=Matrix.Translation(end) @ M)
        th = np.array(M.to_3x3().inverted() @ Vector((0, 1, .28))); th[2] = 0; th /= np.linalg.norm(th)
        def hand():
            sd = np.cross(th, (0, 0, 1))
            def f(P):
                d = smin(ell(P, (0, 0, -.01), (.15, .15, .17)), ell(P, tuple(-th * .012 + np.array((0, 0, .07))), (.142, .142, .135)), .06)
                for x in (-.075, 0, .075): q = P - (th * -.13 + sd * x).astype(np.float32); d = d + .012 * np.exp(-((q @ sd.astype(np.float32)) / .014) ** 2) * np.clip((P[..., 2] - .05) / .06, 0, 1)
                return smin(d, rod(P, th * .085 + (0, 0, -.07), th * .128 + sd * .012 + (0, 0, .105), .058, .05), .022)
            return sculpt(f, (-.3, -.3, -.3), (.3, .3, .32), .0125)
        h = Matrix.Translation(end + d * .15) @ M; solid(f'hand_{side}', None, hand, skin, up, h)
        if side == 'r' and wh: pencil(up, Matrix.Translation(end + d * .15 + np.array([-.13, -.24, .2])) @ rot3(.1 - ln, 0, -.5 + sx * 1.6))
    # ── 머리
    neck = group('neck', up, Matrix.Translation((0, 1, .02)) @ rot3(nd + pitch + bow * .34, yaw * (1 - bow), shake * .8)); head = group('head', neck, Matrix.Translation((0, .62, .02)))
    face(head, mood, blink, bow); solid('hair', 'hair', hair, wool, head); horns(head)
    K['sweat'] = [float(v) for x, y in ((.6, .26), (-.62, .2), (.75, -.02)) for v in (x, y)]; K['head'] = head.name
    for x, y, run in [(.6, .26, .35), (-.62, .2, .55), (.75, -.02, .2)][:drops]: drop(head, x, y - run * .34)
    return K

def seat(K, gold):  # 방석
    cu = clay('cushion', 'cushion')
    c = lathe('cushion', [(.001, .03), (1.12, .02), (1.38, .08), (1.46, .215), (1.38, .36), (1.1, .44), (.6, .44), (.001, .4)], cu, K, 120, 260); me = c.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); a = np.arctan2(V[:, 0], V[:, 2]); r = np.hypot(V[:, 0], V[:, 2])
    k = np.clip((r - 1.0) / .4, 0, 1); k = k * k * (3 - 2 * k) * np.clip((V[:, 1] - .22) / .08, 0, 1); V[:, 1] += .013 * np.cos(a * 24 + .6 * np.sin(a * 5)) * k; V[:, 2] *= .9; me.vertices.foreach_set('co', V.ravel()); me.update()
    w = np.linspace(0, 2 * math.pi, 400); P = np.stack([np.sin(w) * 1.465, np.full(400, .212), np.cos(w) * 1.465 * .9], 1); sweep('piping', (P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])), .05, gold, K, 400, 28, False)
    for f in range(10):
        a = f / 10 * 2 * math.pi; petal(K, gold, (math.sin(a) * 1.2, .425, math.cos(a) * 1.2 * .9), (math.sin(a) * .34, 1, math.cos(a) * .34), (math.cos(a), 0, -math.sin(a)), .105)
    def tassel():  # 매듭 아래로 골이 진 치마가 퍼진다. z가 뻗는 쪽
        def f(P):
            d = np.linalg.norm(P - np.array((0, .015, -.01), np.float32), axis=-1) - .08; z = P[..., 2]; t = np.clip((z - .07) / .3, 0, 1); cy = -.025 - .05 * t; x, y = P[..., 0], P[..., 1] - cy; g = np.arctan2(y, x)
            r = .05 + .062 * t ** .75; c = (np.hypot(x, y / .82) - r * (1 - .1 * (1 - np.abs(np.sin(g * 5))) ** 1.5 * np.clip(t * 4, 0, 1))) * .82; c = smax(c, z - .365 - .012 * np.abs(np.sin(g * 5)), .045); c = smax(c, .06 - z, .02)
            return smin(smin(d, c, .015), ell(P, (0, -.022, .085), (.064, .056, .028)), .008)
        return sculpt(f, (-.2, -.2, -.12), (.2, .14, .42), .0095)
    for s in (-1, 1): a = s * .98; o = Vector((math.sin(a), 0, math.cos(a))); solid('tassel', 'tassel', tassel, gold, K, face_to(Vector((math.sin(a) * 1.53, .15, math.cos(a) * 1.53 * .9)), o))

def petal(parent, mat, p, n, t, s):  # 도톰한 꽃
    n = np.array(n) / np.linalg.norm(n); t = np.array(t) / np.linalg.norm(t); b = np.cross(n, t); t = np.cross(b, n); M = Matrix((*zip(t, b, n),)).to_4x4(); M.translation = p
    for i in range(5): blob('petal', (s * .44, s * .4, s * .2), mat, parent, (s * .5, 0, 0), M @ Matrix.Rotation(i * 1.2566, 4, 'Z'), 16, 24)
    blob('petal0', (s * .26, s * .26, s * .26), clay('white', 'white'), parent, (0, 0, s * .08), M, 16, 24)

def pencil(parent, M):
    def cyl(name, r0, r1, h, y, seg, mat):
        a = np.linspace(0, 2 * math.pi, seg + 1)[:-1]; V = [(math.sin(x) * r1, h / 2, math.cos(x) * r1) for x in a] + [(math.sin(x) * r0, -h / 2, math.cos(x) * r0) for x in a]; F = [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i][::-1] for i in range(seg)] + [list(range(seg)), list(range(seg, 2 * seg))[::-1]]
        ob = build(name, V, F, mat, parent, None, M @ Matrix.Translation((0, y, 0)))
        bv = ob.modifiers.new('b', 'BEVEL'); bv.width = .012; bv.segments = 4; bv.limit_method = 'ANGLE'; ob.modifiers.new('n', 'WEIGHTED_NORMAL')
    cyl('pen', .06, .06, .72, .5, 6, clay('gold', 'gold')); cyl('pen_w', .012, .058, .16, .06, 24, clay('pen_w', '#ecc9a0')); cyl('pen_t', .004, .024, .07, -.0, 16, clay('ink', 'ink', .5))
    cyl('pen_m', .063, .063, .09, .9, 32, clay('pen_m', '#cfc8c4', .6)); blob('pen_e', .06, clay('pink', 'pink'), parent, (0, .965, 0), M, 24, 32)

def bulge(D):  # 볼은 도톰하게, 눈가는 살짝 들어가게
    b = np.zeros(len(D)); g = lambda c, w: np.exp(-(np.arccos(np.clip(D @ (np.array(c) / np.linalg.norm(c)), -1, 1)) / w) ** 2)
    for s in (-1, 1): b += .034 * g((s * .56, -.3, .77), .33) - .02 * g((s * .4, .03, .91), .24) + .05 * g((s * .84, -.5, .2), .5)
    return 1 + b
def on(x, y, lift=0):
    d = np.array([x, y, math.sqrt(max(0, 1 - x * x - y * y))]); return d * (HEAD * bulge(d[None])[0] + lift)

def face(head, mood, blink, bow=0):
    p0 = on(0, -.36); F = face_to(p0, p0); R = np.array(F.to_3x3()); shape = {'smile': 'smile', 'listen': 'o'}.get(mood)
    def hole(P):  # 입 안. 안쪽이 음수
        q = (P - p0.astype(np.float32)) @ R.astype(np.float32); x, y = q[..., 0], q[..., 1]
        if shape == 'smile':
            r = np.maximum((np.abs(x / .182) ** 2.5 + np.abs((y - .055) / .24) ** 2.5) ** (1 / 2.5), 1e-4); d = smax((r - 1) * .175, y - .05 + .03 * (1 - (x / .18) ** 2), .055)
        else: d = np.hypot(x, y / 1.12) - .056
        return np.where(q[..., 2] > -.35, d, 1.), q[..., 2]
    def skull():
        def f(P):
            l = np.maximum(np.linalg.norm(P / HEAD.astype(np.float32), axis=-1), 1e-4); D = P / HEAD.astype(np.float32) / l[..., None]; d = (l - bulge(D).astype(np.float32)) * .79
            if shape: h, z = hole(P); d = smax(d, -smax(h, -(z + (.15 if shape == 'smile' else .1)), .05), .022)
            return d
        P, Q, N = sculpt(f, (-1, -.86, -.86), (1, .86, .94), .0135); D = P / HEAD; D = D / np.linalg.norm(D, axis=1)[:, None]; w = np.zeros(len(P))
        for s in (-1, 1): c = np.array((s * .56, -.27, .79)); w += .55 * np.exp(-(np.arccos(np.clip(D @ (c / np.linalg.norm(c)), -1, 1)) / .2) ** 2.2)
        base, pink = np.array(lin(C['skin'])), np.array(lin(C['blush'])); col = base * (1 - w[:, None]) + pink * w[:, None]
        return P, Q, N, dict(col=col, hole=-hole(P)[0] if shape else np.full(len(P), -1.))
    def mix(m):
        attr_color(m); N, L, b = nodes(m); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'hole'; r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = -.001; r.inputs[2].default_value = .013; L.new(a.outputs['Fac'], r.inputs[0])
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[7].default_value = lin(C['mouth']); L.new(r.outputs[0], x.inputs[0]); L.new(b.inputs['Base Color'].links[0].from_socket, x.inputs[6]); L.new(x.outputs[2], b.inputs['Base Color'])
    solid('skull', 'skull_' + (shape or '-'), skull, clay('face', None, .62, .3, .3, .09, .5, .3, prep=mix), head)
    ink = clay('ink', 'ink', .5, .1, .0, grain=0, spec=.35); tongue = clay('tongue', 'tongue', .55, .1, .3, .05, .3)
    st = lambda pts, r: sweep('line', [on(x, y, .004) for x, y in pts], lambda t: r * (.72 + .28 * math.sin(math.pi * min(1, max(0, t))) ** .6), ink, head, 48, 20)
    nz = on(0, -.13, .02); blob('nose', (.082, .066, .058), clay('nose', 'nose', .6, .25, .35, .05, .5, .35), head, m=face_to(nz, nz), n=36, k=48)
    X, Y = .37, 0.
    if mood in ('listen', 'vow'):
        for s in (-1, 1):
            p = on(s * X, Y, -.008); M = face_to(p, p)
            if blink: st([(s * (X - .1), Y - .005), (s * X, Y - .035), (s * (X + .1), Y - .005)], .025)
            else:
                blob('eye', (.088, .116, .05), principled('eye', '#2a1c22', .22, coat=.5, coat_r=.15, spec=.5), head, m=M); sh = principled('shine', '#fff6ea', .5, emit=1.0, emit_c='#fff6ea')
                blob('sh1', (.028, .03, .012), sh, head, (.028, .045, .046), M, 16, 20); blob('sh2', (.012, .013, .008), sh, head, (-.032, -.045, .045), M, 16, 20)
            br = [(X - .12, .27), (X - .02, .265), (X + .1, .205)] if mood == 'listen' else [(X - .125, .222 + .2 * bow), (X, .258 + .1 * bow), (X + .115, .252 - .04 * bow)]  # 고개를 숙이면 눈썹이 안쪽으로 기울어 보여서 그만큼 편다
            st([(s * x, y) for x, y in br], .024)
    for s in (-1, 1):
        if mood == 'smile': st([(s * (X - .12), Y - .03), (s * (X - .06), Y + .045), (s * X, Y + .07), (s * (X + .06), Y + .045), (s * (X + .12), Y - .03)], .032)
        if mood == 'ouch': st([(s * (X + .12), .1), (s * X, .05), (s * (X - .1), 0)], .031); st([(s * (X - .1), 0), (s * X, -.05), (s * (X + .12), -.1)], .031)
        if mood == 'write': st([(s * (X - .12), .01), (s * (X - .05), -.045), (s * (X + .05), -.045), (s * (X + .12), .01)], .03); st([(s * (X - .11), .2), (s * X, .222), (s * (X + .11), .185)], .023)
    if mood == 'smile': blob('tongue', (.1, .055, .06), tongue, head, (0, -.118, -.075), F, 32, 44)
    if mood == 'ouch': st([(-.19, -.37), (-.13, -.32), (-.065, -.37), (0, -.32), (.065, -.37), (.13, -.32), (.19, -.37)], .027)
    if mood == 'write': st([(-.1, -.345), (-.03, -.365), (.05, -.362), (.115, -.335)], .025); p = on(.075, -.4, .014); blob('tongue', (.058, .064, .028), tongue, head, m=face_to(p, p) @ rot3(0, 0, .25), n=24, k=32)
    if mood == 'vow': st([(-.125, -.338), (0, -.368), (.125, -.338)], .028)

# 양털: 큰 뭉치. (좌우 각도, 높이 각도, 반지름, 밖으로 내민 정도, 돌돌 말린 방향)
PUFFS = [(-4, 46, .335, .04, 1), (40, 48, .275, .05, 0), (-46, 47, .265, .05, 0), (73, 37, .265, .05, 0), (-78, 36, .275, .05, 0),
         (24, 76, .31, .15, 0), (-33, 73, .285, .14, 0), (72, 64, .275, .11, 0), (-82, 62, .29, .11, 0), (140, 72, .32, .08, 0), (-138, 72, .32, .08, 0), (180, 24, .3, .03, 0), (180, -10, .3, .03, 0)]
for s in (-1, 1): PUFFS += [(s * 88, 12, .275, .02, 0), (s * 95, -17, .255, .01, 0), (s * 113, 40, .30, .04, 0), (s * 122, 8, .30, .03, 0), (s * 128, -24, .27, .01, 0), (s * 152, 40, .31, .04, 0), (s * 156, 6, .31, .03, 0), (s * 160, -26, .27, .0, 0)]
def hair():
    B = []
    for az, el, r, o, w in PUFFS:
        a, e = math.radians(az), math.radians(el); d = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]); c = d * (HEAD * .95 + o); M = np.array(face_to((0, 0, 0), d * .6 + np.array([0, 0, .62])).to_3x3(), np.float32); B.append((c.astype(np.float32), r, w, M))
    def f(P):
        q = P + .014 * np.stack([np.sin(P[..., 1] * 7 + 1.3), np.sin(P[..., 2] * 6.3 + .4), np.sin(P[..., 0] * 6.7 + 2.1)], -1).astype(np.float32); d = ell(P, (0, .08, -.13), (.855, .77, .775))
        for c, r, w, M in B:
            v = q - c; x = np.linalg.norm(v, axis=-1) - r
            if w:
                n = v @ M / r; rho = np.hypot(n[..., 0], n[..., 1]); th = np.arctan2(n[..., 1], n[..., 0]) * w; u = rho / .56 - th / (2 * math.pi) - .15; u = (u - np.round(u)) * .56
                x = x + .032 * np.exp(-(u / .105) ** 2) * np.clip((rho - .08) / .16, 0, 1) * np.clip((.97 - rho) / .2, 0, 1) * (n[..., 2] > 0)
            d = smin(d, x, .036)
        return d
    return sculpt(f, (-1.4, -.98, -1.36), (1.4, 1.42, 1.04), .0145)

def horns(head):
    def ramp(m):
        N, L, b = nodes(m); uv = N.new('ShaderNodeUVMap'); sp = N.new('ShaderNodeSeparateXYZ'); rp = N.new('ShaderNodeValToRGB'); L.new(uv.outputs[0], sp.inputs[0]); L.new(sp.outputs[0], rp.inputs[0]); L.new(rp.outputs[0], b.inputs['Base Color']); e = rp.color_ramp.elements; e[0].color = lin(C['horn']); e[0].position = .15; e[1].color = lin(C['horn2'])
    mat = clay('horn', 'horn', .7, .25, .2, .05, .8, .3, prep=ramp)
    for s in (-1, 1):
        pts = []
        for i in range(27): t = i / 26; a = 2.2 - t * math.pi * 1.75; r = .36 * (1 - .6 * t); pts.append((s * (.3 + math.cos(a) * r), math.sin(a) * r - .05, .1 * t))
        H = group('horn', head, Matrix.Translation((s * .8, .22, .08)) @ rot3(0, -s * .42, 0))
        rg = lambda t: (.186 * (1 - t) ** .74 + .022) * (1 + (.115 * abs(math.sin(t * math.pi * 9)) ** .7 - .085) * (1 - t * .45)); sweep('horn', pts, rg, mat, H, 460, 56)

def water(): return MATS.get('water') or principled('water', '#6fc3ee', .22, sss=.4, sss_r=(.3, .7, 1), sss_s=.06, coat=.6, coat_r=.18, spec=.5)
def drop(head, x, y):
    w = water(); z = math.sqrt(max(0, 1 - x * x - y * y)); p = np.array([x, y, z]) * (HEAD + np.array([.075, .05, .075]))
    lathe('drop', [(.001, -.1), (.07, -.075), (.095, -.01), (.055, .09), (.001, .19)], w, head, 40, 48, Matrix.Translation(p))
