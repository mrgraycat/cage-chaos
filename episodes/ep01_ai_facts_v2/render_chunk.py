"""Blender 4.5 worker: render a global inclusive frame chunk from baked clips."""
import json
import sys
import time
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index('--')+1:]
scenes = Path(args[0]).resolve()
first, last = int(args[1]), int(args[2])
out = Path(args[3]).resolve()
out.mkdir(parents=True, exist_ok=True)
manifest = json.loads((scenes/'manifest.json').read_text())
assert 1 <= first <= last <= manifest['total_frames']
rendered = 0
t0 = time.time()
for clip in manifest['clips']:
    lo, hi = max(first, clip['start']), min(last, clip['end'])
    if lo > hi:
        continue
    bpy.ops.wm.open_mainfile(filepath=str(scenes/clip['blend']))
    scene = bpy.context.scene
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 30
    if hasattr(scene.render, 'use_persistent_data'):
        scene.render.use_persistent_data = True
    if clip['kind'] == 'cage':
        body = bpy.data.objects['Hamedes_Body']
        mod = next(m for m in body.modifiers if m.type == 'SOFT_BODY')
        assert mod.point_cache.is_baked, f'{clip["id"]}: unbaked Soft Body'
    for global_frame in range(lo, hi+1):
        local_frame = global_frame - clip['start'] + 1
        scene.frame_set(local_frame)
        scene.render.filepath = str(out/f'frame_{global_frame:04d}.png')
        bpy.ops.render.render(write_still=True)
        rendered += 1
        if rendered % 10 == 0:
            print(f'[render] {first}-{last}: {rendered}/{last-first+1} ({time.time()-t0:.1f}s)', flush=True)

expected = last-first+1
files = sorted(out.glob('frame_*.png'))
assert rendered == expected and len(files) == expected, (rendered, len(files), expected)
(out/'render_stats.json').write_text(json.dumps(dict(first=first,last=last,frames=rendered,seconds=round(time.time()-t0,1))))
print(f'[render done] {first}-{last}: {rendered} frames', flush=True)
