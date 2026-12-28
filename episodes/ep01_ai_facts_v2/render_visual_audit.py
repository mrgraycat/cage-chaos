"""Render the planned visual-audit stills without Soft Body bakes."""
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

EP = Path(__file__).resolve().parent
sys.path.insert(0, str(EP))
import build_scenes as builder
import camera_cuts as cc
from common import clips, load_timeline

args = sys.argv[sys.argv.index('--') + 1:]
work = Path(args[0]).resolve()
clip_id = args[1]
out = Path(args[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
plan = json.loads((work / 'visual-audit-plan.json').read_text())
timeline = load_timeline(work)
clip = next(c for c in clips(timeline) if c['id'] == clip_id)
samples = [s for s in plan['samples'] if s['clip'] == clip_id]
assert samples, f'no audit samples assigned to {clip_id}'
builder.work = work
builder.scenes = work / 'audit_scenes'
builder.scenes.mkdir(exist_ok=True)
if clip['kind'] == 'room':
    builder.build_room(clip)
else:
    builder.build_cage(clip, bake=False)
scene = bpy.context.scene
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 70
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 35
print(f'[audit rig] Barkimedes bones: {sorted(bpy.data.objects["barkimedes_rig"].pose.bones.keys()) if bpy.data.objects.get("barkimedes_rig") else "not in this scene"}', flush=True)

for sample in samples:
    frame = sample['local_frame']
    scene.frame_set(frame)
    if sample['label'].startswith('line-') and sample['label'].endswith('-start'):
        rig = bpy.data.objects['Hamedes_Rig']
        camera = cc.active_camera_at(scene, frame)
        beat = clip['beat']
        first = 'CloseUp' if beat['i'] in (1,13) else builder.ANGLES.get(beat.get('action'), ['CloseUp'])[0]
        expected_camera = 'Cam_'+builder.camera_sequence(beat, clip['end']-clip['start']+1, first)[0][1]
        assert camera and camera.name == expected_camera, (sample['label'], camera.name if camera else None, expected_camera)
        if sample['label'] in ('line-01-start', 'line-13-start'):
            assert camera.name == 'Cam_CloseUp', (sample['label'], camera.name)
        bpy.context.view_layer.update()
        head = rig.pose.bones.get('head')
        assert head is not None, 'Hamedes head bone is missing'
        projected = world_to_camera_view(scene, camera, rig.matrix_world @ head.matrix.translation)
        assert projected.z > 0 and -.03 <= projected.x <= 1.03 and -.03 <= projected.y <= 1.03, (sample['label'], tuple(projected))
        facing = rig.matrix_world.to_3x3() @ Vector((0,-1,0))
        to_camera = camera.matrix_world.translation - rig.matrix_world.translation
        assert facing.normalized().dot(to_camera.normalized()) > .75, (sample['label'], 'Hamedes must face the camera')
        print(f'[framing check] {sample["label"]}: {camera.name}, centered and facing camera', flush=True)
    elif sample['label'] == 'interior-closeup-open-front':
        camera = cc.active_camera_at(scene, frame)
        assert camera and camera.name == 'Cam_CloseUp', (sample['label'], camera.name if camera else None)
        assert bpy.data.objects.get('Cage_FrontBars') is None
    path = out / f'{clip_id}__{sample["label"]}.png'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_size > 1000, f'missing still {path}'
    print(f'[audit still] {sample["global_frame"]} {sample["label"]} -> {path.name}', flush=True)
