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


def pose_delta(bone, current_frame, reference_frame):
    scene.frame_set(reference_frame)
    bpy.context.view_layer.update()
    reference_rotation = Vector(bone.rotation_euler[:])
    reference_location = bone.location.copy()
    scene.frame_set(current_frame)
    bpy.context.view_layer.update()
    current_rotation = Vector(bone.rotation_euler[:])
    current_location = bone.location.copy()
    return (current_rotation-reference_rotation).length, (current_location-reference_location).length, reference_location, current_location


ROOM_WIDE_LABELS = {'opener-wide', 'opener-wide-late', 'fact-05-wide-chewing', 'line-12-wide', 'line-12-wide-late'}
ROOM_BENNY_PUNCH_LABELS = {'opener-benny-punch-in', 'line-12-benny-punch-in'}
ROOM_BARK_LABELS = {'fact-05-mid-chew', 'fact-05-before-bark', 'fact-05-after-bark-punch-in', 'fact-05-barkimedes-front-punch-in'}

for sample in samples:
    frame = sample['local_frame']
    label = sample['label']
    scene.frame_set(frame)
    if clip['kind'] == 'room':
        for name in ('Benny', 'Lorenza', 'barkimedes'):
            actor = bpy.data.objects[name + ('_rig' if name == 'barkimedes' else '_Rig')]
            points = list(builder.room_vertices(name))
            gap = min(p.z for p in points) - actor['floor_z']
            assert -.00001 <= gap <= (.0001 if name == 'barkimedes' else .006), (label, name, 'floor clearance', gap)
            if name == 'barkimedes':
                prop = bpy.data.objects['Barkimedes_Bone_Root']
                vertices = [obj.matrix_world @ v.co for obj in prop.children for v in obj.data.vertices]
                assert abs(min(p.z for p in vertices)-actor['floor_z']) < .0001, (label, 'bone off rug')
                assert max(p.x for p in vertices) < -.08, (label, 'bone near stand')
            if name != 'barkimedes':
                hip = min(p.z for p in points if p.y >= 1.21 and abs(p.x-actor.location.x)<.19)
                assert abs(hip-actor['seat_z']) <= .025, (label, name, 'seat gap', hip-actor['seat_z'])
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
        cage_coords = assert_in_frame(label, camera, mesh_corners(cage_meshes), margin=.06)
        cage_right = max(point.x for point in cage_coords)
        for name in ('Benny_Rig', 'Lorenza_Rig'):
            sitter = bpy.data.objects[name]
            thigh = sitter.pose.bones.get('thigh_L') or sitter.pose.bones.get('upper_leg_L')
            shin = sitter.pose.bones.get('shin_L') or sitter.pose.bones.get('lower_leg_L')
            assert thigh and shin, (label, name, 'sitting leg bones missing')
            assert builder.D(-107) <= thigh.rotation_euler.x <= builder.D(-65), (label, name, 'thigh is not seated')
            assert abs(shin.rotation_euler.x + thigh.rotation_euler.x - builder.D(4)) < .02, (label, name, 'shin is not upright')
            assert any((sitter.pose.bones.get(bone) and sitter.pose.bones[bone].rotation_euler.x < 0)
                       for bone in ('spine', 'chest')), (label, name, 'torso is not leaning back')
            if name == 'Lorenza_Rig':
                lor_head = bone_point(sitter, 'head')
                lor_chest = bone_point(sitter, 'chest')
                if lor_chest is None:
                    lor_chest = bone_point(sitter, 'spine')
                assert lor_head is not None and lor_chest is not None, (label, name, 'head/chest bones missing')
                assert_in_frame(label, camera, [lor_head, lor_chest], margin=.05)
                lor_screen = projected(camera, lor_head)
                assert lor_screen.x > cage_right + .005, (label, 'Lorenza is still hidden behind the cage', lor_screen.x, cage_right)
            else:
                mug = bpy.data.objects['Benny_Coffee_Root']
                hand = bone_point(sitter, 'hand_R')
                assert hand is not None and (hand-mug.matrix_world.translation).length < .24, (label, 'Benny mug is not in his right hand')
                mug_meshes = [obj for obj in mug.children_recursive if obj.type == 'MESH']
                assert_in_frame(label, camera, mesh_corners(mug_meshes), margin=.04)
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
        assert hand is not None and (hand-mug.matrix_world.translation).length < .24, (label, 'Benny mug is not in his right hand')
        mug_meshes = [obj for obj in mug.children_recursive if obj.type == 'MESH']
        points.extend(mesh_corners(mug_meshes))
        assert_in_frame(label, camera, points, margin=.05)
        print(f'[framing check] {label}: Benny head, shoulders and mug inside 5% margin', flush=True)
    elif clip['kind'] == 'room' and label in ROOM_BARK_LABELS:
        camera = cc.active_camera_at(scene, frame)
        assert camera and camera.name == 'Cam_LivingRoom_Cameo', (label, camera.name if camera else None)
        rig = bpy.data.objects['barkimedes_rig']
        head_bone = rig.pose.bones.get('head')
        head = bone_point(rig, 'head')
        bone = bpy.data.objects['Barkimedes_Bone_Root']
        assert head_bone and head is not None, (label, 'Barkimedes head bone missing')
        assert_in_frame(label, camera, [head, bone.matrix_world.translation], margin=.04)
        facing = rig.matrix_world.to_3x3() @ Vector((0,-1,0))
        to_camera = camera.matrix_world.translation - head
        assert facing.normalized().dot(to_camera.normalized()) > .75, (label, 'Barkimedes must face the camera')
        eyes = [rig.pose.bones.get(name) for name in ('eye_L', 'eye_R')]
        eyes = [eye for eye in eyes if eye is not None]
        assert eyes, (label, 'Barkimedes eye bones missing')
        if label == 'fact-05-mid-chew':
            assert all(.9 <= eye.scale.x <= 1.1 for eye in eyes), (label, 'eyes should be normal while chewing', [eye.scale[:] for eye in eyes])
            rotation_delta, location_delta, _, _ = pose_delta(head_bone, frame, max(scene.frame_start, frame-2))
            assert rotation_delta >= builder.D(1.5) or location_delta >= .01, (label, 'Barkimedes head is not bobbing onto the bone', rotation_delta, location_delta)
            bone_distance = (head - bone.matrix_world.translation).length
            assert bone_distance <= .45, (label, 'chewing bone is not near Barkimedes muzzle', bone_distance)
        elif label == 'fact-05-before-bark':
            assert all(.9 <= eye.scale.x <= 1.1 for eye in eyes), (label, 'eyes should remain normal before the bark', [eye.scale[:] for eye in eyes])
        else:
            assert all(eye.scale.x >= 1.5 for eye in eyes), (label, 'bark reaction eyes are not enlarged', [eye.scale[:] for eye in eyes])
            reference_frame = max(scene.frame_start, frame-6)
            head_rotation_delta, head_location_delta, _, _ = pose_delta(head_bone, frame, reference_frame)
            assert head_rotation_delta >= builder.D(12) or head_location_delta >= .04, (label, 'Barkimedes head did not snap for the bark', head_rotation_delta, head_location_delta)
            for name in ('brow_L', 'brow_R'):
                brow = rig.pose.bones.get(name)
                assert brow is not None, (label, name, 'brow bone missing')
                _, _, previous_location, current_location = pose_delta(brow, frame, reference_frame)
                assert current_location.z - previous_location.z >= .02, (label, name, 'brow did not lift for the bark')
        print(f'[framing check] {label}: frontal face and bone visible; head/eye pose verified', flush=True)
    path = out / f'{clip_id}__{label}.png'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_size > 1000, f'missing still {path}'
    print(f'[audit still] {sample["global_frame"]} {sample["label"]} -> {path.name}', flush=True)
