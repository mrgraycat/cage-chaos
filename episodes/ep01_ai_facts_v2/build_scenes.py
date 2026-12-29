"""Blender 4.5: bake short per-clip scenes for the Episode 1 v2 matrix render."""
import json
import math
import subprocess
import sys
from pathlib import Path

import bpy
import bmesh

EP = Path(__file__).resolve().parent
REPO = EP.parents[1]
sys.path[:0] = [str(EP), str(REPO/'episodes/ref_10s_showcase'), str(REPO/'scripts')]
from common import clips, load_timeline
import render_ref_showcase as ref
import camera_cuts as cc
import lipsync as ls
import softbody_reactions as sb

work = None
scenes = None
D = math.radians
BACK_BAR_FORWARD_SHIFT = 1.05
BACK_BAR_RIGHT_SHIFT = 0.45

ACTIONS = {
    'escape_fail_bars': lambda arm, body, b, n: sb.escape_fail_bars(arm, body, start_frame=35, side='back', height=1.02, expression='chaotic'),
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


def open_front_for_closeups():
    """Remove front corner posts and rail as whole mesh islands for clean interior views."""
    frame = next((o for o in bpy.data.objects if o.name.startswith('Cage_Bars_Frame') and o.type == 'MESH'), None)
    if frame is None:
        raise RuntimeError('Cage_Bars_Frame is missing; cannot clear the interior camera view')
    if frame.data.users > 1:
        frame.data = frame.data.copy()
    bpy.context.view_layer.update()
    matrix = frame.matrix_world.copy()
    bm = bmesh.new()
    bm.from_mesh(frame.data)
    remaining = set(bm.faces)
    front = []
    components = 0
    while remaining:
        island = []
        pending = [remaining.pop()]
        while pending:
            face = pending.pop()
            island.append(face)
            for edge in face.edges:
                for neighbor in edge.link_faces:
                    if neighbor in remaining:
                        remaining.remove(neighbor)
                        pending.append(neighbor)
        center_y = sum((matrix @ face.calc_center_median()).y for face in island) / len(island)
        if center_y < -1.50:
            front.extend(island)
            components += 1
    if not front:
        bm.free()
        raise RuntimeError('No front cage components found to remove for the interior close-up')
    bmesh.ops.delete(bm, geom=front, context='FACES')
    bm.to_mesh(frame.data)
    bm.free()
    print(f'[open-front] Removed {components} front-frame components; side and rear bars retained', flush=True)



def bring_back_bar_path_in_front_of_wheel(arm, action):
    """Back-bar breakouts/climbs parked Hamedes at y=0.78, inside the wheel drum
    (wheel spans x -1.475..0.195, y 0.265..0.97), so his tan back blended into the wheel.
    Pull the back-bar portion of his path forward (toward camera) so he stands in front of
    the wheel, fully visible and separated from it, while staying centered in frame."""
    if action not in ('escape_fail_bars', 'climb_bars'):
        return
    ad = arm.animation_data
    if not ad or not ad.action:
        return
    ycurves = [fc for fc in ad.action.fcurves if fc.data_path == 'location' and fc.array_index == 1]
    if not ycurves:
        return
    fy = ycurves[0]
    for k in fy.keyframe_points:
        y = k.co.y
        w = max(0.0, min(1.0, (y - 0.25) / 0.45))
        if w <= 0:
            continue
        dy = -BACK_BAR_FORWARD_SHIFT * w
        k.co.y += dy
        k.handle_left.y += dy
        k.handle_right.y += dy
    fy.update()
    fx = [fc for fc in ad.action.fcurves if fc.data_path == 'location' and fc.array_index == 0]
    if fx:
        fx = fx[0]
        for k in fx.keyframe_points:
            y = fy.evaluate(k.co.x)
            w = max(0.0, min(1.0, (y + BACK_BAR_FORWARD_SHIFT - 0.25) / 0.45)) if y < 0.25 else max(0.0, min(1.0, (y - 0.25) / 0.45))
            # after the forward pull, the back-bar keys sit near y = 0.78 - 1.05 = -0.27
            if y > -0.05:
                continue
            dx = BACK_BAR_RIGHT_SHIFT
            k.co.y += dx
            k.handle_left.y += dx
            k.handle_right.y += dx
        fx.update()
    print('[staging] pulled back-bar path forward %.2f and right %.2f to clear the wheel' % (BACK_BAR_FORWARD_SHIFT, BACK_BAR_RIGHT_SHIFT), flush=True)


def assert_softbody_sane(body, n, clip_id):
    """Fail the bake loudly if the Soft Body solver ever explodes (NaN / huge vertices)."""
    scene = bpy.context.scene
    samples = sorted({1, 2, 3, 4, 5, 10, max(1, n // 4), max(1, n // 2), max(1, 3 * n // 4), n})
    dg = bpy.context.evaluated_depsgraph_get()
    for f in samples:
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = body.evaluated_get(dg)
        me = ev.to_mesh()
        nan_count = 0
        maxabs = 0.0
        for v in me.vertices:
            for c in v.co:
                if c != c or c in (float('inf'), float('-inf')):
                    nan_count += 1
                else:
                    maxabs = max(maxabs, abs(c))
        ev.to_mesh_clear()
        if nan_count or maxabs >= 5.0:
            raise RuntimeError(f'Soft Body exploded on {clip_id} frame {f}: nan_count={nan_count} maxabs={maxabs:.3g}')
    print(f'[softbody-check] {clip_id} sane on frames {samples}', flush=True)


def build_cage(clip, bake=True):
    b, n = clip['beat'], clip['end']-clip['start']+1
    bpy.ops.wm.open_mainfile(filepath=ref.MASTER_BLEND)
    scene = bpy.context.scene
    ref.configure_render(scene, samples=4)
    scene.frame_start, scene.frame_end = 1, n
    cc.ensure_cameras(scene)
    scene.timeline_markers.clear()
    arm, body = sb.get_rig(), sb.get_body()
    open_front_for_closeups()
    action = b.get('action')
    first = 'CloseUp' if b['i'] in (1,13) else ANGLES.get(action, ['CloseUp'])[0]
    camera = bpy.data.objects['Cam_'+first]
    direction = camera.location - arm.location
    sb.motion_rest(arm, 1)
    arm.rotation_mode = 'XYZ'
    arm.rotation_euler = (0, 0, math.atan2(direction.x, -direction.y))
    arm.keyframe_insert('location', frame=1)
    arm.keyframe_insert('rotation_euler', frame=1)
    if action not in ACTIONS:
        sb.idle_alive_bob(arm, 1, n, amplitude=.012, period=42, sway=.009)
        sb.key_expression_hold(b.get('expression','glare') if b['i'] == 1 else 'glare', 1, arm, body)
        settled = 2
    else:
        settled = ACTIONS[action](arm, body, b, n)
        if settled < n-5:
            sb.key_expression_hold('glare' if b['i'] in (10,11) else b.get('expression','glare'), settled+1, arm, body)
    if settled < n-4:
        sb.talk_gestures(arm, max(2, settled+1), n-2, energy=.9, step=12, seed=11+b['i'])
    res = ls.apply_wav_lipsync(body, arm, str(work/clip['voice']), start_frame=1, fps=30, intensity=1.2, head_nod_deg=4.5, eyes='auto')
    bring_back_bar_path_in_front_of_wheel(arm, action)
    ls.move_mouth_animation_to_live(body)
    print(f'[bake] {clip["id"]} mouth {res.get("end_frame")} local frames=1..{n}', flush=True)
    assert bpy.data.objects.get('Hamedes_MouthLive') is not None
    cams = bpy.data.objects
    for cut, name in camera_sequence(b, n, first):
        cc.cut_to_camera(scene, 'Cam_'+name, cut)
    if action in ('escape_fail_bars', 'climb_bars'):
        # Tight Medium/CloseUp cameras crop the shifted breakout and let the wheel rim cross him.
        wide = bpy.data.objects['Cam_Wide']
        for m in scene.timeline_markers:
            if m.camera and m.camera.name != 'Cam_Wide':
                m.camera = wide
                m.name = 'CUT_Cam_Wide'
        scene.camera = wide
        print('[staging] back-bar clip framed on Cam_Wide so Hamedes stays clear of the wheel', flush=True)
    if b['i'] in (2,8,9):
        # Keep the Medium opener on lines 2 and 8, then cut wide for wheel clearance.
        wide = cams['Cam_Wide']
        opening = cams['Cam_Medium'] if b['i'] in (2,8) else wide
        scene.camera = opening
        for marker in scene.timeline_markers:
            if marker.camera:
                marker.camera = opening if marker.frame == 1 else wide
                marker.name = 'CUT_' + marker.camera.name
        for camera in {opening, wide}:
            track = camera.constraints.new('DAMPED_TRACK')
            track.target = arm
            track.subtarget = 'belly'
            track.track_axis = 'TRACK_NEGATIVE_Z'
    # One punch-in per clip, timed to the close-up rather than to a hard cut.
    closeups = [f for f,a in camera_sequence(b,n,first) if a=='CloseUp']
    if closeups:
        at = closeups[-1]
        cc.punch_zoom(cams['Cam_CloseUp'], frame=at+3, duration=7, zoom_factor=1.35 if b['i']==13 else 1.10, hold=max(10,n-at-11))
    if action in ('escape_fail_bars','escape_fail_door','dig_bedding'):
        cc.camera_shake(cams['Cam_'+first], start_frame=15, duration=8, strength=.018, seed=b['i'])
    if bake:
        sb.configure_softbody(body, frame_start=1, frame_end=n)
        sb.bake_softbody(body, frame_start=1, frame_end=n)
        assert any(m.type=='SOFT_BODY' and m.point_cache.is_baked for m in body.modifiers)
        assert_softbody_sane(body, n, clip['id'])
    else:
        for modifier in body.modifiers:
            if modifier.type == 'SOFT_BODY':
                modifier.show_viewport = False
                modifier.show_render = False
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
    for owner, paths in ((cam, {'location','rotation_euler'}), (cam.data, {'lens'})):
        action = owner.animation_data.action if owner.animation_data else None
        if action:
            for curve in action.fcurves:
                if curve.data_path in paths:
                    for key in curve.keyframe_points:
                        if abs(key.co.x-frame) < .01:
                            key.interpolation = 'CONSTANT'


def cameo_material(name, color, roughness=.55):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (*color, 1)
    mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = roughness
    return mat


def parent_to(obj, parent, location):
    obj.parent = parent
    obj.location = location
    return obj


def add_coffee_mug(name, rig, location):
    root = bpy.data.objects.new(name+'_Root', None)
    bpy.context.scene.collection.objects.link(root)
    root.parent = rig
    root.location = location
    ceramic = cameo_material(name+'_Ceramic', (.84,.34,.19), .3)
    coffee = cameo_material(name+'_Coffee', (.12,.055,.025), .24)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.073, depth=.135, location=(0,0,0))
    cup = bpy.context.object
    cup.name = name+'_Cup'
    cup.data.materials.append(ceramic)
    parent_to(cup, root, (0,0,0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.061, depth=.006, location=(0,0,0))
    surface = bpy.context.object
    surface.name = name+'_Coffee'
    surface.data.materials.append(coffee)
    parent_to(surface, root, (0,0,.069))
    bpy.ops.mesh.primitive_torus_add(major_radius=.043, minor_radius=.011, major_segments=24, minor_segments=8,
                                    location=(0,0,0), rotation=(D(90),0,0))
    handle = bpy.context.object
    handle.name = name+'_Handle'
    handle.data.materials.append(ceramic)
    parent_to(handle, root, (.078,0,0))
    return root


def sit_character(rig, cup, start, end):
    bones = rig.pose.bones
    for side in ('L','R'):
        thigh = bones.get('thigh_'+side) or bones.get('upper_leg_'+side)
        shin = bones.get('shin_'+side) or bones.get('lower_leg_'+side)
        if thigh:
            thigh.rotation_mode='XYZ'
            thigh.rotation_euler=(D(-72),0,D(2 if side=='L' else -2))
            thigh.keyframe_insert('rotation_euler',frame=start)
            thigh.keyframe_insert('rotation_euler',frame=end)
        if shin:
            shin.rotation_mode='XYZ'
            shin.rotation_euler=(D(76),0,0)
            shin.keyframe_insert('rotation_euler',frame=start)
            shin.keyframe_insert('rotation_euler',frame=end)
    upper=bones.get('upper_arm_R')
    lower=bones.get('lower_arm_R')
    if upper:
        upper.rotation_mode='XYZ'
        upper.rotation_euler=(D(-24),0,D(10))
        upper.keyframe_insert('rotation_euler',frame=start)
        upper.keyframe_insert('rotation_euler',frame=end)
    if lower:
        lower.rotation_mode='XYZ'
        lower.rotation_euler=(D(-48),0,D(-12))
        lower.keyframe_insert('rotation_euler',frame=start)
        lower.keyframe_insert('rotation_euler',frame=end)
    head=bones.get('head')
    if head:
        head.rotation_mode='XYZ'
        head.rotation_euler=(D(3),D(-2),D(-11))
        head.keyframe_insert('rotation_euler',frame=start)
        head.keyframe_insert('rotation_euler',frame=end)
    for name in ('spine','chest'):
        torso=bones.get(name)
        if torso:
            torso.rotation_mode='XYZ'
            torso.rotation_euler=(D(-7),0,0)
            torso.keyframe_insert('rotation_euler',frame=start)
            torso.keyframe_insert('rotation_euler',frame=end)
    if cup is not None:
        hand=bones.get('hand_R')
        if hand:
            bpy.context.view_layer.update()
            grip=hand.matrix.translation.copy()
            cup.location=(grip.x,grip.y-.05,grip.z+.025)
        base=cup.location.copy()
        cup.keyframe_insert('location',frame=start)
        cup.keyframe_insert('location',frame=end)
        for lift in (start+5, start+48):
            if lift > end-10:
                continue
            for frame, height in ((lift-4,0),(lift,.20),(lift+7,.20),(lift+13,0)):
                if frame < start or frame > end:
                    continue
                if lower:
                    lower.rotation_euler=(D(-48-30*(height>0)),0,D(-12))
                    lower.keyframe_insert('rotation_euler',frame=frame)
                if hand:
                    bpy.context.view_layer.update()
                    grip=hand.matrix.translation.copy()
                    cup.location=(grip.x,grip.y-.05,grip.z+.025)
                else:
                    cup.location=(base.x,base.y,base.z+height)
                cup.keyframe_insert('location',frame=frame)


def add_bone_prop(rig):
    root=bpy.data.objects.new('Barkimedes_Bone_Root',None)
    bpy.context.scene.collection.objects.link(root)
    root.parent=rig
    root.location=(.12,-.42,.07)
    bone_mat=cameo_material('Barkimedes_Bone_Ivory',(.91,.82,.62),.48)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.027,depth=.23,location=(0,0,0),rotation=(0,D(90),0))
    shaft=bpy.context.object
    shaft.name='Barkimedes_Bone_Shaft'; shaft.data.materials.append(bone_mat)
    parent_to(shaft,root,(0,0,0))
    for side in (-1,1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.048,location=(0,0,0))
        end=bpy.context.object
        end.name=f'Barkimedes_Bone_End_{side}'
        end.scale=(1,1,.9); end.data.materials.append(bone_mat)
        parent_to(end,root,(side*.105,0,0))
    return root


def pose_barkimedes(rig, start, end, bark, bone):
    for pb in rig.pose.bones:
        pb.rotation_mode='XYZ'
    body=rig.pose.bones.get('body')
    if body:
        body.rotation_euler=(D(58),0,0)
        body.location=(0,0,-.07)
        for frame in (start,end):
            body.keyframe_insert('rotation_euler',frame=frame)
            body.keyframe_insert('location',frame=frame)
    for name in ('front_leg_L','front_leg_R','leg_front_L','leg_front_R','paw_front_L','paw_front_R'):
        paw=rig.pose.bones.get(name)
        if paw:
            paw.rotation_euler=(D(-24),0,0)
            paw.keyframe_insert('rotation_euler',frame=start)
            paw.keyframe_insert('rotation_euler',frame=end)
    head=rig.pose.bones.get('head')
    head_base_rotation=head.rotation_euler.copy() if head else None
    head_base_location=head.location.copy() if head else None
    ears=[]
    for name in ('ear_L','ear_R','ear_tip_L','ear_tip_R'):
        ear=rig.pose.bones.get(name)
        if ear:
            side=-1 if name.endswith('_L') else 1
            amount=1.5 if 'tip' in name else 1
            ears.append((ear,ear.rotation_euler.copy(),side,amount))
    tail=rig.pose.bones.get('tail')
    tail_base_rotation=tail.rotation_euler.copy() if tail else None
    bone_base=bone.location.copy()
    chew_end=max(start,min(end,bark-2 if bark else end))
    for k,frame in enumerate(range(start,chew_end+1,6)):
        chew=1 if k%2==0 else 0
        if head:
            head.rotation_euler=(head_base_rotation.x+D(-2-8*chew),
                                 head_base_rotation.y+D(1.5*math.sin(frame*.12)),
                                 head_base_rotation.z+D(-2+3*chew))
            head.location=(head_base_location.x,head_base_location.y,
                           head_base_location.z+.045-.025*chew)
            head.keyframe_insert('rotation_euler',frame=frame)
            head.keyframe_insert('location',frame=frame)
            bpy.context.view_layer.update()
            muzzle=head.matrix.translation.copy()
            bone.location=(muzzle.x+.02,muzzle.y-.12,muzzle.z-.07)
        else:
            bone.location=bone_base
        bone.keyframe_insert('location',frame=frame)
    for frame in range(start,chew_end+1,5):
        swing=math.sin((frame-start)*.55)
        for ear,base,side,amount in ears:
            ear.rotation_euler=(base.x+D(2*amount*swing),base.y+D(3*side*swing),
                                base.z+D(5*side*swing))
            ear.keyframe_insert('rotation_euler',frame=frame)
        if tail:
            tail.rotation_euler=(tail_base_rotation.x+D(4*swing),
                                 tail_base_rotation.y+D(3*swing),
                                 tail_base_rotation.z+D(18*swing))
            tail.keyframe_insert('rotation_euler',frame=frame)
    if bark:
        pre_bark=max(start,bark-2)
        hold_frame=min(end,bark+4)
        recovery_frame=bark+9
        for name in ('eye_L','eye_R'):
            eye=rig.pose.bones.get(name)
            if eye:
                eye.scale=(1,1,1); eye.keyframe_insert('scale',frame=start)
                eye.keyframe_insert('scale',frame=pre_bark)
                eye.scale=(1.72,1.72,1.72); eye.keyframe_insert('scale',frame=bark)
                eye.keyframe_insert('scale',frame=hold_frame)
                if recovery_frame<=end:
                    eye.scale=(1,1,1); eye.keyframe_insert('scale',frame=recovery_frame)
                    eye.keyframe_insert('scale',frame=end)
        for name in ('brow_L','brow_R'):
            brow=rig.pose.bones.get(name)
            if brow:
                brow_base=brow.location.copy()
                brow.location=brow_base; brow.keyframe_insert('location',frame=pre_bark)
                brow.location=brow_base.copy(); brow.location.z+=.05
                brow.keyframe_insert('location',frame=bark)
                brow.keyframe_insert('location',frame=hold_frame)
                if recovery_frame<=end:
                    brow.location=brow_base; brow.keyframe_insert('location',frame=recovery_frame)
                    brow.keyframe_insert('location',frame=end)
        bone_pre_bark=bone_base.copy()
        if head:
            head.rotation_euler=(head_base_rotation.x+D(-2),head_base_rotation.y,
                                 head_base_rotation.z+D(-2))
            head.location=(head_base_location.x,head_base_location.y,
                           head_base_location.z+.045)
            head.keyframe_insert('rotation_euler',frame=pre_bark)
            head.keyframe_insert('location',frame=pre_bark)
            bpy.context.view_layer.update()
            muzzle=head.matrix.translation.copy()
            bone_pre_bark=(muzzle.x+.02,muzzle.y-.12,muzzle.z-.07)
            head.rotation_euler=(head_base_rotation.x+D(-32),head_base_rotation.y+D(5),
                                 head_base_rotation.z+D(-8))
            head.location=(head_base_location.x,head_base_location.y-.02,
                           head_base_location.z+.045)
            head.keyframe_insert('rotation_euler',frame=bark)
            head.keyframe_insert('location',frame=bark)
            head.keyframe_insert('rotation_euler',frame=hold_frame)
            head.keyframe_insert('location',frame=hold_frame)
            if recovery_frame<=end:
                head.rotation_euler=(head_base_rotation.x+D(-2),head_base_rotation.y,
                                     head_base_rotation.z+D(-2))
                head.location=(head_base_location.x,head_base_location.y,
                               head_base_location.z+.045)
                head.keyframe_insert('rotation_euler',frame=recovery_frame)
                head.keyframe_insert('location',frame=recovery_frame)
                head.keyframe_insert('rotation_euler',frame=end)
                head.keyframe_insert('location',frame=end)
        if body:
            body.rotation_euler=(D(48),0,0); body.keyframe_insert('rotation_euler',frame=bark)
            if recovery_frame<=end:
                body.rotation_euler=(D(58),0,0); body.keyframe_insert('rotation_euler',frame=recovery_frame)
                body.keyframe_insert('rotation_euler',frame=end)
        bone.location=bone_pre_bark
        bone.keyframe_insert('location',frame=pre_bark)
        bone.location=bone_base
        bone.keyframe_insert('location',frame=bark)
        bone.keyframe_insert('location',frame=hold_frame)
        if recovery_frame<=end:
            bone.keyframe_insert('location',frame=recovery_frame)
            bone.keyframe_insert('location',frame=end)


def room_height(x, y, ceiling):
    scene = bpy.context.scene
    hit, p, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), (x,y,ceiling), (0,0,-1))
    assert hit, ('missing room support', x,y)
    return p.z


def room_vertices(collection):
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.data.collections[collection].all_objects:
        if obj.type == 'MESH' and not obj.hide_render:
            ev = obj.evaluated_get(dg)
            matrix = ev.matrix_world.copy()
            for v in ev.data.vertices:
                yield matrix @ v.co


def fit_sitter(rig, name, seat, floor, n):
    scene = bpy.context.scene
    # Fit the mesh beneath the pelvis to the cushion while keeping soles planted.
    best = None
    for angle in range(66, 107, 2):
        for side in ('L','R'):
            bones = rig.pose.bones
            for pb, deg in ((bones.get('thigh_'+side) or bones.get('upper_leg_'+side), -angle),
                            (bones.get('shin_'+side) or bones.get('lower_leg_'+side), angle+4)):
                pb.rotation_euler.x = D(deg)
                for f in (1,n):
                    pb.keyframe_insert('rotation_euler', index=0, frame=f)
        scene.frame_set(1)
        points = list(room_vertices(name))
        low = min(p.z for p in points)
        hip = min(p.z for p in points if p.y >= 1.21 and abs(p.x-rig.location.x)<.19)
        candidate = (abs((hip-low)-(seat-floor)),angle, floor+.002-low)
        if best is None or candidate < best:
            best = candidate
    error, angle, dz = best
    for side in ('L','R'):
        thigh = bones.get('thigh_'+side) or bones.get('upper_leg_'+side)
        shin = bones.get('shin_'+side) or bones.get('lower_leg_'+side)
        for pb, deg in ((thigh,-angle),(shin,angle+4)):
            pb.rotation_euler.x = D(deg)
            for f in (1,n):
                pb.keyframe_insert('rotation_euler', index=0, frame=f)
    rig.location.z += dz
    rig['floor_z'] = floor
    rig['seat_z'] = seat
    print('[seat]', name, seat, floor, angle, error, flush=True)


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
    # Probe the bare set before adding cast or props.
    supports = [(room_height(x,1.39,.80), max(room_height(x+d,.90,.16) for d in (-.13,0,.13)))
                for x in (-.50,.58)]
    rug = max(room_height(-.12,y,.15) for y in (-.72,-.42,-.22,.05))
    col_benny=ref._append_collection(ref.BENNY_BLEND,'Benny')
    col_lorenza=ref._append_collection(ref.LORENZA_BLEND,'Lorenza')
    col_bark=ref._append_collection(ref.BARK_BLEND,'barkimedes')
    stand_col=bpy.data.collections.new('Cameo_Cage_Stand'); scene.collection.children.link(stand_col)
    stand=ref._build_cage_stand(stand_col, loc=(.38,-.42,0), rot_z_deg=-22)
    root=bpy.data.objects.new('Cage_On_Stand_Root',None)
    root.location=(0,0,.735); root.scale=(.21,.21,.21); stand_col.objects.link(root); root.parent=stand
    for cn in ['Cage_Bars','Cage_Base','Cage_Bedding','Cage_Door','Cage_FoodBowl','Cage_WaterBottle','Cage_Wheel','Hamedes']:
        for o in ref._append_collection(ref.MASTER_BLEND,cn).objects:
            if o.parent is None: o.parent=root
            for m in list(o.modifiers):
                if m.type=='SOFT_BODY': m.show_viewport=m.show_render=False
    ref.add_front_cage_bars(root)
    assert bpy.data.objects.get('Cage_FrontBars') is not None
    benny=bpy.data.objects['Benny_Rig']; lorenza=bpy.data.objects['Lorenza_Rig']; bark_rig=bpy.data.objects['barkimedes_rig']; hamedes=bpy.data.objects['Hamedes_Rig']
    benny.location=(-.50,1.39,0); benny.rotation_euler=(0,0,D(16))
    lorenza.location=(.58,1.39,0); lorenza.rotation_euler=(0,0,D(-10))
    bark_rig.location=(-.12,-.22,0); bark_rig.rotation_euler=(0,0,D(-8))
    for rig in (benny,lorenza,bark_rig,hamedes):
        for pb in rig.pose.bones: pb.rotation_mode='XYZ'
    benny_cup=add_coffee_mug('Benny_Coffee',benny,(-.24,-.18,.82))
    lorenza_cup=add_coffee_mug('Lorenza_Coffee',lorenza,(-.24,-.18,.82))
    sit_character(benny,benny_cup,1,n)
    sit_character(lorenza,lorenza_cup,1,n)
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
        ls.move_mouth_animation_to_live(body)
    bone=add_bone_prop(bark_rig)
    pose_barkimedes(bark_rig,1,n,bark,bone)
    fit_sitter(benny,'Benny',*supports[0],n)
    fit_sitter(lorenza,'Lorenza',*supports[1],n)
    bark_rig['floor_z'] = rug
    # Measure each animated pose before inserting any root keys.
    heights = []
    for f in range(1,n+1):
        scene.frame_set(f)
        heights.append(rug+.002-min(p.z for p in room_vertices('barkimedes')))
    for f,z in enumerate(heights,1):
        bark_rig.location.z = z
        bark_rig.keyframe_insert('location',index=2,frame=f)
    scene.frame_set(1)
    # Bright, even living-room lighting.
    def area(name,loc,target,energy,size,color):
        data=bpy.data.lights.new(name,'AREA'); data.energy=energy; data.size=size; data.color=color
        obj=bpy.data.objects.new(name,data); obj.location=loc; scene.collection.objects.link(obj); ref._look_at(obj,target)
    area('LR_Key',(-1.4,-2.1,2.45),(.05,.35,.95),260,1.6,(1,.95,.88))
    area('LR_Fill',(1.8,-1.9,1.95),(.05,.35,.90),150,2,(.88,.93,1))
    area('LR_Rim',(.2,1.75,2.55),(.05,.35,1.05),130,1.5,(1,.96,.9))
    cam_data=bpy.data.cameras.new('Cam_LivingRoom_Cameo'); cam=bpy.data.objects.new('Cam_LivingRoom_Cameo',cam_data)
    scene.collection.objects.link(cam); scene.camera=cam
    wide=((1.68,-3.65,1.26),(.34,.30,.90),27)
    benny_shot=((- .35,-.98,1.28),(-.50,1.39,1.00),36)
    bark_shot=((-.42,-1.80,.28),(-.12,-.58,.36),42)
    set_camera(cam,1,*wide)
    if b['i']==0:
        set_camera(cam,6,*wide); set_camera(cam,22,*benny_shot); set_camera(cam,n,*benny_shot)
        cc.punch_zoom(cam,frame=24,duration=8,zoom_factor=1.10,hold=max(8,n-36))
    elif b['i']==6:
        if bark:
            set_camera(cam,max(1,bark-24),*bark_shot); set_camera(cam,n,*bark_shot)
            cc.punch_zoom(cam,frame=max(2,bark-4),duration=8,zoom_factor=1.10,hold=max(8,n-bark))
    elif b['i']==12:
        set_camera(cam,7,*wide); set_camera(cam,21,*benny_shot); set_camera(cam,max(22,(bark or n)-13),*benny_shot)
        cc.punch_zoom(cam,frame=23,duration=8,zoom_factor=1.10,hold=max(8,(bark or n)-35))
        if bark: set_camera(cam,bark-2,*bark_shot); set_camera(cam,n,*bark_shot)
    path=scenes/f'{clip["id"]}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return path


def main():
    global work, scenes
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if not args:
        raise SystemExit('usage: blender -b --python build_scenes.py -- WORK [CLIP_ID]')
    work = Path(args[0]).resolve()
    only = args[1] if len(args) > 1 else None
    scenes = work/'scenes'
    scenes.mkdir(exist_ok=True)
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


if __name__ == '__main__':
    main()
