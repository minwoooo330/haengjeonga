# 복주머니: 광택 없는 도톰한 천, 부드럽게 꼰 끈. blender -b -P pouch.py --
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, stage, kid
from stage import *
def twist(m, k):  # 끈을 꼰 결. 골이 깊지 않게
    N, L, b = nodes(m); uv = N.new('ShaderNodeUVMap'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sp.inputs[0])
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = k; L.new(sp.outputs[0], a.inputs[0]); L.new(sp.outputs[1], a.inputs[2])
    c = N.new('ShaderNodeMath'); c.operation = 'MULTIPLY'; c.inputs[1].default_value = 4 * math.pi; L.new(a.outputs[0], c.inputs[0]); s = N.new('ShaderNodeMath'); s.operation = 'SINE'; L.new(c.outputs[0], s.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .3; bp.inputs['Distance'].default_value = .013; L.new(s.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
def calm(m, sat, val):  # 색을 한 톤 가라앉힌다
    N, L, b = nodes(m); I = b.inputs['Base Color']; h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = val
    if I.links: L.new(I.links[0].from_socket, h.inputs['Color'])
    else: h.inputs['Color'].default_value = I.default_value
    L.new(h.outputs[0], I)
def dressup(obs):
    done = set()
    for o in obs:
        if o.type != 'MESH': continue
        m = o.material_slots[0].material; me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); size = float(np.linalg.norm(V.max(0) - V.min(0))); cord = len(V) > 600 and size > .3
        im = any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes); paper = any(x in m.name for x in ('fff6df', 'ffc9d3', 'ffe07a', 'b9def8')); gold = m.name.startswith('gloss')
        dyed = m.name in done
        if cord and not im and not paper and not gold: m = m.copy(); o.material_slots[0].material = m
        if m.name in done: continue
        done.add(m.name); I = m.node_tree.nodes['Principled BSDF'].inputs
        for k in ('Sheen Weight', 'Coat Weight', 'Sheen Tint', 'Sheen Roughness', 'Coat Roughness', 'Metallic', 'Roughness'):
            for l in list(I[k].links): m.node_tree.links.remove(l)
        I['Metallic'].default_value = 0; I['Coat Weight'].default_value = 0; I['Roughness'].default_value = .84; I['Specular IOR Level'].default_value = .22; I['Sheen Weight'].default_value = .12; I['Sheen Roughness'].default_value = .5
        if im: calm(m, .8, .93); bump(m, 165, .28, .004)
        elif gold: I['Base Color'].default_value = lin('#e6bd74'); bump(m, 165, .2, .004)
        elif paper: I['Sheen Weight'].default_value = 0; calm(m, .85, .97)
        else:
            if not dyed: calm(m, .8, .95)
            if cord: twist(m, max(4, size * 9))
            else: bump(m, 165, .2, .004)
s, root = setup(64); lights(root)
for n in ('rimL', 'rimR'): o = bpy.data.objects[n]; o.light_linking.receiver_collection = o.light_linking.blocker_collection = None; o.data.energy *= .6
d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', d); s.collection.objects.link(cam); cam.parent = root; z = (Vector((0, 2.5, 9.7)) - Vector((0, 1.43, 0))).normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); y = z.cross(x); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = (0, 2.5, 9.7); cam.matrix_basis = M
d.sensor_fit = 'VERTICAL'; d.angle = math.radians(18); s.camera = cam; s.render.resolution_x, s.render.resolution_y = 420, 571; OUT = os.path.join(HERE, 'out', 'p'); os.makedirs(OUT, exist_ok=True); want = sys.argv[sys.argv.index('--') + 1:]
for f in sorted(os.listdir(os.path.join(HERE, 'in'))):
    if not f.startswith('pouch-') or (want and f[:-4] not in want): continue
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'in', f)); obs = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update(); dressup(obs); shoot(os.path.join(OUT, f[:-4] + '.png'), True)
    for o in obs: bpy.data.objects.remove(o, do_unlink=True)
