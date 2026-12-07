"""reel44 v6 realistic shots.  blender -b -P shots.py -- S04 still|anim [res] [samples] [step]"""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, '/home/user/reel44/v6/real')
import rk

OFF = 1.0
T = {  # global seconds (VO + 1.0 s pre-roll)
    'S01': (0.00, 2.15), 'S02': (2.15, 4.30), 'S03': (4.30, 9.35), 'S04': (9.35, 11.10), 'S05': (11.10, 15.90),
    'S06': (15.90, 21.60), 'S07': (21.60, 23.45), 'S08': (23.45, 27.60), 'S09': (27.60, 31.90), 'S10': (31.90, 37.60),
    'S11': (37.60, 39.40), 'S12': (39.40, 43.00), 'S13': (43.00, 46.95), 'S14': (46.95, 50.10), 'S15': (50.10, 52.45),
    'S16': (52.45, 56.90), 'S17': (56.90, 62.90), 'S18': (62.90, 65.70), 'S19': (65.70, 69.55), 'S20': (69.55, 72.05),
    'S21': (72.05, 76.55), 'S22': (76.55, 80.85), 'S23': (80.85, 85.80), 'S24': (85.80, 89.25), 'S25': (89.25, 91.85),
    'S26': (91.85, 98.45), 'S27': (98.45, 99.65), 'S28': (99.65, 102.90), 'S29': (102.90, 110.00),
}


def nf(sid):
    a, b = T[sid[:3]]
    return round(b * 30) - round(a * 30)


R = math.radians


def diya_flame(loc, s=1.0, light=80, seed=0):
    """small oil-lamp flame: emissive teardrop + flickering point light."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012 * s, location=loc, segments=16, ring_count=8)
    f = bpy.context.object; f.scale = (1, 1, 2.6)
    f.location.z += 0.02 * s
    f.data.materials.append(rk.m_emit('flame', (1.0, 0.62, 0.22), 40))
    l = rk.light('POINT', (loc[0], loc[1], loc[2] + 0.05 * s), loc, light, (1, 0.55, 0.2), 0.02 * s)
    d = l.data.driver_add('energy').driver
    d.expression = f'{light}*(0.85+0.09*sin(frame*0.9+{seed})+0.06*sin(frame*2.3+{seed}))'
    return f, l


def stone_relief(loc, scale=0.5, rz=0.0):
    pp = rk.pushpak(scale, loc, rz)
    st = rk.m_stone('relief', (0.5, 0.42, 0.33), 14, 0.4)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent and (o.parent == pp or o.parent.parent == pp):
            o.data.materials.clear(); o.data.materials.append(st)
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith('core'):
            o.data.energy = 0
    pp.scale = (scale, scale * 0.22, scale)
    return pp


def ground(size=400, mat=None, z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    g = bpy.context.object
    if mat:
        g.data.materials.append(mat)
    return g


def logs_pyre(loc, n=14):
    m = rk.m_pbr('charlog', (0.05, 0.035, 0.025), 0.9, 0, (1, 0.25, 0.04), 1.5)
    random.seed(5)
    for i in range(n):
        lay = i // 4
        bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=3.2, vertices=10,
                                            location=(loc[0] + random.uniform(-.2, .2), loc[1] + random.uniform(-.2, .2), loc[2] + 0.15 + lay * 0.24))
        c = bpy.context.object
        c.rotation_euler = (R(90), 0, R((lay % 2) * 90 + random.uniform(-8, 8)))
        c.location.x += ((i % 4) - 1.5) * 0.3 * (lay % 2 == 0)
        c.location.y += ((i % 4) - 1.5) * 0.3 * (lay % 2 == 1)
        c.data.materials.append(m)


def embers(loc, size=(20, 20), count=400, frames=(-60, 200), life=90, speed=2.0, col=(1, 0.45, 0.1), psize=0.03, seed=1):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    e = bpy.context.object; e.scale = (size[0], size[1], 1); e.name = 'emb'
    rk.particles(e, count, life, frames, psize, rk.m_emit('ember', col, 30), speed, 0.7, -0.05, seed)
    ps = e.particle_systems[0].settings
    ps.brownian_factor = 0.4
    return e


def sky_night_fire():
    return rk.world_grad((0.03, 0.01, 0.02), (0.55, 0.12, 0.03), (0.08, 0.02, 0.01), 1.0, ((1.2, 0.3, 0.05), 6), (0, 1, 0.05))


def terrain_snow(km):
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 150, -1.2))
    g = bpy.context.object; g.name = 'terrain'
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=150); bpy.ops.object.mode_set(mode='OBJECT')
    t1 = bpy.data.textures.new('tt', 'CLOUDS'); t1.noise_scale = 9; t1.noise_depth = 5
    d = g.modifiers.new('d', 'DISPLACE'); d.texture = t1; d.strength = 3.0; d.texture_coords = 'GLOBAL'; d.mid_level = 0.7
    for p in g.data.polygons:
        p.use_smooth = True
    mt, N, L = rk.nodes_mat('snowfield')
    b = N['Principled BSDF']
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 12; nz.inputs['Roughness'].default_value = 0.65
    rp = N.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position = 0.38; rp.color_ramp.elements[0].color = (0.42, 0.46, 0.56, 1)
    rp.color_ramp.elements[1].position = 0.62; rp.color_ramp.elements[1].color = (0.9, 0.93, 1.0, 1)
    L.new(nz.outputs['Fac'], rp.inputs[0]); L.new(rp.outputs[0], b.inputs['Base Color'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 3.0; n2.inputs['Detail'].default_value = 8
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.9
    L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.55
    g.data.materials.append(mt)
    return g


def kailash(loc=(0, 0, 0), h=60, r=40, seed=2, snow=0.78):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=r, depth=h, location=(loc[0], loc[1], loc[2] + h / 2))
    m = bpy.context.object; m.name = 'kailash'
    m.rotation_euler.z = R(12)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=90); bpy.ops.object.mode_set(mode='OBJECT')
    # round the pyramid slightly (Kailash is a snow-capped rounded pyramid)
    for v in m.data.vertices:
        z = v.co.z / h + 0.5
        k = 1.0 + 0.12 * math.sin(z * math.pi)
        v.co.x *= k; v.co.y *= k
    t1 = bpy.data.textures.new('kt', 'CLOUDS'); t1.noise_scale = h * 0.25; t1.noise_depth = 4
    d = m.modifiers.new('d', 'DISPLACE'); d.texture = t1; d.strength = h * 0.07; d.texture_coords = 'GLOBAL'
    t2 = bpy.data.textures.new('kt2', 'CLOUDS'); t2.noise_scale = h * 0.04; t2.noise_depth = 4
    d2 = m.modifiers.new('d2', 'DISPLACE'); d2.texture = t2; d2.strength = h * 0.012; d2.texture_coords = 'GLOBAL'
    for p in m.data.polygons:
        p.use_smooth = True
    mt, N, L = rk.nodes_mat('snowrock')
    b = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sep.inputs[0])
    tc = N.new('ShaderNodeTexCoord'); sepo = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sepo.inputs[0])
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6, 6, 40)
    L.new(tc.outputs['Generated'], mp.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 10
    L.new(mp.outputs[0], nz.inputs['Vector'])
    # f = 0.55*nz + 0.6*height + 0.5*normalZ
    def mul(a, k):
        n = N.new('ShaderNodeMath'); n.operation = 'MULTIPLY'; n.inputs[1].default_value = k; L.new(a, n.inputs[0]); return n.outputs[0]
    def add(a, b2):
        n = N.new('ShaderNodeMath'); n.operation = 'ADD'; L.new(a, n.inputs[0]); L.new(b2, n.inputs[1]); return n.outputs[0]
    f = add(add(mul(nz.outputs['Fac'], 0.55), mul(sepo.outputs['Z'], 0.6)), mul(sep.outputs['Z'], 0.5))
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = snow; ramp.color_ramp.elements[0].color = (0.07, 0.065, 0.065, 1)
    ramp.color_ramp.elements[1].position = snow + 0.08; ramp.color_ramp.elements[1].color = (0.92, 0.95, 1.0, 1)
    L.new(f, ramp.inputs[0])
    L.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.65
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.4
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    m.data.materials.append(mt)
    return m


# ===================================================================== shots
def S01(sh):
    sc = bpy.context.scene
    wall = rk.m_stone('wall', (0.36, 0.30, 0.24), 3, 0.8)
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0.5, 2), rotation=(R(90), 0, 0))
    bpy.context.object.data.materials.append(wall)
    ground(30, rk.m_stone('floor', (0.25, 0.2, 0.16), 2, 0.5))
    stone_relief((0, 0.45, 1.25), 0.32)
    # niche shelf + diya
    d = rk.imp('diya', height=0.09, loc=(0.55, -0.55, 0.0))
    diya_flame((0.55, -0.55, 0.085), 1.0, 60, 1)
    sun = rk.light('AREA', (-4, -6, 6), (0, 0, 1.5), 10, (0.4, 0.5, 0.8), 6)
    rk.light('AREA', (0.9, -0.6, 0.15), (0, 0.45, 1.2), 25, (1, 0.6, 0.3), 0.3)
    rk.light('SPOT', (-1.5, -1.2, 0.3), (0, 0.45, 1.3), 300, (1, 0.55, 0.25), 0.2).data.spot_size = R(40)
    rk.world_grad((0, 0, 0), (0.005, 0.004, 0.004), (0, 0, 0), 1.0)
    cam = rk.camera(40, 2.0, None)
    t = rk.tgt((0.1, 0.4, 1.2)); rk.track(cam, t)
    cam.data.dof.focus_object = t
    rk.key(cam, 'location', [(1, Vector((1.4, -2.0, 0.45))), (sh, Vector((0.7, -2.2, 0.9)))])
    rk.key(t, 'location', [(1, Vector((0.55, -0.4, 0.2))), (sh, Vector((0.0, 0.45, 1.3)))])
    rk.comp(0.8, 0.8, 0.45)


def S02(sh):
    sky_night_fire()
    ground(1200, rk.m_pbr('ash', (0.03, 0.025, 0.022), 0.95))
    t1 = rk.imp('hindu_temple', height=22, loc=(-18, 70, 0), rz=R(20))
    t2 = rk.imp('temples', height=30, loc=(22, 110, 0), rz=R(-15))
    t3 = rk.imp('temple_kit', height=14, loc=(4, 55, 0), rz=R(5))
    for root in (t1, t2, t3):
        rk.tint(root, lambda b, m: (b.inputs['Base Color'].links and None))
    random.seed(3)
    for i in range(16):
        x = random.uniform(-45, 45); y = random.uniform(40, 130)
        s = random.uniform(5, 12)
        rk.fire_card((x, y, s * 0.45), (s * 0.8, s), (90, 0, 0), 14, i * 3.1, 0.02, f'f{i}')
    for i in range(8):
        rk.smoke_card((random.uniform(-50, 50), random.uniform(60, 160), random.uniform(20, 45)), (60, 40), (90, 0, 0),
                      (0.06, 0.04, 0.04), i * 5, 0.004, 0.9, f'sm{i}')
    logs_pyre((0, 8, 0))
    for i in range(5):
        rk.fire_card((random.uniform(-0.8, 0.8), 8 + random.uniform(-0.6, 0.6), 2.2), (2.6, 4.5), (90, 0, random.uniform(-20, 20)), 22, i * 1.7, 0.03, f'pf{i}')
    rk.light('POINT', (0, 7, 2.5), (0, 0, 0), 4000, (1, 0.4, 0.1), 1.5)
    rk.light('AREA', (0, 90, 30), (0, 0, 0), 300000, (1, 0.3, 0.06), 80)
    embers((0, 30, 1), (60, 60), 900, (-80, sh), 120, 3.0, psize=0.05)
    cam = rk.camera(24)
    rk.key(cam, 'location', [(1, Vector((-3, -14, 1.2))), (sh, Vector((-1.5, -10.5, 1.6)))])
    t = rk.tgt((0, 30, 6)); rk.track(cam, t)
    rk.comp(0.9, 1.2, 0.45, mist=(20, 200, (0.35, 0.08, 0.03), 0.6))


def S03(sh):
    sky_night_fire()
    random.seed(9)
    for i in range(10):
        rk.smoke_card((random.uniform(-40, 40), random.uniform(30, 80), random.uniform(0, 40)), (50, 35), (90, 0, random.uniform(-30, 30)),
                      (0.09, 0.05, 0.045), i * 4, 0.006, 0.92, f'sm{i}')
    embers((0, 20, -10), (60, 40), 700, (-80, sh), 140, 4.0, psize=0.05)
    pp = rk.pushpak(3.0, (6, 120, 70), R(30))
    gl = rk.light('POINT', (6, 112, 78), (0, 0, 0), 60000, (1, 0.75, 0.35), 4)
    rk.key(gl.data, 'energy', [(1, 5000), (int(sh * 0.6), 90000), (sh, 60000)])
    rk.light('AREA', (0, 40, -30), (6, 120, 70), 200000, (1, 0.3, 0.05), 60)
    cam = rk.camera(30)
    t = rk.tgt((0, 50, 5)); rk.track(cam, t)
    cam.location = (0, -10, 2)
    rk.key(t, 'location', [(1, Vector((0, 50, 2))), (int(sh * 0.7), Vector((5, 120, 72))), (sh, Vector((6, 120, 73)))])
    rk.comp(1.0, 1.0, 0.45)


def S04(sh):
    rk.world_hdri('kloppenheim_06_puresky', 0.8, 200, (1, 0.82, 0.62), 1.0)
    pp = rk.pushpak(2.0, (0, 0, 20), 0.3)
    rk.key(pp, 'rotation_euler', [(1, Vector((0, 0, 0.1))), (sh, Vector((0, 0, 0.5)))])
    rk.sun((84, 0, 195), 3.5, (1, 0.75, 0.48))
    rk.light('AREA', (-20, -25, 5), (0, 0, 22), 20000, (1, 0.75, 0.5), 15)
    cam = rk.camera(20, 5.6, 26)
    t = rk.tgt((0, 0, 24)); rk.track(cam, t)
    rk.key(cam, 'location', [(1, Vector((6, -20, 9))), (sh, Vector((4, -15, 12)))])
    rk.comp(0.7, 1.0, 0.3, mist=(40, 600, (1.0, 0.8, 0.62), 0.6))


def S05(sh):
    rk.world_grad((0, 0, 0), (0.02, 0.012, 0.006), (0, 0, 0), 1.0)
    ground(40, rk.m_stone('wfloor', (0.2, 0.15, 0.1), 2))
    monk = rk.imp('monk', height=1.25, loc=(0, 0.6, 0), rz=R(0))
    pp = rk.pushpak(0.07, (0.05, -0.15, 0.32), 0.0)
    # anvil
    bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.3, vertices=8, location=(0.05, -0.15, 0.15))
    bpy.context.object.data.materials.append(rk.m_stone('anvil', (0.35, 0.3, 0.25), 8, 0.6))
    # hammer
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.35, location=(0.32, -0.05, 0.62), rotation=(0, R(70), 0))
    h1 = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(size=0.08, location=(0.18, -0.05, 0.56))
    h2 = bpy.context.object; h2.scale = (0.7, 0.7, 1.3); h2.parent = h1; h2.matrix_parent_inverse = h1.matrix_world.inverted()
    gm = rk.m_gold('hgold')
    h1.data.materials.append(gm); h2.data.materials.append(gm)
    piv = rk.tgt((0.42, -0.05, 0.62)); h1.parent = piv; h1.matrix_parent_inverse = piv.matrix_world.inverted()
    beats = list(range(8, sh, 22))
    kv = []
    for b in beats:
        kv += [(b - 8, Vector((0, R(-35), 0))), (b, Vector((0, R(8), 0)))]
    rk.key(piv, 'rotation_euler', kv)
    # sparks at impacts
    bpy.ops.mesh.primitive_plane_add(size=0.12, location=(0.05, -0.15, 0.36))
    em = bpy.context.object
    ps = rk.particles(em, 0, 18, (1, sh), 0.004, rk.m_emit('spark', (1, 0.7, 0.25), 60), 2.5, 1.0, 1.0, 3)
    s = ps.settings; s.count = 60 * len(beats); s.frame_start = 1; s.frame_end = sh
    # forge light
    fl = rk.light('POINT', (0.1, -0.35, 0.45), (0, 0, 0), 60, (1, 0.5, 0.15), 0.1)
    fd = fl.data.driver_add('energy').driver; fd.expression = '60+25*sin(frame*1.1)+15*sin(frame*2.7)'
    rk.light('AREA', (-1.5, -1.0, 2.2), (0, 0.5, 0.8), 60, (1, 0.8, 0.6), 1.5)
    rk.light('AREA', (1.2, 1.8, 1.6), (0, 0.6, 0.9), 80, (0.5, 0.6, 1.0), 1.0)
    cam = rk.camera(50, 2.2, None)
    t = rk.tgt((0.05, -0.1, 0.4)); rk.track(cam, t); cam.data.dof.focus_object = t
    rk.key(cam, 'location', [(1, Vector((0.6, -1.4, 0.55))), (int(sh * 0.55), Vector((0.45, -1.2, 0.55))), (sh, Vector((0.9, -2.2, 1.0)))])
    rk.key(t, 'location', [(1, Vector((0.05, -0.15, 0.36))), (int(sh * 0.55), Vector((0.05, -0.15, 0.4))), (sh, Vector((0.0, 0.35, 0.8)))])
    rk.comp(0.9, 0.8, 0.45)


def S06(sh):
    rk.world_hdri('kloofendal_48d_partly_cloudy_puresky', 0.9, 120, (1, 0.92, 0.8), 1.0)
    pp = rk.pushpak(1.5, (0, 0, 0), R(-90))
    rk.sun((60, 0, 120), 4, (1, 0.9, 0.75))
    speed = 0.9  # m per frame
    rk.key(pp, 'location', [(1, Vector((0, 0, 0))), (sh, Vector((speed * sh, 0, 2)))], 'LINEAR')
    random.seed(4)
    for i in range(16):
        x = random.uniform(-20, speed * sh + 40)
        y = random.choice([-1, 1]) * random.uniform(6, 30)
        rk.cloud_card(f'w{i}', (x, y, random.uniform(-6, 6)), (random.uniform(10, 22), random.uniform(5, 9)), (90, 0, 0),
                      (1, 0.97, 0.93), 0.9, random.uniform(1.2, 2), random.uniform(0, 60))
    cam = rk.camera(28, 4, 12)
    rk.key(cam, 'location', [(1, Vector((-16, -17, 3.5))), (sh, Vector((speed * sh - 4, -15, 4.5)))], 'LINEAR')
    t = rk.tgt((0, 0, 1)); rk.track(cam, t)
    rk.key(t, 'location', [(1, Vector((0, 0, 1.2))), (sh, Vector((speed * sh, 0, 3.2)))], 'LINEAR')
    rk.shake(cam, 0.05, 1.5, 2)
    rk.comp(0.6, 1.0, 0.3)


def S07(sh):
    rk.world_hdri('kloppenheim_06_puresky', 0.6, 200, (1, 0.8, 0.55), 0.8)
    b = rk.imp('brahma', height=3.2, loc=(-1.6, 3, 0), rz=R(20))
    k = rk.imp('kuber', height=1.9, loc=(2.0, 1.5, 0), rz=R(-25))
    pp = rk.pushpak(0.25, (0, 1.6, 1.2), 0)
    rk.key(pp, 'location', [(1, Vector((-0.9, 2.4, 1.9))), (sh, Vector((1.1, 1.4, 1.2)))])
    rk.key(pp, 'rotation_euler', [(1, Vector((0, 0, 0))), (sh, Vector((0, 0, 1.2)))])
    rk.vol = rk.haze(0.015, (1, 0.9, 0.7), 0.6, 30, (0, 2, 0))
    rk.light('SPOT', (0, 6, 8), (0, 2, 0), 3000, (1, 0.9, 0.7), 1.0)
    rk.light('AREA', (-3, -4, 4), (0, 2, 1), 600, (1, 0.9, 0.75), 4)
    rk.light('POINT', (0, 1.6, 1.4), (0, 0, 0), 150, (1, 0.8, 0.4), 0.3)
    rk.cloud_floor(z=-0.6, size=400, res=200, amp=0.6, cell=2.5, col=(1, 0.9, 0.75))
    cam = rk.camera(35, 3.5, 5.0)
    t = rk.tgt((0, 2, 1.4)); rk.track(cam, t)
    rk.key(cam, 'location', [(1, Vector((-0.4, -3.3, 1.2))), (sh, Vector((0.4, -3.0, 1.35)))])
    rk.comp(1.0, 0.9, 0.3)


def S08(sh):
    rk.world_grad((0.02, 0.0, 0.03), (0.25, 0.0, 0.05), (0.02, 0.0, 0.01), 1.0)
    rv = rk.imp('ravanan', height=4.2, loc=(0, 0, 0))
    rk.light('AREA', (0, 4, 5), (0, 0, 3), 6000, (1, 0.05, 0.02), 4)
    rk.light('AREA', (-4, 2, 2), (0, 0, 3), 2500, (0.6, 0.1, 0.8), 3)
    rk.light('SPOT', (2, -5, 1), (0, 0, 3.8), 1500, (1, 0.6, 0.35), 0.3)
    rk.haze(0.006, (1, 0.4, 0.3), 0.5, 30)
    embers((0, 1, -0.5), (8, 6), 200, (-40, sh), 100, 1.5, (1, 0.2, 0.05), 0.012)
    cam = rk.camera(24, 2.8, None)
    t = rk.tgt((0, 0, 3.3)); rk.track(cam, t); cam.data.dof.focus_object = t
    k1 = int(sh * 0.55)
    rk.key(cam, 'location', [(1, Vector((0.6, -3.6, 0.4))), (k1, Vector((0.3, -3.0, 0.9))), (k1 + 1, Vector((0.12, -1.05, 3.72))), (sh, Vector((0.08, -0.85, 3.72)))])
    rk.key(t, 'location', [(1, Vector((0, 0, 3.0))), (k1, Vector((0, 0, 3.4))), (k1 + 1, Vector((0, 0, 3.72))), (sh, Vector((0, 0, 3.72)))])
    rk.comp(0.8, 0.9, 0.5)


def S09(sh):
    rk.world_grad((0.03, 0.0, 0.02), (0.3, 0.02, 0.04), (0.02, 0, 0), 1.0)
    ground(60, rk.m_stone('pal', (0.25, 0.12, 0.1), 3))
    k = rk.imp('kuber', height=1.7, loc=(0, 0, 0))
    rk.key(k, 'rotation_euler', [(1, Vector((0, 0, 0))), (int(sh * 0.45), Vector((0, 0, 0))), (int(sh * 0.75), Vector((R(-80), 0, R(10))))], 'BOUNCE', 'EASE_OUT')
    rv = rk.imp('ravanan', height=4.0, loc=(0, 2.6, 0), rz=R(180))
    rk.light('AREA', (0, 5, 5), (0, 0, 1), 3000, (1, 0.08, 0.02), 4)
    rk.light('AREA', (3, -3, 4), (0, 0, 1), 500, (1, 0.6, 0.4), 2)
    rk.haze(0.006, (1, 0.5, 0.4), 0.4, 30)
    cam = rk.camera(30, 4, None)
    t = rk.tgt((0, 0.6, 1.2)); rk.track(cam, t); cam.data.dof.focus_object = t
    rk.key(cam, 'location', [(1, Vector((1.6, -2.6, 1.9))), (sh, Vector((1.2, -2.2, 1.6)))])
    rk.shake(cam, 0.03, 3, 5)
    rk.comp(0.8, 0.9, 0.5)


def S10(sh):
    rk.world_hdri('kloofendal_48d_partly_cloudy_puresky', 0.7, 30, (0.75, 0.85, 1.0), 1.0)
    k = kailash((0, 230, -60), 190, 120)
    kailash((-170, 330, -60), 120, 110, 5); kailash((190, 360, -60), 140, 120, 6)
    rk.cloud_floor(z=-30, size=1600, res=200, amp=10, cell=40, col=(0.9, 0.93, 1.0))
    rk.sun((40, 0, 210), 4, (0.85, 0.92, 1.0))
    pp = rk.pushpak(1.5, (0, 0, 0), 0)
    st = int(sh * 0.45)
    rk.key(pp, 'location', [(1, Vector((-60, 40, 6))), (st, Vector((0, 60, 8))), (st + 6, Vector((1.5, 61, 8.4))), (sh, Vector((1.5, 61, 8.2)))])
    rk.key(pp, 'rotation_euler', [(1, Vector((0, R(8), 0))), (st, Vector((0, R(8), 0))), (st + 6, Vector((0, R(-14), 0))), (st + 20, Vector((0, R(3), 0))), (sh, Vector((0, 0, 0)))])
    random.seed(7)
    for i in range(6):
        rk.cloud_card(f'kc{i}', (random.uniform(-80, 80), random.uniform(150, 230), random.uniform(-10, 30)), (90, 30), (90, 0, 0), (0.9, 0.95, 1), 0.8, 1.6, i * 9)
    cam = rk.camera(32, 8, 60)
    cam.location = (8, -14, 4)
    t = rk.tgt((0, 60, 18)); rk.track(cam, t)
    rk.key(t, 'location', [(1, Vector((-40, 60, 14))), (st, Vector((0, 60, 14))), (sh, Vector((0, 60, 16)))])
    rk.comp(0.6, 1.0, 0.3, mist=(60, 400, (0.75, 0.82, 0.95), 0.6))


def rocks_fall(loc, size, count, frames, psize=0.4, seed=2):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    e = bpy.context.object; e.scale = (size[0], size[1], 1)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(0, -9999, 0))
    r = bpy.context.object; r.scale = (1, 0.7, 0.8)
    r.data.materials.append(rk.m_stone('rock', (0.3, 0.28, 0.27), 3, 1))
    ps = e.modifiers.new('ps', 'PARTICLE_SYSTEM').particle_system; s = ps.settings
    s.count = count; s.frame_start, s.frame_end = frames; s.lifetime = 200
    s.normal_factor = -1; s.factor_random = 2; s.render_type = 'OBJECT'; s.instance_object = r
    s.particle_size = psize; s.size_random = 0.8; s.use_rotations = True; s.rotation_factor_random = 1; s.angular_velocity_factor = 3
    e.show_instancer_for_render = False
    ps.seed = seed
    return e


def strip_chariot(root, mat_body, mat_gold, mat_wheel):
    for o in rk.meshes(root):
        if 'Horse' in o.name:
            o.hide_render = True; o.hide_viewport = True
            continue
        o.data.materials.clear()
        mn, mx = rk.bbox([o])
        o.data.materials.append(mat_body)


def hide_wedge(cam_deg, wedge_deg):
    ca = math.radians(cam_deg); w = math.radians(wedge_deg)
    bpy.context.view_layer.update()
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and (ob.name[:2] in ('pB', 'pC', 'bl', 'bs', 'pA') or ob.name.startswith('pil') or ob.name.startswith('rail')):
            wp = ob.matrix_world.translation
            a = math.atan2(wp.y, wp.x)
            if abs((a - ca + math.pi) % (2 * math.pi) - math.pi) < w:
                ob.hide_render = True


def S11(sh):
    """Extreme low angle: Ravan heaves Kailash overhead, rocks rain down."""
    rk.world_hdri('kloofendal_48d_partly_cloudy_puresky', 0.5, 30, (0.7, 0.75, 0.95), 0.6)
    rv = rk.imp('ravanan', height=7.0, loc=(0, 6, 0), rz=0)
    k = kailash((0, 9, 0), 22, 12, 3, snow=0.52)
    terrain_snow(k)
    for (x, y, h, r, sd) in ((-75, 120, 60, 48, 5), (70, 135, 66, 50, 7), (-10, 190, 100, 75, 9), (130, 175, 55, 45, 11), (-140, 170, 62, 52, 13)):
        pk = kailash((x, y, -h * 0.12), h, r, sd, snow=0.8); pk.rotation_euler.z = R(sd * 23)
    rk.key(k, 'location', [(1, Vector((0, 9, 18.2))), (sh, Vector((0, 9, 19.6)))])
    rk.key(k, 'rotation_euler', [(1, Vector((R(30), 0, R(12)))), (sh, Vector((R(24), R(4), R(14))))])
    rocks_fall((0, 8, 7.4), (14, 10), 140, (1, sh), 0.3)
    rk.sun((30, 0, 180), 2.2, (0.85, 0.9, 1))
    rk.light('AREA', (2.5, -3, 1.5), (0, 6, 4), 500, (1, 0.55, 0.35), 3)
    rk.light('AREA', (0, -4, 12), (0, 9, 7), 1500, (0.8, 0.85, 1.0), 8)
    cam = rk.camera(18)
    t = rk.tgt((0, 7, 12.5)); rk.track(cam, t)
    rk.key(cam, 'location', [(1, Vector((1.8, -3.6, 0.3))), (sh, Vector((1.2, -4.4, 0.25)))])
    rk.shake(cam, 0.06, 4, 3, 0.01)
    rk.comp(0.6, 1.0, 0.4, mist=(10, 150, (0.7, 0.75, 0.9), 0.5))


def S12(sh):
    rk.world_hdri('kloofendal_48d_partly_cloudy_puresky', 0.5, 30, (0.8, 0.85, 1.0), 0.7)
    k = kailash((0, 40, -10), 40, 28, 3)
    sv = rk.imp('shiva', height=140, loc=(0, 40, 28.5), rz=R(0))
    sv.parent = k; sv.matrix_parent_inverse = k.matrix_world.inverted()
    snow = rk.m_pbr('snowg', (0.85, 0.88, 0.95), 0.6)
    ground(2000, snow, -10)
    rk.cloud_floor(z=-14, size=1600, res=160, amp=6, cell=40, col=(0.9, 0.93, 1.0))
    cut = int(sh * 0.80)
    k0 = k.location.copy()
    rk.key(k, 'location', [(1, k0 + Vector((0, 0, 12))), (cut - 6, k0 + Vector((0, 0, 10))), (cut, k0), (sh, k0)])
    rv = rk.imp('ravanan', height=10.0, loc=(0, 14, -10), rz=R(180))
    rk.key(rv, 'location', [(1, Vector((0, 14, -10))), (cut, Vector((0, 14, -10))), (cut + 4, Vector((0, 14, -11.5)))])
    rk.light('AREA', (10, 10, 60), (0, 40, 45), 2e4, (0.85, 0.9, 1.0), 20)
    rk.light('AREA', (0, 90, 60), (0, 40, 45), 1e5, (0.7, 0.85, 1.0), 30)
    rk.sun((40, 0, 190), 3, (0.85, 0.9, 1))
    cam = rk.camera(20)
    t = rk.tgt((0, 40, 50)); rk.track(cam, t)
    rk.key(cam, 'location', [(1, Vector((8, -26, -7))), (cut - 1, Vector((6, -18, -6))), (cut, Vector((8, -6, 22))), (sh, Vector((7, -4, 19)))], 'CONSTANT')
    rk.key(t, 'location', [(1, Vector((0, 40, 52))), (cut - 1, Vector((0, 40, 48))), (cut, Vector((0, 14, -6))), (sh, Vector((0, 14, -7)))], 'CONSTANT')
    for o in (cam, t):
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR' if kp.co[0] in (1, cut) else 'CONSTANT'
    rk.shake(cam, 0.05, 4, 7)
    rk.comp(0.8, 1.0, 0.35, mist=(30, 400, (0.8, 0.85, 0.95), 0.5))


def S13(sh):
    rk.world_hdri('belfast_sunset_puresky', 0.6, 100, (1, 0.85, 0.7), 0.8)
    pp = rk.pushpak(1.8, (0, 0, 0), 0.2)
    rk.sun((80, 0, 120), 3, (1, 0.7, 0.45))
    cam = rk.camera(35, 5.6, 22)
    t = rk.tgt((0, 0, 4)); rk.track(cam, t)
    rk.key(cam, 'location', [(1, Vector((10, -20, 5))), (sh, Vector((8, -17, 5.5)))])
    rk.comp(0.5, 1.0, 0.35)


def S14(sh):
    rk.world_hdri('belfast_sunset_puresky', 0.5, 160, (0.9, 0.6, 0.55), 0.55)
    dark = rk.m_pbr('rathwood', (0.05, 0.03, 0.025), 0.6, 0.2)
    ch = rk.imp('chariot', length := None) if False else rk.imp('chariot', height=3.0, loc=(0, 0, 0), rz=R(-90))
    strip_chariot(ch, dark, None, None)
    for o in rk.meshes(ch):
        if 'Bezier' in o.name: o.hide_render = True
    bpy.context.view_layer.update()
    _mn, _mx = rk.bbox([o for o in rk.meshes(ch) if 'Horse' not in o.name and 'Bezier' not in o.name])
    fx = _mx.x
    # donkeys
    random.seed(2)
    for i, (dx, dy) in enumerate([(fx + 0.75, -0.55), (fx + 0.75, 0.55), (fx + 2.25, -0.55), (fx + 2.25, 0.55)]):
        dn = rk.imp('donkey', height=1.5, loc=(dx, dy, 0), rz=R(0))
        arm = [o for o in bpy.data.objects if o.type == 'ARMATURE' and o.animation_data is None or (o.type == 'ARMATURE' and o.parent and o.parent.parent == dn)]
        for o in bpy.data.objects:
            if o.type == 'ARMATURE' and o.parent and o.parent.parent == dn:
                o.animation_data_create(); o.animation_data.action = bpy.data.actions.get('H_Gallop_Donkey_Animated') or bpy.data.actions.get('H_Canter_Donkey_Animated')
                tr = o.animation_data.nla_tracks
        for o in rk.meshes(dn):
            if o.name.startswith('Icosphere'):
                o.hide_render = True
        dn.parent = ch; dn.matrix_parent_inverse = ch.matrix_world.inverted()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=2.9, location=(fx + 1.3, 0, 0.8), rotation=(0, R(90), 0))
    pole = bpy.context.object; pole.data.materials.append(dark)
    pole.parent = ch; pole.matrix_parent_inverse = ch.matrix_world.inverted()
    grp = ch
    rk.key(grp, 'location', [(1, Vector((-6, 0, 30))), (sh, Vector((10, 0, 31)))], 'LINEAR')
    for i in range(10):
        rk.cloud_card(f'sc{i}', (random.uniform(-40, 60), random.uniform(10, 60), random.uniform(15, 40)), (40, 15), (90, 0, 0), (0.5, 0.35, 0.4), 0.9, 1.5, i * 7)
    rk.sun((80, 0, 160), 2.5, (1, 0.5, 0.35))
    rk.light('AREA', (0, -10, 34), (0, 0, 31), 4000, (0.6, 0.6, 1.0), 10)
    cam = rk.camera(40, 5.6, 8.6)
    gx = lambda f: -6 + 16 * (f - 1) / (sh - 1) + fx + 0.45
    rk.key(cam, 'location', [(1, Vector((gx(1) - 1.0, -7.0, 30.6))), (sh, Vector((gx(sh) + 0.8, -6.6, 30.9)))], 'LINEAR')
    t = rk.tgt((0, 0, 31)); rk.track(cam, t)
    rk.key(t, 'location', [(1, Vector((gx(1), 0, 31.5))), (sh, Vector((gx(sh), 0, 31.6)))], 'LINEAR')
    rk.shake(cam, 0.08, 2.5, 4)
    rk.comp(0.6, 1.0, 0.45)


def S14b(sh):
    """Sita CU (fear) - used as insert in S14 second half."""
    rk.world_grad((0.06, 0.02, 0.04), (0.5, 0.15, 0.1), (0.05, 0.02, 0.02), 1.0)
    st = rk.imp('sareewoman', height=1.62, loc=(0, 0, 0))
    rk.light('AREA', (1.4, -0.4, 1.6), (0, 0, 1.5), 50, (1, 0.25, 0.1), 0.6)
    rk.light('AREA', (-1, 1.0, 1.9), (0, 0, 1.5), 160, (0.45, 0.5, 1.0), 0.6)
    cam = rk.camera(85, 2.0, None)
    t = rk.tgt((0, 0, 1.5)); rk.track(cam, t); cam.data.dof.focus_object = t
    rk.key(cam, 'location', [(1, Vector((0.25, -1.1, 1.52))), (sh, Vector((0.15, -0.85, 1.52)))])
    rk.shake(cam, 0.006, 3, 1)
    rk.comp(0.5, 1.0, 0.45)


def S15(sh):
    rk.world_hdri('belfast_sunset_puresky', 0.5, 160, (0.9, 0.6, 0.55), 0.55)
    eg = rk.imp('eagle', width=7.0, loc=(0, 0, 0))
    cut = int(sh * 0.45)
    rk.key(eg, 'location', [(1, Vector((-2, 13, 6))), (cut, Vector((0, 1.0, 1.0)))], 'LINEAR')
    rk.key(eg, 'rotation_euler', [(1, Vector((R(35), 0, R(180)))), (cut, Vector((R(10), R(20), R(180))))])
    dark = rk.m_pbr('rathwood', (0.05, 0.03, 0.025), 0.6, 0.2)
    ch = rk.imp('chariot', height=3.0, loc=(0, 200, 0), rz=R(-90))
    strip_chariot(ch, dark, None, None)
    for o in rk.meshes(ch):
        if 'Bezier' in o.name: o.hide_render = True
    rk.key(ch, 'location', [(1, Vector((0, 200, 0))), (cut, Vector((0, 200, 0))), (cut + 1, Vector((0, 200, 0))), (sh, Vector((0.6, 200, -0.8)))])
    rk.key(ch, 'rotation_euler', [(cut + 1, Vector((0, 0, R(-90)))), (sh, Vector((R(25), R(-15), R(-90))))])
    # broken wheel
    bpy.ops.mesh.primitive_torus_add(major_radius=0.9, minor_radius=0.08, location=(0, 199, 0.9), rotation=(R(90), 0, 0))
    wh = bpy.context.object; wh.data.materials.append(dark); wh.hide_render = True
    rk.key(wh, 'location', [(cut + 1, Vector((1.2, 198.8, 0.9))), (sh, Vector((3.5, 197, -1.5)))])
    rk.key(wh, 'rotation_euler', [(cut + 1, Vector((R(90), 0, 0))), (sh, Vector((R(150), R(200), 0)))])
    random.seed(4)
    for i in range(14):
        bpy.ops.mesh.primitive_cube_add(size=0.15, location=(0, 199, 1))
        c = bpy.context.object; c.scale = (0.3, 2.5, 0.3); c.data.materials.append(dark)
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 0.2), random.uniform(0, 1))).normalized() * random.uniform(2, 4)
        rk.key(c, 'location', [(cut + 1, Vector((0.8, 199, 1.0))), (sh, Vector((0.8, 199, 1.0)) + d)])
        rk.key(c, 'rotation_euler', [(cut + 1, Vector((0, 0, 0))), (sh, Vector((random.uniform(-6, 6), random.uniform(-6, 6), 0)))])
    rk.sun((80, 0, 160), 2.5, (1, 0.5, 0.35))
    rk.light('AREA', (0, -6, 4), (0, 0, 1), 3000, (1, 0.7, 0.6), 6)
    cam = rk.camera(24, 3, None)
    t = rk.tgt((0, 0, 1)); rk.track(cam, t); cam.data.dof.focus_object = eg
    rk.key(cam, 'location', [(1, Vector((0.5, -4, 0.5))), (cut, Vector((0.5, -4.5, 0.5))), (cut + 1, Vector((3.2, 195, 1.2))), (sh, Vector((3.4, 195.6, 1.0)))], 'CONSTANT')
    rk.key(t, 'location', [(1, Vector((-1.5, 12, 5.2))), (cut, Vector((0, 0, 1))), (cut + 1, Vector((0.6, 199, 0.8))), (sh, Vector((1, 198.5, 0.3)))], 'CONSTANT')
    for o in (cam, t):
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR' if kp.co[0] in (1, cut + 1) else 'CONSTANT'
    cam.data.lens = 24; cam.data.keyframe_insert('lens', frame=cut)
    cam.data.lens = 50; cam.data.keyframe_insert('lens', frame=cut + 1)
    for kp in cam.data.animation_data.action.fcurves[0].keyframe_points: kp.interpolation = 'CONSTANT'
    rk.shake(cam, 0.05, 5, 6)
    rk.comp(0.6, 1.0, 0.45)


def S16(sh):
    rk.world_hdri('kloppenheim_06_puresky', 0.7, 230, (1, 0.85, 0.65), 0.9)
    ground(200, rk.m_stone('terrace', (0.55, 0.45, 0.36), 0.35, 0.15))
    ram = rk.imp('shri_ram', height=1.9, loc=(-1.0, 0.6, 0), rz=R(-30))
    vb = rk.imp('indian_man', height=1.85, loc=(1.0, 0.0, 0), rz=R(-60))
    cr = rk.imp('crown', height=0.26, loc=(0, 0, 0))
    mn, mx = rk.bbox(rk.meshes(vb))
    hx = [o for o in rk.meshes(vb)]
    # crown on top of head: highest verts centre
    import bmesh
    top = max((o.matrix_world @ v.co for o in hx for v in o.data.vertices), key=lambda p: p.z)
    cr.location = (top.x, top.y, top.z - 0.07); cr.rotation_euler = (0, 0, R(30))
    cr.scale = (0.8, 0.8, 0.8)
    pp = rk.pushpak(1.6, (3, 30, 5), 0.4)
    rk.sun((75, 0, 230), 4, (1, 0.75, 0.5))
    rk.light('AREA', (-3, -4, 3), (0, 0, 1.2), 400, (1, 0.8, 0.6), 3)
    cam = rk.camera(45, 2.8, None)
    t = rk.tgt((0, 0.3, 1.25)); rk.track(cam, t); cam.data.dof.focus_object = t
    rk.key(cam, 'location', [(1, Vector((0.5, -4.4, 1.0))), (sh, Vector((0.0, -3.7, 1.15)))])
    rk.comp(0.7, 1.0, 0.3, mist=(10, 200, (1, 0.8, 0.6), 0.5))


def S17(sh):
    rk.world_hdri('kloppenheim_06_puresky', 0.8, 200, (1, 0.85, 0.65), 1.0)
    S = 3.0
    pp = rk.pushpak(S, (0, 0, 0), 0)
    dz = 0.55 * S
    hide_wedge(-90, 55)
    dar = rk.imp('ram_lak_sita', height=3.4, loc=(0, -5.8, dz), rz=0)
    hn = rk.imp('hanuman', height=2.9, loc=(2.9, -5.3, dz), rz=R(25))
    rk.sun((80, 0, 200), 3.5, (1, 0.78, 0.5))
    rk.light('AREA', (0, -14, 6), (0, -5, 2.5), 3000, (1, 0.8, 0.6), 6)
    cam = rk.camera(32, 4, None)
    t = rk.tgt((0.9, -5.6, dz + 1.5)); rk.track(cam, t); cam.data.dof.focus_object = t
    h = int(sh * 0.42)
    rk.key(cam, 'location', [(1, Vector((0.6, -11.0, dz + 1.3))), (h, Vector((1.1, -11.8, dz + 1.5))), (sh, Vector((2.5, -24, dz + 8)))])
    rk.key(t, 'location', [(1, Vector((0.9, -5.6, dz + 1.5))), (h, Vector((0.9, -5.6, dz + 1.6))), (sh, Vector((0, -2, dz + 3)))])
    rk.comp(0.6, 1.0, 0.3, mist=(40, 600, (1.0, 0.8, 0.62), 0.5))


def S18(sh):
    rk.world_hdri('belfast_sunset_puresky', 0.7, 150, (1, 0.8, 0.6), 0.9)
    dar = rk.imp('ram_lak_sita', height=2.4, loc=(0, 0, 0), rz=0)
    rk.light('AREA', (2.5, -2.5, 3), (0, 0, 2), 400, (1, 0.75, 0.5), 2)
    rk.light('AREA', (-2, 2, 3), (0, 0, 2), 300, (1, 0.6, 0.4), 2)
    cam = rk.camera(85, 2.0, None)
    t = rk.tgt((0.15, 0, 2.0)); rk.track(cam, t); cam.data.dof.focus_object = t
    rk.key(cam, 'location', [(1, Vector((0.6, -2.6, 2.0))), (sh, Vector((0.35, -2.1, 2.02)))])
    rk.comp(0.6, 1.0, 0.35)


def S19(sh):
    rk.world_grad((0.5, 0.7, 1.0), (0.8, 0.9, 1.0), None, 1.0)
    # ocean
    sea = rk.m_pbr('sea', (0.01, 0.12, 0.2), 0.15, 0)
    ground(800, sea, 0)
    # land: displaced grid with noise threshold
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=300, size=400, location=(0, 0, 0))
    land = bpy.context.object
    tx = bpy.data.textures.new('land', 'CLOUDS'); tx.noise_scale = 60; tx.noise_depth = 5
    d = land.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = 30; d.mid_level = 0.55; d.texture_coords = 'GLOBAL'
    lm, N, L = rk.nodes_mat('landm')
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 0.9
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 14
    L.new(sep.outputs['Z'], mr.inputs['Value'])
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.75, 0.65, 0.45, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.35, 0.3, 0.25, 1)
    e = cr.elements.new(0.08); e.color = (0.12, 0.3, 0.08, 1)
    e = cr.elements.new(0.5); e.color = (0.08, 0.22, 0.06, 1)
    L.new(mr.outputs['Result'], ramp.inputs[0]); L.new(ramp.outputs[0], b.inputs['Base Color'])
    land.data.materials.append(lm)
    # setu
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -40, 0.3))
    st = bpy.context.object; st.scale = (1.2, 60, 0.6); st.data.materials.append(rk.m_stone('setu', (0.55, 0.5, 0.42), 2))
    pp = rk.pushpak(1.6, (0, -120, 25), 0)
    rk.key(pp, 'location', [(1, Vector((-2, -110, 25))), (sh, Vector((2, 60, 25)))], 'LINEAR')
    rk.sun((40, 0, 30), 4, (1, 0.92, 0.8))
    for i in range(8):
        rk.cloud_card(f'tc{i}', (random.uniform(-60, 60), random.uniform(-150, 100), 60 + i), (40, 25), (0, 0, random.uniform(0, 90)), (1, 1, 1), 0.7, 1.6, i * 11)
    cam = rk.camera(30)
    rk.key(cam, 'location', [(1, Vector((0, -100, 160))), (sh, Vector((0, 50, 170)))], 'LINEAR')
    cam.rotation_euler = (0, 0, 0)
    rk.comp(0.4, 1.0, 0.3, mist=(80, 300, (0.75, 0.85, 1.0), 0.3))


def S20(sh):
    rk.world_hdri('qwantani_dusk_2_puresky', 0.6, 60, (1, 0.8, 0.6), 0.8)
    ground(600, rk.m_stone('ayground', (0.35, 0.28, 0.2), 1, 0.3))
    md = rk.imp('ram_mandir', width=60, loc=(0, 60, 0), rz=R(90))
    rk.mat_override(md, rk.m_stone('pinksand', (0.85, 0.6, 0.48), 30, 0.25))
    for o in rk.meshes(md):
        for s in o.data.materials:
            if s and s.node_tree:
                for n in s.node_tree.nodes:
                    if n.type == 'TEX_IMAGE':
                        pass
    # diya rows
    dm = rk.m_emit('diyaflame', (1, 0.6, 0.2), 30)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, segments=8, ring_count=6, location=(0, -9999, 0))
    src = bpy.context.object; src.data.materials.append(dm)
    random.seed(1)
    for i in range(700):
        o = src.copy(); bpy.context.scene.collection.objects.link(o)
        ang = random.uniform(0, 2 * math.pi); rr = random.choice([34, 36, 38, 44, 50]) + random.uniform(-0.3, 0.3)
        o.location = (rr * math.cos(ang) * 1.2, 60 + rr * math.sin(ang), 0.12)
        if o.location.y < 18: o.location.y = 18 + random.uniform(0, 3)
    rk.light('AREA', (0, 40, 2), (0, 60, 10), 60000, (1, 0.55, 0.2), 60)
    rk.sun((84, 0, 60), 2.0, (1, 0.6, 0.4))
    pp = rk.pushpak(1.2, (0, 0, 0), 0)
    rk.key(pp, 'location', [(1, Vector((-10, 2, 26))), (sh, Vector((-7, 24, 24)))])
    for i in range(4):
        c = rk.cloud_card(f'ac{i}', (0, 0, 0), (40, 20), (90, 0, 0), (1, 0.85, 0.75), 0.95, 1.5, i * 13)
        side = -1 if i % 2 else 1
        rk.key(c, 'location', [(1, Vector((side * 8, -24 + i, 22 + i * 3))), (int(sh * 0.7), Vector((side * 45, -24 + i, 22 + i * 3)))])
    cam = rk.camera(26, None)
    t = rk.tgt((0, 60, 14)); rk.track(cam, t)
    rk.key(cam, 'location', [(1, Vector((2, -18, 16))), (sh, Vector((1, -8, 11)))])
    rk.comp(0.9, 0.9, 0.3, mist=(40, 300, (1, 0.7, 0.5), 0.4))


def S21(sh):
    rk.world_hdri('belfast_sunset_puresky', 0.7, 20, (1, 0.85, 0.7), 0.9)
    pp = rk.pushpak(1.5, (0, 0, 0), 0)
    rk.key(pp, 'location', [(1, Vector((0, 8, 2))), (sh, Vector((10, 260, 22)))])
    rk.sun((82, 0, 200), 3, (1, 0.7, 0.45))
    cam = rk.camera(35)
    cam.location = (-2, -14, 3)
    t = rk.tgt((0, 8, 4)); rk.track(cam, t)
    rk.key(t, 'location', [(1, Vector((0, 8, 4))), (sh, Vector((8, 200, 20)))])
    rk.comp(0.8, 1.0, 0.3)


def S22(sh):
    rk.world_hdri('kloppenheim_06_puresky', 0.8, 180, (1, 0.85, 0.65), 1.0)
    pp = rk.pushpak(2.0, (0, 0, 0), 0)
    rk.key(pp, 'location', [(1, Vector((0, 60, 12))), (sh, Vector((0, -40, 9)))], 'LINEAR')
    rk.key(pp, 'rotation_euler', [(1, Vector((0, 0, 0))), (sh, Vector((0, 0, 0.6)))])
    rk.sun((70, 0, 180), 3.5, (1, 0.78, 0.5))
    rk.light('AREA', (0, 0, -10), (0, 0, 10), 30000, (1, 0.7, 0.45), 20)
    cam = rk.camera(16)
    cam.location = (0, 0, 0)
    t = rk.tgt((0, 25, 10)); rk.track(cam, t)
    rk.key(t, 'location', [(1, Vector((0, 40, 12))), (int(sh * 0.5), Vector((0, 2, 14))), (sh, Vector((0, -30, 10)))])
    rk.shake(cam, 0.03, 3, 2)
    rk.comp(0.8, 1.0, 0.3)


def S23(sh):
    rk.world_hdri('belfast_sunset_puresky', 0.6, 150, (1, 0.8, 0.6), 0.9)
    ram = rk.imp('shri_ram2', height=1.9, loc=(0, 0, 0), rz=R(0))
    bb = rk.meshes(ram); mn, mx = rk.bbox(bb)
    rk.light('AREA', (1.5, -2.5, 2.6), (0, 0, 1.6), 140, (1, 0.8, 0.6), 1.5)
    rk.light('AREA', (-1.5, 1.5, 2.4), (0, 0, 1.7), 220, (1, 0.6, 0.35), 1)
    cam = rk.camera(85, 1.8, None)
    head = Vector((float(os.environ.get('HX', 0.0)), float(os.environ.get('HY', 0.0)), float(os.environ.get('HZ', 1.68))))
    t = rk.tgt(head); rk.track(cam, t); cam.data.dof.focus_object = t
    rk.key(cam, 'location', [(1, head + Vector((0.2, -1.6, 0.0))), (sh, head + Vector((0.1, -1.1, 0.0)))])
    rk.comp(0.6, 1.0, 0.35)


def S24(sh):
    rk.world_hdri('rogland_clear_night', 0.5, 0, (0.6, 0.7, 1.0), 1.5)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=40, segments=64, ring_count=32, location=(0, 600, 120))
    moon = bpy.context.object
    mm, N, L = rk.nodes_mat('moon')
    N.remove(N['Principled BSDF'])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 6
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 8
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.55, 0.55, 0.6, 1); ramp.color_ramp.elements[1].color = (1, 0.97, 0.9, 1)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.6
    L.new(nz.outputs['Fac'], ramp.inputs[0]); L.new(ramp.outputs[0], em.inputs[0]); L.new(em.outputs[0], N['Material Output'].inputs[0])
    moon.data.materials.append(mm)
    pp = rk.pushpak(3.0, (0, 0, 0), 0)
    rk.key(pp, 'location', [(1, Vector((-70, 300, 82))), (sh, Vector((60, 300, 90)))], 'LINEAR')
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith('core'):
            o.data.energy = 3000
    rk.light('SUN', (0, 0, 0), (0, 1, 0.1), 0.3, (0.6, 0.7, 1.0))
    cam = rk.camera(85)
    cam.location = (0, -200, 30)
    t = rk.tgt((0, 600, 120)); rk.track(cam, t)
    rk.comp(1.0, 1.0, 0.4)


def paper_shot(tex, sh, lens=50, cam0=(0.05, -0.9, 0.55), cam1=(0.0, -0.6, 0.42), tgt0=(0, 0, 0), tgt1=(0, 0.1, 0), w=1.6, h=1.0):
    rk.world_grad((0.02, 0.015, 0.01), (0.05, 0.035, 0.02), None, 1.0)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.002))
    p = bpy.context.object; p.scale = (w, h, 1)
    m, N, L = rk.nodes_mat('paper')
    im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(tex)
    L.new(im.outputs[0], N['Principled BSDF'].inputs['Base Color'])
    N['Principled BSDF'].inputs['Roughness'].default_value = 0.8
    p.data.materials.append(m)
    sub = p.modifiers.new('sub', 'SUBSURF'); sub.levels = 3; sub.subdivision_type = 'SIMPLE'
    tx = bpy.data.textures.new('crumple', 'CLOUDS'); tx.noise_scale = 0.3
    d = p.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = 0.012
    ground(10, rk.m_pbr('desk', (0.12, 0.06, 0.03), 0.5))
    rk.light('SPOT', (0.6, -0.4, 1.6), (0, 0, 0), 120, (1, 0.85, 0.65), 0.3).data.spot_size = R(70)
    rk.light('AREA', (-1, 1, 1.2), (0, 0, 0), 10, (0.5, 0.6, 1.0), 1)
    cam = rk.camera(lens, 2.8, None)
    t = rk.tgt(tgt0); rk.track(cam, t); cam.data.dof.focus_object = t
    rk.key(cam, 'location', [(1, Vector(cam0)), (sh, Vector(cam1))])
    rk.key(t, 'location', [(1, Vector(tgt0)), (sh, Vector(tgt1))])
    rk.comp(0.4, 1.0, 0.45)


def S25(sh):
    paper_shot('/home/user/reel44/v6/real/tex/newspaper.jpg', sh, 40, (0.1, -0.9, 0.9), (0.0, -0.45, 0.6), (0, 0.05, 0), (0, 0.18, 0), 0.75, 1.0)


def S26(sh):
    paper_shot('/home/user/reel44/v6/real/tex/blueprint.jpg', sh, 35, (-0.3, -0.9, 0.8), (0.25, -0.75, 0.75), (-0.15, 0, 0), (0.15, 0, 0), 1.5, 1.0)


def S27(sh):
    S01(sh)
    cam = bpy.context.scene.camera
    cam.animation_data_clear()
    t = [o for o in bpy.data.objects if o.name.startswith('tgt')][0]
    t.animation_data_clear(); t.location = (0.0, 0.45, 1.2)
    rk.key(cam, 'location', [(1, Vector((-0.3, -1.9, 1.0))), (sh, Vector((-0.2, -1.6, 1.05)))])


def S28(sh):
    rk.world_hdri('kloppenheim_06_puresky', 0.9, 20, (1, 0.85, 0.65), 1.0)
    ground(800, rk.m_stone('tground', (0.45, 0.38, 0.3), 1, 0.3))
    gp = rk.imp('temples', height=40, loc=(0, 30, 0), rz=R(0))
    rk.sun((70, 0, 20), 4, (1, 0.8, 0.55))
    cam = rk.camera(18)
    t = rk.tgt((0, 30, 30)); rk.track(cam, t)
    rk.key(cam, 'location', [(1, Vector((2, -4, 1.5))), (sh, Vector((1, 6, 2.5)))])
    rk.comp(0.8, 1.0, 0.3, mist=(30, 400, (1, 0.8, 0.6), 0.4))


def S29(sh):
    rk.world_hdri('kloppenheim_06_puresky', 0.9, 20, (1, 0.85, 0.65), 1.0)
    ground(800, rk.m_stone('tground', (0.45, 0.38, 0.3), 1, 0.3))
    gp = rk.imp('temples', height=40, loc=(0, 30, 0), rz=R(0))
    pp = rk.pushpak(2.4, (0, 0, 0), 0)
    rk.key(pp, 'location', [(1, Vector((-30, 40, 52))), (int(sh * 0.6), Vector((4, 34, 50))), (sh, Vector((6, 34, 50.5)))])
    rk.sun((70, 0, 20), 4, (1, 0.8, 0.55))
    cam = rk.camera(20)
    t = rk.tgt((0, 30, 34)); rk.track(cam, t)
    rk.key(cam, 'location', [(1, Vector((6, -40, 6))), (sh, Vector((4, -32, 8)))])
    rk.comp(0.8, 1.0, 0.3, mist=(30, 400, (1, 0.8, 0.6), 0.4))


SHOTS = {k: v for k, v in globals().items() if k.startswith('S') and k[1:3].isdigit() and callable(v)}


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    sid, mode = a[0], a[1]
    res = float(a[2]) if len(a) > 2 else 0.5
    spp = int(a[3]) if len(a) > 3 else 16
    step = int(a[4]) if len(a) > 4 else 2
    sc = rk.reset(spp, res)
    sh = nf(sid)
    SHOTS[sid](sh)
    sc.frame_start, sc.frame_end = 1, sh
    if mode == 'still':
        fr = int(a[5]) if len(a) > 5 else max(1, sh // 2)
        rk.still(f'/home/user/reel44/v6/real/tests/{sid}.jpg', fr)
    elif mode == 'anim':
        os.makedirs(f'/home/user/.cache/rtmp/{sid}', exist_ok=True)
        sc.frame_step = step
        sc.eevee.use_raytracing = False
        rk.out_frames(f'/home/user/.cache/rtmp/{sid}/f_', 1, sh)
        f0 = int(os.environ.get('FR0', 1)); f1 = min(sh, int(os.environ.get('FR1', sh)))
        f0 = 1 + -(-(max(1, f0) - 1) // step) * step   # keep the 1, 1+step, ... grid
        sc.frame_start, sc.frame_end = f0, f1
        sc.render.use_overwrite = False; sc.render.use_placeholder = True
        bpy.ops.render.render(animation=True)
    elif mode == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath=f'/home/user/reel44/v6/real/{sid}.blend')


if __name__ == '__main__':
    main()
