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
bark_collection = next((collection for collection in bpy.data.collections if collection.name.lower().startswith('barkimedes')), None)
if bark_collection:
    bark_shape_keys = [(obj.name, [key.name for key in obj.data.shape_keys.key_blocks])
                       for obj in bark_collection.all_objects if obj.type == 'MESH' and obj.data.shape_keys]
    print(f'[audit rig] Barkimedes shape keys: {bark_shape_keys}', flush=True)


def projected(camera, point):
    return world_to_camera_view(scene, camera, point)


def assert_in_frame(label, camera, points, margin=.04):
    bpy.context.view_layer.update()
    coords = [projected(camera, point) for point in points]
    outside = [tuple(p) for p in coords if p.z <= 0 or not margin <= p.x <= 1-margin or not margin <= p.y <= 1-margin]
    assert not outside, (label, 'required subject points outside frame margin', outside)
    return coords


def bone_point(rig, name):
    pose_bone = rig.pose.bones.get(name)
    return rig.matrix_world @ pose_bone.matrix.translation if pose_bone else None


def mesh_corners(objects):
    return [obj.matrix_world @ Vector(corner) for obj in objects if obj.type == 'MESH' for corner in obj.bound_box]


ROOM_WIDE_LABELS = {'opener-wide', 'opener-wide-late', 'fact-05-wide-chewing', 'line-12-wide', 'line-12-wide-late'}
ROOM_BENNY_PUNCH_LABELS = {'opener-benny-punch-in', 'line-12-benny-punch-in'}
ROOM_BARK_LABELS = {'fact-05-mid-chew', 'fact-05-before-bark', 'fact-05-after-bark-punch-in', 'fact-05-barkimedes-front-punch-in'}

for sample in samples:
    frame = sample['local_frame']
    label = sample['label']
    scene.frame_set(frame)
    if label.startswith('line-') and label.endswith('-start'):
        rig = bpy.data.objects['Hamedes_Rig']
        camera = cc.active_camera_at(scene, frame)
        beat = clip['beat']
        first = 'CloseUp' if beat['i'] in (1,13) else builder.ANGLES.get(beat.get('action'), ['CloseUp'])[0]
        expected_camera = 'Cam_'+builder.camera_sequence(beat, clip['end']-clip['start']+1, first)[0][1]
        assert camera and camera.name == expected_camera, (label, camera.name if camera else None, expected_camera)
        if label in ('line-01-start', 'line-13-start'):
            assert camera.name == 'Cam_CloseUp', (label, camera.name)
        bpy.context.view_layer.update()
        head = rig.pose.bones.get('head')
        assert head is not None, 'Hamedes head bone is missing'
        projected_head = projected(camera, rig.matrix_world @ head.matrix.translation)
        assert projected_head.z > 0 and -.03 <= projected_head.x <= 1.03 and -.03 <= projected_head.y <= 1.03, (label, tuple(projected_head))
        facing = rig.matrix_world.to_3x3() @ Vector((0,-1,0))
        to_camera = camera.matrix_world.translation - rig.matrix_world.translation
        assert facing.normalized().dot(to_camera.normalized()) > .75, (label, 'Hamedes must face the camera')
        print(f'[framing check] {label}: {camera.name}, centered and facing camera', flush=True)
    elif label == 'interior-closeup-open-front':
        camera = cc.active_camera_at(scene, frame)
        assert camera and camera.name == 'Cam_CloseUp', (label, camera.name if camera else None)
        assert bpy.data.objects.get('Cage_FrontBars') is None
    elif clip['kind'] == 'room' and label in ROOM_WIDE_LABELS:
        camera = cc.active_camera_at(scene, frame)
        assert camera and camera.name == 'Cam_LivingRoom_Cameo', (label, camera.name if camera else None)
        cage = bpy.data.objects['Cage_On_Stand_Root']
        cage_meshes = [obj for obj in cage.children_recursive if obj.type == 'MESH']
        assert any(obj.name == 'Cage_FrontBars' for obj in cage_meshes), (label, 'front bars missing')
        assert any(obj.name.startswith('Cage_Bars_Frame') for obj in cage_meshes), (label, 'side/rear cage frame missing')
        assert_in_frame(label, camera, mesh_corners(cage_meshes), margin=.06)
        for name in ('Benny_Rig', 'Lorenza_Rig'):
            sitter = bpy.data.objects[name]
            thigh = sitter.pose.bones.get('thigh_L') or sitter.pose.bones.get('upper_leg_L')
            shin = sitter.pose.bones.get('shin_L') or sitter.pose.bones.get('lower_leg_L')
            assert thigh and shin, (label, name, 'sitting leg bones missing')
            assert abs(thigh.rotation_euler.x - builder.D(-72)) < .02, (label, name, 'thigh is not in seated pose')
            assert abs(shin.rotation_euler.x - builder.D(76)) < .02, (label, name, 'shin is not in seated pose')
            assert any((sitter.pose.bones.get(bone) and sitter.pose.bones[bone].rotation_euler.x < 0)
                       for bone in ('spine', 'chest')), (label, name, 'torso is not leaning back')
        dog = bpy.data.objects['barkimedes_rig']
        dog_head = bone_point(dog, 'head')
        dog_bone = bpy.data.objects['Barkimedes_Bone_Root']
        assert dog_head is not None, (label, 'Barkimedes head bone missing')
        assert_in_frame(label, camera, [dog_head, dog_bone.matrix_world.translation], margin=.02)
        dog_facing = dog.matrix_world.to_3x3() @ Vector((0,-1,0))
        assert dog_facing.normalized().dot((camera.matrix_world.translation-dog_head).normalized()) > .70, (label, 'Barkimedes face must read in the wide')
        print(f'[framing check] {label}: four-sided cage inside 6% margin; seated cameos and Barkimedes face/bone visible', flush=True)
    elif clip['kind'] == 'room' and label in ROOM_BENNY_PUNCH_LABELS:
        camera = cc.active_camera_at(scene, frame)
        assert camera and camera.name == 'Cam_LivingRoom_Cameo', (label, camera.name if camera else None)
        rig = bpy.data.objects['Benny_Rig']
        points = [bone_point(rig, name) for name in ('head', 'spine', 'chest', 'upper_arm_L', 'upper_arm_R')]
        points = [point for point in points if point is not None]
        assert points, (label, 'Benny framing bones missing')
        mug = bpy.data.objects['Benny_Coffee_Root']
        hand = bone_point(rig, 'hand_R')
        assert hand is not None and (hand-mug.matrix_world.translation).length < .75, (label, 'Benny mug is not held near his right hand')
        mug_meshes = [obj for obj in mug.children_recursive if obj.type == 'MESH']
        points.extend(mesh_corners(mug_meshes))
        assert_in_frame(label, camera, points, margin=.05)
        print(f'[framing check] {label}: Benny head, shoulders and mug inside 5% margin', flush=True)
    elif clip['kind'] == 'room' and label in ROOM_BARK_LABELS:
        camera = cc.active_camera_at(scene, frame)
        assert camera and camera.name == 'Cam_LivingRoom_Cameo', (label, camera.name if camera else None)
        rig = bpy.data.objects['barkimedes_rig']
        head = bone_point(rig, 'head')
        bone = bpy.data.objects['Barkimedes_Bone_Root']
        assert head is not None, (label, 'Barkimedes head bone missing')
        assert_in_frame(label, camera, [head, bone.matrix_world.translation], margin=.04)
        facing = rig.matrix_world.to_3x3() @ Vector((0,-1,0))
        to_camera = camera.matrix_world.translation - head
        assert facing.normalized().dot(to_camera.normalized()) > .75, (label, 'Barkimedes must face the camera')
        eyes = [rig.pose.bones.get(name) for name in ('eye_L', 'eye_R')]
        eyes = [eye for eye in eyes if eye is not None]
        assert eyes, (label, 'Barkimedes eye bones missing')
        jaw_bones = [pb for pb in rig.pose.bones if 'jaw' in pb.name.lower() or 'mouth' in pb.name.lower()]
        mouth_keys = [key for obj in bpy.data.objects if obj.type == 'MESH' and obj.data.shape_keys
                      for key in obj.data.shape_keys.key_blocks
                      if any(token in key.name.lower() for token in ('chew', 'jaw', 'mouth_open', 'mouth open'))]
        jaw_angle = max((abs(jaw.rotation_euler.x) for jaw in jaw_bones), default=0)
        mouth_value = max((key.value for key in mouth_keys), default=0)
        if label == 'fact-05-mid-chew':
            assert all(.9 <= eye.scale.x <= 1.1 for eye in eyes), (label, 'eyes should be normal while chewing', [eye.scale[:] for eye in eyes])
            assert jaw_angle >= builder.D(1) or mouth_value >= .1, (label, 'no visible chew motion')
        elif label == 'fact-05-before-bark':
            assert all(.9 <= eye.scale.x <= 1.1 for eye in eyes), (label, 'eyes should remain normal before the bark', [eye.scale[:] for eye in eyes])
        else:
            assert all(eye.scale.x >= 1.5 for eye in eyes), (label, 'bark reaction eyes are not enlarged', [eye.scale[:] for eye in eyes])
            assert jaw_angle >= builder.D(8) or mouth_value >= .5, (label, 'bark mouth is not open')
        print(f'[framing check] {label}: frontal face and bone visible; eye/mouth pose verified', flush=True)
    path = out / f'{clip_id}__{label}.png'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_size > 1000, f'missing still {path}'
    print(f'[audit still] {sample["global_frame"]} {sample["label"]} -> {path.name}', flush=True)
