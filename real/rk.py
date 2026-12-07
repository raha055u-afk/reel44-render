"""reel44 v6 realistic framework (Sketchfab assets + EEVEE Next, 1993-film framing/colour)."""
import bpy, glob, math, os, random
from mathutils import Vector, Euler

A = '/home/user/kg/assets'
FPS = 30
W, H = 1080, 1920


def reset(samples=32, res=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    e = sc.eevee
    e.taa_render_samples = samples
    e.use_shadows = True
    e.shadow_ray_count = 1
    e.shadow_step_count = 6
    try:
        e.use_raytracing = True
        e.ray_tracing_method = 'SCREEN'
    except Exception:
        pass
    e.volumetric_tile_size = '8'
    e.volumetric_samples = 48
    e.volumetric_end = 400
    sc.render.resolution_x = int(W * res)
    sc.render.resolution_y = int(H * res)
    sc.render.fps = FPS
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.0
    sc.render.use_motion_blur = False
    return sc


def nodes_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links


# ---------------------------------------------------------------- assets
def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def imp(name, height=None, width=None, loc=(0, 0, 0), rz=0.0, ground=True):
    """Import a Sketchfab gltf, normalise its size, put base centre at loc. Returns root empty."""
    sc = bpy.context.scene
    f = glob.glob(f'{A}/{name}/**/*.gltf', recursive=True)[0]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    mn, mx = bbox(new)
    s = 1.0
    if height:
        s = height / (mx.z - mn.z)
    elif width:
        s = width / max(mx.x - mn.x, mx.y - mn.y)
    inner = bpy.data.objects.new(name + '_n', None)
    sc.collection.objects.link(inner)
    for o in new:
        if o.parent == root:
            o.parent = inner
    inner.parent = root
    inner.scale = (s, s, s)
    inner.location = (-(mn.x + mx.x) / 2 * s, -(mn.y + mx.y) / 2 * s, -(mn.z if ground else (mn.z + mx.z) / 2) * s)
    root.location = loc
    root.rotation_euler = (0, 0, rz)
    root['meshes'] = [o.name for o in new if o.type == 'MESH']
    bpy.context.view_layer.update()
    return root


def meshes(root):
    return [bpy.data.objects[n] for n in root['meshes']]


def tint(root, fn):
    """fn(principled_node, material) for every material of a root."""
    seen = set()
    for o in meshes(root):
        for m in o.data.materials:
            if m and m.name not in seen and m.use_nodes:
                seen.add(m.name)
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        fn(n, m)


def mat_override(root, mat):
    for o in meshes(root):
        o.data.materials.clear()
        o.data.materials.append(mat)


# ---------------------------------------------------------------- materials
def m_emit(name, col, strength=5.0):
    m, N, L = nodes_mat(name)
    N.clear()
    o = N.new('ShaderNodeOutputMaterial')
    e = N.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*col, 1)
    e.inputs[1].default_value = strength
    L.new(e.outputs[0], o.inputs[0])
    return m


def m_pbr(name, col, rough=0.5, metal=0.0, emit=None, es=0.0):
    m, N, L = nodes_mat(name)
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = es
    return m


def m_gold(name='gold', rough=0.28, col=(1.0, 0.70, 0.28)):
    return m_pbr(name, col, rough, 1.0)


def m_stone(name='stone', col=(0.42, 0.36, 0.30), scale=6.0, bump=0.6):
    m, N, L = nodes_mat(name)
    b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.85
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 12
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (col[0] * 0.6, col[1] * 0.6, col[2] * 0.6, 1)
    ramp.color_ramp.elements[1].color = (*col, 1)
    L.new(nz.outputs['Fac'], ramp.inputs[0])
    L.new(ramp.outputs[0], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = scale * 8; nz2.inputs['Detail'].default_value = 8
    L.new(tc.outputs['Object'], nz2.inputs['Vector'])
    L.new(nz2.outputs['Fac'], bp.inputs['Height'])
    L.new(bp.outputs[0], b.inputs['Normal'])
    return m


def frame_driver(sock, expr):
    d = sock.driver_add('default_value').driver
    d.expression = expr
    return d


# ---------------------------------------------------------------- world / light
def world_grad(top, hor, bottom=None, strength=1.0, sun_glow=None, sun_dir=(0, 1, 0.2)):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    N.clear()
    out = N.new('ShaderNodeOutputWorld')
    bg = N.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    bottom = bottom or tuple(c * 0.5 for c in hor)
    cr.elements[0].position = 0.45; cr.elements[0].color = (*bottom, 1)
    cr.elements[1].position = 0.75; cr.elements[1].color = (*top, 1)
    e = cr.elements.new(0.52); e.color = (*hor, 1)
    # generated z in [0,1] for world: map normal z
    mp = N.new('ShaderNodeMapRange')
    mp.inputs['From Min'].default_value = -1; mp.inputs['From Max'].default_value = 1
    L.new(N.new('ShaderNodeSeparateXYZ').outputs[0], mp.inputs[0]) if False else None
    sep2 = N.new('ShaderNodeSeparateXYZ')
    nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'
    L.new(tc.outputs['Generated'], nrm.inputs[0])
    L.new(nrm.outputs[0], sep2.inputs[0])
    L.new(sep2.outputs['Z'], mp.inputs['Value'])
    L.new(mp.outputs['Result'], ramp.inputs[0])
    col = ramp.outputs[0]
    if sun_glow:
        dv = Vector(sun_dir).normalized()
        dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = dv
        L.new(nrm.outputs[0], dot.inputs[0])
        pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = sun_glow[1]
        cl = N.new('ShaderNodeMath'); cl.operation = 'MAXIMUM'; cl.inputs[1].default_value = 0
        L.new(dot.outputs['Value'], cl.inputs[0]); L.new(cl.outputs[0], pw.inputs[0])
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'ADD'
        a = [s for s in mix.inputs if s.type == 'RGBA']
        L.new(pw.outputs[0], mix.inputs[0])
        L.new(col, a[0]); a[1].default_value = (*sun_glow[0], 1)
        col = [s for s in mix.outputs if s.type == 'RGBA'][0]
    L.new(col, bg.inputs[0])
    L.new(bg.outputs[0], out.inputs['Surface'])
    return w


def world_hdri(path='/home/user/assets/hdri/sky2k.hdr', strength=1.0, rot=0.0, tint=None, cam_strength=None):
    if not path.startswith('/'):
        path = f'/home/user/assets/hdri/{path}.hdr'
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(path)
    mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = rot
    tc = N.new('ShaderNodeTexCoord')
    L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], env.inputs[0])
    col = env.outputs[0]
    if tint:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        a = [s for s in mx.inputs if s.type == 'RGBA']
        mx.inputs[0].default_value = 1.0
        L.new(col, a[0]); a[1].default_value = (*tint, 1)
        col = [s for s in mx.outputs if s.type == 'RGBA'][0]
    mp.inputs['Rotation'].default_value[2] = math.radians(rot)
    L.new(col, N['Background'].inputs[0])
    N['Background'].inputs[1].default_value = strength
    if cam_strength is not None:
        bg2 = N.new('ShaderNodeBackground'); L.new(env.outputs[0], bg2.inputs[0]); bg2.inputs[1].default_value = cam_strength
        lp = N.new('ShaderNodeLightPath'); ms = N.new('ShaderNodeMixShader')
        L.new(lp.outputs['Is Camera Ray'], ms.inputs[0])
        L.new(N['Background'].outputs[0], ms.inputs[1]); L.new(bg2.outputs[0], ms.inputs[2])
        L.new(ms.outputs[0], N['World Output'].inputs[0])
    return w


def haze(density=0.01, col=(0.8, 0.85, 1.0), aniso=0.3, size=200, loc=(0, 0, 0), emit=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    c = bpy.context.object; c.name = 'haze'; c.scale = (size, size, size * 0.5)
    m, N, L = nodes_mat('haze')
    N.remove(N['Principled BSDF'])
    v = N.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value = density
    v.inputs['Color'].default_value = (*col, 1)
    v.inputs['Anisotropy'].default_value = aniso
    if emit:
        v.inputs['Emission Color'].default_value = (*emit[0], 1)
        v.inputs['Emission Strength'].default_value = emit[1]
    L.new(v.outputs[0], N['Material Output'].inputs['Volume'])
    c.data.materials.append(m)
    c.visible_shadow = False
    return c


def sun(rot=(50, 0, 30), energy=4.0, col=(1, 0.95, 0.85), angle=2.0):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = energy; l.color = col; l.angle = math.radians(angle)
    o = bpy.data.objects.new('sun', l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def light(kind='AREA', loc=(0, 0, 3), target=(0, 0, 0), energy=500, col=(1, 1, 1), size=2.0):
    l = bpy.data.lights.new(kind, kind); l.energy = energy; l.color = col
    if kind == 'AREA':
        l.size = size
    elif kind in ('POINT', 'SPOT'):
        l.shadow_soft_size = size
    o = bpy.data.objects.new(kind, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    look(o, target)
    return o


def look(o, target):
    d = Vector(target) - Vector(o.location)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


# ---------------------------------------------------------------- camera
def camera(lens=35, fstop=None, focus=None, sensor=36):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.sensor_width = sensor; c.sensor_fit = 'HORIZONTAL'
    c.clip_start = 0.05; c.clip_end = 5000
    o = bpy.data.objects.new('cam', c); sc.collection.objects.link(o); sc.camera = o
    if fstop:
        c.dof.use_dof = True; c.dof.aperture_fstop = fstop
        if isinstance(focus, (int, float)):
            c.dof.focus_distance = focus
        elif focus is not None:
            c.dof.focus_object = focus
    return o


def tgt(loc):
    e = bpy.data.objects.new('tgt', None); bpy.context.scene.collection.objects.link(e); e.location = loc
    return e


def track(o, target):
    t = o.constraints.new('TRACK_TO'); t.target = target; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'
    return t


def key(o, path, frames_vals, interp='BEZIER', ease='AUTO'):
    for f, v in frames_vals:
        setattr(o, path, v)
        o.keyframe_insert(path, frame=f)
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == path:
                for k in fc.keyframe_points:
                    k.interpolation = interp
                    k.easing = ease


def shake(o, amp=0.02, freq=2.0, seed=0, rot_amp=0.0):
    """Noise modifier handheld shake on location (and rotation)."""
    if not o.animation_data or not o.animation_data.action:
        o.keyframe_insert('location', frame=1)
    if rot_amp:
        o.keyframe_insert('rotation_euler', frame=1)
    for fc in o.animation_data.action.fcurves:
        a = amp if fc.data_path == 'location' else rot_amp if fc.data_path == 'rotation_euler' else 0
        if a:
            n = fc.modifiers.new('NOISE'); n.scale = 30 / freq; n.strength = a * 2; n.phase = seed * 7 + fc.array_index * 13


# ---------------------------------------------------------------- fx
def cloud_card(name, loc, size=(40, 20), rot=(90, 0, 0), col=(1, 1, 1), density=1.0, scale=1.6, seed=0.0,
               emit=0.0, drift=(0, 0, 0), soft=0.35):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    p = bpy.context.object; p.name = name; p.scale = (size[0], size[1], 1)
    p.rotation_euler = [math.radians(a) for a in rot]
    m, N, L = nodes_mat(name)
    N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    L.new(tc.outputs['Generated'], mp.inputs[0])
    mp.inputs['Location'].default_value = (seed, seed * 1.7, 0)
    if any(drift):
        for i in range(3):
            if drift[i]:
                fc = mp.inputs['Location'].driver_add('default_value', i)
                fc.driver.expression = f'{seed * (1.7 if i else 1):.3f}+frame*{drift[i]}'
    nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '3D'
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = 0.62
    L.new(mp.outputs[0], nz.inputs['Vector'])
    # radial falloff so edges vanish
    grad = N.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'
    mp2 = N.new('ShaderNodeMapping'); mp2.inputs['Location'].default_value = (0.5, 0.5, 0)
    mp2.vector_type = 'TEXTURE'
    L.new(tc.outputs['Generated'], mp2.inputs[0])
    L.new(mp2.outputs[0], grad.inputs[0])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    L.new(nz.outputs['Fac'], mul.inputs[0]); L.new(grad.outputs['Fac'], mul.inputs[1])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.18; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.18 + soft; ramp.color_ramp.elements[1].color = (density, density, density, 1)
    L.new(mul.outputs[0], ramp.inputs[0])
    tr = N.new('ShaderNodeBsdfTransparent')
    pr = N.new('ShaderNodeBsdfDiffuse'); pr.inputs[0].default_value = (*col, 1)
    tl = N.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = (*col, 1)
    ad = N.new('ShaderNodeAddShader')
    L.new(pr.outputs[0], ad.inputs[0]); L.new(tl.outputs[0], ad.inputs[1])
    sh = ad.outputs[0]
    if emit:
        em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = emit
        ad2 = N.new('ShaderNodeAddShader'); L.new(sh, ad2.inputs[0]); L.new(em.outputs[0], ad2.inputs[1]); sh = ad2.outputs[0]
    mx = N.new('ShaderNodeMixShader')
    L.new(ramp.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(sh, mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    p.data.materials.append(m)
    p.visible_shadow = False
    return p


def cloud_sea(z=0, n=14, spread=120, depth=(10, 220), col=(1, 1, 1), seed=1, card=(60, 25), emit=0.0, drift=0.0004):
    random.seed(seed)
    cs = []
    for i in range(n):
        y = random.uniform(*depth)
        x = random.uniform(-spread, spread) * (y / depth[1] + 0.3)
        s = random.uniform(0.7, 1.4) * (1 + y / depth[1])
        cs.append(cloud_card(f'cl{i}', (x, y, z + random.uniform(-2, 3)), (card[0] * s, card[1] * s), (90, 0, random.uniform(-8, 8)),
                             col, 1.0, random.uniform(1.2, 2.2), random.uniform(0, 50), emit, (drift, 0, 0)))
    return cs


def fire_card(loc, size=(3, 5), rot=(90, 0, 0), strength=12, seed=0, speed=0.02, name='fire'):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    p = bpy.context.object; p.name = name; p.scale = (size[0], size[1], 1)
    p.rotation_euler = [math.radians(a) for a in rot]
    m, N, L = nodes_mat(name)
    N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    L.new(tc.outputs['Generated'], mp.inputs[0])
    fc = mp.inputs['Location'].driver_add('default_value', 1)
    fc.driver.expression = f'{seed}-frame*{speed}'
    mp.inputs['Scale'].default_value = (2.0, 1.0, 1.0)
    nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 4.0; nz.inputs['Detail'].default_value = 8; nz.inputs['Distortion'].default_value = 0.6
    fw = nz.inputs['W'].driver_add('default_value'); fw.driver.expression = f'frame*0.04+{seed}'
    L.new(mp.outputs[0], nz.inputs['Vector'])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    # vertical falloff: 1 at bottom -> 0 at top ; horizontal taper
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L.new(sep.outputs['Y'], inv.inputs[1])
    cx = N.new('ShaderNodeMath'); cx.operation = 'SUBTRACT'; cx.inputs[1].default_value = 0.5
    L.new(sep.outputs['X'], cx.inputs[0])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(cx.outputs[0], ab.inputs[0])
    hx = N.new('ShaderNodeMath'); hx.operation = 'SUBTRACT'; hx.inputs[0].default_value = 0.5; L.new(ab.outputs[0], hx.inputs[1])
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(inv.outputs[0], m1.inputs[0]); L.new(hx.outputs[0], m1.inputs[1])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 3.2
    L.new(m1.outputs[0], m2.inputs[0])
    m3 = N.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L.new(m2.outputs[0], m3.inputs[0]); L.new(nz.outputs['Fac'], m3.inputs[1])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.22; cr.elements[0].color = (0, 0, 0, 1)
    cr.elements[1].position = 0.75; cr.elements[1].color = (1.0, 0.85, 0.5, 1)
    e = cr.elements.new(0.32); e.color = (0.6, 0.06, 0.0, 1)
    e = cr.elements.new(0.48); e.color = (1.0, 0.35, 0.03, 1)
    L.new(m3.outputs[0], ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = strength
    L.new(ramp.outputs[0], em.inputs[0])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.25
    L.new(m3.outputs[0], gt.inputs[0])
    sm = N.new('ShaderNodeMapRange'); sm.inputs['From Min'].default_value = 0.2; sm.inputs['From Max'].default_value = 0.36
    L.new(m3.outputs[0], sm.inputs['Value'])
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader')
    L.new(sm.outputs['Result'], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    p.data.materials.append(m)
    p.visible_shadow = False
    return p


def smoke_card(loc, size=(20, 20), rot=(90, 0, 0), col=(0.08, 0.06, 0.06), seed=0, speed=0.003, dens=0.85, name='smoke'):
    return cloud_card(name, loc, size, rot, col, dens, 1.4, seed, 0.0, (speed * 0.3, -speed, 0), 0.45)


def particles(emitter, count, life, frames, size, mat, vel=(0, 0, 1), rand_vel=0.5, gravity=0.0, seed=0, shape='ICO'):
    """Particle system on emitter mesh rendering small instanced objects."""
    if shape == 'ICO':
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=(0, -9999, 0))
    else:
        bpy.ops.mesh.primitive_plane_add(size=2, location=(0, -9999, 0))
    inst = bpy.context.object; inst.name = 'pinst'; inst.data.materials.append(mat)
    inst.hide_render = False
    ps = emitter.modifiers.new('ps', 'PARTICLE_SYSTEM').particle_system
    s = ps.settings
    s.count = count; s.frame_start = frames[0]; s.frame_end = frames[1]; s.lifetime = life; s.lifetime_random = 0.4
    s.emit_from = 'FACE'; s.normal_factor = vel if isinstance(vel, (int, float)) else 0
    if not isinstance(vel, (int, float)):
        s.object_align_factor = vel
    s.factor_random = rand_vel
    s.effector_weights.gravity = gravity
    s.render_type = 'OBJECT'; s.instance_object = inst
    s.particle_size = size; s.size_random = 0.6
    s.use_rotation_instance = False
    ps.seed = seed
    s.show_unborn = False; s.use_dead = False
    emitter.show_instancer_for_render = False
    return ps


# ---------------------------------------------------------------- compositor
def comp(glare=0.6, glare_thr=0.9, vignette=0.35, grain=0.0, lens=0.0, size=7, mist=None):
    sc = bpy.context.scene
    sc.use_nodes = True
    N, L = sc.node_tree.nodes, sc.node_tree.links
    N.clear()
    rl = N.new('CompositorNodeRLayers'); out = N.new('CompositorNodeComposite')
    cur = rl.outputs['Image']
    if mist:
        vl = sc.view_layers[0]; vl.use_pass_mist = True; vl.use_pass_z = True
        w = sc.world; w.mist_settings.start = mist[0]; w.mist_settings.depth = mist[1]; w.mist_settings.falloff = 'QUADRATIC'
        rl = N.new('CompositorNodeRLayers')
        mm = N.new('CompositorNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = mist[3]
        L.new(rl.outputs['Mist'], mm.inputs[0])
        lt = N.new('CompositorNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 4000
        L.new(rl.outputs['Depth'], lt.inputs[0])
        mm2 = N.new('CompositorNodeMath'); mm2.operation = 'MULTIPLY'
        L.new(mm.outputs[0], mm2.inputs[0]); L.new(lt.outputs[0], mm2.inputs[1])
        mx = N.new('CompositorNodeMixRGB'); mx.blend_type = 'MIX'
        L.new(mm2.outputs[0], mx.inputs[0]); L.new(cur, mx.inputs[1]); mx.inputs[2].default_value = (*mist[2], 1)
        cur = mx.outputs[0]
    if glare:
        g = N.new('CompositorNodeGlare'); g.glare_type = 'FOG_GLOW'; g.quality = 'MEDIUM'; g.size = size
        g.threshold = glare_thr; g.mix = -1 + glare
        L.new(cur, g.inputs[0]); cur = g.outputs[0]
    if lens:
        ld = N.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = lens
        L.new(cur, ld.inputs[0]); cur = ld.outputs[0]
    if vignette:
        em = N.new('CompositorNodeEllipseMask'); em.width = 0.95; em.height = 0.82
        bl = N.new('CompositorNodeBlur'); bl.size_x = 300; bl.size_y = 300; bl.filter_type = 'GAUSS'
        L.new(em.outputs[0], bl.inputs[0])
        mr = N.new('CompositorNodeMapRange')
        mr.inputs['To Min'].default_value = 1 - vignette
        L.new(bl.outputs[0], mr.inputs[0])
        mu = N.new('CompositorNodeMixRGB'); mu.blend_type = 'MULTIPLY'
        L.new(mr.outputs[0], mu.inputs[0])
        L.new(cur, mu.inputs[1]); mu.inputs[2].default_value = (0, 0, 0, 1)
        # multiply by vignette value: use math via mix: fac=1-mask
        mu2 = N.new('CompositorNodeMixRGB'); mu2.blend_type = 'MULTIPLY'; mu2.inputs[0].default_value = 1
        L.new(cur, mu2.inputs[1]); L.new(mr.outputs[0], mu2.inputs[2])
        N.remove(mu)
        cur = mu2.outputs[0]
    L.new(cur, out.inputs[0])


# ---------------------------------------------------------------- render
def out_video(path, f0, f1):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'
    sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'HIGH'
    sc.render.ffmpeg.ffmpeg_preset = 'GOOD'
    sc.render.filepath = path


def out_frames(path, f0, f1):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 93
    sc.render.filepath = path


def still(path, frame=1):
    sc = bpy.context.scene
    sc.frame_set(frame)
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 92
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def pushpak(scale=1.0, loc=(0, 0, 0), rz=0.0):
    """Our detailed procedural Pushpak (round jali dome, gold lotus petals). Height ~ 6.4*scale."""
    os.environ.setdefault('DOME4', '0')
    import sys
    if '/home/user/reel44/bl' not in sys.path:
        sys.path.insert(0, '/home/user/reel44/bl')
    import pushpak as P
    root = P.build()
    root.scale = (scale, scale, scale)
    root.location = loc
    root.rotation_euler = (0, 0, rz)
    # core glow inside dome
    p = bpy.data.lights.new('core', 'POINT'); p.energy = 250 * scale * scale; p.color = (1, 0.5, 0.15); p.shadow_soft_size = 0.8 * scale
    po = bpy.data.objects.new('core', p); bpy.context.scene.collection.objects.link(po)
    po.parent = root; po.location = (0, 0, 1.6)
    return root


def vol_clouds(loc=(0, 0, 0), size=(400, 400, 30), density=1.2, scale=0.02, col=(1, 1, 1), cover=0.48, seed=0.0,
               drift=(0, 0, 0), name='vclouds', detail=6):
    """Volumetric cloud slab: noise density thresholded, fading to top/bottom (puffy tops)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    c = bpy.context.object; c.name = name; c.scale = size
    m, N, L = nodes_mat(name)
    N.remove(N['Principled BSDF'])
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed, seed * 0.7, 0)
    if any(drift):
        for i in range(3):
            if drift[i]:
                fc = mp.inputs['Location'].driver_add('default_value', i)
                fc.driver.expression = f'{seed * (0.7 if i else 1):.3f}+frame*{drift[i]}'
    L.new(tc.outputs['Object'], mp.inputs[0])
    # object coords -> world-ish scale
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = (size[0] * scale, size[1] * scale, size[2] * scale)
    L.new(mp.outputs[0], sc.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = detail; nz.inputs['Roughness'].default_value = 0.55
    L.new(sc.outputs[0], nz.inputs['Vector'])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    # height profile: z in [-0.5,0.5] -> bell, flatter bottom
    hp = N.new('ShaderNodeMapRange'); hp.inputs['From Min'].default_value = -0.5; hp.inputs['From Max'].default_value = 0.5
    L.new(sep.outputs['Z'], hp.inputs['Value'])
    fl = N.new('ShaderNodeFloatCurve')
    cv = fl.mapping.curves[0]
    cv.points[0].location = (0, 0); cv.points[1].location = (1, 0)
    cv.points.new(0.12, 1.0); cv.points.new(0.45, 0.75)
    fl.mapping.update()
    L.new(hp.outputs['Result'], fl.inputs['Value'])
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    L.new(nz.outputs['Fac'], mu.inputs[0]); L.new(fl.outputs[0], mu.inputs[1])
    th = N.new('ShaderNodeMapRange'); th.inputs['From Min'].default_value = cover; th.inputs['From Max'].default_value = cover + 0.12
    th.inputs['To Max'].default_value = density
    L.new(mu.outputs[0], th.inputs['Value'])
    v = N.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (*col, 1); v.inputs['Anisotropy'].default_value = 0.35
    L.new(th.outputs['Result'], v.inputs['Density'])
    L.new(v.outputs[0], N['Material Output'].inputs['Volume'])
    c.data.materials.append(m)
    return c


def cloud_floor(z=-16, size=1600, res=360, amp=14.0, cell=38.0, col=(1.0, 0.96, 0.92), trans=0.45, name='cloudsea', seed=0):
    """solid billowy cloud-sea surface: grid displaced by inverted voronoi (puffs) + clouds noise; diffuse+translucent"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=size, location=(0, 0, z))
    o = bpy.context.active_object; o.name = name
    tv = bpy.data.textures.new(name + '_vor', 'VORONOI'); tv.noise_scale = cell; tv.distance_metric = 'DISTANCE_SQUARED'
    tv.weight_1 = 1.0; tv.contrast = 1.0; tv.noise_intensity = 1.0
    d1 = o.modifiers.new('puff', 'DISPLACE'); d1.texture = tv; d1.strength = -amp; d1.mid_level = 0.9; d1.texture_coords = 'GLOBAL'
    tc = bpy.data.textures.new(name + '_cl', 'CLOUDS'); tc.noise_scale = cell * 0.35; tc.noise_depth = 4
    d2 = o.modifiers.new('det', 'DISPLACE'); d2.texture = tc; d2.strength = amp * 0.45; d2.texture_coords = 'GLOBAL'
    tv2 = bpy.data.textures.new(name + '_vor2', 'VORONOI'); tv2.noise_scale = cell * 0.33; tv2.distance_metric = 'DISTANCE_SQUARED'
    d4 = o.modifiers.new('puff2', 'DISPLACE'); d4.texture = tv2; d4.strength = -amp * 0.35; d4.mid_level = 0.9; d4.texture_coords = 'GLOBAL'
    tb = bpy.data.textures.new(name + '_big', 'CLOUDS'); tb.noise_scale = cell * 4; tb.noise_depth = 2
    d3 = o.modifiers.new('big', 'DISPLACE'); d3.texture = tb; d3.strength = amp * 1.6; d3.texture_coords = 'GLOBAL'
    for p in o.data.polygons: p.use_smooth = True
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial')
    if True:
        df = N.new('ShaderNodeBsdfPrincipled'); df.inputs['Base Color'].default_value = (*col, 1); df.inputs['Roughness'].default_value = 1.0
        df.inputs['Subsurface Weight'].default_value = 1.0; df.inputs['Subsurface Radius'].default_value = (1.0, 0.85, 0.7)
        df.inputs['Subsurface Scale'].default_value = 3.0; df.inputs['Specular IOR Level'].default_value = 0.0
        df.subsurface_method = 'BURLEY'
    else:
        df = N.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (*col, 1); df.inputs['Roughness'].default_value = 1.0
    tcn = N.new('ShaderNodeTexCoord'); bn = N.new('ShaderNodeTexNoise'); bn.inputs['Scale'].default_value = 0.35; bn.inputs['Detail'].default_value = 8; bn.inputs['Roughness'].default_value = 0.7
    L.new(tcn.outputs['Object'], bn.inputs['Vector'])
    bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = 0.9; bu.inputs['Distance'].default_value = 1.5
    L.new(bn.outputs['Fac'], bu.inputs['Height']); L.new(bu.outputs['Normal'], df.inputs['Normal'])
    tr = N.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (col[0], col[1] * 0.9, col[2] * 0.8, 1)
    mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = trans
    L.new(df.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    # soft volume skin for fluff
    L.new(mx.outputs[0], out.inputs['Surface'])
    o.data.materials.append(m)
    o.visible_shadow = True
    return o


