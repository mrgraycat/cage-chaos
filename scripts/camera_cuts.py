"""
camera_cuts.py - multi-angle fast-cut camera rig, punch-in zooms and impact shakes for Cage Chaos.

The master template templates/cage_chaos_master.blend contains 6 named cameras (1080x1920, 9:16),
all placed in front of the cage (camera side, -Y) so cage bars never block Hamedes:
    Cam_Wide      full-cage establishing shot (same framing as the original Cage_Camera)
    Cam_Medium    waist-up energetic talking shot
    Cam_CloseUp   tight dramatic face shot for Butcher Glares and punchlines
    Cam_LowAngle  low angle looking slightly up at Hamedes (heroic / unhinged)
    Cam_Wheel     three-quarter angle toward the hamster wheel on the left
    Cam_Bottle    three-quarter angle toward the water bottle / food bowl on the right

Usage:
    import sys; sys.path.insert(0, "/path/to/cage-chaos/scripts")
    import camera_cuts as C
    C.ensure_cameras(bpy.context.scene)                 # adds any missing camera (idempotent)
    C.cut_to_camera(scene, "Cam_Wide", 1)
    C.cut_to_camera(scene, "Cam_Medium", 70)
    C.punch_zoom(bpy.data.objects["Cam_Medium"], 84, duration=6, zoom_factor=1.22)
    C.camera_shake(bpy.data.objects["Cam_CloseUp"], 150, duration=8, strength=0.015)
    C.plan_fast_cuts(scene, 1, 1860, cameras=["Cam_Wide", "Cam_Medium", "Cam_CloseUp", ...])

Hard cuts use timeline camera markers (marker.camera), so the cut happens exactly on the marker
frame. Cut every 2-3.5 s (60-105 frames at 30 fps) to keep it fast paced.
"""
import math
import random

import bpy
from mathutils import Vector

CAMERA_SPECS = {
    # name: (location, look-at target, lens mm) -- kept in sync with templates/cage_chaos_master.blend
    "Cam_Wide":     ((0.00, -7.60, 0.90), (0.00, 0.00, 1.22), 45.0),
    "Cam_Medium":   ((0.05, -4.60, 1.00), (0.00, -0.10, 0.78), 55.0),
    "Cam_CloseUp":  ((0.00, -4.70, 1.04), (0.00, -0.30, 0.84), 70.0),
    "Cam_LowAngle": ((0.35, -5.60, 0.12), (0.00, -0.10, 1.05), 46.0),
    "Cam_Wheel":    ((-2.70, -5.20, 1.25), (-0.45, 0.10, 0.72), 46.0),
    "Cam_Bottle":   ((2.90, -5.00, 1.35), (0.55, 0.25, 0.80), 44.0),
}
CAMERA_ORDER = ["Cam_Wide", "Cam_Medium", "Cam_CloseUp", "Cam_LowAngle", "Cam_Wheel", "Cam_Bottle"]
COLLECTION = "Cage_Cameras"


def _look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def ensure_cameras(scene=None, collection=COLLECTION):
    """Create any missing named camera from CAMERA_SPECS. Existing cameras are left untouched."""
    scene = scene or bpy.context.scene
    coll = bpy.data.collections.get(collection)
    if coll is None:
        coll = bpy.data.collections.new(collection)
        scene.collection.children.link(coll)
    created = []
    for name in CAMERA_ORDER:
        if bpy.data.objects.get(name) is not None:
            continue
        loc, target, lens = CAMERA_SPECS[name]
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.sensor_fit = 'VERTICAL'
        cd.clip_start = 0.05
        cam = bpy.data.objects.new(name, cd)
        coll.objects.link(cam)
        cam.location = loc
        _look_at(cam, target)
        cam["cage_chaos_camera"] = True
        created.append(name)
    return created


def _marker_at(scene, frame):
    for m in scene.timeline_markers:
        if m.frame == frame:
            return m
    return None


def cut_to_camera(scene, cam_name, frame):
    """Hard cut to camera cam_name starting on 'frame' (timeline camera marker)."""
    scene = scene or bpy.context.scene
    cam = bpy.data.objects.get(cam_name)
    if cam is None or cam.type != 'CAMERA':
        ensure_cameras(scene)
        cam = bpy.data.objects[cam_name]
    frame = int(frame)
    m = _marker_at(scene, frame)
    if m is None:
        m = scene.timeline_markers.new(f"CUT_{cam_name}", frame=frame)
    else:
        m.name = f"CUT_{cam_name}"
    m.camera = cam
    # the first cut also sets the scene camera so playback starts on it
    first = min((mk.frame for mk in scene.timeline_markers if mk.camera), default=frame)
    if frame <= first:
        scene.camera = cam
    return m


def _cam_data(cam_obj):
    return cam_obj.data if hasattr(cam_obj, "data") and cam_obj.type == 'CAMERA' else cam_obj


def punch_zoom(cam_obj, frame, duration=6, zoom_factor=1.22, hold=None, ease_out=True):
    """Snappy punch-in zoom on a punchline: focal length jumps up over ~2 frames, holds, then
    eases back. Keyframes the camera's lens. If the same camera is used by several cuts, the
    zoom returns to its base lens so later cuts start clean."""
    cd = _cam_data(cam_obj)
    frame = int(frame)
    base = cd.lens
    # if a previous zoom left keys, use the lens value before this zoom as base
    cd.lens = base
    attack = 2
    hold = hold if hold is not None else max(1, duration - 4)
    cd.keyframe_insert("lens", frame=frame - 1)
    cd.lens = base * zoom_factor
    cd.keyframe_insert("lens", frame=frame + attack)
    cd.keyframe_insert("lens", frame=frame + attack + hold)
    if ease_out:
        cd.lens = base
        cd.keyframe_insert("lens", frame=frame + duration + 2)
    return base * zoom_factor


def camera_shake(cam_obj, start_frame, duration=8, strength=0.015, seed=3, rot_strength=0.004):
    """Quick micro-shake on big impacts / slams: decaying random offsets on camera location
    (and a tiny roll), returning exactly to the original transform."""
    start_frame = int(start_frame)
    rng = random.Random(seed + start_frame)
    base_loc = cam_obj.location.copy()
    base_rot = cam_obj.rotation_euler.copy()
    cam_obj.keyframe_insert("location", frame=start_frame - 1)
    cam_obj.keyframe_insert("rotation_euler", frame=start_frame - 1)
    for i in range(duration):
        decay = 1.0 - i / float(duration)
        sgn = 1 if i % 2 == 0 else -1
        cam_obj.location = base_loc + Vector((
            sgn * strength * decay * rng.uniform(0.6, 1.0),
            rng.uniform(-0.3, 0.3) * strength * decay,
            -sgn * strength * decay * rng.uniform(0.5, 1.0)))
        cam_obj.rotation_euler = (base_rot.x, base_rot.y + sgn * rot_strength * decay, base_rot.z)
        cam_obj.keyframe_insert("location", frame=start_frame + i)
        cam_obj.keyframe_insert("rotation_euler", frame=start_frame + i)
    cam_obj.location = base_loc
    cam_obj.rotation_euler = base_rot
    cam_obj.keyframe_insert("location", frame=start_frame + duration)
    cam_obj.keyframe_insert("rotation_euler", frame=start_frame + duration)


def plan_fast_cuts(scene, start_frame, end_frame, cameras=None, min_s=2.0, max_s=3.5, fps=30, seed=11):
    """Lay down hard cuts every 2-3.5 s across [start_frame, end_frame], cycling through cameras
    without repeating the same camera twice in a row. Returns [(frame, camera_name)]."""
    scene = scene or bpy.context.scene
    cams = list(cameras or CAMERA_ORDER)
    rng = random.Random(seed)
    cuts = []
    f = int(start_frame)
    prev = None
    i = 0
    while f <= end_frame:
        choices = [c for c in cams if c != prev] or cams
        cam = choices[i % len(choices)] if len(choices) > 1 else choices[0]
        if rng.random() < 0.5 and len(choices) > 1:
            cam = rng.choice(choices)
        cut_to_camera(scene, cam, f)
        cuts.append((f, cam))
        prev = cam
        i += 1
        f += int(round(rng.uniform(min_s, max_s) * fps))
    return cuts


def active_camera_at(scene, frame):
    """Which camera is active on 'frame' given the timeline markers."""
    best = None
    for m in sorted(scene.timeline_markers, key=lambda m: m.frame):
        if m.camera and m.frame <= frame:
            best = m.camera
    return best or scene.camera
