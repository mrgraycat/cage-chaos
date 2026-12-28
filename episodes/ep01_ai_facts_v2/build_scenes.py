"""Blender 4.5: bake short per-clip scenes for the Episode 1 v2 matrix render."""
import json
import math
import subprocess
import sys
from pathlib import Path

import bpy

EP = Path(__file__).resolve().parent
REPO = EP.parents[1]
sys.path[:0] = [str(EP), str(REPO/'episodes/ref_10s_showcase'), str(REPO/'scripts')]
from common import clips, load_timeline
import render_ref_showcase as ref
import camera_cuts as cc
import lipsync as ls
import softbody_reactions as sb

args = sys.argv[sys.argv.index('--')+1:]
work = Path(args[0]).resolve()
only = args[1] if len(args) > 1 else None
scenes = work/'scenes'
scenes.mkdir(exist_ok=True)
D = math.radians

ACTIONS = {
    'escape_fail_bars': lambda arm, body, b, n: sb.escape_fail_bars(arm, body, start_frame=2, side='back', height=1.02, expression='chaotic'),
    'wheel_sprint_exhausted': lambda arm, body, b, n: sb.wheel_sprint_exhausted(arm, start_frame=2, end_frame=min(64,n), turns=7, expression='chaotic'),
    'dig_bedding': lambda arm, body, b, n: sb.dig_bedding(arm, start=2, kicks=6, expression='glare'),
    'munch_nuts_stuffed': lambda arm, body, b, n: sb.munch_nuts_stuffed(arm, body, start_frame=2, end_frame=min(64,n), expression='neutral'),
    'escape_fail_door': lambda arm, body, b, n: sb.escape_fail_door(arm, start_frame=2, expression='chaotic'),
    'drink_water_desperate': lambda arm, body, b, n: sb.drink_water_desperate(arm, start_frame=2, end_frame=min(72,n), expression='stupid'),
    'climb_bars': lambda arm, body, b, n: sb.climb_bars(arm, start=2, side='back', height=1.25, expression='chaotic'),
}
ANGLES = {
    'escape_fail_bars': ['Medium','CloseUp','LowAngle','Bottle'],
    'wheel_sprint_exhausted': ['Wheel','LowAngle','CloseUp','Medium'],
    'dig_bedding': ['LowAngle','CloseUp','Medium','Bottle'],
    'munch_nuts_stuffed': ['Bottle','CloseUp','Medium'],
    'escape_fail_door': ['Wide','CloseUp','LowAngle','Medium'],
    'drink_water_desperate': ['Bottle','CloseUp','Medium'],
    'climb_bars': ['Wide','LowAngle','CloseUp','Medium'],
}


def camera_sequence(beat, n, first):
    cuts = [max(1, c-beat['start']+1) for c in beat['cuts'] if beat['start'] <= c <= beat['end']]
    if not cuts or cuts[0] != 1:
        cuts.insert(0, 1)
    cuts = sorted(set(cuts))
    seq = [first] + [a for a in ['CloseUp','Medium','Wheel','LowAngle','Bottle','Wide'] if a != first]
    out = []
    for k in range(len(cuts)):
        pick = seq[k % len(seq)]
        if out and pick == out[-1]:
            pick = seq[(k+1) % len(seq)]
        out.append(pick)
    return list(zip(cuts, out))


def build_cage(clip):
    b, n = clip['beat'], clip['end']-clip['start']+1
    bpy.ops.wm.open_mainfile(filepath=ref.MASTER_BLEND)
    scene = bpy.context.scene
    ref.configure_render(scene, samples=4)
    scene.frame_start, scene.frame_end = 1, n
    cc.ensure_cameras(scene)
    scene.timeline_markers.clear()
    arm, body = sb.get_rig(), sb.get_body()
    sb.motion_rest(arm, 1)
    action = b.get('action')
    if action not in ACTIONS:
        sb.idle_alive_bob(arm, 1, n, amplitude=.012, period=42, sway=.009)
        sb.key_expression_hold(b.get('expression','glare') if b['i'] == 1 else 'glare', 1, arm, body)
        settled = 2
    else:
        settled = ACTIONS[action](arm, body, b, n)
        if settled < n-5:
            sb.key_expression_hold('glare' if b['i'] in (10,11) else b.get('expression','glare'), settled+1, arm, body)
    if settled < n-4:
        sb.talk_gestures(arm, max(2, settled+1), n-2, energy=1.08, step=5, seed=11+b['i'])
    res = ls.apply_wav_lipsync(body, arm, str(work/clip['voice']), start_frame=1, fps=30, intensity=1.2, head_nod_deg=4.5, eyes='auto')
    print(f'[bake] {clip["id"]} mouth {res.get("end_frame")} local frames=1..{n}', flush=True)
    assert bpy.data.objects.get('Hamedes_MouthLive') is not None
    first = ANGLES.get(action, ['CloseUp'])[0]
    cams = bpy.data.objects
    for cut, name in camera_sequence(b, n, first):
        cc.cut_to_camera(scene, 'Cam_'+name, cut)
    # One punch-in per clip, timed to the close-up rather than to a hard cut.
    closeups = [f for f,a in camera_sequence(b,n,first) if a=='CloseUp']
    if closeups:
        at = closeups[-1]
        cc.punch_zoom(cams['Cam_CloseUp'], frame=at+3, duration=7, zoom_factor=1.35 if b['i']==13 else 1.10, hold=max(10,n-at-11))
    if action in ('escape_fail_bars','escape_fail_door','dig_bedding'):
        cc.camera_shake(cams['Cam_'+first], start_frame=15, duration=8, strength=.018, seed=b['i'])
    sb.configure_softbody(body, frame_start=1, frame_end=n)
    sb.bake_softbody(body, frame_start=1, frame_end=n)
    assert any(m.type=='SOFT_BODY' and m.point_cache.is_baked for m in body.modifiers)
    path = scenes/f'{clip["id"]}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return path


def angle_x(rig, name, angle, frame):
    bone = rig.pose.bones.get(name)
    if bone:
        bone.rotation_mode = 'XYZ'
        bone.rotation_euler.x = D(angle)
        bone.keyframe_insert('rotation_euler', frame=frame)


def animate_walker(rig, start, end, phase=0):
    """Small weight-shifting walk/sip motion; avoids rigid standing cameos."""
    x0, y0, z0 = tuple(rig.location)
    for f in range(start, end+9, 6):
        u = (f-start)/max(1,end-start)
        s = math.sin((f-start)*.16+phase)
        rig.location.x = x0 + .10*s
        rig.location.z = z0 + .018*abs(math.cos((f-start)*.16+phase))
        rig.location.y = y0 + .025*math.sin((f-start)*.10+phase)
        rig.keyframe_insert('location', frame=f)
        for k, name in enumerate(('thigh_L','thigh_R')):
            angle_x(rig, name, 13*s*(1 if k else -1), f)
        for k, name in enumerate(('shin_L','shin_R')):
            angle_x(rig, name, -9*max(0,s)*(1 if k else -1), f)
        arm = rig.pose.bones.get('lower_arm_R')
        if arm:
            arm.rotation_mode='XYZ'
            # Raise the forearm toward a mug twice per cycle, then relax.
            arm.rotation_euler = (D(-32-24*(.5+.5*math.sin(u*math.pi*4+phase))), 0, D(-11))
            arm.keyframe_insert('rotation_euler', frame=f)
        head=rig.pose.bones.get('head')
        if head:
            head.rotation_mode='XYZ'
            head.rotation_euler = (D(3+2*s), D(4*s), D(-9+4*s))
            head.keyframe_insert('rotation_euler', frame=f)


def set_camera(cam, frame, pos, target, lens):
    cam.location = pos
    cam.data.lens = lens
    cam.data.keyframe_insert('lens', frame=frame)
    cam.keyframe_insert('location', frame=frame)
    ref._look_at(cam, target)
    cam.keyframe_insert('rotation_euler', frame=frame)


def build_room(clip):
    b, start, end = clip['beat'], clip['start'], clip['end']
    n = end-start+1
    bark = b['bark'] - start + 1 if b.get('bark') else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    ref.configure_render(scene, samples=4)
    scene.frame_start, scene.frame_end = 1, n
    world=bpy.data.worlds.new('LivingRoom_World'); scene.world=world; world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.32,.30,.28,1); bg.inputs['Strength'].default_value=.45
    ref._append_collection(ref.LIVING_ROOM_BLEND,'living_room')
    col_benny=ref._append_collection(ref.BENNY_BLEND,'Benny')
    col_lorenza=ref._append_collection(ref.LORENZA_BLEND,'Lorenza')
    col_bark=ref._append_collection(ref.BARK_BLEND,'barkimedes')
    stand_col=bpy.data.collections.new('Cameo_Cage_Stand'); scene.collection.children.link(stand_col)
    stand=ref._build_cage_stand(stand_col, loc=(.76,-.42,0), rot_z_deg=-22)
    root=bpy.data.objects.new('Cage_On_Stand_Root',None)
    root.location=(0,0,.735); root.scale=(.19,.19,.19); stand_col.objects.link(root); root.parent=stand
    for cn in ['Cage_Bars','Cage_Base','Cage_Bedding','Cage_Door','Cage_FoodBowl','Cage_WaterBottle','Cage_Wheel','Hamedes']:
        for o in ref._append_collection(ref.MASTER_BLEND,cn).objects:
            if o.parent is None: o.parent=root
            for m in list(o.modifiers):
                if m.type=='SOFT_BODY': m.show_viewport=m.show_render=False
    ref.add_front_cage_bars(root)
    assert bpy.data.objects.get('Cage_FrontBars') is not None
    benny=bpy.data.objects['Benny_Rig']; lorenza=bpy.data.objects['Lorenza_Rig']; bark_rig=bpy.data.objects['barkimedes_rig']; hamedes=bpy.data.objects['Hamedes_Rig']
    benny.location=(-.50,.58,0); benny.rotation_euler=(0,0,D(16))
    lorenza.location=(.08,.66,0); lorenza.rotation_euler=(0,0,D(-10))
    bark_rig.location=(-.12,-.22,0); bark_rig.rotation_euler=(0,0,D(-8))
    for rig in (benny,lorenza,bark_rig,hamedes):
        for pb in rig.pose.bones: pb.rotation_mode='XYZ'
    animate_walker(benny,1,n,0); animate_walker(lorenza,1,n,1.7)
    # Lorenza never speaks: closed, quiet smile only.
    lm=next((o for o in col_lorenza.objects if o.type=='MESH' and o.data.shape_keys),None)
    if lm and lm.data.shape_keys and 'smile_big' in lm.data.shape_keys.key_blocks:
        key=lm.data.shape_keys.key_blocks['smile_big']; key.value=.8; key.keyframe_insert('value',frame=1)
    # Benny's mouth is driven by his WAV only on his two short lines.
    if b.get('speaker') == 'Benny':
        bm=next((o for o in col_benny.objects if o.type=='MESH' and o.data.shape_keys),None)
        assert bm is not None
        ref._apply_benny_wav_lipsync(bm,benny,str(work/clip['voice']),start_frame=1,fps=30)
    # Hamedes's cage is small, but his mouth still follows the roasting line during Fact 5's cameo.
    if b['i']==6:
        body = bpy.data.objects.get('Hamedes_Body')
        assert body is not None
        offset = (clip['start'] - b['start']) / 30
        trimmed = work/f'{clip["id"]}_voice.wav'
        subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-ss',str(offset),
                        '-i',str(work/clip['voice']),'-t',str(n/30),'-ar','44100','-ac','1',str(trimmed)],check=True)
        ls.apply_wav_lipsync(body, hamedes, str(trimmed), start_frame=1, fps=30, intensity=1.1, head_nod_deg=0, eyes=None)
    # Lounging, tail and chewing motion keep Barkimedes alive without speech.
    if 'tail' in bark_rig.pose.bones:
        tail=bark_rig.pose.bones['tail']
        for k,f in enumerate(range(1,n+1,5)):
            tail.rotation_euler=(0,0,D(17 if k%2 else -17)); tail.keyframe_insert('rotation_euler',frame=f)
    bh=bark_rig.pose.bones.get('head')
    if bh:
        for f in range(1,n+1,12):
            bh.rotation_euler=(D(-5+4*math.sin(f*.18)),D(4*math.sin(f*.12)),D(5))
            bh.keyframe_insert('rotation_euler',frame=f)
    if bark:
        for name in ('eye_L','eye_R'):
            pb=bark_rig.pose.bones.get(name)
            if pb:
                pb.scale=(1,1,1); pb.keyframe_insert('scale',frame=bark-2)
                pb.scale=(1.72,1.72,1.72); pb.keyframe_insert('scale',frame=bark+1)
                pb.keyframe_insert('scale',frame=n)
        for name in ('brow_L','brow_R'):
            pb=bark_rig.pose.bones.get(name)
            if pb:
                pb.location=(0,0,0); pb.keyframe_insert('location',frame=bark-2)
                pb.location=(0,0,.032); pb.keyframe_insert('location',frame=bark+1); pb.keyframe_insert('location',frame=n)
        if bh:
            bh.rotation_euler=(D(-18),D(4),D(-3)); bh.keyframe_insert('rotation_euler',frame=bark+1)
    # Bright, even living-room lighting.
    def area(name,loc,target,energy,size,color):
        data=bpy.data.lights.new(name,'AREA'); data.energy=energy; data.size=size; data.color=color
        obj=bpy.data.objects.new(name,data); obj.location=loc; scene.collection.objects.link(obj); ref._look_at(obj,target)
    area('LR_Key',(-1.4,-2.1,2.45),(.05,.35,.95),260,1.6,(1,.95,.88))
    area('LR_Fill',(1.8,-1.9,1.95),(.05,.35,.90),150,2,(.88,.93,1))
    area('LR_Rim',(.2,1.75,2.55),(.05,.35,1.05),130,1.5,(1,.96,.9))
    cam_data=bpy.data.cameras.new('Cam_LivingRoom_Cameo'); cam=bpy.data.objects.new('Cam_LivingRoom_Cameo',cam_data)
    scene.collection.objects.link(cam); scene.camera=cam
    wide=((.12,-3.12,1.14),(.12,.30,.93),30)
    benny_shot=((-.32,-1.35,1.48),(-.50,.58,1.45),62)
    bark_shot=((-.08,-1.55,.70),(-.12,-.22,.45),68)
    set_camera(cam,1,*wide)
    if b['i']==0:
        set_camera(cam,6,*wide); set_camera(cam,22,*benny_shot); set_camera(cam,n,*benny_shot)
    elif b['i']==12:
        set_camera(cam,7,*wide); set_camera(cam,21,*benny_shot); set_camera(cam,max(22,(bark or n)-13),*benny_shot)
        if bark: set_camera(cam,bark-2,*bark_shot); set_camera(cam,n,*bark_shot)
    else:
        set_camera(cam,7,*wide)
        if bark:
            set_camera(cam,bark-12,*bark_shot); set_camera(cam,bark-2,*bark_shot); set_camera(cam,n,*bark_shot)
    path=scenes/f'{clip["id"]}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return path


manifest=[]
all_clips = clips(load_timeline(work))
if only:
    all_clips = [c for c in all_clips if c['id'] == only]
    assert len(all_clips) == 1, f'unknown clip {only}'
for clip in all_clips:
    path = build_room(clip) if clip['kind']=='room' else build_cage(clip)
    manifest.append(dict(id=clip['id'],kind=clip['kind'],start=clip['start'],end=clip['end'],blend=path.name))
    print(f'[baked clip] {clip["id"]} {clip["start"]}..{clip["end"]}', flush=True)
if not only:
    (scenes/'manifest.json').write_text(json.dumps(dict(fps=30,total_frames=manifest[-1]['end'],
        clips=manifest),indent=2))
