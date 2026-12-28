"""Render a contiguous range of Episode 1 frames from the baked .blend (run inside Blender).

  blender -b episodes/ep01_ai_facts/ep01.blend -P episodes/ep01_ai_facts/render_range.py -- START END OUTDIR
"""
import json
import os
import sys
import time

import bpy


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) < 3:
        raise SystemExit("usage: ... -- START END OUTDIR")
    start, end, outdir = int(argv[0]), int(argv[1]), argv[2]
    os.makedirs(outdir, exist_ok=True)
    sc = bpy.context.scene
    total = int(sc.frame_end)
    end = min(end, total)
    if start > total:
        print(f"RENDER_RANGE nothing to do start={start} total={total}")
        return
    sc.camera = bpy.data.objects["Cage_Camera"]
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.render.fps_base = 1.0
    sc.eevee.taa_render_samples = 4
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    if hasattr(sc.render, "use_persistent_data"):
        sc.render.use_persistent_data = True
    body = bpy.data.objects["Hamedes_Body"]
    sb = body.modifiers.get("Softbody")
    baked = bool(sb and sb.point_cache.is_baked)
    print(f"RENDER_RANGE start={start} end={end} total={total} softbody_baked={baked} "
          f"cache={sb.point_cache.frame_start if sb else '-'}..{sb.point_cache.frame_end if sb else '-'}", flush=True)
    if not baked:
        raise RuntimeError("Soft Body cache is not baked in the episode .blend")
    t_all = time.time()
    per = []
    for f in range(start, end + 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(outdir, f"frame_{f:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t
        per.append(dt)
        if (f - start) % 5 == 0 or f == end:
            print(f"RENDERED frame={f} ({f - start + 1}/{end - start + 1}) {dt:.1f}s avg={sum(per) / len(per):.1f}s", flush=True)
    stats = {"start": start, "end": end, "frames": len(per), "seconds": round(time.time() - t_all, 1),
             "avg_s": round(sum(per) / len(per), 2), "max_s": round(max(per), 2)}
    with open(os.path.join(outdir, f"render_stats_{start}.json"), "w") as fh:
        json.dump(stats, fh, indent=2)
    print("RENDER_DONE", json.dumps(stats), flush=True)


if __name__ == "__main__":
    main()
