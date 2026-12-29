#!/usr/bin/env python3
"""
render_ref_showcase.py — Clean, modular 2-pass reference renderer for the
Cage Chaos All-Cast Showcase (1080x1920, 30 fps, EEVEE Next).

Pass A (Cage Shots — Beats 1, 2, 4):
  Opens templates/cage_chaos_master.blend, applies softbody_reactions.py,
  camera_cuts.py, and lipsync.py (BEFORE baking Soft Body!), bakes Soft Body,
  and renders Beats 1, 2, and 4 to /workspace/cc_ref10_frames/.

Pass B (Far-Out Living Room Cameo — Beat 3):
  Builds a clean human-scale living-room scene from living_room.blend (read-only),
  appends Benny, Lorenza, Barkimedes (untouched), and a scaled-down copy of
  Hamedes's cage sitting on a cute wooden stand, with front cage bars added so
  the zoomed-out cage is fully barred on all 4 sides (Ben's rule), animates Benny's WAV lip-sync,
  Lorenza's quiet smile/head-tilt, and Barkimedes's big-eye bark reaction,
  and renders Beat 3 to /workspace/cc_ref10_frames/.

Usage:
  blender -b --python episodes/ref_10s_showcase/render_ref_showcase.py -- [--preview-only]
"""
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root, wherever the repo is cloned
SCRIPTS_DIR = os.path.join(REPO, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

EP_DIR = os.path.join(REPO, "episodes", "ref_10s_showcase")
TIMELINE_PATH = os.path.join(EP_DIR, "timeline.json")
FRAMES_DIR = "/workspace/cc_ref10_frames"
PREVIEW_DIR = "/workspace/cc_ref10_frames/preview_check"

MASTER_BLEND = os.path.join(REPO, "templates", "cage_chaos_master.blend")
BENNY_BLEND = os.path.join(REPO, "rigs", "benny.blend")
LORENZA_BLEND = os.path.join(REPO, "rigs", "lorenza.blend")
BARK_BLEND = os.path.join(REPO, "rigs", "barkimedes.blend")
LIVING_ROOM_BLEND = os.path.join(REPO, "sets", "living_room.blend")  # vendored into this repo (was /workspace/barkimedes-3d/sets/living_room.blend)

D = math.radians


def configure_render(scene, width=1080, height=1920, fps=30, samples=20):
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = samples
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False
    if hasattr(scene.eevee, "use_shadow_jitter_viewport"):
        scene.eevee.use_shadow_jitter_viewport = False
    if hasattr(scene.eevee, "shadow_resolution_scale"):
        scene.eevee.shadow_resolution_scale = 0.5
    if hasattr(scene.eevee, "shadow_step_count"):
        scene.eevee.shadow_step_count = 3
    if hasattr(scene.eevee, "shadow_ray_count"):
        scene.eevee.shadow_ray_count = 1
    if hasattr(scene.eevee, "use_volumetric_shadows"):
        scene.eevee.use_volumetric_shadows = False
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.05


def render_frame_list(scene, frames, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for f in frames:
        scene.frame_set(int(f))
        # Ensure active camera follows timeline markers
        if scene.timeline_markers:
            best = None
            for m in scene.timeline_markers:
                if m.camera is not None and m.frame <= f:
                    if best is None or m.frame >= best.frame:
                        best = m
            if best is not None:
                scene.camera = best.camera
        scene.render.filepath = os.path.join(out_dir, f"frame_{int(f):04d}.png")
        bpy.ops.render.render(write_still=True)


def run_pass_a_cage(tl, preview_only=False):
    import camera_cuts as cc
    import lipsync as ls
    import softbody_reactions as sb

    bpy.ops.wm.open_mainfile(filepath=MASTER_BLEND)
    scene = bpy.context.scene
    configure_render(scene, samples=6)

    total_frames = int(tl["total_frames"])
    scene.frame_start = 1
    scene.frame_end = total_frames

    arm = sb.get_rig()
    body = sb.get_body()
    wheel_pivot = bpy.data.objects.get("Wheel_Spin_Pivot")

    # Ensure all 6 master cameras exist
    cc.ensure_cameras(scene)
    cams = {o.name: o for o in bpy.data.objects if o.type == "CAMERA"}
    scene.timeline_markers.clear()

    b1 = tl["beats"]["beat1"]
    b2 = tl["beats"]["beat2"]
    b4 = tl["beats"]["beat4"]

    # ------------------------------------------------------------------
    # 1. KEYFRAME BODY ACTING & CHAOS PRESETS (before lip-sync & bake!)
    # ------------------------------------------------------------------
    sb.motion_rest(arm, 1)

    # Beat 1: escape_fail_bars -> bounce back -> talk_gestures + Butcher glare
    settled_b1 = sb.escape_fail_bars(arm, body, start_frame=2, side="back", height=1.02, expression="chaotic")
    sb.key_expression_hold("glare", max(settled_b1 + 2, 76), arm, body)
    sb.talk_gestures(arm, max(settled_b1 + 4, 78), b1["end_frame"] - 2, energy=1.05, step=5, seed=11)

    # Beat 2: wheel_sprint_exhausted -> wipeout squish -> shocked eyes -> glare
    w_start = b2["start_frame"]
    w_run_end = min(b2["cut_to_low_frame"] - 2, w_start + 52)
    settled_b2 = sb.wheel_sprint_exhausted(
        arm, wheel_pivot=wheel_pivot, start_frame=w_start, end_frame=w_run_end, turns=6, expression="chaotic"
    )
    if settled_b2 < b2["end_frame"] - 6:
        sb.talk_gestures(arm, settled_b2 + 1, b2["end_frame"] - 2, energy=1.0, step=5, seed=23)

    # Keep Hamedes resting cleanly during Beat 3 frames (not rendered in Pass A,
    # but keeps Soft Body sim calm heading into Beat 4)
    sb.motion_rest(arm, b2["end_frame"] + 6)
    sb.motion_rest(arm, b4["start_frame"] - 2)

    # Beat 4: munch_nuts_stuffed -> snap to deadpan Butcher glare at camera
    munch_end = min(b4["cut_to_closeup_frame"] + 10, b4["start_frame"] + 34)
    settled_b4 = sb.munch_nuts_stuffed(arm, body, start_frame=b4["start_frame"], end_frame=munch_end, expression="neutral")
    sb.key_expression_hold("glare", max(settled_b4, b4["cut_to_closeup_frame"] + 2), arm, body)
    if settled_b4 < b4["end_frame"] - 4:
        sb.talk_gestures(arm, settled_b4 + 1, b4["end_frame"] - 2, energy=1.1, step=5, seed=37)

    # ------------------------------------------------------------------
    # 2. KEYFRAME WAV-DRIVEN LIP-SYNC + EYE/BROW POPS (before Soft Body bake!)
    # ------------------------------------------------------------------
    for label, beat in [("beat1", b1), ("beat2", b2), ("beat4", b4)]:
        res = ls.apply_wav_lipsync(
            body, arm, beat["voice_path"], start_frame=beat["voice_start_frame"],
            fps=30, intensity=1.15, head_nod_deg=4.5, cheek_bounce=1.0, eyes="auto",
        )
        print(f"[Pass A lipsync] {label}: frames {beat['voice_start_frame']}..{res['end_frame']}", flush=True)

    # ------------------------------------------------------------------
    # 3. FAST CAMERA CUTS, PUNCH-ZOOMS & IMPACT SHAKES
    # ------------------------------------------------------------------
    # Beat 1: start on Cam_Medium for bar climb/fail, hard cut to Cam_CloseUp + punch-zoom for glare
    b1_cut = max(72, min(92, settled_b1 + 2))
    cc.cut_to_camera(scene, "Cam_Medium", 1)
    cc.camera_shake(cams["Cam_Medium"], start_frame=max(10, settled_b1 - 14), duration=8, strength=0.020, seed=5)
    cc.cut_to_camera(scene, "Cam_CloseUp", b1_cut)
    cc.punch_zoom(cams["Cam_CloseUp"], frame=b1_cut + 6, duration=6, zoom_factor=1.06, hold=b1["end_frame"] - (b1_cut + 12))

    # Beat 2: Cam_Wheel -> hard cut to Cam_LowAngle + impact shake on wipeout
    cc.cut_to_camera(scene, "Cam_Wheel", b2["start_frame"])
    cc.cut_to_camera(scene, "Cam_LowAngle", b2["cut_to_low_frame"])
    cc.camera_shake(cams["Cam_LowAngle"], start_frame=b2["cut_to_low_frame"] + 2, duration=10, strength=0.022, seed=9)

    # Beat 4: Cam_Bottle while munching -> hard cut to Cam_CloseUp once back at center
    b4_cu = max(b4["cut_to_closeup_frame"], settled_b4 - 2)
    cc.cut_to_camera(scene, "Cam_Bottle", b4["start_frame"])
    cc.cut_to_camera(scene, "Cam_CloseUp", b4_cu)
    cc.punch_zoom(cams["Cam_CloseUp"], frame=b4_cu + 4, duration=6, zoom_factor=1.07, hold=b4["end_frame"] - (b4_cu + 10))

    # ------------------------------------------------------------------
    # 4. CONFIGURE & BAKE SOFT BODY (ALWAYS LAST!)
    # ------------------------------------------------------------------
    sb.configure_softbody(body, frame_start=1, frame_end=total_frames)
    sb.bake_softbody(body, frame_start=1, frame_end=total_frames)
    print(f"[Pass A] Soft Body baked for frames 1..{total_frames}", flush=True)
    baked_path = os.path.join(FRAMES_DIR, "pass_a_baked.blend")
    os.makedirs(FRAMES_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=baked_path)
    print(f"[Pass A] Saved baked blend -> {baked_path}", flush=True)

    if preview_only:
        preview_frames = [
            b1_cut + 38,                       # Beat 1 close-up mouth open + Butcher glare
            b2["start_frame"] + 22,            # Beat 2 wheel sprint
            b2["cut_to_low_frame"] + 12,       # Beat 2 low-angle wipeout / shocked eyes
            b4["cut_to_closeup_frame"] + 26,   # Beat 4 nut-stuffed / close-up glare
        ]
        render_frame_list(scene, preview_frames, PREVIEW_DIR)
        print("[Pass A] Preview frames rendered:", preview_frames, flush=True)
    else:
        frames = (
            list(range(b1["start_frame"], b1["end_frame"] + 1))
            + list(range(b2["start_frame"], b2["end_frame"] + 1))
            + list(range(b4["start_frame"], b4["end_frame"] + 1))
        )
        print(f"[Pass A] Rendering {len(frames)} cage frames...", flush=True)
        render_frame_list(scene, frames, FRAMES_DIR)


# ----------------------------------------------------------------------
# PASS B: LIVING ROOM CAMEO (ALL 4 CHARACTERS!)
# ----------------------------------------------------------------------
def _append_collection(blend_path, col_name):
    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        if col_name not in data_from.collections:
            raise ValueError(f"Collection {col_name!r} not in {blend_path}: {data_from.collections}")
        data_to.collections = [col_name]
    col = data_to.collections[0]
    bpy.context.scene.collection.children.link(col)
    return col


def _make_wood_mat(name, color, roughness=0.72):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def _build_cage_stand(parent_col, loc=(0.62, -0.32, 0.0), rot_z_deg=-24.0):
    """Build a cute faceted low-poly warm-oak hamster cage stand (top at Z=0.72m)."""
    root = bpy.data.objects.new("Cage_Stand_Root", None)
    root.location = loc
    root.rotation_euler = (0.0, 0.0, D(rot_z_deg))
    parent_col.objects.link(root)

    wood_main = _make_wood_mat("Stand_Wood_Main", (0.52, 0.31, 0.16), roughness=0.70)
    wood_trim = _make_wood_mat("Stand_Wood_Trim", (0.38, 0.21, 0.10), roughness=0.75)

    def add_box(name, size, pos, mat, rot=(0, 0, 0)):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = False
        obj = bpy.data.objects.new(name, mesh)
        obj.location = pos
        obj.rotation_euler = rot
        obj.data.materials.append(mat)
        parent_col.objects.link(obj)
        obj.parent = root
        return obj

    # Tabletop (0.72m x 0.56m x 0.04m, top surface at Z=0.72m)
    add_box("Stand_Top", (0.74, 0.58, 0.045), (0.0, 0.0, 0.6975), wood_main)
    # Lower storage shelf at Z=0.22m
    add_box("Stand_Shelf", (0.62, 0.46, 0.03), (0.0, 0.0, 0.22), wood_trim)
    # 4 cute slightly splayed wooden legs
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_box(
                f"Stand_Leg_{sx}_{sy}",
                (0.052, 0.052, 0.69),
                (sx * 0.28, sy * 0.21, 0.34),
                wood_trim,
                rot=(sy * D(3.5), -sx * D(3.5), 0.0),
            )
    return root


def _look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _apply_benny_wav_lipsync(benny_mouth, benny_arm, wav_path, start_frame, fps=30):
    import lipsync as ls
    an = ls.analyze_wav(wav_path, fps=fps, silence_db=-34.0)
    sk = benny_mouth.data.shape_keys
    if sk is None:
        return
    keys = ["smirk", "talk_open", "talk_wide", "talk_o"]
    for k in keys:
        if k in sk.key_blocks:
            sk.key_blocks[k].value = 0.55 if k == "smirk" else 0.0
            sk.key_blocks[k].keyframe_insert("value", frame=start_frame - 1)

    head = benny_arm.pose.bones.get("head")
    if head:
        head.rotation_mode = "XYZ"
    base_head = tuple(head.rotation_euler) if head else (0, 0, 0)

    n = len(an["rms"])
    for i in range(n):
        f = start_frame + i
        loud = float(an["loud"][i])
        voiced = loud > 0.14
        open_v = min(.38, loud * .42) if voiced else 0.0
        wide_v = min(.16, loud * .18) if voiced else 0.0
        o_v = min(.10, loud * .12) if voiced and i % 4 == 3 else 0.0
        smirk_v = .10 + .12 * open_v

        vals = {"smirk": smirk_v, "talk_open": open_v, "talk_wide": wide_v, "talk_o": o_v}
        for k, v in vals.items():
            if k == 'talk_open' and k not in sk.key_blocks:
                k = 'Mouth_Open'
            if k == 'talk_wide' and k not in sk.key_blocks:
                k = 'Smile'
            if k in sk.key_blocks:
                sk.key_blocks[k].value = v
                sk.key_blocks[k].keyframe_insert("value", frame=f)

        if head:
            nod = D(3.8) * loud
            head.rotation_euler = (base_head[0] + nod, base_head[1], base_head[2])
            head.keyframe_insert("rotation_euler", frame=f)

    end_f = start_frame + n
    for k in keys:
        if k in sk.key_blocks:
            sk.key_blocks[k].value = 0.65 if k == "smirk" else 0.0
            sk.key_blocks[k].keyframe_insert("value", frame=end_f + 2)


def run_pass_b_living_room(tl, preview_only=False):
    b3 = tl["beats"]["beat3"]
    f_start = int(b3["start_frame"])
    f_end = int(b3["end_frame"])
    f_voice = int(b3["voice_start_frame"])
    f_bark = int(b3["bark_frame"])

    # Fresh clean scene for human-scale living room
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_render(scene, samples=6)
    scene.frame_start = f_start
    scene.frame_end = f_end

    # Soft warm world background
    world = bpy.data.worlds.new("LivingRoom_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.32, 0.30, 0.28, 1.0)
        bg.inputs["Strength"].default_value = 0.45

    # 1. Append living_room set (read-only!)
    _append_collection(LIVING_ROOM_BLEND, "living_room")

    # 2. Append Benny, Lorenza, and Barkimedes (untouched!)
    col_benny = _append_collection(BENNY_BLEND, "Benny")
    col_lorenza = _append_collection(LORENZA_BLEND, "Lorenza")
    col_bark = _append_collection(BARK_BLEND, "barkimedes")

    # 3. Build cute wooden stand + append scaled-down Hamedes cage on top
    stand_col = bpy.data.collections.new("Cameo_Cage_Stand")
    scene.collection.children.link(stand_col)
    stand_root = _build_cage_stand(stand_col, loc=(0.76, -0.42, 0.0), rot_z_deg=-22.0)

    cage_root = bpy.data.objects.new("Cage_On_Stand_Root", None)
    # Place cage right on top of the 0.72m wooden tabletop
    cage_root.location = (0.0, 0.0, 0.735)
    cage_root.scale = (0.19, 0.19, 0.19)
    stand_col.objects.link(cage_root)
    cage_root.parent = stand_root

    cage_cols = [
        "Cage_Bars", "Cage_Base", "Cage_Bedding", "Cage_Door",
        "Cage_FoodBowl", "Cage_WaterBottle", "Cage_Wheel", "Hamedes",
    ]
    for cn in cage_cols:
        col = _append_collection(MASTER_BLEND, cn)
        for o in col.objects:
            if o.parent is None:
                o.parent = cage_root
            # Disable Soft Body in far-out cameo so Hamedes stays crisp at 0.205x scale
            for m in list(o.modifiers):
                if m.type == "SOFT_BODY":
                    m.show_viewport = False
                    m.show_render = False

    # Zoomed-out cameo: cage must be fully barred on all 4 sides (front bars visible).
    add_front_cage_bars(cage_root)

    # Position Benny, Lorenza, and Barkimedes
    benny_arm = bpy.data.objects["Benny_Rig"]
    benny_arm.location = (-0.50, 0.58, 0.0)
    benny_arm.rotation_euler = (0.0, 0.0, D(16.0))

    lorenza_arm = bpy.data.objects["Lorenza_Rig"]
    lorenza_arm.location = (0.08, 0.66, 0.0)
    lorenza_arm.rotation_euler = (0.0, 0.0, D(-10.0))

    bark_arm = bpy.data.objects["barkimedes_rig"]
    bark_arm.location = (-0.12, -0.22, 0.0)
    bark_arm.rotation_euler = (0.0, 0.0, D(-8.0))

    # ------------------------------------------------------------------
    # ANIMATE BENNY (glancing toward cage + amused smirk + WAV lip-sync)
    # ------------------------------------------------------------------
    for pb in benny_arm.pose.bones:
        pb.rotation_mode = "XYZ"
    if "head" in benny_arm.pose.bones:
        # Glance toward the cage on the right-front
        benny_arm.pose.bones["head"].rotation_euler = (D(4.0), D(-2.0), D(-14.0))
        benny_arm.pose.bones["head"].keyframe_insert("rotation_euler", frame=f_start)
    if "upper_arm_R" in benny_arm.pose.bones:
        # Relaxed casual gesture arm
        benny_arm.pose.bones["upper_arm_R"].rotation_euler = (D(-12.0), 0.0, D(12.0))
        benny_arm.pose.bones["upper_arm_R"].keyframe_insert("rotation_euler", frame=f_start)
    if "lower_arm_R" in benny_arm.pose.bones:
        benny_arm.pose.bones["lower_arm_R"].rotation_euler = (D(-28.0), 0.0, D(-10.0))
        benny_arm.pose.bones["lower_arm_R"].keyframe_insert("rotation_euler", frame=f_start)
        benny_arm.pose.bones["lower_arm_R"].rotation_euler = (D(-42.0), 0.0, D(-14.0))
        benny_arm.pose.bones["lower_arm_R"].keyframe_insert("rotation_euler", frame=f_voice + 25)
        benny_arm.pose.bones["lower_arm_R"].rotation_euler = (D(-24.0), 0.0, D(-8.0))
        benny_arm.pose.bones["lower_arm_R"].keyframe_insert("rotation_euler", frame=f_end)

    benny_mouth = next((o for o in col_benny.objects if o.type == "MESH" and o.data.shape_keys), None)
    if benny_mouth:
        _apply_benny_wav_lipsync(benny_mouth, benny_arm, b3["voice_path"], start_frame=f_voice, fps=30)

    # ------------------------------------------------------------------
    # ANIMATE LORENZA (completely silent, cute smile + gentle head tilt)
    # ------------------------------------------------------------------
    for pb in lorenza_arm.pose.bones:
        pb.rotation_mode = "XYZ"
    lorenza_mouth = next((o for o in col_lorenza.objects if o.type == "MESH" and o.data.shape_keys), None)
    if lorenza_mouth and lorenza_mouth.data.shape_keys:
        sk = lorenza_mouth.data.shape_keys
        if "smile_big" in sk.key_blocks:
            sk.key_blocks["smile_big"].value = 0.72
            sk.key_blocks["smile_big"].keyframe_insert("value", frame=f_start)
            sk.key_blocks["smile_big"].value = 0.85
            sk.key_blocks["smile_big"].keyframe_insert("value", frame=f_bark)
    if "head" in lorenza_arm.pose.bones:
        h = lorenza_arm.pose.bones["head"]
        h.rotation_euler = (D(2.0), D(6.0), D(-8.0))
        h.keyframe_insert("rotation_euler", frame=f_start)
        h.rotation_euler = (D(4.0), D(11.0), D(-14.0))
        h.keyframe_insert("rotation_euler", frame=(f_start + f_end) // 2)
        h.rotation_euler = (D(1.0), D(8.0), D(-10.0))
        h.keyframe_insert("rotation_euler", frame=f_end)

    # ------------------------------------------------------------------
    # ANIMATE BARKIMEDES (sits cute, NO talking, huge shocked cartoon eyes on bark!)
    # ------------------------------------------------------------------
    for pb in bark_arm.pose.bones:
        pb.rotation_mode = "XYZ"
    # Cute idle tail wag before bark
    if "tail" in bark_arm.pose.bones:
        tail = bark_arm.pose.bones["tail"]
        for k, ff in enumerate(range(f_start, f_end + 1, 5)):
            tail.rotation_euler = (0.0, 0.0, D(18.0 if k % 2 == 0 else -18.0))
            tail.keyframe_insert("rotation_euler", frame=ff)

    # Normal cute eyes before bark -> HUGE shocked cartoon eyes right at f_bark!
    for bn in ("eye_L", "eye_R"):
        pb = bark_arm.pose.bones.get(bn)
        if pb:
            pb.scale = (1.0, 1.0, 1.0)
            pb.keyframe_insert("scale", frame=f_start)
            pb.keyframe_insert("scale", frame=f_bark - 2)
            pb.scale = (1.72, 1.72, 1.72)
            pb.keyframe_insert("scale", frame=f_bark + 1)
            pb.scale = (1.62, 1.62, 1.62)
            pb.keyframe_insert("scale", frame=f_end)

    for bn in ("brow_L", "brow_R"):
        pb = bark_arm.pose.bones.get(bn)
        if pb:
            pb.location = (0.0, 0.0, 0.0)
            pb.keyframe_insert("location", frame=f_bark - 2)
            pb.location = (0.0, 0.0, 0.032)
            pb.keyframe_insert("location", frame=f_bark + 1)
            pb.keyframe_insert("location", frame=f_end)

    if "head" in bark_arm.pose.bones:
        bh = bark_arm.pose.bones["head"]
        bh.rotation_euler = (D(-6.0), 0.0, D(8.0))
        bh.keyframe_insert("rotation_euler", frame=f_start)
        bh.keyframe_insert("rotation_euler", frame=f_bark - 2)
        bh.rotation_euler = (D(-20.0), D(5.0), D(-4.0))
        bh.keyframe_insert("rotation_euler", frame=f_bark + 1)
        bh.rotation_euler = (D(-12.0), D(3.0), D(-2.0))
        bh.keyframe_insert("rotation_euler", frame=f_end)

    if "body" in bark_arm.pose.bones:
        bb = bark_arm.pose.bones["body"]
        bb.location = (0.0, 0.0, 0.0)
        bb.keyframe_insert("location", frame=f_bark - 2)
        bb.location = (0.0, 0.0, 0.045)
        bb.keyframe_insert("location", frame=f_bark + 1)
        bb.location = (0.0, 0.0, 0.0)
        bb.keyframe_insert("location", frame=f_bark + 6)

    # ------------------------------------------------------------------
    # COZY 3-POINT LIVING ROOM LIGHTING + VERTICAL 9:16 CAMERA
    # ------------------------------------------------------------------
    def add_area(name, loc, target, energy, size, color):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        scene.collection.objects.link(lobj)
        _look_at(lobj, target)
        return lobj

    add_area("LR_Key", (-1.4, -2.1, 2.45), (0.05, 0.35, 0.95), energy=260, size=1.6, color=(1.0, 0.95, 0.88))
    add_area("LR_Fill", (1.8, -1.9, 1.95), (0.05, 0.35, 0.90), energy=150, size=2.0, color=(0.88, 0.93, 1.0))
    add_area("LR_Rim", (0.2, 1.75, 2.55), (0.05, 0.35, 1.05), energy=130, size=1.5, color=(1.0, 0.96, 0.90))

    cam_data = bpy.data.cameras.new("Cam_LivingRoom_Cameo")
    cam_data.lens = 30.0
    cam_obj = bpy.data.objects.new("Cam_LivingRoom_Cameo", cam_data)
    cam_obj.location = (0.12, -3.12, 1.14)
    scene.collection.objects.link(cam_obj)
    _look_at(cam_obj, (0.12, 0.30, 0.93))
    scene.camera = cam_obj

    b_blend = os.path.join(FRAMES_DIR, "pass_b_ready.blend")
    os.makedirs(FRAMES_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=b_blend)
    print(f"[Pass B] Saved ready blend -> {b_blend}", flush=True)

    if preview_only:
        preview_frames = [
            f_voice + 18,          # Beat 3 full 4-character living room cameo (Benny talking)
            min(f_end, f_bark + 2),  # Beat 3 Barkimedes big-eye bark reaction
        ]
        render_frame_list(scene, preview_frames, PREVIEW_DIR)
        print("[Pass B] Preview frames rendered:", preview_frames, flush=True)
    else:
        frames = list(range(f_start, f_end + 1))
        print(f"[Pass B] Rendering {len(frames)} living-room cameo frames...", flush=True)
        render_frame_list(scene, frames, FRAMES_DIR)


def add_front_cage_bars(cage_root):
    """Ben's rule (Dec 28, 2026): zoomed-out living-room / cameo shots must show the cage
    fully barred up on all 4 sides, with Hamedes inside. The master cage deliberately has an
    OPEN front (for clean close-ups), so Pass B adds matching front bars + front rails here.
    Close-up / interior cage shots (Pass A) are untouched and keep the open front."""
    if bpy.data.objects.get("Cage_FrontBars"):
        return bpy.data.objects["Cage_FrontBars"]
    FRONT_Y_BAR = -1.62          # FRONT_Y (-1.55) - WALL_T/2, same plane as the front corner posts
    LIP_TOP, BAR_TOP, BAR_R = 0.40, 3.55, 0.022
    side_x = 1.50 + 0.14 / 2
    metal = bpy.data.materials.get("Cage_Bar_Metal")
    bars_col = bpy.data.collections["Cage_Bars"]
    made = []

    def cyl(name, r, depth, loc, rot=(0, 0, 0), verts=12):
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
        o = bpy.context.active_object
        o.name = name
        for c in list(o.users_collection):
            c.objects.unlink(o)
        bars_col.objects.link(o)
        if metal:
            o.data.materials.append(metal)
        for poly in o.data.polygons:
            poly.use_smooth = True
        made.append(o)

    h = BAR_TOP - LIP_TOP + 0.05
    zc = (BAR_TOP + LIP_TOP) / 2
    for x in [round(-1.5 + 0.3 * i, 3) for i in range(1, 10)]:
        cyl(f"bar_front_{x}", BAR_R, h, (x, FRONT_Y_BAR, zc))
    for z in (1.45, 2.55):
        cyl(f"rail_front_{z}", 0.03, 2 * side_x + 0.06, (0, FRONT_Y_BAR, z), rot=(0, math.pi / 2, 0))
    cyl("rail_front_bottom", 0.03, 2 * side_x + 0.06, (0, FRONT_Y_BAR, LIP_TOP + 0.02), rot=(0, math.pi / 2, 0))
    bpy.ops.object.select_all(action="DESELECT")
    for o in made:
        o.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    bpy.ops.object.join()
    fb = bpy.context.active_object
    fb.name = "Cage_FrontBars"
    fb.parent = cage_root
    fb.matrix_parent_inverse.identity()
    fb.hide_render = False
    fb.hide_viewport = False
    print("[Pass B] Added front cage bars (Cage_FrontBars) for fully barred zoomed-out cage", flush=True)
    return fb


def render_from_blend(blend_path, start_f, end_f):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    configure_render(scene, samples=3)
    scene.frame_start = int(start_f)
    scene.frame_end = int(end_f)
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
    scene.render.use_overwrite = False
    scene.render.use_placeholder = False
    print(f"[Worker] Rendering {blend_path} frames {start_f}..{end_f} via animation=True", flush=True)
    bpy.ops.render.render(animation=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    preview_only = "--preview-only" in args
    only_a = "--pass-a" in args
    only_b = "--pass-b" in args
    bake_only = "--bake-only" in args

    if "--worker" in args:
        i = args.index("--worker")
        render_from_blend(args[i + 1], int(args[i + 2]), int(args[i + 3]))
        return

    with open(TIMELINE_PATH) as fh:
        tl = json.load(fh)
    # timeline.json stores absolute /workspace/cage-chaos paths; remap them to this clone's REPO
    for beat in tl.get("beats", {}).values():
        vp = beat.get("voice_path")
        if vp and not os.path.exists(vp):
            beat["voice_path"] = os.path.join(EP_DIR, "audio", "voice", os.path.basename(vp))
    if bake_only:
        # Build & save both ready blends (skipping still renders)
        run_pass_a_cage(tl, preview_only=True)
        run_pass_b_living_room(tl, preview_only=True)
        return
    if not only_b:
        run_pass_a_cage(tl, preview_only=preview_only)
    if not only_a:
        run_pass_b_living_room(tl, preview_only=preview_only)
    print("DONE! preview_only =", preview_only, flush=True)


if __name__ == "__main__":
    main()
