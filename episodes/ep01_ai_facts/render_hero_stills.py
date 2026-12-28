"""Render the key hero stills for Soft Body visual inspection (run inside Blender).

  blender -b episodes/ep01_ai_facts/ep01.blend -P episodes/ep01_ai_facts/render_hero_stills.py
"""
import json
import os
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(ROOT, "work", "ep01")
OUT = os.path.join(WORK, "hero")
TL = os.path.join(HERE, "timeline.json")


def hero_frames(tl):
    picks = []
    def add(f):
        f = int(max(1, min(tl["total_frames"], f)))
        if f not in picks:
            picks.append(f)
    for seg in tl["segments"]:
        i = seg["index"]
        ev = seg["events"]
        if i == 0:
            add(ev[0]["frame"]); add(seg["seg_end"] - 2)
        elif i == 1:
            add(ev[0]["frame"]); add(ev[0]["frame"] + 5)
        elif i == 2:
            add(ev[0]["frame"]); add(ev[1]["frame"] if len(ev) > 1 else ev[0]["frame"] + 14)
        elif i == 3:
            add(ev[0]["frame"]); add(ev[1]["frame"] + 8)
        elif i == 4:
            add(ev[0]["frame"])
        elif i == 5:
            add(ev[0]["frame"])
        elif i == 6:
            add(ev[0]["frame"] + 16)
            add(ev[1]["frame"] if len(ev) > 1 else ev[0]["frame"] + 30)
        elif i == 7:
            add(ev[0]["frame"])
        elif i == 8:
            add(ev[0]["frame"])
        elif i == 9:
            add(ev[0]["frame"])
        else:
            add(ev[0]["frame"]); add(ev[0]["final_glare"] + 6); add(seg["seg_end"] - 1)
    return picks


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(TL) as fh:
        tl = json.load(fh)
    frames = hero_frames(tl)
    sc = bpy.context.scene
    sc.camera = bpy.data.objects["Cage_Camera"]
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x = 432
    sc.render.resolution_y = 768
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = 8
    sc.render.image_settings.file_format = "PNG"
    t0 = time.time()
    for i, f in enumerate(frames):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f"hero_{f:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"HERO frame={f} ({i + 1}/{len(frames)}) time={time.time() - t:.1f}s", flush=True)
    with open(os.path.join(OUT, "hero_frames.json"), "w") as fh:
        json.dump(frames, fh)
    print(f"HERO DONE frames={len(frames)} total={time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
