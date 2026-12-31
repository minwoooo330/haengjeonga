# 행정이와 방 그림을 뽑는다: blender -b -P frames.py -- room diary base write bow look
# 이미 뽑은 그림은 건너뛴다. 다시 뽑으려면 뒤에 --again을 붙인다
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, stage, kid, time
from stage import *
P = 210; OUT = os.path.join(HERE, 'out', 'f'); os.makedirs(OUT, exist_ok=True)
ease = lambda t: t * t * (3 - 2 * t)
YAW = {i: i * .12 for i in range(-3, 4)}
SETS = dict(
    base=[('smile', dict(mood='smile')), ('listen', dict(mood='listen')), ('ouch', dict(mood='ouch')), ('vow', dict(mood='vow')), ('listen-blink', dict(mood='listen', blink=True)), ('vow-blink', dict(mood='vow', blink=True))],
    write=[(f'write{i}', dict(mood='write', ph=i / 6 * 2 * math.pi)) for i in range(6)],
    bow=[(f'bow{i}', dict(mood='smile', bow=ease(i / 11))) for i in range(1, 12)] + [(f'nod{i}', dict(mood='vow', bow=b, blink=i > 1)) for i, b in ((1, .12), (2, .24), (3, .32))],
    look=[(f'{m}{i:+d}', dict(mood=m, yaw=YAW[i])) for m in ('smile', 'listen') for i in YAW if i],
)
s, root = setup(48); lights(root); room(); names = sys.argv[sys.argv.index('--') + 1:]
if 'room' in names:
    s.cycles.samples = 72; layer(False); rims = [bpy.data.objects[n] for n in ('rimL', 'rimR')]; [setattr(o, 'hide_render', True) for o in rims]  # 행정이가 없는 장면이라 끈다
    Q = 170; camera(root, 24 * Q, 7.1 * Q, Q, 12 * Q, 5.05 * Q, .1); shoot(os.path.join(OUT, 'room.png')); [setattr(o, 'hide_render', False) for o in rims]
if 'diary' in names:
    s.cycles.samples = 64; layer(False); t = bpy.data.objects['table']; hid = [t, *t.children_recursive]; [setattr(o, 'hide_render', True) for o in hid]
    q = 1.3; camera(root, 910 * q, 430 * q, 100 * q, 205 * q, 372 * q, .1, cam_y=3.4); K = kid.make(root, 'ouch', drops=3); shoot(os.path.join(OUT, 'diary.png')); wipe(K); [setattr(o, 'hide_render', False) for o in hid]
layer(True); anchors = {}
for n in names:
    for name, o in SETS.get(n, []):
        path = os.path.join(OUT, name + '.png')
        if os.path.exists(path) and '--again' not in sys.argv: continue
        s.cycles.samples = 48; camera(root, 4.4 * P, 4.5 * P, P, 2.2 * P, 3.82 * P, .1)
        K = kid.make(root, **o); bpy.context.view_layer.update()
        if n in ('base',) or name == 'write0':
            H = bpy.data.objects[K['head']]; M = root.matrix_world.inverted() @ H.matrix_world; w = list(K['sweat']); pts = []
            for x, y in zip(w[0::2], w[1::2]):
                z = math.sqrt(max(0, 1 - x * x - y * y)); q = M @ Vector((x * (kid.HEAD[0] + .07), y * (kid.HEAD[1] + .05), z * (kid.HEAD[2] + .07))); k = CAM_Z / (CAM_Z - q.z); pts.append([round(q.x * k, 3), round(CAM_Y - (CAM_Y - q.y) * k, 3)])
            anchors[name] = pts
        shoot(path, True); wipe(K)
if anchors: json.dump(anchors, open(os.path.join(OUT, 'sweat.json'), 'w')); print(anchors)
