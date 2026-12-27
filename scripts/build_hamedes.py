"""
build_hamedes.py - builds the production Hamedes hamster character (Cage Chaos) in Blender 4.5 LTS.

Run:
  /workspace/tools/blender/blender -b --factory-startup -P /workspace/cage-chaos/scripts/build_hamedes.py
Output:
  /workspace/cage-chaos/rigs/hamedes.blend

Character faces -Y, Z up, stands on Z=0. Units: 1 BU ~ 10 cm (Hamedes is ~1.3 BU tall incl. ears).
Main mesh "Hamedes_Body" = body+head (cube-sphere, all quads) + joined quad-sphere shells for
ears, front paws, back feet and tail (disconnected but all-quad, each rigidly weighted to its bone).
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Quaternion

OUT = "/workspace/cage-chaos/rigs/hamedes.blend"
TAU = math.tau

# ---------------------------------------------------------------- helpers
def smoothstep(a, b, x):
    if b == a:
        return 0.0 if x < a else 1.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def gauss(d, s):
    return math.exp(-(d / s) ** 2)

def lerp(a, b, t):
    return a + (b - a) * t

def mix(c1, c2, t):
    return tuple(lerp(c1[i], c2[i], t) for i in range(4))

def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj

def new_mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob

def srgb(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hexcol(h):
    h = h.lstrip('#')
    return tuple(srgb(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + (1.0,)

def quad_sphere_bm(cuts=5):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        v.co = v.co.normalized()
    return bm

def set_color_attr(me, name, cols):
    attr = me.color_attributes.get(name) or me.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(cols):
        attr.data[i].color = c

# ---------------------------------------------------------------- colours
COL_TOP = hexcol("C9823E")      # golden-cinnamon back
COL_SIDE = hexcol("DDA05A")     # honey-tan sides
COL_HEAD = hexcol("D28E48")
COL_CREAM = hexcol("F9ECD6")    # belly / muzzle cream
COL_BLUSH = hexcol("F3B3A4")
COL_EAR_OUT = hexcol("C27A42")
COL_EAR_IN = hexcol("F2A9A6")
COL_NOSE = hexcol("EE8F98")
COL_PAW = hexcol("F1CBB6")
COL_TAIL = hexcol("E9B7A6")
COL_MOUTH = hexcol("6E332C")
COL_TONGUE = hexcol("E9787F")
COL_BROW = hexcol("6B3A1C")

# ---------------------------------------------------------------- body shape
PROFILE = [
    (-1.00, 0.00), (-0.98, 0.30), (-0.92, 0.52), (-0.82, 0.68), (-0.66, 0.81),
    (-0.45, 0.90), (-0.22, 0.945), (0.00, 0.955), (0.22, 0.935), (0.42, 0.885),
    (0.60, 0.80), (0.75, 0.675), (0.87, 0.51), (0.95, 0.33), (0.99, 0.15),
    (1.00, 0.00),
]

def profile_r(t):
    if t <= PROFILE[0][0]:
        return PROFILE[0][1]
    for (t0, r0), (t1, r1) in zip(PROFILE[:-1], PROFILE[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            u = u * u * (3 - 2 * u)
            return r0 + (r1 - r0) * u
    return PROFILE[-1][1]

BODY_C = Vector((0.0, 0.0, 0.60))
BODY_SZ = Vector((0.64, 0.60, 0.585))

def body_point(n):
    """map unit direction n (cube-sphere) to body surface"""
    t = n.z
    r = profile_r(t)
    horiz = math.sqrt(max(0.0, 1 - t * t))
    if horiz < 1e-9:
        x = y = 0.0
    else:
        x = n.x / horiz * r
        y = n.y / horiz * r
    p = Vector((x, y, t))
    front = max(0.0, -n.y)
    p.y -= 0.05 * front * gauss(t + 0.35, 0.5)
    # hamster cheek pouches: bulge on the lower front sides of the head
    for sx in (-1, 1):
        c = Vector((sx * 0.62, -0.62, 0.30)).normalized()
        d = (n - c).length
        p += Vector((sx * 0.55, -0.45, -0.1)).normalized() * 0.075 * gauss(d, 0.42)
    if t < -0.9:
        p.z = -0.9 + (p.z + 0.9) * 0.55
    return Vector((p.x * BODY_SZ.x, p.y * BODY_SZ.y, p.z * BODY_SZ.z)) + BODY_C

def build_body_bm():
    bm = quad_sphere_bm(11)
    for v in bm.verts:
        v.co = body_point(v.co.normalized())
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

# ---------------------------------------------------------------- feature layout
EYE_C = {1: Vector((0.225, -0.455, 0.885)), -1: Vector((-0.225, -0.455, 0.885))}
EYE_R = Vector((0.168, 0.150, 0.178))
NOSE_C = Vector((0.0, -0.575, 0.735))
MOUTH_C = Vector((0.0, -0.592, 0.655))
EAR_C = {1: Vector((0.30, -0.02, 1.13)), -1: Vector((-0.30, -0.02, 1.13))}
EAR_R = Vector((0.165, 0.075, 0.185))
PAWF_C = {1: Vector((0.165, -0.545, 0.43)), -1: Vector((-0.165, -0.545, 0.43))}
PAWF_R = Vector((0.105, 0.085, 0.125))
PAWB_C = {1: Vector((0.30, -0.40, 0.075)), -1: Vector((-0.30, -0.40, 0.075))}
PAWB_R = Vector((0.15, 0.17, 0.072))
TAIL_C = Vector((0.0, 0.575, 0.27))
TAIL_R = Vector((0.075, 0.085, 0.075))
CHEEK_C = {1: Vector((0.36, -0.40, 0.66)), -1: Vector((-0.36, -0.40, 0.66))}

def side(sx):
    return "L" if sx > 0 else "R"   # character's left = +X

# ---------------------------------------------------------------- materials
def fur_material():
    m = bpy.data.materials.new("Hamedes_Fur")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.80
    b.inputs["Sheen Weight"].default_value = 0.75
    b.inputs["Sheen Roughness"].default_value = 0.40
    b.inputs["Sheen Tint"].default_value = (1.0, 0.93, 0.84, 1.0)
    b.inputs["Specular IOR Level"].default_value = 0.30
    b.inputs["Subsurface Weight"].default_value = 0.06
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.25)
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Fur"
    attr.location = (-600, 200)
    nt.links.new(attr.outputs["Color"], b.inputs["Base Color"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1000, -200)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-800, -200)
    noise.inputs["Scale"].default_value = 160.0
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-400, -250)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def simple_mat(name, col, rough=0.8, sheen=0.0, coat=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = spec
    return m

def eye_material():
    """Glossy dark eye: deep black pupil, warm dark-brown iris ring, near-black limbal edge."""
    m = bpy.data.materials.new("Hamedes_Eye")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Specular IOR Level"].default_value = 0.6
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Normal"], sep.inputs[0])
    # front of eye faces -Y: use -Normal.y as "facing camera" measure (0..1)
    neg = nt.nodes.new("ShaderNodeMath")
    neg.operation = 'MULTIPLY'
    neg.inputs[1].default_value = -1.0
    nt.links.new(sep.outputs["Y"], neg.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    stops = [
        (0.00, hexcol("050304")),   # back / sides
        (0.55, hexcol("0A0605")),   # limbal edge
        (0.70, hexcol("4A2612")),   # warm dark brown iris ring
        (0.80, hexcol("6B3A1C")),
        (0.885, hexcol("030202")),  # pupil
    ]
    cr.elements[0].position = stops[0][0]
    cr.elements[0].color = stops[0][1]
    cr.elements[1].position = stops[1][0]
    cr.elements[1].color = stops[1][1]
    for pos, col in stops[2:]:
        e = cr.elements.new(pos)
        e.color = col
    nt.links.new(neg.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m

def catchlight_material():
    m = bpy.data.materials.new("Hamedes_Catchlight")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1, 1, 1, 1)
    em.inputs["Strength"].default_value = 3.0
    nt.links.new(em.outputs[0], out.inputs[0])
    return m

# ---------------------------------------------------------------- body colours
def body_fur_color(p):
    x, y, z = p
    col = mix(COL_SIDE, COL_TOP, smoothstep(0.0, 0.45, y) * 0.8 + 0.1)
    col = mix(col, COL_HEAD, 0.35 * smoothstep(0.75, 1.05, z))
    # cream belly: front lower area
    belly = smoothstep(-0.05, -0.38, y) * (1 - smoothstep(0.50, 0.70, z)) * (1 - smoothstep(0.30, 0.50, abs(x)))
    # cream muzzle / lower cheeks
    dx = x / 0.30
    dz = (z - 0.66) / 0.17
    muz = (1 - smoothstep(0.55, 1.0, math.sqrt(dx * dx + dz * dz))) * smoothstep(-0.25, -0.45, y)
    cream = max(belly, muz)
    col = mix(col, COL_CREAM, cream)
    # rosy blush on cheeks
    for sx in (-1, 1):
        d = (Vector(p) - Vector((sx * 0.40, -0.40, 0.70))).length
        col = mix(col, COL_BLUSH, 0.28 * gauss(d, 0.11) * (1 - muz * 0.5))
    return col

# ---------------------------------------------------------------- parts
def ellipsoid(center, radii, cuts=4, rot=None):
    bm = quad_sphere_bm(cuts)
    for v in bm.verts:
        v.co = Vector((v.co.x * radii.x, v.co.y * radii.y, v.co.z * radii.z))
        if rot is not None:
            v.co = rot @ v.co
        v.co += center
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def build_parts():
    """returns list of (obj, region_name) ; region used for weights/goal"""
    parts = []
    body = new_mesh_obj("Hamedes_Body", build_body_bm())
    set_color_attr(body.data, "Fur", [body_fur_color(v.co) for v in body.data.vertices])
    parts.append((body, "body"))
    for sx in (1, -1):
        rot = Matrix.Rotation(sx * math.radians(-14), 4, 'Y') @ Matrix.Rotation(math.radians(-8), 4, 'X')
        ear = new_mesh_obj(f"ear_{side(sx)}", ellipsoid(EAR_C[sx], EAR_R, 4, rot))
        set_color_attr(ear.data, "Fur", [COL_EAR_OUT] * len(ear.data.vertices))
        parts.append((ear, f"ear_{side(sx)}"))
        pf = new_mesh_obj(f"pawf_{side(sx)}", ellipsoid(PAWF_C[sx], PAWF_R, 3, Matrix.Rotation(sx * math.radians(12), 4, 'Y')))
        set_color_attr(pf.data, "Fur", [COL_PAW] * len(pf.data.vertices))
        parts.append((pf, f"paw_front_{side(sx)}"))
        pb = new_mesh_obj(f"pawb_{side(sx)}", ellipsoid(PAWB_C[sx], PAWB_R, 3))
        set_color_attr(pb.data, "Fur", [COL_PAW] * len(pb.data.vertices))
        parts.append((pb, f"paw_back_{side(sx)}"))
    tail = new_mesh_obj("tail", ellipsoid(TAIL_C, TAIL_R, 3))
    set_color_attr(tail.data, "Fur", [COL_TAIL] * len(tail.data.vertices))
    parts.append((tail, "tail"))
    return parts

import bpy, math, sys
from mathutils import Vector

def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def setup_studio(rx=720, ry=1280, samples=32):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = samples
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    # warm studio backdrop
    w = bpy.data.worlds.new("StudioWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = hexcol("F3DCC0")
    bg.inputs[1].default_value = 0.55
    # floor
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=12)
    fl = new_mesh_obj("Studio_Floor", bm)
    fl.data.materials.append(simple_mat("Studio_Floor_Mat", hexcol("EBCBA6"), 0.85))
    # backdrop wall (curved-ish big plane behind)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=12)
    bw = new_mesh_obj("Studio_Backdrop", bm)
    bw.location = (0, 6, 0)
    bw.rotation_euler = (math.radians(90), 0, 0)
    bw.data.materials.append(simple_mat("Studio_Backdrop_Mat", hexcol("F6E2C9"), 0.9))
    # 3-point lighting
    def area(name, loc, energy, size, color=(1, 1, 1), target=(0, 0, 0.7)):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        ld.shape = 'DISK'
        ob = bpy.data.objects.new(name, ld)
        ob.location = loc
        link(ob)
        look_at(ob, target)
        return ob
    area("Key_Light", (-2.2, -3.0, 3.2), 420, 3.0, (1.0, 0.96, 0.90))
    area("Fill_Light", (2.8, -2.4, 1.4), 140, 3.5, (0.92, 0.95, 1.0))
    area("Rim_Light", (0.8, 2.6, 2.8), 380, 2.0, (1.0, 0.93, 0.82))
    return sc

def simple_mat(name, col, rough=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough
    return m

def add_camera(name, loc, target, lens=70):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = 'VERTICAL' if bpy.context.scene.render.resolution_y >= bpy.context.scene.render.resolution_x else 'HORIZONTAL'
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    link(ob)
    look_at(ob, target)
    bpy.context.scene.camera = ob
    return ob


# ---------------------------------------------------------------- face & detail parts
def surf_y(x, z, off=0.0):
    ok, loc, n, idx = BODY_OBJ.ray_cast(Vector((x, -3, z)), Vector((0, 1, 0)))
    return (loc.y - off) if ok else -0.5

def tube_bm(points, radius, nseg=8, cap=True):
    """tube along a polyline of Vectors"""
    bm = bmesh.new()
    rings = []
    n = len(points)
    for i, p in enumerate(points):
        if i == 0:
            t = (points[1] - points[0]).normalized()
        elif i == n - 1:
            t = (points[-1] - points[-2]).normalized()
        else:
            t = (points[i + 1] - points[i - 1]).normalized()
        up = Vector((0, -1, 0))
        if abs(t.dot(up)) > 0.95:
            up = Vector((0, 0, 1))
        a = t.cross(up).normalized()
        b = t.cross(a).normalized()
        r = radius[i] if isinstance(radius, (list, tuple)) else radius
        ring = []
        for k in range(nseg):
            ang = TAU * k / nseg
            ring.append(bm.verts.new(p + a * (math.cos(ang) * r) + b * (math.sin(ang) * r)))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(nseg):
            k2 = (k + 1) % nseg
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def quad_sphere_obj_bm(center, radii, cuts=4, rot=None):
    bm = quad_sphere_bm(cuts)
    for v in bm.verts:
        v.co = Vector((v.co.x * radii.x, v.co.y * radii.y, v.co.z * radii.z))
        if rot is not None:
            v.co = rot @ v.co
        v.co += center
    return bm

def build_eye(sx, mats):
    s = side(sx)
    c = EYE_C[sx]
    bm = quad_sphere_bm(6)
    for v in bm.verts:
        v.co = Vector((v.co.x * EYE_R.x, v.co.y * EYE_R.y, v.co.z * EYE_R.z)) + c
    eye = new_mesh_obj(f"Hamedes_Eye_{s}", bm)
    eye.data.materials.append(mats["eye"])
    # catchlights parented to the eye
    catches = []
    for nm, lx, lz, rr in (("A", -0.052, 0.062, 0.040), ("B", 0.058, -0.052, 0.020)):
        k = 1 - (lx / EYE_R.x) ** 2 - (lz / EYE_R.z) ** 2
        yy = -EYE_R.y * math.sqrt(max(0.02, k))
        bm = quad_sphere_bm(2)
        for v in bm.verts:
            v.co = Vector((v.co.x * rr, v.co.y * rr * 0.30, v.co.z * rr)) + c + Vector((lx, yy - 0.002, lz))
        ob = new_mesh_obj(f"Hamedes_Catch{nm}_{s}", bm)
        ob.data.materials.append(mats["catch"])
        catches.append(ob)
    return eye, catches

def build_lid(sx, upper, mat):
    """Lid shell hugging the eye, built in the eye's vertical (Y-Z) profile and swept across X.
    The upper lid starts BEHIND the top pole so it can rotate closed without exposing a gap."""
    c = EYE_C[sx]
    R = EYE_R * 1.075
    nu, nv = 20, 8
    # profile angle phi in the Y-Z plane: 0 = front equator (-Y), +90 = top pole, 180 = back equator
    if upper:
        phi0, phi1 = math.radians(128), math.radians(34)   # behind the top -> rim above eye middle
    else:
        phi0, phi1 = math.radians(-125), math.radians(-62)
    bm = bmesh.new()
    grid = []
    for j in range(nv + 1):
        f = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu
            xn = lerp(-1.0, 1.0, u)
            # rim arch: middle of the upper lid rim sits a bit higher than the corners
            arch = 0.10 * math.cos(math.pi * (u - 0.5)) if upper else 0.0
            phi_end = phi1 + arch * (0.6 if upper else 0.0)
            # corners of the lid wrap a little less far down
            phi = lerp(phi0, phi_end, f)
            # profile radius shrinks toward the side edges so the lid closes around the eye sides
            yz_r = math.sqrt(max(0.0, 1.0 - xn * xn))
            yy = -math.cos(phi) * yz_r
            zz = math.sin(phi) * yz_r
            p = Vector((xn * R.x * 0.99, yy * R.y, zz * R.z))
            row.append(bm.verts.new(c + p))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = new_mesh_obj(f"Hamedes_Lid{'Upper' if upper else 'Lower'}_{side(sx)}", bm)
    ob.data.materials.append(mat)
    m = ob.modifiers.new("Solidify", 'SOLIDIFY')
    m.thickness = 0.010
    m.offset = 1.0
    return ob

def build_brow(sx, mat):
    """soft brow tuft sitting on the forehead just above the upper lid"""
    c = EYE_C[sx]
    pts = []
    n = 9
    for i in range(n):
        u = i / (n - 1)
        lx = lerp(-0.135, 0.135, u)
        outer = u if sx > 0 else 1 - u
        lz = 0.205 + 0.022 * math.sin(math.pi * u) - 0.030 * outer
        x = c.x + lx
        z = c.z + lz
        y = surf_y(x, z, 0.010)
        pts.append(Vector((x, y, z)))
    radii = [0.008 + 0.013 * math.sin(math.pi * i / (n - 1)) ** 0.7 for i in range(n)]
    bm = tube_bm(pts, radii, 8)
    return new_mesh_obj(f"Hamedes_Brow_{side(sx)}", bm)

def build_nose(mat):
    bm = quad_sphere_bm(4)
    for v in bm.verts:
        # rounded triangle-ish nose: wider at top
        x, y, z = v.co
        w = 1.0 + 0.25 * z
        v.co = Vector((x * 0.070 * w, y * 0.045, z * 0.050 * (0.85 if z < 0 else 1.0))) + NOSE_C
    return new_mesh_obj("Hamedes_Nose", bm)

def mouth_curve(kind, n=25):
    """returns list of (x, z) points in mouth plane for each shape"""
    pts = []
    for i in range(n):
        u = i / (n - 1)
        x = lerp(-1, 1, u)
        if kind == "neutral":
            # tiny cute 'w': two little arcs
            xx = lerp(-0.075, 0.075, u)
            zz = -0.012 - 0.020 * math.sin(math.pi * ((u * 2) % 1.0)) ** 0.8 + 0.010 * (1 - abs(x))
            if u < 0.02 or u > 0.98:
                zz += 0.006
        elif kind == "deadpan":
            xx = lerp(-0.070, 0.070, u)
            zz = -0.020 - 0.004 * math.cos(math.pi * x)
        elif kind == "manic":
            xx = lerp(-0.13, 0.13, u)
            zz = -0.010 - 0.030 * math.sin(math.pi * u)
        elif kind == "dumb":
            xx = lerp(-0.045, 0.045, u)
            zz = -0.03
        pts.append((xx, zz))
    return pts

def build_mouth(mat):
    pts2 = mouth_curve("neutral")
    pts = []
    for xx, zz in pts2:
        x = MOUTH_C.x + xx
        z = MOUTH_C.z + zz
        y = surf_y(x, z, 0.006)
        pts.append(Vector((x, y, z)))
    n = len(pts)
    radii = [0.006 + 0.0065 * math.sin(math.pi * i / (n - 1)) ** 0.5 for i in range(n)]
    bm = tube_bm(pts, radii, 8)
    return new_mesh_obj("Hamedes_Mouth", bm)

def build_inner_ear(sx, mat):
    c = EAR_C[sx]
    rot = Matrix.Rotation(sx * math.radians(-14), 4, 'Y')
    bm = quad_sphere_bm(4)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.105, v.co.y * 0.035, v.co.z * 0.125))
        v.co = rot @ v.co
        v.co += c + Vector((0, -0.058, -0.005))
    return new_mesh_obj(f"Hamedes_InnerEar_{side(sx)}", bm)




# ---------------------------------------------------------------- materials bundle
def make_materials():
    return {
        "fur": fur_material(),
        "eye": eye_material(),
        "catch": catchlight_material(),
        "lid": simple_mat("Hamedes_Lid", COL_HEAD, 0.78),
        "brow": simple_mat("Hamedes_Brow", COL_BROW, 0.75),
        "nose": simple_mat("Hamedes_Nose", COL_NOSE, 0.35),
        "mouth": simple_mat("Hamedes_Mouth", COL_MOUTH, 0.55),
        "tongue": simple_mat("Hamedes_Tongue", COL_TONGUE, 0.45),
        "inner": simple_mat("Hamedes_InnerEar", COL_EAR_IN, 0.7),
    }

# ---------------------------------------------------------------- assemble main mesh
REGIONS = {}   # region name -> list of vertex indices in Hamedes_Body

def assemble_main(mats):
    global BODY_OBJ
    parts = build_parts()
    BODY_OBJ = parts[0][0]
    # detail parts that are rigidly attached to head
    extras = []
    for sx in (1, -1):
        ie = build_inner_ear(sx, mats["inner"])
        extras.append((ie, f"ear_{side(sx)}"))
    # record regions by vertex counts, in join order
    order = [(ob, reg) for ob, reg in parts] + extras
    counts = [(reg, len(ob.data.vertices)) for ob, reg in order]
    base = parts[0][0]
    # join extras into base
    bpy.ops.object.select_all(action='DESELECT')
    for ob, reg in order:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.join()
    base.name = "Hamedes_Body"
    base.data.name = "Hamedes_Body"
    # materials: slot 0 fur, slot 1 inner ear
    base.data.materials.clear()
    base.data.materials.append(mats["fur"])
    base.data.materials.append(mats["inner"])
    REGIONS.clear()
    idx = 0
    for reg, n in counts:
        REGIONS.setdefault(reg, []).extend(range(idx, idx + n))
        idx += n
    inner_idx = set()
    for reg, n in counts:
        pass
    # assign inner ear material
    idx = 0
    for (ob_reg, n), (ob, reg) in zip(counts, order):
        if reg.startswith("ear_") and ob_reg == reg:
            pass
        idx += n
    # inner ears are the extras (last two)
    start = sum(n for _, n in counts[:-2])
    for p in base.data.polygons:
        p.material_index = 1 if p.vertices[0] >= start else 0
        p.use_smooth = True
    return base

# ---------------------------------------------------------------- rig
BONES = {}

def bone_defs():
    """name: (head, tail, parent, deform)"""
    d = {}
    d["root"] = ((0, 0.0, 0.0), (0, -0.30, 0.0), None)
    d["pelvis"] = ((0, 0.05, 0.22), (0, 0.05, 0.42), "root")
    d["belly"] = ((0, 0.02, 0.42), (0, 0.0, 0.60), "pelvis")
    d["chest"] = ((0, 0.0, 0.60), (0, -0.02, 0.78), "belly")
    d["head"] = ((0, -0.02, 0.78), (0, -0.02, 1.10), "chest")
    d["tail"] = (tuple(TAIL_C + Vector((0, -0.05, 0))), tuple(TAIL_C + Vector((0, 0.10, 0.02))), "pelvis")
    for sx in (1, -1):
        s = side(sx)
        ec = EAR_C[sx]
        d[f"ear_{s}"] = ((ec.x * 0.85, ec.y, ec.z - 0.14), (ec.x * 1.1, ec.y, ec.z + 0.16), "head")
        cc = CHEEK_C[sx]
        d[f"cheek_{s}"] = ((cc.x * 0.6, cc.y * 0.6, cc.z), (cc.x * 1.15, cc.y * 1.1, cc.z - 0.02), "head")
        yc = EYE_C[sx]
        d[f"eye_{s}"] = ((yc.x, yc.y, yc.z), (yc.x, yc.y - 0.16, yc.z), "head")
        d[f"lid_upper_{s}"] = ((yc.x, yc.y, yc.z), (yc.x, yc.y - 0.14, yc.z + 0.10), "head")
        d[f"lid_lower_{s}"] = ((yc.x, yc.y, yc.z), (yc.x, yc.y - 0.14, yc.z - 0.10), "head")
        d[f"brow_{s}"] = ((yc.x, yc.y - 0.05, yc.z + 0.22), (yc.x + 0.10 * sx, yc.y - 0.08, yc.z + 0.22), "head")
        pf = PAWF_C[sx]
        d[f"arm_{s}"] = ((sx * 0.20, -0.30, 0.52), (pf.x, pf.y + 0.04, pf.z + 0.04), "chest")
        d[f"paw_front_{s}"] = ((pf.x, pf.y + 0.04, pf.z + 0.04), (pf.x, pf.y - 0.06, pf.z - 0.10), f"arm_{s}")
        pb = PAWB_C[sx]
        d[f"leg_{s}"] = ((sx * 0.26, -0.10, 0.20), (pb.x, pb.y + 0.05, pb.z), "pelvis")
        d[f"paw_back_{s}"] = ((pb.x, pb.y + 0.06, pb.z), (pb.x, pb.y - 0.14, pb.z), f"leg_{s}")
    return d

NON_DEFORM_PREFIX = ()

def build_rig():
    arm = bpy.data.armatures.new("Hamedes_Rig")
    rig = bpy.data.objects.new("Hamedes_Rig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    defs = bone_defs()
    for name, (h, t, parent) in defs.items():
        b = arm.edit_bones.new(name)
        b.head = h
        b.tail = t
        b.roll = 0.0
    for name, (h, t, parent) in defs.items():
        if parent:
            arm.edit_bones[name].parent = arm.edit_bones[parent]
            arm.edit_bones[name].use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.show_in_front = True
    arm.display_type = 'OCTAHEDRAL'
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
    return rig

def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared)))
    return (p - (a + ab * t)).length

def skin_main(body, rig):
    me = body.data
    defs = bone_defs()
    groups = {}
    deform_bones = ["pelvis", "belly", "chest", "head", "cheek_L", "cheek_R",
                    "ear_L", "ear_R", "arm_L", "arm_R", "paw_front_L", "paw_front_R",
                    "leg_L", "leg_R", "paw_back_L", "paw_back_R", "tail", "root"]
    for n in deform_bones:
        groups[n] = body.vertex_groups.new(name=n)
    region_of = {}
    for reg, ids in REGIONS.items():
        for i in ids:
            region_of[i] = reg
    for v in me.vertices:
        reg = region_of.get(v.index, "body")
        w = {}
        if reg.startswith("ear_"):
            w[reg] = 1.0
        elif reg.startswith("paw_"):
            w[reg] = 1.0
        elif reg == "tail":
            w["tail"] = 1.0
        else:
            p = v.co
            z = p.z
            # vertical chain
            wp = 1 - smoothstep(0.26, 0.42, z)
            wb = smoothstep(0.26, 0.42, z) * (1 - smoothstep(0.50, 0.64, z))
            wc = smoothstep(0.50, 0.64, z) * (1 - smoothstep(0.70, 0.84, z))
            wh = smoothstep(0.70, 0.84, z)
            w["pelvis"] = wp
            w["belly"] = wb
            w["chest"] = wc
            w["head"] = wh
            # cheeks: influence on front side cheek pouches, only near head
            for sx in (1, -1):
                s = side(sx)
                cc = CHEEK_C[sx]
                d = (p - cc).length
                infl = 0.55 * gauss(d, 0.20) * smoothstep(-0.05, -0.30, p.y)
                if infl > 0.01 and p.x * sx > 0.05:
                    w[f"cheek_{s}"] = infl
            # front paws / arms: small influence around the shoulder so arms can move nearby fur
        tot = sum(w.values())
        for k, val in w.items():
            if val > 1e-4:
                groups[k].add([v.index], val / tot, 'REPLACE')
    # armature modifier
    m = body.modifiers.new("Armature", 'ARMATURE')
    m.object = rig
    m.use_vertex_groups = True
    body.parent = rig
    return groups

def bind_to_bone(ob, rig, bone):
    """skin a separate part rigidly to one bone via armature modifier"""
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    m = ob.modifiers.new("Armature", 'ARMATURE')
    m.object = rig
    ob.parent = rig




# ---------------------------------------------------------------- mouth with shape keys
MOUTH_KEYS = ["mouth_deadpan", "mouth_open_dumb", "mouth_manic_grin", "mouth_shock_o"]

def _mouth_outline(kind, cx, sy):
    """cx in [-1,1] across, sy in [-1,1] (square param vertical). returns (x, z) local"""
    if kind == "mouth_neutral":
        x = 0.074 * cx
        t = abs(cx)
        zline = -0.020 + 0.017 * t ** 1.5 - 0.015 * math.sin(math.pi * t) ** 1.2
        return x, zline + sy * 0.0072
    if kind == "mouth_deadpan":
        x = 0.066 * cx
        return x, -0.024 - 0.003 * (1 - cx * cx) + sy * 0.0058
    if kind == "mouth_open_dumb":
        return 0.040 * cx, -0.036 + 0.034 * sy
    if kind == "mouth_manic_grin":
        x = 0.128 * cx
        if sy >= 0:
            z = -0.006 + 0.008 * sy
        else:
            z = -0.006 + 0.062 * sy * (0.6 + 0.4 * (1 - cx * cx))
        z += 0.020 * cx * cx
        return x, z
    if kind == "mouth_shock_o":
        return 0.046 * cx, -0.038 + 0.050 * sy
    raise ValueError(kind)

def mouth_grid(kind, n=8):
    """(n+1)x(n+1) grid mapped from square to disc, then to mouth outline"""
    pts = []
    for j in range(n + 1):
        v = -1 + 2 * j / n
        for i in range(n + 1):
            u = -1 + 2 * i / n
            cx = u * math.sqrt(max(0.0, 1 - v * v / 2))
            sy = v * math.sqrt(max(0.0, 1 - u * u / 2))
            pts.append(_mouth_outline(kind, cx, sy))
    return pts

def mouth_world(x, z, lift=0.0):
    X = MOUTH_C.x + x
    Z = MOUTH_C.z + z
    y = surf_y(X, Z, 0.007 + lift)
    return Vector((X, y, Z))

def build_mouth_shapekeys(mats):
    n = 8
    base = mouth_grid("mouth_neutral", n)
    bm = bmesh.new()
    vs = []
    for x, z in base:
        vs.append(bm.verts.new(mouth_world(x, z)))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            bm.faces.new((vs[a], vs[a + 1], vs[a + 1 + n + 1], vs[a + n + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = new_mesh_obj("Hamedes_Mouth", bm)
    ob.data.materials.append(mats["mouth"])
    m = ob.modifiers.new("Solidify", 'SOLIDIFY')
    m.thickness = 0.006
    m.offset = 0.0
    ob.shape_key_add(name="Basis")
    for key in MOUTH_KEYS:
        pts = mouth_grid(key, n)
        sk = ob.shape_key_add(name=key)
        for vi, (x, z) in enumerate(pts):
            sk.data[vi].co = mouth_world(x, z, 0.002)
        sk.value = 0.0
    return ob




# ---------------------------------------------------------------- cheeks_stuffed shape key (body)
def add_cheek_shapekey(body):
    body.shape_key_add(name="Basis")
    sk = body.shape_key_add(name="cheeks_stuffed")
    body_ids = set(REGIONS["body"])
    for v in body.data.vertices:
        co = v.co.copy()
        if v.index in body_ids:
            for sx in (1, -1):
                cc = Vector((sx * 0.40, -0.36, 0.64))
                d = (co - cc).length
                g = gauss(d, 0.27)
                if co.x * sx > -0.02:
                    out = Vector((sx * 0.55, -0.75, -0.25)).normalized()
                    co = co + out * (0.16 * g)
        sk.data[v.index].co = co
    sk.value = 0.0
    return sk

# ---------------------------------------------------------------- SoftBody_Goal
def goal_weight(p, reg):
    if reg.startswith("ear_"):
        return 0.95
    if reg.startswith("paw_front_"):
        return 0.94
    if reg.startswith("paw_back_"):
        return 0.96
    if reg == "tail":
        return 0.60
    if reg.startswith("face:"):
        # eyes, lids, brows, nose, mouth: follow the (firm) head so the face stays readable
        return 0.95
    x, y, z = p
    # chubby torso base
    g = 0.40
    # belly front a bit floppier
    g -= 0.08 * smoothstep(-0.15, -0.45, y) * (1 - smoothstep(0.45, 0.7, z))
    # rump
    g += 0.04 * smoothstep(0.2, 0.5, y)
    # head / face firm
    g = lerp(g, 0.94, smoothstep(0.70, 0.88, z))
    # bottom underside a bit firmer so he rests on the floor without collapsing
    g = lerp(g, 0.70, 1 - smoothstep(0.08, 0.22, z))
    return max(0.28, min(0.98, g))

def add_goal_group(body):
    vg = body.vertex_groups.new(name="SoftBody_Goal")
    region_of = {}
    for reg, ids in REGIONS.items():
        for i in ids:
            region_of[i] = reg
    for v in body.data.vertices:
        vg.add([v.index], goal_weight(v.co, region_of.get(v.index, "body")), 'REPLACE')
    return vg

SB_SETTINGS = dict(
    mass=0.35,
    goal_default=0.7,
    goal_min=0.0,
    goal_max=1.0,
    goal_spring=0.55,
    goal_friction=6.0,
    pull=0.55,
    push=0.55,
    bend=1.2,
    damping=0.8,
    friction=0.5,
    spring_length=0,
)

def add_softbody(body, enabled_viewport=True):
    sb = body.modifiers.new("Softbody", 'SOFT_BODY')
    s = sb.settings
    s.vertex_group_goal = "SoftBody_Goal"
    s.use_goal = True
    for k, v in SB_SETTINGS.items():
        setattr(s, k, v)
    s.use_edges = True
    s.use_stiff_quads = True
    s.shear = 0.5
    s.use_self_collision = False
    sb.point_cache.frame_start = 1
    sb.point_cache.frame_end = 30
    return sb

def add_subsurf(body, levels=1):
    m = body.modifiers.new("Subdivision", 'SUBSURF')
    m.levels = levels
    m.render_levels = levels
    return m




# ---------------------------------------------------------------- join face parts into the simulated main mesh
FACE_GROUPS = {}   # control bone -> vertex indices in Hamedes_Body
MOUTH_IDX = []

def _apply_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)

def join_face_into_body(body, face_parts, mats):
    """face_parts: list of (obj, bone_name). Applies modifiers, joins into body, records groups.
    Mouth shape keys are transferred onto the joined mesh."""
    global MOUTH_IDX
    bpy.context.view_layer.update()
    # apply solidify etc.
    for ob, bone in face_parts:
        if ob.modifiers:
            _apply_modifiers(ob)
    # mouth shape key coordinates (world == local)
    mouth = next(ob for ob, b in face_parts if ob.name == "Hamedes_Mouth")
    mouth_keys = {}
    if mouth.data.shape_keys:
        for kb in mouth.data.shape_keys.key_blocks:
            mouth_keys[kb.name] = [d.co.copy() for d in kb.data]
    # material slots on body: keep existing, append new ones
    slot_names = [m.name for m in body.data.materials]
    part_mat = {}
    for ob, bone in face_parts:
        mn = ob.data.materials[0].name if ob.data.materials else None
        if mn and mn not in slot_names:
            body.data.materials.append(bpy.data.materials[mn])
            slot_names.append(mn)
        part_mat[ob.name] = slot_names.index(mn) if mn else 0
    # record counts
    start = len(body.data.vertices)
    counts = [(ob.name, bone, len(ob.data.vertices)) for ob, bone in face_parts]
    # join: body active
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    for ob, bone in face_parts:
        # remove armature modifiers on parts before join
        for m in list(ob.modifiers):
            ob.modifiers.remove(m)
        ob.parent = None
        ob.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    idx = start
    FACE_GROUPS.clear()
    mouth_start = None
    for name, bone, n in counts:
        ids = list(range(idx, idx + n))
        FACE_GROUPS.setdefault(bone, []).extend(ids)
        REGIONS[f"face:{name}"] = ids
        if name == "Hamedes_Mouth":
            mouth_start = idx
            MOUTH_IDX = ids
        idx += n
    # material assignment by vertex range
    idx = start
    ranges = []
    for name, bone, n in counts:
        ranges.append((idx, idx + n, part_mat[name]))
        idx += n
    for p in body.data.polygons:
        v0 = p.vertices[0]
        for a, b, mi in ranges:
            if a <= v0 < b:
                p.material_index = mi
                break
        p.use_smooth = True
    # shape keys on body: Basis + cheeks_stuffed already exist; add mouth keys
    if body.data.shape_keys is None:
        body.shape_key_add(name="Basis")
    for key in MOUTH_KEYS:
        sk = body.shape_key_add(name=key)
        if key in mouth_keys:
            for j, vid in enumerate(MOUTH_IDX):
                sk.data[vid].co = mouth_keys[key][j]
        sk.value = 0.0
    # mouth Basis may differ from neutral? Basis is neutral already in mesh
    return body

def skin_face_groups(body):
    """rigidly weight joined face parts to their control bones"""
    for bone, ids in FACE_GROUPS.items():
        vg = body.vertex_groups.get(bone) or body.vertex_groups.new(name=bone)
        vg.add(ids, 1.0, 'REPLACE')


if __name__ == "__main__" and os.environ.get("HAMEDES_PROTO") == "3":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = build_parts()
    fur = fur_material()
    for ob, reg in parts:
        ob.data.materials.append(fur)
    setup_studio(600, 600, 32)
    add_camera("cam", (1.3, -3.4, 1.2), (0, 0, 0.62), 60)
    bpy.context.scene.render.filepath = "/workspace/cage-chaos/work/proto_parts.png"
    bpy.ops.render.render(write_still=True)

if __name__ == "__main__" and os.environ.get("HAMEDES_PROTO") == "4":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = build_parts()
    BODY_OBJ = parts[0][0]
    fur = fur_material()
    for ob, reg in parts:
        ob.data.materials.append(fur)
    mats = {
        "eye": eye_material(),
        "catch": catchlight_material(),
        "lid": simple_mat("Hamedes_LidMat", COL_HEAD, 0.8),
        "brow": simple_mat("Hamedes_BrowMat", COL_BROW, 0.8),
        "nose": simple_mat("Hamedes_NoseMat", COL_NOSE, 0.35),
        "mouth": simple_mat("Hamedes_MouthMat", COL_MOUTH, 0.6),
        "inner": simple_mat("Hamedes_InnerEarMat", COL_EAR_IN, 0.7),
    }
    for sx in (1, -1):
        eye, catches = build_eye(sx, mats)
        build_lid(sx, True, mats["lid"])
        build_lid(sx, False, mats["lid"])
        b = build_brow(sx, mats["brow"])
        b.data.materials.append(mats["brow"])
        ie = build_inner_ear(sx, mats["inner"])
        ie.data.materials.append(mats["inner"])
    nose = build_nose(mats["nose"]); nose.data.materials.append(mats["nose"])
    mo = build_mouth(mats["mouth"]); mo.data.materials.append(mats["mouth"])
    setup_studio(600, 600, 32)
    add_camera("cam", (0.9, -3.4, 1.0), (0, 0, 0.7), 60)
    bpy.context.scene.render.filepath = "/workspace/cage-chaos/work/proto_face.png"
    bpy.ops.render.render(write_still=True)
    add_camera("cam2", (0.0, -3.4, 0.85), (0, 0, 0.7), 70)
    bpy.context.scene.render.filepath = "/workspace/cage-chaos/work/proto_face_front.png"
    bpy.ops.render.render(write_still=True)



# ---------------------------------------------------------------- full build
def build_character():
    mats = make_materials()
    body = assemble_main(mats)
    rig = build_rig()
    skin_main(body, rig)
    add_cheek_shapekey(body)
    face = []
    for sx in (1, -1):
        sd = side(sx)
        eye, catches = build_eye(sx, mats)
        face.append((eye, f"eye_{sd}"))
        for c in catches:
            face.append((c, f"eye_{sd}"))
        face.append((build_lid(sx, True, mats["lid"]), f"lid_upper_{sd}"))
        face.append((build_lid(sx, False, mats["lid"]), f"lid_lower_{sd}"))
        br = build_brow(sx, mats["brow"])
        br.data.materials.append(mats["brow"])
        face.append((br, f"brow_{sd}"))
    nose = build_nose(mats["nose"])
    nose.data.materials.append(mats["nose"])
    face.append((nose, "head"))
    mo = build_mouth_shapekeys(mats)
    face.append((mo, "head"))
    join_face_into_body(body, face, mats)
    skin_face_groups(body)
    add_goal_group(body)
    add_softbody(body)
    add_subsurf(body, 1)
    return body, rig, mats

def configure_scene(rx=720, ry=1280, samples=32):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.fps = 24
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    sc.frame_start = 1
    sc.frame_end = 30
    try:
        sc.view_settings.view_transform = 'AgX'
    except Exception:
        pass
    return sc

def build_production():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body, rig, mats = build_character()
    setup_studio(720, 1280, 32)
    configure_scene()
    add_camera("Camera_9x16", (0.0, -4.2, 1.0), (0, 0, 0.68), 70)
    # organise collections
    coll = bpy.data.collections.new("Hamedes")
    bpy.context.scene.collection.children.link(coll)
    for ob in (body, rig):
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
    rig["character"] = "Hamedes"
    rig["series"] = "Cage Chaos"
    bpy.context.scene.frame_set(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    me = body.data
    print("SAVED", OUT)
    print("STATS verts", len(me.vertices), "faces", len(me.polygons),
          "quads", sum(1 for p in me.polygons if len(p.vertices) == 4),
          "tris", sum(1 for p in me.polygons if len(p.vertices) == 3),
          "ngons", sum(1 for p in me.polygons if len(p.vertices) > 4))
    print("STATS bones", len(rig.data.bones), [b.name for b in rig.data.bones])
    print("STATS vgroups", [g.name for g in body.vertex_groups])
    print("STATS shapekeys", [k.name for k in me.shape_keys.key_blocks])
    print("STATS modifiers", [m.type for m in body.modifiers])

if __name__ == "__main__" and os.environ.get("HAMEDES_BUILD") == "1":
    build_production()
