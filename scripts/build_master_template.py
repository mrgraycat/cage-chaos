"""
build_master_template.py - builds the Cage Chaos master .blend template.

  /workspace/tools/blender/blender -b --factory-startup -P /workspace/cage-chaos/scripts/build_master_template.py

Combines:
  sets/cage.blend                 modular collision cage + lighting + cameras
  rigs/hamedes.blend              locked Hamedes rig (collection "Hamedes")
and writes:
  templates/cage_chaos_master.blend

The master is saved UNBAKED, frame 1, cute neutral expression, Soft Body configured with the
locked production-brief settings, 1080x1920, 30 fps, EEVEE Next, Cage_Camera active.
Duplicate it for every episode; never edit the master directly.
"""
import bpy, os, sys

ROOT = "/workspace/cage-chaos"
CAGE = f"{ROOT}/sets/cage.blend"
RIG = f"{ROOT}/rigs/hamedes.blend"
OUT = f"{ROOT}/templates/cage_chaos_master.blend"
sys.path.insert(0, f"{ROOT}/scripts")
import softbody_reactions as R
import hamedes_poses as P

FPS = 30
EPISODE_FRAMES = 60 * FPS   # 60 s


def build():
    bpy.ops.wm.open_mainfile(filepath=CAGE)
    sc = bpy.context.scene
    with bpy.data.libraries.load(RIG, link=False) as (src, dst):
        dst.collections = ["Hamedes"]
    for c in dst.collections:
        if c is not None and c.name not in [x.name for x in sc.collection.children]:
            sc.collection.children.link(c)

    rig = bpy.data.objects["Hamedes_Rig"]
    body = bpy.data.objects["Hamedes_Body"]
    home = bpy.data.objects.get("Hamedes_Home")
    rig.location = home.location if home else (0, 0, 0)
    rig.rotation_euler = (0, 0, 0)

    # scene spec
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.fps_base = 1.0
    sc.frame_start = 1
    sc.frame_end = EPISODE_FRAMES
    sc.camera = bpy.data.objects["Cage_Camera"]
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = "//../episodes/render/"

    # locked soft body, unbaked
    R.configure_softbody(body, 1, EPISODE_FRAMES)
    P.apply_expression("neutral")
    sc.frame_set(1)

    # metadata for collaborators
    sc["cage_chaos_template"] = "Cage Chaos master template - duplicate per episode"
    sc["spec"] = "1080x1920, 30 fps, EEVEE Next, Soft Body unbaked"

    # make sure no leftover caches / images
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print("SAVED", OUT)

    # report
    sb = body.modifiers["Softbody"]
    print("MODIFIERS", [m.type for m in body.modifiers])
    print("BAKED", sb.point_cache.is_baked, sb.point_cache.frame_start, sb.point_cache.frame_end)
    s = sb.settings
    print("SB", s.vertex_group_goal, s.goal_default, s.pull, s.damping, s.bend, s.friction, s.mass,
          s.use_self_collision, s.step_min, s.step_max, s.error_threshold)
    print("COLLECTIONS", sorted(c.name for c in bpy.data.collections))
    print("COLLIDERS", sorted(o.name for o in bpy.data.objects if any(m.type == 'COLLISION' for m in o.modifiers)))


if __name__ == "__main__":
    build()
