# blender -b --python walk_evo2.py -- <out_dir> <test|full> [stage names...]
# Human evolution, walking: ape on all fours -> hunched hairy hominids -> caveman with a spear -> modern human.
# MPFB bodies with primitive face/body targets, procedural gaits (analytic two-bone IK for legs, and for
# arms on the knuckle-walker), fur from displacement + stroke shading, rendered as ink engravings and
# packed into one sprite strip per figure.
import bpy, math, sys, os, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, MODE = argv[0], argv[1]
ONLY = set(argv[2:])
N, RES, ORTHO, CAMZ, SF = 24, (480, 640), 2.1, 0.98, 0.62
os.makedirs(OUT, exist_ok=True)
TROOT = LocationService.get_mpfb_data('targets')


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


PAPER, INK = lin('#E9E3D4'), lin('#1A1714')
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
sun.rotation_euler = Vector((0.55, -0.45, -0.7)).to_track_quat('-Z', 'Y').to_euler()
sc.render.use_freestyle = True
sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 1.0
vl = sc.view_layers[0]; vl.use_freestyle = True
fs = vl.freestyle_settings; fs.crease_angle = math.radians(128)
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ink')
ls.select_by_visibility = True; ls.visibility = 'VISIBLE'
ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True; ls.select_external_contour = True
ls.linestyle.color = INK; ls.linestyle.thickness = 1.8


def sock(node, ident, out=False):
    for s in (node.outputs if out else node.inputs):
        if s.identifier == ident: return s
    raise KeyError(ident)


def engraving(fur):
    m = bpy.data.materials.new(f'engraving_{fur:.2f}'); m.use_nodes = True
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
    D = M('MULTIPLY', M('SUBTRACT', 0.97, bw.outputs[0]), 1.35, True)
    tc = Nn.new('ShaderNodeTexCoord'); sep = Nn.new('ShaderNodeSeparateXYZ'); Ln.new(tc.outputs['Generated'], sep.inputs[0])
    b1 = M('ADD', M('MULTIPLY', M('SINE', M('MULTIPLY', sep.outputs['Z'], 2 * math.pi * 112)), 0.5), 0.5)
    l1 = M('GREATER_THAN', b1, M('SUBTRACT', 1.0, M('MULTIPLY', D, 0.82)))
    b2 = M('ADD', M('MULTIPLY', M('SINE', M('MULTIPLY', M('ADD', sep.outputs['X'], sep.outputs['Z']), 2 * math.pi * 84)), 0.5), 0.5)
    l2 = M('GREATER_THAN', b2, M('SUBTRACT', 1.62, D))
    line = M('MAXIMUM', l1, l2)
    if fur > 0:
        # hair: short wavy strokes, denser where the body turns from the light
        wv = Nn.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
        wv.inputs['Scale'].default_value = 34.0; wv.inputs['Distortion'].default_value = 9.0
        wv.inputs['Detail'].default_value = 3.0; wv.inputs['Detail Scale'].default_value = 2.5
        Ln.new(tc.outputs['Generated'], wv.inputs['Vector'])
        nz = Nn.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 95.0; nz.inputs['Detail'].default_value = 1.0
        Ln.new(tc.outputs['Generated'], nz.inputs['Vector'])
        th = M('SUBTRACT', 1.0, M('MULTIPLY', fur, M('ADD', 0.3, M('MULTIPLY', D, 0.55))))
        strokes = M('MULTIPLY', M('GREATER_THAN', wv.outputs['Fac'], th), M('GREATER_THAN', nz.outputs['Fac'], 0.46))
        line = M('MAXIMUM', line, strokes)
    mix = Nn.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    Ln.new(line, sock(mix, 'Factor_Float')); sock(mix, 'A_Color').default_value = (*PAPER, 1); sock(mix, 'B_Color').default_value = (*INK, 1)
    em = Nn.new('ShaderNodeEmission'); Ln.new(sock(mix, 'Result_Color', True), em.inputs['Color']); em.inputs['Strength'].default_value = 1
    Ln.new(em.outputs[0], out.inputs['Surface'])
    return m


FACE = {('chin', 'chin-prognathism-incr'): 1.0, ('mouth', 'mouth-trans-forward'): 0.9, ('forehead', 'forehead-trans-backward'): 1.0,
        ('eyebrows', 'eyebrows-trans-forward'): 1.0, ('chin', 'chin-prominent-decr'): 0.9, ('nose', 'nose-flaring-incr'): 0.9,
        ('nose', 'nose-scale-horiz-incr'): 0.7, ('nose', 'nose-compression-compress'): 0.6, ('head', 'head-scale-depth-incr'): 0.5,
        ('neck', 'neck-scale-horiz-incr'): 0.8, ('torso', 'torso-scale-depth-incr'): 0.6, ('torso', 'measure-shoulder-dist-incr'): 0.6}

STAGES = [
    dict(name='s1', quad=True, lean=66, drop=0.07, arm=1.40, leg=0.80, L=0.40, h=0.06, swing=0, fwd=0, fur=1.0, face=1.0, muscle=0.95, weight=0.75, prop=0.0, height=0.25),
    dict(name='s2', lean=33, drop=0.06, arm=1.27, leg=0.86, L=0.46, h=0.065, swing=20, fwd=12, fur=0.9, face=0.9, muscle=0.9, weight=0.7, prop=0.1, height=0.3),
    dict(name='s3', lean=18, drop=0.035, arm=1.14, leg=0.92, L=0.56, h=0.075, swing=19, fwd=7, fur=0.6, face=0.65, muscle=0.85, weight=0.62, prop=0.25, height=0.42),
    dict(name='s4', lean=7, drop=0.02, arm=1.05, leg=0.96, L=0.64, h=0.08, swing=17, fwd=4, fur=0.3, face=0.4, muscle=0.92, weight=0.72, prop=0.35, height=0.5, spear=True),
    dict(name='s5', lean=2, drop=0.012, arm=1.0, leg=1.0, L=0.74, h=0.085, swing=18, fwd=2, fur=0.0, face=0.0, muscle=0.58, weight=0.46, prop=0.6, height=0.66),
]
if ONLY:
    STAGES = [s for s in STAGES if s['name'] in ONLY]
UP = Vector((0, 0, 1)); FWD = Vector((0, -1, 0))


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def path(tt, L, lift, rest_h, scale):
    """foot/hand travel for phase tt: stance backwards on the ground, then an arched swing forward"""
    if tt < SF:
        u = tt / SF; y = -L / 2 + L * u
        heel = smooth(0.72, 1.0, u)
        return y, rest_h + 0.05 * heel * scale, math.radians(24) * heel, True
    u = (tt - SF) / (1 - SF); e = u * u * (3 - 2 * u)
    y = L / 2 - L * e
    z = rest_h + 0.05 * (1 - u) * scale + lift * math.sin(math.pi * u)
    pitch = math.radians(24) * (1 - u) ** 2 - math.radians(12) * math.sin(math.pi * min(1, u * 1.15)) * u
    return y, z, pitch, False


manifest = {}
for st in STAGES:
    d = {"gender": 1.0, "age": 0.5, "muscle": st['muscle'], "weight": st['weight'], "proportions": st['prop'],
         "height": st['height'], "cupsize": 0.5, "firmness": 0.5, "race": {"african": 0.333, "asian": 0.333, "caucasian": 0.334}}
    bm = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=False, scale=0.1, macro_detail_dict=d)
    if st['face'] > 0:
        for (cat, tn), wgt in FACE.items():
            fp = os.path.join(TROOT, cat, tn + '.target.gz')
            if os.path.exists(fp):
                TargetService.load_target(bm, fp, weight=wgt * st['face'])
    RIG = HumanService.add_builtin_rig(bm, 'game_engine', import_weights=True)
    MAT = engraving(st['fur'])
    bm.data.materials.clear(); bm.data.materials.append(MAT)
    for p in bm.data.polygons: p.material_index = 0
    if st['fur'] > 0:
        sub = bm.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
        tex = bpy.data.textures.new('fur', 'CLOUDS'); tex.noise_scale = 0.012; tex.noise_depth = 1
        dis = bm.modifiers.new('fur', 'DISPLACE'); dis.texture = tex; dis.texture_coords = 'UV'
        dis.strength = 0.016 * st['fur']; dis.mid_level = 0.45

    def upd(): bpy.context.view_layer.update()
    upd()
    MW = RIG.matrix_world.copy(); MWi = MW.inverted(); R3 = MWi.to_3x3()
    def P(v): return MWi @ Vector(v)
    def Dv(v): return (R3 @ Vector(v)).normalized()

    def aim_a(name, direction):
        pb = RIG.pose.bones[name]; upd()
        cur = pb.matrix.copy(); cdir = (cur.to_3x3() @ Vector((0, 1, 0))).normalized()
        q = cdir.rotation_difference(Vector(direction).normalized())
        pb.matrix = Matrix.Translation(cur.translation) @ q.to_matrix().to_4x4() @ cur.to_3x3().to_4x4()

    def aim(name, direction): aim_a(name, Dv(direction))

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

    def two_bone(upper, lower, target, l1, l2, pole_world):
        """aim an upper/lower bone pair so the lower bone's tail reaches target (armature space)"""
        upd()
        H = RIG.pose.bones[upper].head.copy()
        dvec = target - H; dd = min(dvec.length, (l1 + l2) * 0.999); u_ = dvec.normalized()
        pw = Dv(pole_world); pole = (pw - u_ * pw.dot(u_)).normalized()
        a = (l1 * l1 - l2 * l2 + dd * dd) / (2 * dd); hk = math.sqrt(max(l1 * l1 - a * a, 1e-6))
        K = H + u_ * a + pole * hk
        aim_a(upper, K - H)
        upd(); Kp = RIG.pose.bones[lower].head.copy()
        aim_a(lower, target - Kp)

    bones = RIG.data.bones
    for pb in RIG.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    upd()
    GZ = min((bm.matrix_world @ Vector(c)).z for c in bm.bound_box)
    cam.location.z = GZ + CAMZ
    for s in 'lr':
        RIG.pose.bones[f'thigh_{s}'].scale = (st['leg'],) * 3
        RIG.pose.bones[f'upperarm_{s}'].scale = (st['arm'],) * 3
    upd()
    hipz = (MW @ bones['thigh_l'].head_local).z
    ankz = (MW @ bones['foot_l'].head_local).z
    l1 = bones['thigh_l'].length * st['leg']; l2 = bones['calf_l'].length * st['leg']
    a1 = bones['upperarm_l'].length * st['arm']; a2 = bones['lowerarm_l'].length * st['arm']
    hand_len = bones['hand_l'].length * st['arm']
    ank_h = GZ + (ankz - GZ) * st['leg'] + 0.004
    leg_short = (hipz - ankz) * (1 - st['leg'])
    pel = RIG.pose.bones['pelvis']; pel_rest = bones['pelvis'].matrix_local.to_3x3()
    foot_rest = {s: (bones[f'foot_{s}'].tail_local - bones[f'foot_{s}'].head_local).normalized() for s in 'lr'}
    spear = None
    for f in range(N):
        t = f / N
        for pb in RIG.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        bob = 0.012 if st.get('quad') else 0.016
        dz = -(st['drop'] + leg_short) - bob * math.cos(4 * math.pi * t)
        pel.location = pel_rest.inverted() @ (R3 @ Vector((0.01 * math.sin(2 * math.pi * t), 0, dz)))
        upd()
        twist = (2.0 if st.get('quad') else 4.0) * math.cos(2 * math.pi * t)
        lean = st['lean'] + 1.5 * math.cos(4 * math.pi * t)
        for i, n in enumerate(['spine_01', 'spine_02', 'spine_03']):
            fr = (i + 1) / 3
            a, frn = frame_for(lean * (0.55 + 0.45 * fr), twist * fr)
            orient(n, a, frn); upd()
        sp_al, sp_fr = frame_for(lean, twist)
        hpb = RIG.pose.bones['head']
        look = Vector((0, -30, GZ + (0.9 if st.get('quad') else 1.45 - st['drop'] * 2)))
        UPa, lk = Dv(UP), P(look)

        def head_frame():
            hc = hpb.head + (hpb.tail - hpb.head) * 0.35
            frn = (lk - hc).normalized(); al = (UPa - frn * UPa.dot(frn)).normalized(); return al, frn
        ha, hf = head_frame()
        orient_a('neck_01', (Dv(sp_al) + ha).normalized(), (Dv(sp_fr) + hf).normalized()); upd()
        ha, hf = head_frame(); orient_a('head', ha, hf); upd()
        # hind legs
        for s, off, xs in (('l', 0.0, 0.09), ('r', 0.5, -0.09)):
            tt = (t + off) % 1.0
            y, z, pitch, stance = path(tt, st['L'], st['h'], ank_h, st['leg'])
            A = P((xs, y, z))
            two_bone(f'thigh_{s}', f'calf_{s}', A, l1, l2, FWD)
            fd = Quaternion(Dv((1, 0, 0)), pitch) @ foot_rest[s]
            aim_a(f'foot_{s}', fd)
            if stance and pitch > 0.02: aim(f'ball_{s}', Vector((0, -1, -0.05)))
            else: aim_a(f'ball_{s}', fd)
        if st.get('quad'):
            # fore limbs: knuckle-walking, lateral sequence (LH, LF, RH, RF)
            upd()
            for s, off, xs in (('l', 0.25, 0.17), ('r', 0.75, -0.17)):
                tt = (t + off) % 1.0
                sh = MW @ RIG.pose.bones[f'upperarm_{s}'].head
                y, z, _, stance = path(tt, st['L'] * 0.95, 0.07, GZ + hand_len * 0.92, 1.0)
                W = P((xs, sh.y - 0.06 + y, z))
                two_bone(f'upperarm_{s}', f'lowerarm_{s}', W, a1, a2, Vector((0, 0.9, 0.15 if s == 'l' else 0.15)) + Vector((0.35 if s == 'l' else -0.35, 0, 0)))
                aim(f'hand_{s}', Vector((0, -0.12, -1)))
        else:
            for s, sign, xo in (('l', -1, 0.12), ('r', 1, -0.12)):
                phi = math.radians(st['fwd'] + sign * st['swing'] * math.cos(2 * math.pi * t))
                ben = math.radians(10 + 14 * max(0.0, math.sin(phi - math.radians(st['fwd'])) / math.sin(math.radians(max(st['swing'], 1)))))
                if st.get('spear') and s == 'r':
                    phi = math.radians(14 + 6 * math.cos(2 * math.pi * t)); ben = math.radians(62)
                def dd(ang): return Vector((xo, -math.sin(ang), -math.cos(ang)))
                aim(f'upperarm_{s}', dd(phi)); aim(f'lowerarm_{s}', dd(phi + ben)); aim(f'hand_{s}', dd(phi + ben + math.radians(6)))
        upd()
        if st.get('spear') and spear is None:
            # a long spear gripped in the right hand, point forward and up
            hb = RIG.pose.bones['hand_r']; grip = MW @ (hb.head + (hb.tail - hb.head) * 0.55)
            axis = Vector((0, -0.2, 1)).normalized()
            shaft = bpy.data.meshes.new('spear'); spear = bpy.data.objects.new('spear', shaft); sc.collection.objects.link(spear)
            import bmesh
            bmsh = bmesh.new()
            bmesh.ops.create_cone(bmsh, cap_ends=True, segments=10, radius1=0.013, radius2=0.011, depth=1.45)
            tipm = bmesh.ops.create_cone(bmsh, cap_ends=True, segments=10, radius1=0.026, radius2=0.0, depth=0.16)
            bmesh.ops.translate(bmsh, verts=tipm['verts'], vec=Vector((0, 0, 0.805)))
            bmsh.to_mesh(shaft); bmsh.free()
            spear.data.materials.append(engraving(0.0))
            rot = Vector((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
            spear.matrix_world = Matrix.Translation(grip + axis * 0.02) @ rot
            upd()
            mw = spear.matrix_world.copy()
            spear.parent = RIG; spear.parent_type = 'BONE'; spear.parent_bone = 'hand_r'
            upd(); spear.matrix_world = mw
        for pb in RIG.pose.bones:
            pb.keyframe_insert('rotation_quaternion', frame=f + 1)
            pb.keyframe_insert('scale', frame=f + 1)
        pel.keyframe_insert('location', frame=f + 1)
    frames = range(1, N + 1) if MODE == 'full' else [1, 9]
    d_out = os.path.join(OUT, st['name']); os.makedirs(d_out, exist_ok=True)
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(d_out, f'f_{f:02d}.png')
        bpy.ops.render.render(write_still=True)
    manifest[st['name']] = dict(L=st['L'])
    for ob in [bm, RIG] + list(bm.children) + ([spear] if spear else []):
        try: bpy.data.objects.remove(ob, do_unlink=True)
        except Exception: pass
    print('DONE', st['name'], flush=True)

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
        img.save_render(os.path.join(OUT, f'evo-{st["name"]}.webp'), scene=sc)
        bpy.data.images.remove(img)
        manifest[st['name']].update(w=int(x1 - x0), h=int(y1 - y0), n=N)
print('MANIFEST', json.dumps(manifest), flush=True)
