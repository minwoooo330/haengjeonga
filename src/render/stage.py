# 무대: 방, 빛, 카메라, 렌더링
import bpy, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, kid
from kit import *

HERE = os.path.dirname(os.path.abspath(__file__))
CAM_Y, CAM_Z = 3.9, 15.0
KEY, FILL, WORLD = 2.45, .66, .56

def setup(samples=48, gpu=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.ops.preferences.addon_enable(module='io_scene_gltf2')
    except Exception: pass
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles
    p = bpy.context.preferences.addons['cycles'].preferences
    if gpu:
        p.compute_device_type = 'ONEAPI'; p.get_devices()
        for d in p.devices: d.use = d.type == 'ONEAPI'
        c.device = 'GPU'
    c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = gpu
    c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 6; c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False
    c.use_light_tree = True; s.render.use_persistent_data = True
    s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'; s.view_settings.exposure = .03; s.view_settings.gamma = 1
    root = bpy.data.objects.new('ROOT', None); s.collection.objects.link(root); root.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'X')
    return s, root

def area(root, name, p, to, size, power, color, sy=None):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.color = lin(color)[:3]; d.size = size
    if sy: d.shape = 'RECTANGLE'; d.size_y = sy
    ob = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(ob); ob.parent = root
    z = -(Vector(to) - Vector(p)).normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); y = z.cross(x); m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = p; ob.matrix_basis = m
    return ob

def lights(root):  # 넓게 퍼진 햇빛과, 행정이 가장자리에만 닿는 연보랏빛
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; bg = N['Background']; bg.inputs[1].default_value = WORLD
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); r = N.new('ShaderNodeValToRGB'); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; L.new(tc.outputs['Generated'], sp.inputs[0]); L.new(sp.outputs[2], mr.inputs[0]); L.new(mr.outputs[0], r.inputs[0]); L.new(r.outputs[0], bg.inputs[0])
    e = r.color_ramp.elements; e[0].color = lin('#ffd9a8'); e[1].color = lin('#dcecff'); x = e.new(.5); x.color = lin('#fff3e6')
    sunlight(root, 'key', (-7.4, 8.4, 7.6), KEY, '#fff1dd', 48); sunlight(root, 'fill', (8.5, 4.6, 8), FILL, '#f1e6f3', 60)
    kc = bpy.data.collections.get('KID') or bpy.data.collections.new('KID')
    if kc.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(kc)
    for o in (area(root, 'rimL', (-6.2, 2.6, -4.4), (0, 1.9, -.3), 4.2, 330, '#a89cff'), area(root, 'rimR', (6.2, 3.0, -4.4), (0, 1.9, -.3), 4.2, 275, '#b5a6ff')): o.light_linking.receiver_collection = kc; o.light_linking.blocker_collection = kc; o.visible_camera = False

def sunlight(root, name, p, power, color, angle):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = power; d.color = lin(color)[:3]; d.angle = math.radians(angle); ob = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(ob); ob.parent = root
    z = Vector(p).normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); y = z.cross(x); m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = p; ob.matrix_basis = m; return ob

def room():
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'in', 'room.glb')); obs = [o for o in bpy.data.objects if o not in before]
    for m in {s.material for o in obs if o.type == 'MESH' for s in o.material_slots if s.material}: dress(m)
    bpy.context.view_layer.update(); return obs

def dress(m):
    n = m.name.split('.')[0]; b = m.node_tree.nodes.get('Principled BSDF')
    if not b: return
    I = b.inputs
    def base(c):
        for l in list(I['Base Color'].links): m.node_tree.links.remove(l)
        I['Base Color'].default_value = lin(c)
    for k in ('Sheen Weight', 'Coat Weight'):
        for l in list(I[k].links): m.node_tree.links.remove(l)
        I[k].default_value = 0
    R = lambda r, coat=0, coat_r=.4: (setattr(I['Roughness'], 'default_value', r), setattr(I['Coat Weight'], 'default_value', coat), setattr(I['Coat Roughness'], 'default_value', coat_r))
    if n == 'clay#a9d3ee': base('#bbe1f7'); R(.95); sun(m)
    elif n == 'clay#f2b33d': base('#f4cd92'); R(.8)
    elif n == 'art':
        t = I['Base Color'].links[0].from_socket; h = m.node_tree.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .92; h.inputs['Value'].default_value = .9; m.node_tree.links.new(t, h.inputs['Color']); m.node_tree.links.new(h.outputs[0], I['Base Color']); R(.85); bump(m, 165, .1, .004)
    elif n == 'clay#7b3b2a' or n == 'gloss#8d4a2b': base('#8a4a34' if n[0] == 'c' else '#9a5a3c'); R(.7, .08); bump(m, 165, .12, .004)
    elif n == 'clay#fffdf8': base('#f7ecda'); R(.9); bump(m, 9, .35, .01, stretch=(.4, .4, 26)); tint(m, 9, .16, stretch=(.4, .4, 26), dark='#b59c74')
    elif n.startswith('gloss#fdfdff'): R(.5, .25); I['Subsurface Weight'].default_value = .15; I['Subsurface Scale'].default_value = .05
    elif n == 'clay#ff8f1f': base('#f0954a'); R(.68, .06); I['Subsurface Weight'].default_value = .25; I['Subsurface Scale'].default_value = .05; bump(m, 165, .16, .004)
    elif n == 'clay#fffefa': R(.5, .2); I['Subsurface Weight'].default_value = .5; I['Subsurface Scale'].default_value = .06
    else:
        if not I['Base Color'].links: c = I['Base Color'].default_value; g = .3 * c[0] + .6 * c[1] + .1 * c[2]; I['Base Color'].default_value = tuple((g + (x - g) * .84) * .94 + .03 for x in c[:3]) + (1,)
        R(.55 if n.startswith('gloss') else .8, .15 if n.startswith('gloss') else 0); I['Sheen Weight'].default_value = .2; bump(m, 165, .14, .004)

def sun(m):
    W, H = 1800, 660; g = np.zeros((H, W)); X, Y = np.meshgrid((np.arange(W) + .5) / W * 60 - 30, 22 - (np.arange(H) + .5) / H * 22)
    for x0, s in ((-8.3, 1.), (8.7, .92)):
        u = (X - x0 - .35 * (Y - 4)) / s; v = (Y - 4) / s; inside = (np.abs(u) < 1.72) & (np.abs(v) < 2.1); bars = (np.abs((u + 1.72) % .86 - .43) < .37) & (np.abs((v + 2.1) % .84 - .42) < .36); g = np.maximum(g, inside & bars)
    k = np.exp(-(np.arange(-9, 10) / 2.6) ** 2); k /= k.sum(); g = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 0, np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, g.astype(float)))
    im = image('sun', np.repeat(g[::-1, :, None], 3, 2)); im.colorspace_settings.name = 'Non-Color'; N, L, b = nodes(m); t = N.new('ShaderNodeTexImage'); t.image = im; ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = .3
    uv = N.new('ShaderNodeUVMap'); L.new(uv.outputs[0], t.inputs[0]); L.new(t.outputs[0], ml.inputs[0]); L.new(ml.outputs[0], b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = lin('#fff0c4')

def camera(root, W, H, ppu, cx, fy, blur=.0, focus=14.7, cam_y=CAM_Y):
    s = bpy.context.scene; d = bpy.data.cameras.new('cam'); ob = bpy.data.objects.new('cam', d); s.collection.objects.link(ob); ob.parent = root; ob.matrix_basis = Matrix.Translation((0, cam_y, CAM_Z))
    d.sensor_fit = 'HORIZONTAL'; d.sensor_width = 36; d.lens = ppu * CAM_Z / W * 36; d.shift_x = (W / 2 - cx) / W; d.shift_y = ((fy - ppu * cam_y) - H / 2) / W; d.clip_end = 200
    if blur: d.dof.use_dof = True; d.dof.focus_distance = focus; d.dof.aperture_fstop = d.lens * 1e-3 / (2 * blur)
    s.camera = ob; s.render.resolution_x, s.render.resolution_y = int(W), int(H); s.render.resolution_percentage = 100
    return ob

def shoot(path, alpha=False):
    s = bpy.context.scene; s.render.film_transparent = alpha; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA' if alpha else 'RGB'; s.render.filepath = path
    t = time.time(); bpy.ops.render.render(write_still=True); print(f'그림 {os.path.basename(path)} {time.time() - t:.1f}초', flush=True)

def wipe(ob):
    for c in list(ob.children): wipe(c)
    d = ob.data; bpy.data.objects.remove(ob, do_unlink=True)
    if d is not None and d.users == 0 and isinstance(d, bpy.types.Mesh): bpy.data.meshes.remove(d)

def layer(on):  # 인물만 남긴다. 바닥은 그림자를 받는 데만 쓴다
    for o in bpy.data.objects:
        if o.type != 'MESH' or 'KID' in [c.name for c in o.users_collection]: continue
        floor = 'floor' in o.name; o.hide_render = bool(on and not floor); o.is_shadow_catcher = bool(on and floor)
