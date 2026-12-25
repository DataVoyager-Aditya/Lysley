# blender -b --python walk_evo.py -- <out_dir> <mode: test|full>
# Five MPFB figures from stooped, long-armed ape-like walker to upright human,
# each with a looping in-place walk cycle, rendered as ink engravings on transparency,
# then packed into one sprite strip per figure.
import bpy, math, sys, os, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from bl_ext.user_default.mpfb.services.humanservice import HumanService

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, MODE = argv[0], argv[1]
N, RES, ORTHO, CAMZ, SF = 24, (480, 640), 2.1, 0.98, 0.62
os.makedirs(OUT, exist_ok=True)

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

PAPER, INK = lin('#F7F4EC'), lin('#1A1714')
sc = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
try: sc.eevee.taa_render_samples = 16
except Exception: pass
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, N
w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = 0.22

cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = ORTHO
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (-8, 0, CAMZ); cam.rotation_euler = (math.radians(90), 0, math.radians(-90))
ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = 3.4; ld.angle = math.radians(2)
try: ld.use_shadow = False
except Exception: pass
sun = bpy.data.objects.new('sun', ld); sc.collection.objects.link(sun)
sun.rotation_euler = Vector((0.55, -0.45, -0.7)).to_track_quat('-Z', 'Y').to_euler()   # light from screen upper-left, camera side

# ink lines
sc.render.use_freestyle = True
sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 1.0
vl = sc.view_layers[0]; vl.use_freestyle = True
fs = vl.freestyle_settings; fs.crease_angle = math.radians(128)
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ink')
ls.select_by_visibility = True; ls.visibility = 'VISIBLE'
ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
ls.select_external_contour = True
ls.linestyle.color = INK; ls.linestyle.thickness = 1.9

def sock(node, ident, out=False):
    for s in (node.outputs if out else node.inputs):
        if s.identifier == ident: return s
    raise KeyError(ident)

def engraving():
    m = bpy.data.materials.new('engraving'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); Nn, Ln = nt.nodes, nt.links
    out = Nn.new('ShaderNodeOutputMaterial')
    dif = Nn.new('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = Nn.new('ShaderNodeShaderToRGB'); Ln.new(dif.outputs[0], s2r.inputs[0])
    bw = Nn.new('ShaderNodeRGBToBW'); Ln.new(s2r.outputs['Color'], bw.inputs[0])
    def M(op, a=None, b=None, clamp=False):
        n = Nn.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: Ln.new(v, n.inputs[i])
        return n.outputs[0]
    D = M('MULTIPLY', M('SUBTRACT', 0.97, bw.outputs[0]), 1.35, True)          # darkness 0..1
    tc = Nn.new('ShaderNodeTexCoord'); sep = Nn.new('ShaderNodeSeparateXYZ'); Ln.new(tc.outputs['Generated'], sep.inputs[0])
    b1 = M('ADD', M('MULTIPLY', M('SINE', M('MULTIPLY', sep.outputs['Z'], 2 * math.pi * 112)), 0.5), 0.5)
    l1 = M('GREATER_THAN', b1, M('SUBTRACT', 1.0, M('MULTIPLY', D, 0.82)))
    b2 = M('ADD', M('MULTIPLY', M('SINE', M('MULTIPLY', M('ADD', sep.outputs['X'], sep.outputs['Z']), 2 * math.pi * 84)), 0.5), 0.5)
    l2 = M('GREATER_THAN', b2, M('SUBTRACT', 1.62, D))
    line = M('MAXIMUM', l1, l2)
    mix = Nn.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    Ln.new(line, sock(mix, 'Factor_Float')); sock(mix, 'A_Color').default_value = (*PAPER, 1); sock(mix, 'B_Color').default_value = (*INK, 1)
    em = Nn.new('ShaderNodeEmission'); Ln.new(sock(mix, 'Result_Color', True), em.inputs['Color']); em.inputs['Strength'].default_value = 1
    Ln.new(em.outputs[0], out.inputs['Surface'])
    return m

MAT = engraving()

STAGES = [
    dict(name='s1', lean=50, drop=0.17, arm=1.30, leg=0.86, L=0.40, h=0.065, swing=24, fwd=10, muscle=0.9, weight=0.72, prop=0.0, height=0.3),
    dict(name='s2', lean=37, drop=0.12, arm=1.20, leg=0.90, L=0.50, h=0.07, swing=22, fwd=7, muscle=0.82, weight=0.62, prop=0.15, height=0.4),
    dict(name='s3', lean=25, drop=0.08, arm=1.12, leg=0.94, L=0.58, h=0.075, swing=20, fwd=5, muscle=0.72, weight=0.55, prop=0.3, height=0.5),
    dict(name='s4', lean=13, drop=0.045, arm=1.05, leg=0.97, L=0.66, h=0.08, swing=19, fwd=3, muscle=0.62, weight=0.5, prop=0.45, height=0.58),
    dict(name='s5', lean=3, drop=0.015, arm=1.0, leg=1.0, L=0.74, h=0.085, swing=18, fwd=2, muscle=0.58, weight=0.46, prop=0.6, height=0.66),
]
if MODE == 'test':
    STAGES = [STAGES[0], STAGES[4]]

def macro(st):
    d = {"gender": 1.0, "age": 0.5, "muscle": st['muscle'], "weight": st['weight'], "proportions": st['prop'],
         "height": st['height'], "cupsize": 0.5, "firmness": 0.5,
         "race": {"african": 0.333, "asian": 0.333, "caucasian": 0.334}}
    return d

UP = Vector((0, 0, 1)); FWD = Vector((0, -1, 0))
def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

manifest = {}
for st in STAGES:
    bm = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=False, scale=0.1, macro_detail_dict=macro(st))
    RIG = HumanService.add_builtin_rig(bm, 'game_engine', import_weights=True)
    bm.data.materials.clear(); bm.data.materials.append(MAT)
    for p in bm.data.polygons: p.material_index = 0
    def upd(): bpy.context.view_layer.update()
    upd()
    MW = RIG.matrix_world.copy(); MWi = MW.inverted(); R3 = MWi.to_3x3()
    print('RIG MW', [round(x, 3) for x in MW.to_translation()], [round(x, 3) for x in MW.to_scale()], [round(math.degrees(x), 1) for x in MW.to_euler()], flush=True)
    def P(v): return MWi @ Vector(v)                       # world point -> armature space
    def Dv(v): return (R3 @ Vector(v)).normalized()        # world direction -> armature space
    def aim_a(name, direction):                            # direction already in armature space
        pb = RIG.pose.bones[name]; upd()
        cur = pb.matrix.copy(); cdir = (cur.to_3x3() @ Vector((0, 1, 0))).normalized()
        q = cdir.rotation_difference(Vector(direction).normalized())
        pb.matrix = Matrix.Translation(cur.translation) @ q.to_matrix().to_4x4() @ cur.to_3x3().to_4x4()
    def aim(name, direction): aim_a(name, Dv(direction))   # world direction
    def orient_a(name, A, F):
        b = RIG.data.bones[name]; rest = b.matrix_local.to_3x3()
        Yr = rest.col[1].normalized(); Fr = Dv((0, -1, 0)); Fr = (Fr - Yr * Fr.dot(Yr)).normalized(); Xr = Yr.cross(Fr)
        A = Vector(A).normalized(); F = Vector(F); F = (F - A * F.dot(A)).normalized(); X = A.cross(F)
        R = Matrix((A, F, X)).transposed() @ Matrix((Yr, Fr, Xr))
        pb = RIG.pose.bones[name]; upd()
        pb.matrix = Matrix.Translation(pb.matrix.translation.copy()) @ (R @ rest).to_4x4()
    def orient(name, along, front): orient_a(name, Dv(along), Dv(front))
    def frame_for(lean, twist):
        tw, ln = math.radians(twist), math.radians(lean)
        fh = Vector((math.sin(tw), -math.cos(tw), 0))
        return UP * math.cos(ln) + fh * math.sin(ln), fh * math.cos(ln) - UP * math.sin(ln)
    bones = RIG.data.bones
    for pb in RIG.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    upd()
    GZ = min((bm.matrix_world @ Vector(c)).z for c in bm.bound_box)      # the floor, from the rest-pose mesh
    # proportions: longer arms, shorter legs for the early figures
    for s in 'lr':
        RIG.pose.bones[f'thigh_{s}'].scale = (st['leg'],) * 3
    upd()
    cam.location.z = GZ + CAMZ
    print('GROUND', round(GZ, 3), 'mesh loc', tuple(round(x, 3) for x in bm.location), 'parent', bm.parent.name if bm.parent else None, flush=True)
    hipz = (MW @ bones['thigh_l'].head_local).z
    ankz = (MW @ bones['foot_l'].head_local).z
    l1 = bones['thigh_l'].length * st['leg']; l2 = bones['calf_l'].length * st['leg']   # armature units
    ank_h = GZ + (ankz - GZ) * st['leg'] + 0.004
    leg_short = (hipz - ankz) * (1 - st['leg'])
    arm_len = sum((MW.to_3x3() @ (bones[f'{b}_l'].tail_local - bones[f'{b}_l'].head_local)).length for b in ('upperarm', 'lowerarm', 'hand'))
    print('LEG', round(hipz, 3), round(ankz, 3), round(l1, 3), round(l2, 3), 'arm', round(arm_len, 3), flush=True)
    pel = RIG.pose.bones['pelvis']; pel_rest = bones['pelvis'].matrix_local.to_3x3()
    foot_rest = {s: (bones[f'foot_{s}'].tail_local - bones[f'foot_{s}'].head_local).normalized() for s in 'lr'}
    armscale = st['arm']
    for f in range(N):
        t = f / N
        for pb in RIG.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        # pelvis: crouch + bob (lowest at heel strike)
        bob = 0.016 * (0.7 if st['lean'] > 30 else 1.0)
        dz = -(st['drop'] + leg_short) - bob * math.cos(4 * math.pi * t)
        sway = 0.012 * math.sin(2 * math.pi * t)
        pel.location = pel_rest.inverted() @ (R3 @ Vector((sway, 0, dz)))
        upd()
        # torso: lean, a little counter-twist, eyes on the horizon
        twist = 4.0 * math.cos(2 * math.pi * t)
        lean = st['lean'] + 1.5 * math.cos(4 * math.pi * t)
        for i, n in enumerate(['spine_01', 'spine_02', 'spine_03']):
            fr = (i + 1) / 3
            a, frn = frame_for(lean * (0.55 + 0.45 * fr), twist * fr)
            orient(n, a, frn); upd()
        sp_al, sp_fr = frame_for(lean, twist)
        hpb = RIG.pose.bones['head']
        look = Vector((0, -30, GZ + 1.45 - st['drop'] * 2))
        UPa, lk = Dv(UP), P(look)
        def head_frame():
            hc = hpb.head + (hpb.tail - hpb.head) * 0.35
            frn = (lk - hc).normalized(); al = (UPa - frn * UPa.dot(frn)).normalized(); return al, frn
        ha, hf = head_frame()
        orient_a('neck_01', (Dv(sp_al) + ha).normalized(), (Dv(sp_fr) + hf).normalized()); upd()
        ha, hf = head_frame(); orient_a('head', ha, hf); upd()
        # legs: analytic two-bone IK to the walk path
        for s, off, xs in (('l', 0.0, 0.085), ('r', 0.5, -0.085)):
            tt = (t + off) % 1.0
            if tt < SF:
                u = tt / SF
                y = -st['L'] / 2 + st['L'] * u
                heel = smooth(0.72, 1.0, u)
                z = ank_h + 0.05 * heel * st['leg']
                pitch = math.radians(24) * heel
            else:
                u = (tt - SF) / (1 - SF)
                e = u * u * (3 - 2 * u)
                y = st['L'] / 2 - st['L'] * e
                z = ank_h + 0.05 * (1 - u) * st['leg'] + st['h'] * math.sin(math.pi * u)
                pitch = math.radians(24) * (1 - u) ** 2 - math.radians(12) * math.sin(math.pi * min(1, u * 1.15)) * u
            A = P((xs, y, z))
            upd()
            H = RIG.pose.bones[f'thigh_{s}'].head.copy()
            dvec = A - H; d = min(dvec.length, (l1 + l2) * 0.999); u_ = dvec.normalized()
            FWa = Dv(FWD); pole = FWa - u_ * FWa.dot(u_); pole.normalize()
            a = (l1 * l1 - l2 * l2 + d * d) / (2 * d); hk = math.sqrt(max(l1 * l1 - a * a, 1e-6))
            K = H + u_ * a + pole * hk
            aim_a(f'thigh_{s}', K - H)
            upd(); Kp = RIG.pose.bones[f'calf_{s}'].head.copy()
            aim_a(f'calf_{s}', A - Kp)
            fd = Quaternion(Dv((1, 0, 0)), pitch) @ foot_rest[s]
            aim_a(f'foot_{s}', fd)
            if tt < SF and pitch > 0.02:
                aim(f'ball_{s}', Vector((0, -1, -0.05)))      # toes stay flat while the heel lifts
            else:
                aim_a(f'ball_{s}', fd)
        # arms: hang, swing opposite to the legs, bend more on the way forward
        for s, sign, xo in (('l', -1, 0.12), ('r', 1, -0.12)):
            phi = math.radians(st['fwd'] + sign * st['swing'] * math.cos(2 * math.pi * t))
            ben = math.radians(10 + 14 * max(0.0, math.sin(phi - math.radians(st['fwd'])) / math.sin(math.radians(st['swing']))))
            def d(ang): return Vector((xo, -math.sin(ang), -math.cos(ang)))
            RIG.pose.bones[f'upperarm_{s}'].scale = (armscale,) * 3
            aim(f'upperarm_{s}', d(phi)); aim(f'lowerarm_{s}', d(phi + ben)); aim(f'hand_{s}', d(phi + ben + math.radians(6)))
        upd()
        # keep long arms off the floor
        lowest = min((RIG.matrix_world @ RIG.pose.bones[f'hand_{s}'].tail).z for s in 'lr')
        if lowest < GZ + 0.06 and f == 0:
            armscale = max(0.9, armscale * (1 - (GZ + 0.06 - lowest) / arm_len))
        for pb in RIG.pose.bones:
            pb.keyframe_insert('rotation_quaternion', frame=f + 1)
            pb.keyframe_insert('scale', frame=f + 1)
        pel.keyframe_insert('location', frame=f + 1)
    # render the cycle
    frames = range(1, N + 1) if MODE == 'full' else [1, 7]
    d_out = os.path.join(OUT, st['name']); os.makedirs(d_out, exist_ok=True)
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(d_out, f'f_{f:02d}.png')
        bpy.ops.render.render(write_still=True)
    manifest[st['name']] = dict(L=st['L'])
    for ob in [bm, RIG] + [c for c in bm.children]:
        try: bpy.data.objects.remove(ob, do_unlink=True)
        except Exception: pass
    print('DONE', st['name'], flush=True)

# pack each cycle into one strip (cropped to the union of all frames, ground row kept)
if MODE == 'full':
    W, Hh = RES
    ground = int(round(Hh / 2 + CAMZ / ORTHO * Hh))
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 90
    for st in STAGES:
        d_out = os.path.join(OUT, st['name']); fr = []
        for f in range(1, N + 1):
            im = bpy.data.images.load(os.path.join(d_out, f'f_{f:02d}.png'))
            a = np.empty(W * Hh * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
            fr.append(a.reshape(Hh, W, 4)[::-1])
        al = np.max([x[..., 3] for x in fr], axis=0)
        ys, xs = np.where(al > 0.02)
        x0, x1 = max(0, xs.min() - 4), min(W, xs.max() + 5)
        y0, y1 = max(0, ys.min() - 4), min(Hh, ground + 6)
        strip = np.concatenate([x[y0:y1, x0:x1] for x in fr], axis=1)
        h, wtot = strip.shape[:2]
        img = bpy.data.images.new('strip', wtot, h, alpha=True)
        img.pixels.foreach_set(np.ascontiguousarray(strip[::-1]).ravel())
        img.save_render(os.path.join(OUT, f'walk-{st["name"]}.webp'), scene=sc)
        bpy.data.images.remove(img)
        manifest[st['name']].update(w=int(x1 - x0), h=int(y1 - y0), n=N)
print('MANIFEST', json.dumps(manifest), flush=True)
