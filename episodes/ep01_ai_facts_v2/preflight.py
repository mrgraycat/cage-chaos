"""Blender 4.5: render review frames before authorizing the expensive full pass."""
import json
import math
import shutil
import sys
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'episodes/ref_10s_showcase'))
import render_ref_showcase as ref
import camera_cuts as cc
import lipsync
import softbody_reactions as sb

work = Path(sys.argv[sys.argv.index('--')+1]).resolve()
ref.FRAMES_DIR = str(work)
ref.MASTER_BLEND = shutil.copyfile(ref.MASTER_BLEND, str(work/'master.blend'))
beats = json.loads((work/'timeline.json').read_text())
stills = work/'audit'
stills.mkdir(exist_ok=True)


def shot(scene, frame, label):
    scene.frame_set(frame)
    scene.render.filepath = str(stills/f'{frame:05}_{label}.png')
    bpy.ops.render.render(write_still=True)


def cage(b):
    bpy.ops.wm.open_mainfile(filepath=ref.MASTER_BLEND)
    scene = bpy.context.scene
    ref.configure_render(scene, samples=4)
    scene.timeline_markers.clear()
    cc.ensure_cameras(scene)
    arm, body = sb.get_rig(), sb.get_body()
    i = b['i']
    end = b['end']-b['start']+1
    scene.frame_start, scene.frame_end = 1, end
    sb.motion_rest(arm, 1)
    sb.idle_alive_bob(arm, 1, end)
    sb.talk_gestures(arm, 1, end, seed=31+i)
    sb.key_expression_hold('glare', 1, arm, body)
    if i in (2,8):
        sb.escape_fail_bars(arm, body, start_frame=2)
    elif i == 3:
        sb.wheel_sprint_exhausted(arm, start_frame=2, end_frame=62)
    elif i == 4:
        sb.dig_bedding(arm, start=2)
    elif i in (5,10):
        sb.munch_nuts_stuffed(arm, body, start_frame=2, end_frame=55)
    elif i in (6,11):
        sb.escape_fail_door(arm, start_frame=2)
        if i == 11:
            door = bpy.data.objects['Cage_Door_Pivot']
            sb.move_to(arm, 58, tuple(arm.location))
            sb.move_to(arm, 68, (.78,.30,0), 80)
            door.keyframe_insert('rotation_euler', frame=66)
            door.rotation_euler.z = math.radians(19)
            door.keyframe_insert('rotation_euler', frame=72)
    elif i == 7:
        sb.drink_water_desperate(arm, start_frame=2, end_frame=60)
    elif i == 9:
        sb.climb_bars(arm, start=2)
    else:
        sb.jiggle_shake(arm, body, frame=16)
    lipsync.apply_wav_lipsync(body, arm, str(work/b['file']), start_frame=1, fps=30, intensity=1.15)
    assert bpy.data.objects.get('Hamedes_MouthLive') is not None
    first = {1:'CloseUp',3:'Wheel',4:'LowAngle',6:'Wide',7:'Bottle',9:'Wide',11:'Wide',13:'CloseUp'}.get(i,'Medium')
    angles = [first] + (['Medium','CloseUp'] if first=='CloseUp' else ['CloseUp','Medium'])*10
    for k, cut in enumerate(b['cuts']):
        frame = cut-b['start']+1
        name = 'Cam_'+angles[k]
        cc.cut_to_camera(scene, name, frame)
        if name == 'Cam_CloseUp':
            cc.punch_zoom(bpy.data.objects[name], frame=frame+3, duration=6, zoom_factor=1.12, hold=25)
    sb.bake_softbody(body, frame_start=1, frame_end=end)
    assert any(m.type=='SOFT_BODY' and m.point_cache.is_baked for m in body.modifiers)
    for f in [19, 73 if i == 11 else min(end, end//2+10)]:
        shot(scene, f, f'line{i:02}')


def living(b):
    start, end = b['start'], b['end']
    bark = b['bark'] or end+20
    if b['i']==6:
        start = end-83
    # Use the reference scene constructor; defer its stills until staging is complete.
    ref.render_frame_list = lambda *args: None
    ref.run_pass_b_living_room({'beats':{'beat3':dict(start_frame=start, end_frame=end,
        voice_start_frame=start, bark_frame=bark, voice_path=str(work/beats[0]['file'] if b['i']==6 else work/b['file']))}}, preview_only=True)
    scene = bpy.context.scene
    objects = bpy.data.objects
    if b['i']==6:
        for obj in bpy.data.collections['Benny'].objects:
            if obj.type=='MESH' and obj.data.shape_keys:
                obj.data.shape_keys.animation_data_clear()
                for key in obj.data.shape_keys.key_blocks:
                    key.value=0
    for j, name in enumerate(['Benny_Rig','Lorenza_Rig']):
        rig=objects[name]
        x = rig.location.x
        for k, f in enumerate(range(start,end+9,8)):
            rig.location.x=x+.16*((f-start)/(end-start)-.5)
            rig.location.z=.018*(k%2)
            rig.keyframe_insert('location',frame=f)
            for side, sign in [('L',1),('R',-1)]:
                leg=rig.pose.bones.get('upper_leg_'+side) or rig.pose.bones.get('thigh_'+side)
                if leg:
                    leg.rotation_euler.x=.16*sign*math.sin((k+j)*math.pi/2)
                    leg.keyframe_insert('rotation_euler',frame=f)
    sb.idle_alive_bob(sb.get_rig(), start, end)
    cam=scene.camera
    for f, target, lens in [(start,(.12,.3,.93),30),(start+22,(-.5,.58,1.5),64)] if not b['bark'] else ([(start,(.12,.3,.93),30),(bark-4,(-.12,-.22,.40),72)] if b['i']==6 else [(start,(.12,.3,.93),30),(start+20,(-.5,.58,1.5),64),(bark-12,(-.5,.58,1.5),64),(bark,(-.12,-.22,.4),72)]):
        ref._look_at(cam,target)
        cam.keyframe_insert('rotation_euler',frame=f)
        cam.data.lens=lens
        cam.data.keyframe_insert('lens',frame=f)
    for f in (start, min(start+24,end), min(bark+2,end)):
        shot(scene,f,'room')


for beat in beats:
    if beat['i'] not in (0,12):
        cage(beat)
    if beat['i'] in (0,6,12):
        living(beat)
