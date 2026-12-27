"""
build_cage.py - builds the reusable modular Cage Chaos cage set.

  /workspace/tools/blender/blender -b --factory-startup -P /workspace/cage-chaos/scripts/build_cage.py

Writes /workspace/cage-chaos/sets/cage.blend  (cage + lighting + cameras, NO hamster).

Coordinates: Z up, camera looks from -Y, so the hamster (which faces -Y) faces the camera.
Floor of the bedding top surface is Z = 0, so Hamedes (feet at Z = 0) stands on the bedding.

Collections (toggle / swap per episode):
  Cage_Base         pastel warm-teal molded tray + raised lip        (Collision)
  Cage_Bedding      cream/tan paper-fluff bedding floor              (Collision)
  Cage_Bars         back wall panel, back / side / roof wire bars    (Collision on bars)
  Cage_Wheel        colorful wheel on the back-left wall + Wheel_Spin_Pivot (Collision)
  Cage_WaterBottle  pastel bottle + sipper tube on the right bars    (Collision)
  Cage_PropSlots    PropSlot_Center / PropSlot_Left / PropSlot_Right empties
  Cage_Collision    invisible collision proxies (floor slab, back, sides, roof, front)
  Cage_Lighting     soft bright 3-point area rig (key, fill, rim)
  Cage_Cameras      Cage_Camera (locked 9:16) + Cage_Camera_Close (punchline push)
"""
import bpy, math, os
from mathutils import Vector

OUT = "/workspace/cage-chaos/sets/cage.blend"

# ---------------------------------------------------------------- dimensions
IX = 1.50          # inner half width of tray
FRONT_Y = -1.55    # inner front wall of tray
BACK_Y = 1.45      # inner back wall of tray
WALL_T = 0.14
LIP_TOP = 0.40     # top of the raised lip
FLOOR_Z = -0.30    # tray floor (under bedding)
BAR_TOP = 3.55
FRONT_LIP_TOP = 0.17   # low front lip: never covers Hamedes's body
BAR_R = 0.022

def hexcol(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(lin(c) for c in srgb) + (1.0,)

def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c

def link_only(obj, cname):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll(cname).objects.link(obj)

def mat(name, color, rough=0.5, metal=0.0, alpha=1.0, coat=0.0, sheen=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hexcol(color) if isinstance(color, str) else color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if "Sheen Weight" in b.inputs:
        b.inputs["Sheen Weight"].default_value = sheen
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = 'BLENDED'
        m.use_transparent_shadow = False
    m.diffuse_color = hexcol(color) if isinstance(color, str) else color
    return m

def bedding_mat():
    m = mat("Cage_Bedding_Mat", "F3E3C3", rough=0.95, sheen=0.4)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 38.0
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = hexcol("E6CFA6")
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = hexcol("F8EBD2")
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 90.0
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def assign(obj, m):
    obj.data.materials.clear()
    obj.data.materials.append(m)

def smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True

def box(name, size, loc, cname, m=None, bevel=0.0, segs=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        bv = o.modifiers.new("Bevel", 'BEVEL')
        bv.width = bevel
        bv.segments = segs
        bv.limit_method = 'ANGLE'
    smooth(o)
    if m:
        assign(o, m)
    link_only(o, cname)
    return o

def cyl(name, r, depth, loc, cname, m=None, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    smooth(o)
    if m:
        assign(o, m)
    link_only(o, cname)
    return o

def torus(name, R, r, loc, cname, m=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=48, minor_segments=12)
    o = bpy.context.object
    o.name = name
    smooth(o)
    if m:
        assign(o, m)
    link_only(o, cname)
    return o

def sphere(name, r, loc, cname, m=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    smooth(o)
    if m:
        assign(o, m)
    link_only(o, cname)
    return o

def empty(name, loc, cname, size=0.25, kind='PLAIN_AXES'):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = kind
    e.empty_display_size = size
    e.location = loc
    coll(cname).objects.link(e)
    return e

# Bake speed: ONLY the simple hidden proxies in Cage_Collision carry Collision physics.
# Collision against the detailed bars / bedding / tray / wheel / bottle made Soft Body bakes
# take many minutes, so those visible meshes stay collision-free.
PROXY_ONLY_COLLISION = True

def add_collision(obj, outer=0.03, inner=0.03, friction=0.9):
    if obj.type != 'MESH':
        return
    if PROXY_ONLY_COLLISION and not obj.name.startswith("CageCol_"):
        return
    if not any(m.type == 'COLLISION' for m in obj.modifiers):
        obj.modifiers.new("Collision", 'COLLISION')
    c = obj.collision
    c.thickness_outer = outer
    c.thickness_inner = inner
    c.damping = 0.6
    c.cloth_friction = friction
    c.use_culling = False
    c.use_normal = False

def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    j = bpy.context.object
    j.name = name
    return j

# ---------------------------------------------------------------- scene setup
def setup_scene(sc):
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.render.fps_base = 1.0
    sc.frame_start = 1
    sc.frame_end = 1800
    sc.eevee.taa_render_samples = 32
    sc.eevee.use_shadows = True
    sc.eevee.use_raytracing = True
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'
    w = sc.world or bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = hexcol("F2D9BE")
    bg.inputs[1].default_value = 0.35

# ---------------------------------------------------------------- build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "CageChaos"
    setup_scene(sc)

    teal = mat("Cage_Tray_Teal", "45AEA3", rough=0.38, coat=0.25)
    teal_lip = mat("Cage_Tray_Lip", "5FB3A8", rough=0.35, coat=0.3)
    wall = mat("Cage_BackWall_Mat", "F6DFC2", rough=0.8)
    metal = mat("Cage_Bar_Metal", "DDE3E8", rough=0.28, metal=0.85)
    bed = bedding_mat()

    # ---------------- Cage_Base : tray with raised lip
    ox = IX + WALL_T
    fy = FRONT_Y - WALL_T
    by = BACK_Y + WALL_T
    base_h = LIP_TOP - (FLOOR_Z - 0.12)
    base_cz = (LIP_TOP + FLOOR_Z - 0.12) / 2
    parts = []
    parts.append(box("tray_floor", (2 * ox, by - fy, 0.12), (0, (fy + by) / 2, FLOOR_Z - 0.06), "Cage_Base", teal, 0.03))
    # front wall is a LOW lip so the camera sees Hamedes's whole body
    fh = FRONT_LIP_TOP - (FLOOR_Z - 0.12)
    parts.append(box("tray_front", (2 * ox, WALL_T, fh), (0, FRONT_Y - WALL_T / 2, (FLOOR_Z - 0.12) + fh / 2), "Cage_Base", teal, 0.04, 6))
    parts.append(box("tray_back", (2 * ox, WALL_T, base_h), (0, BACK_Y + WALL_T / 2, base_cz), "Cage_Base", teal, 0.05, 6))
    parts.append(box("tray_left", (WALL_T, by - fy, base_h), (-IX - WALL_T / 2, (fy + by) / 2, base_cz), "Cage_Base", teal, 0.05, 6))
    parts.append(box("tray_right", (WALL_T, by - fy, base_h), (IX + WALL_T / 2, (fy + by) / 2, base_cz), "Cage_Base", teal, 0.05, 6))
    # rounded lip rim on top edge
    lip_z = LIP_TOP
    parts.append(box("lip_front", (2 * ox + 0.08, WALL_T + 0.08, 0.08), (0, FRONT_Y - WALL_T / 2, FRONT_LIP_TOP), "Cage_Base", teal_lip, 0.035, 6))
    parts.append(box("lip_back", (2 * ox + 0.08, WALL_T + 0.08, 0.09), (0, BACK_Y + WALL_T / 2, lip_z), "Cage_Base", teal_lip, 0.04, 6))
    parts.append(box("lip_left", (WALL_T + 0.08, by - fy + 0.08, 0.09), (-IX - WALL_T / 2, (fy + by) / 2, lip_z), "Cage_Base", teal_lip, 0.04, 6))
    parts.append(box("lip_right", (WALL_T + 0.08, by - fy + 0.08, 0.09), (IX + WALL_T / 2, (fy + by) / 2, lip_z), "Cage_Base", teal_lip, 0.04, 6))
    base = join(parts, "Cage_Base_Tray")
    add_collision(base)

    # ---------------- Cage_Bedding : soft sculpted fluff floor, top at Z = 0
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=40, size=1, location=(0, (FRONT_Y + BACK_Y) / 2, 0))
    b = bpy.context.object
    b.name = "Cage_Bedding_Floor"
    b.scale = (2 * IX + 0.02, BACK_Y - FRONT_Y + 0.02, 1)
    bpy.ops.object.transform_apply(scale=True)
    import random
    rnd = random.Random(7)
    for v in b.data.vertices:
        x, y = v.co.x, v.co.y
        h = 0.018 * math.sin(x * 3.1 + 0.7) * math.cos(y * 2.6) + 0.012 * math.sin(x * 7.3 - y * 5.1) + 0.006 * math.sin(x * 13.0 + y * 11.0)
        v.co.z = h - 0.0
    # solidify down to tray floor so it is a closed fluffy slab
    sol = b.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = 0.30
    sol.offset = -1
    smooth(b)
    assign(b, bed)
    link_only(b, "Cage_Bedding")
    add_collision(b, outer=0.02, inner=0.03)
    # a few scattered chunky shavings / fluff tufts for texture (no collision needed, tiny)
    shav_mats = [mat("Cage_Shaving_A", "E9D2A8", rough=0.9), mat("Cage_Shaving_B", "F7E8CC", rough=0.9),
                 mat("Cage_Shaving_C", "DDBE90", rough=0.9)]
    tufts = []
    for i in range(46):
        x = rnd.uniform(-IX + 0.1, IX - 0.1)
        y = rnd.uniform(FRONT_Y + 0.1, BACK_Y - 0.1)
        if abs(x) < 0.75 and -0.75 < y < 0.75:
            continue  # keep the spot where Hamedes stands clean
        t = sphere(f"tuft_{i}", 1.0, (x, y, 0.012), "Cage_Bedding", shav_mats[i % 3],
                   scale=(rnd.uniform(0.06, 0.12), rnd.uniform(0.025, 0.045), 0.018))
        t.rotation_euler = (0, 0, rnd.uniform(0, math.pi))
        tufts.append(t)
    if tufts:
        join(tufts, "Cage_Bedding_Scatter")
    # animatable loose bedding clumps (kicked up when digging)
    tparent = empty("Bedding_Tufts", (0, 0, 0), "Cage_Bedding", 0.25, 'PLAIN_AXES')
    clump_spots = [(-0.55, -0.75), (0.45, -0.85), (-0.95, -0.25), (0.85, -0.15), (0.15, -1.05),
                   (-0.25, -0.95), (1.05, -0.75), (-1.15, -0.85), (0.62, -0.55), (-0.72, -0.5)]
    for i, (x, y) in enumerate(clump_spots):
        c = sphere(f"Bedding_Tuft_{i+1:02d}", 1.0, (x, y, 0.035), "Cage_Bedding", shav_mats[i % 3],
                   scale=(rnd.uniform(0.11, 0.16), rnd.uniform(0.07, 0.10), 0.05))
        c.rotation_euler = (0, 0, rnd.uniform(0, math.pi))
        bpy.context.view_layer.update()
        mw = c.matrix_world.copy()
        c.parent = tparent
        c.matrix_world = mw
    # diggable mound near the front-left of Hamedes
    mound = sphere("Bedding_Mound", 1.0, (-0.62, -0.62, 0.0), "Cage_Bedding", shav_mats[1], scale=(0.42, 0.34, 0.11))
    bpy.context.view_layer.objects.active = mound
    mound.select_set(True)
    bpy.ops.object.transform_apply(scale=True)
    bpy.context.view_layer.update()
    mw = mound.matrix_world.copy()
    mound.parent = tparent
    mound.matrix_world = mw

    # ---------------- Cage_Bars : back wall panel + wire frame
    back_panel = box("Cage_BackWall", (2 * ox + 0.1, 0.06, BAR_TOP - LIP_TOP + 0.3),
                     (0, by + 0.05, (BAR_TOP + LIP_TOP) / 2 + 0.05), "Cage_Bars", wall, 0.02)
    bars = []
    bar_y = by - 0.0   # back bars just in front of back panel
    xs = [round(-1.5 + 0.3 * i, 3) for i in range(11)]
    for x in xs:
        bars.append(cyl(f"bar_back_{x}", BAR_R, BAR_TOP - LIP_TOP + 0.05, (x, BACK_Y + 0.07, (BAR_TOP + LIP_TOP) / 2), "Cage_Bars", metal, verts=12))
    # side bars (run along Y)
    side_x = IX + WALL_T / 2
    ys = [round(FRONT_Y + 0.25 + 0.3 * i, 3) for i in range(10)]
    for y in ys:
        if y > BACK_Y:
            continue
        bars.append(cyl(f"bar_sideL_{y}", BAR_R, BAR_TOP - LIP_TOP + 0.05, (-side_x, y, (BAR_TOP + LIP_TOP) / 2), "Cage_Bars", metal, verts=12))
        bars.append(cyl(f"bar_sideR_{y}", BAR_R, BAR_TOP - LIP_TOP + 0.05, (side_x, y, (BAR_TOP + LIP_TOP) / 2), "Cage_Bars", metal, verts=12))
    # corner posts (slightly thicker), front posts frame the shot edges
    for sx in (-1, 1):
        for yy in (FRONT_Y - WALL_T / 2, BACK_Y + WALL_T / 2):
            bars.append(cyl(f"post_{sx}_{yy}", 0.04, BAR_TOP - LIP_TOP + 0.1, (sx * side_x, yy, (BAR_TOP + LIP_TOP) / 2), "Cage_Bars", metal, verts=16))
    # horizontal rails: back + sides at two heights, plus top frame. No front rails (front stays open).
    for z in (1.45, 2.55, BAR_TOP):
        bars.append(cyl(f"rail_back_{z}", 0.03, 2 * side_x + 0.06, (0, BACK_Y + 0.07, z), "Cage_Bars", metal, rot=(0, math.pi / 2, 0), verts=12))
        for sx in (-1, 1):
            bars.append(cyl(f"rail_side_{sx}_{z}", 0.03, by - fy, (sx * side_x, (fy + by) / 2, z), "Cage_Bars", metal, rot=(math.pi / 2, 0, 0), verts=12))
    # top side rails connecting front posts to back (frame), and a front top rail high above
    bars.append(cyl("rail_front_top", 0.035, 2 * side_x + 0.06, (0, FRONT_Y - WALL_T / 2, BAR_TOP), "Cage_Bars", metal, rot=(0, math.pi / 2, 0), verts=12))
    # roof bars running front-to-back
    for x in xs[1:-1]:
        bars.append(cyl(f"bar_roof_{x}", BAR_R, by - fy, (x, (fy + by) / 2, BAR_TOP + 0.0), "Cage_Bars", metal, rot=(math.pi / 2, 0, 0), verts=12))
    frame = join(bars, "Cage_Bars_Frame")
    add_collision(frame, outer=0.03, inner=0.02)

    # ---------------- Cage_Wheel : low floor-standing running drum, back-left, open toward camera
    # Hamedes (~1.3 tall) steps inside the open front and runs on the inner track at the bottom.
    wheel_colors = [mat("Wheel_Coral", "FF7A6B", rough=0.4, coat=0.3),
                    mat("Wheel_Yellow", "FFC857", rough=0.4, coat=0.3),
                    mat("Wheel_Mint", "7ED6A5", rough=0.4, coat=0.3),
                    mat("Wheel_Lilac", "B9A3F0", rough=0.4, coat=0.3)]
    hub_mat = mat("Wheel_Hub", "FFF4E0", rough=0.35, coat=0.3)
    stand_mat = mat("Wheel_Stand", "6FB7D6", rough=0.4, coat=0.3)
    RW = 0.80          # drum radius
    DEPTH = 0.62       # running drum depth
    wc = Vector((-0.64, 0.62, RW + 0.05))   # bottom of drum just above bedding
    pivot = empty("Wheel_Spin_Pivot", wc, "Cage_Wheel", size=0.3, kind='ARROWS')
    pivot.rotation_mode = 'XYZ'

    def tube(name, r_out, r_in, depth, loc, cname, m, verts=64):
        import bmesh
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        rings = []
        for yy in (-depth / 2, depth / 2):
            for rr in (r_out, r_in):
                ring = []
                for i in range(verts):
                    a = 2 * math.pi * i / verts
                    ring.append(bm.verts.new((math.cos(a) * rr, yy, math.sin(a) * rr)))
                rings.append(ring)
        fo, fi, bo, bi = rings
        for i in range(verts):
            j = (i + 1) % verts
            bm.faces.new((fo[i], fo[j], bo[j], bo[i]))   # outer wall
            bm.faces.new((fi[j], fi[i], bi[i], bi[j]))   # inner running track
            bm.faces.new((fo[j], fo[i], fi[i], fi[j]))   # front lip
            bm.faces.new((bo[i], bo[j], bi[j], bi[i]))   # back lip
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        o.location = loc
        coll(cname).objects.link(o)
        smooth(o)
        assign(o, m)
        return o

    parts = []
    parts.append(tube("Wheel_Drum", RW, RW - 0.05, DEPTH, (0, 0, 0), "Cage_Wheel", wheel_colors[1]))
    parts.append(torus("Wheel_Rim_Front", RW - 0.01, 0.045, (0, -DEPTH / 2, 0), "Cage_Wheel", wheel_colors[0], rot=(math.pi / 2, 0, 0)))
    parts.append(torus("Wheel_Rim_Back", RW - 0.01, 0.04, (0, DEPTH / 2, 0), "Cage_Wheel", wheel_colors[0], rot=(math.pi / 2, 0, 0)))
    # back plate with spokes (behind the runner), open front
    for i in range(8):
        a = i * math.pi / 4
        sp = cyl(f"Wheel_Spoke_{i}", 0.026, RW - 0.05, (math.cos(a) * (RW - 0.05) / 2, DEPTH / 2 - 0.02, math.sin(a) * (RW - 0.05) / 2),
                 "Cage_Wheel", wheel_colors[2 + (i % 2)], verts=10)
        sp.rotation_euler = (0, math.pi / 2 - a, 0)
        parts.append(sp)
    parts.append(cyl("Wheel_Hub", 0.12, 0.08, (0, DEPTH / 2 - 0.02, 0), "Cage_Wheel", hub_mat, rot=(math.pi / 2, 0, 0), verts=24))
    parts.append(sphere("Wheel_HubCap", 0.065, (0, DEPTH / 2 - 0.07, 0), "Cage_Wheel", wheel_colors[0]))
    # grip ridges on the running track
    for i in range(16):
        a = i * math.pi / 8
        rr = RW - 0.06
        g = box(f"Wheel_Grip_{i}", (0.035, DEPTH - 0.12, 0.018), (math.cos(a) * rr, 0, math.sin(a) * rr), "Cage_Wheel", wheel_colors[3], 0.005, 2)
        g.rotation_euler = (0, math.pi / 2 - a, 0)
        parts.append(g)
    wheel = join(parts, "Cage_Wheel_Spinner")
    sc.cursor.location = (0, 0, 0)
    bpy.context.view_layer.objects.active = wheel
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    wheel.parent = pivot
    wheel.matrix_parent_inverse.identity()
    wheel.location = (0, 0, 0)
    wheel.rotation_euler = (0, 0, 0)

    # floor stand behind the drum holding the axle
    stand = []
    axle_y = wc.y + DEPTH / 2 + 0.08
    stand.append(cyl("Wheel_Axle", 0.04, 0.22, (wc.x, wc.y + DEPTH / 2 + 0.06, wc.z), "Cage_Wheel", metal, rot=(math.pi / 2, 0, 0), verts=16))
    stand.append(box("Wheel_Stand_Post", (0.10, 0.08, wc.z), (wc.x, axle_y + 0.06, wc.z / 2), "Cage_Wheel", stand_mat, 0.02))
    stand.append(box("Wheel_Stand_Foot", (0.62, 0.30, 0.06), (wc.x, axle_y + 0.02, 0.03), "Cage_Wheel", stand_mat, 0.025, 4))
    join(stand, "Cage_Wheel_Stand")
    # marker: where Hamedes stands to run (inside the drum, on the track, facing camera)
    empty("Wheel_Run_Spot", (wc.x, wc.y - 0.02, 0.05 + 0.0), "Cage_Wheel", 0.2, 'CIRCLE')

    # ---------------- Cage_WaterBottle : lowered on the back-right bars, spout at drinking height
    bottle_mat = mat("Bottle_Pastel", "9FD8F2", rough=0.08, alpha=0.45, coat=0.6)
    water_mat = mat("Bottle_Water", "6CC4EE", rough=0.1, alpha=0.7)
    cap_mat = mat("Bottle_Cap", "FF8FA3", rough=0.4, coat=0.3)
    bc = Vector((1.02, BACK_Y - 0.20, 1.50))
    broot = empty("WaterBottle_Root", bc, "Cage_WaterBottle", 0.25, 'ARROWS')
    body_b = cyl("Bottle_Body", 0.18, 0.58, bc, "Cage_WaterBottle", bottle_mat, verts=32)
    bv = body_b.modifiers.new("Bevel", 'BEVEL')
    bv.width = 0.05
    bv.segments = 4
    water = cyl("Bottle_Water", 0.155, 0.34, (bc.x, bc.y, bc.z - 0.10), "Cage_WaterBottle", water_mat, verts=32)
    top = sphere("Bottle_Top", 0.18, (bc.x, bc.y, bc.z + 0.29), "Cage_WaterBottle", bottle_mat, scale=(1, 1, 0.6))
    cap = cyl("Bottle_Cap", 0.11, 0.10, (bc.x, bc.y, bc.z + 0.40), "Cage_WaterBottle", cap_mat, verts=24)
    tube_b = cyl("Bottle_Sipper", 0.026, 0.42, (bc.x, bc.y - 0.06, bc.z - 0.47), "Cage_WaterBottle", metal, rot=(math.radians(16), 0, 0), verts=12)
    tip = sphere("Bottle_Sipper_Tip", 0.036, (bc.x, bc.y - 0.12, bc.z - 0.67), "Cage_WaterBottle", metal)
    holder = torus("Bottle_Holder", 0.205, 0.022, (bc.x, bc.y, bc.z + 0.05), "Cage_WaterBottle", metal)
    strap = box("Bottle_Strap", (0.05, 0.24, 0.05), (bc.x, bc.y + 0.2, bc.z + 0.05), "Cage_WaterBottle", metal, 0.01)
    bottle = join([body_b, water, top, cap, tube_b, tip, holder, strap], "Cage_WaterBottle_Assembly")
    bpy.context.view_layer.objects.active = bottle
    sc.cursor.location = bc
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bottle.parent = broot
    bottle.matrix_parent_inverse.identity()
    bottle.location = (0, 0, 0)
    # spout tip world position ~ (1.02, 1.13, 0.83): reachable when Hamedes stands up on his hind legs
    empty("Water_Drink_Spot", (bc.x, bc.y - 0.12 - 0.62, 0.0), "Cage_WaterBottle", 0.2, 'CIRCLE')

    # ---------------- Cage_Door : hinged door in the RIGHT side wall (does not clutter the front view)
    door_mat = mat("Cage_Door_Frame", "FFB25E", rough=0.38, coat=0.3)
    dy0, dy1 = -0.55, 0.65          # door opening along Y
    dz0, dz1 = LIP_TOP + 0.04, 2.05  # door opening heights
    hinge = Vector((side_x, dy1, 0))
    dpiv = empty("Cage_Door_Pivot", hinge, "Cage_Door", 0.3, 'ARROWS')
    dpiv.rotation_mode = 'XYZ'
    dparts = []
    ym = (dy0 + dy1) / 2
    zm = (dz0 + dz1) / 2
    dparts.append(cyl("door_top", 0.034, dy1 - dy0, (side_x, ym, dz1), "Cage_Door", door_mat, rot=(math.pi / 2, 0, 0), verts=12))
    dparts.append(cyl("door_bot", 0.034, dy1 - dy0, (side_x, ym, dz0), "Cage_Door", door_mat, rot=(math.pi / 2, 0, 0), verts=12))
    dparts.append(cyl("door_front", 0.034, dz1 - dz0, (side_x, dy0, zm), "Cage_Door", door_mat, verts=12))
    dparts.append(cyl("door_back", 0.034, dz1 - dz0, (side_x, dy1, zm), "Cage_Door", door_mat, verts=12))
    yy = dy0 + 0.2
    while yy < dy1 - 0.1:
        dparts.append(cyl(f"door_bar_{yy:.2f}", BAR_R, dz1 - dz0, (side_x, yy, zm), "Cage_Door", metal, verts=12))
        yy += 0.2
    dparts.append(box("door_latch", (0.05, 0.10, 0.12), (side_x - 0.03, dy0 + 0.02, zm + 0.2), "Cage_Door", door_mat, 0.015))
    door = join(dparts, "Cage_Door_Panel")
    bpy.context.view_layer.objects.active = door
    sc.cursor.location = hinge
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    door.parent = dpiv
    door.matrix_parent_inverse.identity()
    door.location = (0, 0, 0)
    # hinge knuckles
    for zz in (dz0 + 0.15, dz1 - 0.15):
        cyl(f"Cage_Door_Hinge_{zz:.2f}", 0.05, 0.12, (side_x, dy1, zz), "Cage_Door", door_mat, verts=12)
    empty("Door_Escape_Spot", (side_x + 0.75, ym, 0.0), "Cage_Door", 0.2, 'CIRCLE')

    # ---------------- Cage_FoodBowl : cute bowl on the bedding, front-right
    bowl_mat = mat("FoodBowl_Mat", "F28C6B", rough=0.35, coat=0.4)
    kibble_mat = mat("FoodBowl_Kibble", "B07A45", rough=0.8)
    fb = Vector((0.98, -0.78, 0.0))
    froot = empty("FoodBowl_Root", fb, "Cage_FoodBowl", 0.25, 'ARROWS')
    bpy.ops.mesh.primitive_cone_add(radius1=0.20, radius2=0.27, depth=0.16, location=(fb.x, fb.y, 0.08), vertices=40)
    bowl = bpy.context.object
    bowl.name = "FoodBowl_Bowl"
    sol = bowl.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = 0.025
    smooth(bowl)
    assign(bowl, bowl_mat)
    link_only(bowl, "Cage_FoodBowl")
    kib = []
    for i in range(9):
        a = i * 2.4
        rr = 0.05 + 0.025 * (i % 4)
        kib.append(sphere(f"kibble_{i}", 0.035, (fb.x + math.cos(a) * rr, fb.y + math.sin(a) * rr, 0.12 + 0.01 * (i % 3)), "Cage_FoodBowl", kibble_mat, scale=(1, 0.8, 0.7)))
    bowl_all = join([bowl] + kib, "FoodBowl_Assembly")
    bpy.context.view_layer.objects.active = bowl_all
    sc.cursor.location = fb
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bowl_all.parent = froot
    bowl_all.matrix_parent_inverse.identity()
    bowl_all.location = (0, 0, 0)

    # ---------------- Cage_PropSlots
    empty("PropSlot_Center", (0.0, 0.85, 0.0), "Cage_PropSlots", 0.3, 'CIRCLE')
    empty("PropSlot_Left", (-0.98, -0.55, 0.0), "Cage_PropSlots", 0.3, 'CIRCLE')
    empty("PropSlot_Right", (0.98, -0.45, 0.0), "Cage_PropSlots", 0.3, 'CIRCLE')
    empty("Hamedes_Home", (0.0, 0.0, 0.0), "Cage_PropSlots", 0.2, 'PLAIN_AXES')

    # ---------------- Cage_Collision : invisible proxies so thin bars never leak
    proxies = []
    proxies.append(box("CageCol_Floor", (2 * IX, BACK_Y - FRONT_Y, 0.2), (0, (FRONT_Y + BACK_Y) / 2, -0.10), "Cage_Collision"))
    proxies.append(box("CageCol_Back", (2 * ox, 0.06, BAR_TOP), (0, BACK_Y + 0.03, BAR_TOP / 2), "Cage_Collision"))
    proxies.append(box("CageCol_Left", (0.06, by - fy, BAR_TOP), (-IX - 0.03, (fy + by) / 2, BAR_TOP / 2), "Cage_Collision"))
    proxies.append(box("CageCol_Right", (0.06, by - fy, BAR_TOP), (IX + 0.03, (fy + by) / 2, BAR_TOP / 2), "Cage_Collision"))
    proxies.append(box("CageCol_Front", (2 * ox, 0.06, BAR_TOP), (0, FRONT_Y - 0.03, BAR_TOP / 2), "Cage_Collision"))
    proxies.append(box("CageCol_Roof", (2 * ox, by - fy, 0.06), (0, (fy + by) / 2, BAR_TOP + 0.03), "Cage_Collision"))
    for p in proxies:
        add_collision(p, outer=0.02, inner=0.02)
        p.hide_render = True
        p.display_type = 'WIRE'
        p.hide_select = True

    # ---------------- Cage_Lighting : soft bright even 3-point
    def area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        ld.shape = 'DISK'
        o = bpy.data.objects.new(name, ld)
        o.location = loc
        coll("Cage_Lighting").objects.link(o)
        look_at(o, target)
        return o
    area("Cage_Key_Light", (-2.6, -3.6, 4.2), (0, 0, 0.8), 520, 4.0, (1.0, 0.96, 0.90))
    area("Cage_Fill_Light", (3.2, -3.0, 2.0), (0, 0, 0.8), 220, 4.5, (0.92, 0.95, 1.0))
    area("Cage_Rim_Light", (0.6, 3.2, 4.0), (0, 0, 1.0), 320, 3.0, (1.0, 0.93, 0.82))
    area("Cage_Top_Soft", (0.0, -0.5, 5.5), (0, 0, 0), 160, 5.0, (1.0, 0.98, 0.95))

    # ---------------- outside backdrop (warm studio sweep) so nothing black shows past the cage
    sweep = mat("Cage_Sweep_Mat", "F4DCC4", rough=0.9)
    box("Cage_Studio_Sweep", (30, 0.1, 30), (0, by + 0.6, 5), "Cage_Lighting", sweep)
    box("Cage_Studio_Floor", (30, 30, 0.1), (0, 0, FLOOR_Z - 0.17), "Cage_Lighting", sweep)

    # ---------------- Cameras
    def camera(name, loc, target, lens):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.sensor_fit = 'VERTICAL'
        cd.sensor_height = 36
        c = bpy.data.objects.new(name, cd)
        c.location = loc
        coll("Cage_Cameras").objects.link(c)
        look_at(c, target)
        return c
    main = camera("Cage_Camera", (0.0, -7.6, 0.9), (0.0, 0.0, 1.25), 45)
    close = camera("Cage_Camera_Close", (0.15, -5.9, 1.0), (0.05, 0.0, 1.12), 50)
    sc.camera = main

    # tidy viewport
    for c in bpy.data.collections:
        pass
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("SAVED", OUT)

if __name__ == "__main__":
    build()
