"""
render_hamedes_previews.py - renders the three Hamedes preview sheets with EEVEE Next.
  /workspace/tools/blender/blender -b --factory-startup -P /workspace/cage-chaos/scripts/render_hamedes_previews.py
Then composes labelled sheets with PIL.
"""
import bpy, sys, os, math, time
sys.path.insert(0, "/workspace/cage-chaos/scripts")
import build_hamedes as H
import hamedes_poses as P
from mathutils import Vector

BLEND = "/workspace/cage-chaos/rigs/hamedes.blend"
OUT = "/workspace/cage-chaos/work/panels"
os.makedirs(OUT, exist_ok=True)
TIMES = []

def open_rig():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    return bpy.context.scene

def shoot(path, rx, ry, samples=48):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.eevee.taa_render_samples = samples
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t
    TIMES.append((os.path.basename(path), rx, ry, round(dt, 2)))
    print("RENDER", os.path.basename(path), rx, ry, round(dt, 2), flush=True)

def cam():
    return bpy.data.objects["Camera_9x16"]

def turnaround():
    open_rig()
    P.apply_expression("neutral")
    c = cam()
    views = {
        "front": (0.0, -5.6, 0.85),
        "three_quarter": (3.9, -4.0, 0.95),
        "side": (5.6, -0.6, 0.85),
        "back": (0.6, 5.6, 0.85),
    }
    for name, loc in views.items():
        c.location = loc
        H.look_at(c, (0, 0, 0.64))
        c.data.lens = 75
        shoot(f"{OUT}/turn_{name}.png", 540, 760, 48)

def expressions():
    open_rig()
    c = cam()
    c.location = (0.2, -5.3, 0.85)
    H.look_at(c, (0, 0, 0.66))
    c.data.lens = 75
    for name in ["neutral", "glare", "chaotic", "stupid"]:
        P.apply_expression(name)
        shoot(f"{OUT}/expr_{name}.png", 540, 700, 48)

def softbody():
    open_rig()
    sc = bpy.context.scene
    P.apply_expression("neutral")
    body = P.body()
    rig = P.rig()
    sb = body.modifiers["Softbody"]
    sb.show_viewport = True
    sb.show_render = True
    # collision floor (the studio floor is at z=0)
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    fl = bpy.context.object
    fl.name = "SoftBody_Collision_Floor"
    fl.modifiers.new("Collision", 'COLLISION')
    fl.collision.thickness_outer = 0.01
    fl.hide_render = True
    sc.frame_start = 1
    sc.frame_end = 30
    root = rig.pose.bones["root"]
    for f, z in [(1, 0.45), (4, 0.45), (11, 0.0), (30, 0.0)]:
        root.location = (0, 0, z)
        root.keyframe_insert("location", frame=f)
    for f in range(1, 31):
        sc.frame_set(f)
    with bpy.context.temp_override(scene=sc, active_object=body, object=body, point_cache=sb.point_cache):
        bpy.ops.ptcache.bake(bake=True)
    print("BAKED", sb.point_cache.is_baked, flush=True)
    # measure
    body_ids = None
    stats = []
    for f in range(1, 31):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = body.evaluated_get(dg)
        me = ev.to_mesh()
        zs = [v.co.z for v in me.vertices]
        xs = [v.co.x for v in me.vertices]
        stats.append((f, min(zs), max(zs), max(zs) - min(zs), max(xs) - min(xs)))
        ev.to_mesh_clear()
    with open(f"{OUT}/softbody_stats.txt", "w") as fh:
        for s in stats:
            fh.write("frame %02d zmin %.3f zmax %.3f height %.3f width %.3f\n" % s)
            print("SB frame %02d zmin %.3f zmax %.3f height %.3f width %.3f" % s)
    c = cam()
    c.location = (1.1, -5.8, 1.05)
    H.look_at(c, (0, 0, 0.80))
    c.data.lens = 60
    frames = {"midair": 7, "impact": 13, "rebound": 18}
    for name, f in frames.items():
        sc.frame_set(f)
        shoot(f"{OUT}/sb_{name}.png", 540, 760, 48)
    # ---- weight visualization panel
    sc.frame_set(1)
    sb.show_viewport = False
    sb.show_render = False
    root.location = (0, 0, 0)
    # remove drop animation influence
    rig.animation_data_clear()
    root.location = (0, 0, 0)
    vg = body.vertex_groups["SoftBody_Goal"]
    cols = []
    for v in body.data.vertices:
        w = 0.0
        for g in v.groups:
            if g.group == vg.index:
                w = g.weight
        # 0.28 (squishy) -> warm coral, 0.98 (firm) -> deep teal/blue
        t = max(0.0, min(1.0, (w - 0.28) / (0.98 - 0.28)))
        squish = H.hexcol("F26B4E")
        firm = H.hexcol("2F6FB5")
        cols.append(H.mix(squish, firm, t))
    attr = body.data.color_attributes.get("GoalViz") or body.data.color_attributes.new("GoalViz", 'FLOAT_COLOR', 'POINT')
    for i, col in enumerate(cols):
        attr.data[i].color = col
    mat = bpy.data.materials.new("GoalViz")
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "GoalViz"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    body.data.materials.clear()
    body.data.materials.append(mat)
    for p in body.data.polygons:
        p.material_index = 0
    # wireframe overlay
    wf = body.copy()
    wf.data = body.data.copy()
    wf.name = "Hamedes_Wire"
    bpy.context.scene.collection.objects.link(wf)
    for m in list(wf.modifiers):
        if m.type != 'ARMATURE':
            wf.modifiers.remove(m)
    wmod = wf.modifiers.new("Wire", 'WIREFRAME')
    wmod.thickness = 0.0045
    wmod.use_replace = True
    wmat = bpy.data.materials.new("WireMat")
    wmat.use_nodes = True
    wb = wmat.node_tree.nodes["Principled BSDF"]
    wb.inputs["Base Color"].default_value = (0.02, 0.02, 0.025, 1)
    wb.inputs["Roughness"].default_value = 0.9
    wf.data.materials.clear()
    wf.data.materials.append(wmat)
    for p in wf.data.polygons:
        p.material_index = 0
    c.location = (1.4, -5.6, 0.95)
    H.look_at(c, (0, 0, 0.66))
    c.data.lens = 70
    shoot(f"{OUT}/sb_goalwire.png", 540, 760, 48)

if __name__ == "__main__":
    which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
    if "all" in which or "turn" in which:
        turnaround()
    if "all" in which or "expr" in which:
        expressions()
    if "all" in which or "sb" in which:
        softbody()
    with open(f"{OUT}/render_times.txt", "a") as fh:
        for t in TIMES:
            fh.write("%s %dx%d %.2fs\n" % t)
    print("DONE")
