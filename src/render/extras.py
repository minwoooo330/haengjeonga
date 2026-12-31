# 따로 쓰는 그림: 공유 창의 세배, 땀방울, 링크 미리보기 배경. blender -b -P extras.py -- greet drop og
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, stage, kid
from stage import *
OUT = os.path.join(HERE, 'out', 'e'); os.makedirs(OUT, exist_ok=True); want = sys.argv[sys.argv.index('--') + 1:]
s, root = setup(56); lights(root); room()
if 'og' in want:
    s.cycles.samples = 80; layer(False); t = bpy.data.objects['table']; hid = [t, *t.children_recursive]; [setattr(o, 'hide_render', True) for o in hid]
    camera(root, 1200, 630, 142, 330, 545, .1, cam_y=3.5); K = kid.make(root, 'smile', yaw=.16); shoot(os.path.join(OUT, 'og.png')); wipe(K); [setattr(o, 'hide_render', False) for o in hid]
layer(True)
if 'greet' in want:
    camera(root, 4.4 * 210, 4.5 * 210, 210, 2.2 * 210, 3.82 * 210, .1); K = kid.make(root, 'smile', bow=.3); shoot(os.path.join(OUT, 'greet.png'), True); wipe(K)
if 'drop' in want:
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = True
    kit.COL = bpy.data.collections['KID'] if 'KID' in bpy.data.collections else None
    H = group('h', root, Matrix.Translation((0, CAM_Y, 0))); m = kid.water()
    lathe('drop', [(.001, -.1), (.07, -.075), (.095, -.01), (.055, .09), (.001, .19)], m, H, 60, 72)
    P = 400; camera(root, 92, 144, P, 46, 84 + P * CAM_Y); s.cycles.samples = 128; shoot(os.path.join(OUT, 'drop.png'), True)
