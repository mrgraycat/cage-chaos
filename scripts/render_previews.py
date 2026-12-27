"""
render_previews.py - renders the Cage Chaos cage previews with EEVEE Next.

  blender -b --factory-startup -P scripts/render_previews.py
  python3 scripts/compose_reactions_sheet.py

Outputs:
  previews/cage_master_preview.png            1080x1920 from Cage_Camera
  work/preview_panels/react_<name>.png         panels for previews/cage_reactions_sheet.png
"""
import bpy, sys, os, time

ROOT = "/workspace/cage-chaos"
sys.path.insert(0, f"{ROOT}/scripts")
import softbody_reactions as R

PANELS = f"{ROOT}/work/preview_panels"
os.makedirs(PANELS, exist_ok=True)
MASTER = f"{ROOT}/templates/cage_chaos_master.blend"


def shoot(path, rx, ry, samples=32):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = samples
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDER", os.path.basename(path), round(time.time() - t, 1), "s", flush=True)


def master_preview():
    bpy.ops.wm.open_mainfile(filepath=MASTER)
    sc = bpy.context.scene
    sc.camera = bpy.data.objects["Cage_Camera"]
    sc.frame_set(1)
    shoot(f"{ROOT}/previews/cage_master_preview.png", 1080, 1920, 48)


def reactions():
    bpy.ops.wm.open_mainfile(filepath=MASTER)
    sc = bpy.context.scene
    sc.camera = bpy.data.objects["Cage_Camera"]
    arm, body = R.get_rig(), R.get_body()
    END = 470
    sc.frame_end = END
    R.configure_softbody(body, 1, END)
    R.idle_alive_bob(arm, 1, END)
    R.key_expression_hold("neutral", 1)
    R.jiggle_shake(arm, body, 50)                 # Butcher glare jiggle
    R.stretch_pop(arm, body, 115)                 # chaotic stretch hop
    R.flop_side(arm, body, 180, side="left")      # stupid side flop
    R.run_wheel(arm, bpy.data.objects["Wheel_Spin_Pivot"], 262, 300)
    R.drink_water(arm, 345)
    R.dig_bedding(arm, 425)
    t = time.time()
    R.bake_softbody(body, 1, END)
    print("BAKE", round(time.time() - t, 1), "s", flush=True)
    picks = {
        "glare_jiggle": 55,
        "chaotic_stretch": 115,
        "stupid_flop": 186,
        "wheel_run": 282,
        "drink_water": 362,
        "dig_bedding": 437,
    }
    for name, f in picks.items():
        sc.frame_set(f)
        shoot(f"{PANELS}/react_{name}.png", 540, 960, 32)
    bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/work/preview_panels/reactions_baked.blend")


if __name__ == "__main__":
    which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
    if "all" in which or "master" in which:
        master_preview()
    if "all" in which or "reactions" in which:
        reactions()
    print("DONE", flush=True)
