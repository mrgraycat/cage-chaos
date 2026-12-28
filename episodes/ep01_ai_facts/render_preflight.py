"""Render Soft Body preflight key stills from the baked Episode 1 .blend (run inside Blender).

  blender -b episodes/ep01_ai_facts/ep01.blend -P episodes/ep01_ai_facts/render_preflight.py
"""
import json
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(ROOT, "work", "ep01")
PRE = os.path.join(WORK, "preflight")
TL = os.path.join(HERE, "timeline.json")


def main():
    os.makedirs(PRE, exist_ok=True)
    with open(TL) as fh:
        tl = json.load(fh)
    sc = bpy.context.scene
    sc.camera = bpy.data.objects["Cage_Camera"]
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x = 432
    sc.render.resolution_y = 768
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = 8
    sc.render.image_settings.file_format = "PNG"
    frames = []
    for cf in tl["check_frames"]:
        for f in cf["frames"]:
            if f not in frames:
                frames.append(f)
    frames = sorted(frames)
    t0 = time.time()
    for i, f in enumerate(frames):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(PRE, f"check_{f:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"PREFLIGHT frame={f} ({i + 1}/{len(frames)}) time={time.time() - t:.1f}s", flush=True)
    print(f"PREFLIGHT DONE frames={len(frames)} total={time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
