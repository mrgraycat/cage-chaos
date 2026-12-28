"""Episode 1 animation, Soft Body bake and baked .blend save (run inside Blender 4.5).

  blender -b episodes/ep01_ai_facts/ep01.blend -P episodes/ep01_ai_facts/animate_episode.py

Driven entirely by episodes/ep01_ai_facts/timeline.json (built from the real WAV durations).
Outputs:
  episodes/ep01_ai_facts/ep01.blend     animated + baked episode file
  work/ep01/bake_stats.json             per-beat Soft Body deformation audit data
"""
import json
import math
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import softbody_reactions as R  # noqa: E402

TIMELINE_PATH = os.path.join(HERE, "timeline.json")
EPISODE_BLEND = os.path.join(HERE, "ep01.blend")
WORK = os.path.join(ROOT, "work", "ep01")
D = math.radians


# ------------------------------------------------------------------ custom beats
def _set_bone_rot(arm, name, rot, frame):
    pb = R._pb(arm, name)
    if pb is None:
        return
    pb.rotation_euler = rot
    pb.keyframe_insert("rotation_euler", frame=frame)


def lean_recoil(arm, body, frame):
    """Fact 5: leans right in toward the viewer, holds a beat, then recoils with a soft pop."""
    R.motion_rest(arm, frame - 26)
    R._root(arm, loc=(0.0, 0.05, -0.03), rot=(D(10), 0, 0), scale=(1.03, 1.03, 0.96))
    R._pb(arm, "chest").rotation_euler = (D(7), 0, 0)
    R._pb(arm, "belly").rotation_euler = (D(4), 0, 0)
    R._key_motion(arm, frame - 8)
    R._key_motion(arm, frame - 3)
    # recoil back/up, stretch
    R._root(arm, loc=(0.0, -0.09, 0.09), rot=(D(-14), 0, 0), scale=(0.96, 0.96, 1.06))
    R._pb(arm, "chest").rotation_euler = (D(-8), 0, 0)
    R._pb(arm, "belly").rotation_euler = (D(-5), 0, 0)
    R._key_motion(arm, frame)
    R._root(arm, loc=(0.0, -0.03, 0.015), rot=(D(4), 0, 0), scale=(1.0, 1.0, 1.0))
    R._pb(arm, "chest").rotation_euler = (0, 0, 0)
    R._pb(arm, "belly").rotation_euler = (0, 0, 0)
    R._key_motion(arm, frame + 6)
    R._root(arm, loc=(0.0, 0.0, 0.0), rot=(D(-1.5), 0, 0), scale=(1.0, 1.0, 1.0))
    R._key_motion(arm, frame + 11)
    R.motion_rest(arm, frame + 28)


def slow_stretch(arm, body, frame):
    """Fact 7: slow, big stretch upward — holds the tall stretch, then drops back with a wobble."""
    R.motion_rest(arm, frame - 18)
    R._root(arm, loc=(0.0, 0.0, -0.07), rot=(0, 0, 0), scale=(1.07, 1.07, 0.89))
    R._key_motion(arm, frame - 6)
    R._root(arm, loc=(0.0, 0.0, 0.30), rot=(0, 0, 0), scale=(0.94, 0.94, 1.11))
    R._key_motion(arm, frame)
    R._root(arm, loc=(0.0, 0.0, 0.34), rot=(0, D(2), 0), scale=(0.95, 0.95, 1.10))
    R._key_motion(arm, frame + 10)
    R._root(arm, loc=(0.0, 0.0, 0.02), rot=(0, D(-2), 0), scale=(1.03, 1.03, 0.96))
    R._key_motion(arm, frame + 17)
    R._root(arm, loc=(0.0, 0.0, 0.035), rot=(0, 0, 0), scale=(1.0, 1.0, 1.0))
    R._key_motion(arm, frame + 22)
    R.motion_rest(arm, frame + 36)


def bar_twist(arm, body, frame, hold=14):
    """Fact 8: hops to the left bars, grips a bar with one paw, twists against it, then returns home."""
    home = (0.0, 0.0, 0.0)
    target = (-0.72, 0.18, 0.0)
    start = frame - 24
    R.move_to(arm, start, home, 0.0)
    R.move_to(arm, frame - 12, target, -18.0)
    R.motion_rest(arm, frame - 12)
    # reach up and grip the bar
    for name, ang in (("arm_R", -72), ("paw_front_R", -18), ("arm_L", -28)):
        _set_bone_rot(arm, name, (D(ang), 0, 0), frame - 12)
    R._root(arm, loc=(0.07, 0.0, 0.20), rot=(D(-4), D(6), D(22)), scale=(0.98, 0.98, 1.02))
    R._key_motion(arm, frame - 2)
    R._root(arm, loc=(0.10, 0.0, 0.22), rot=(D(-6), D(10), D(30)), scale=(0.96, 0.96, 1.03))
    R._key_motion(arm, frame)
    # soft twist back and forth while gripping
    R._root(arm, loc=(0.09, 0.0, 0.20), rot=(D(-3), D(2), D(-18)), scale=(1.02, 1.0, 0.99))
    R._key_motion(arm, frame + 7)
    R._root(arm, loc=(0.08, 0.0, 0.21), rot=(D(-5), D(7), D(18)), scale=(0.99, 0.98, 1.01))
    R._key_motion(arm, frame + 14)
    R._root(arm, loc=(0.08, 0.0, 0.20), rot=(D(-4), D(5), D(12)), scale=(1.0, 1.0, 1.0))
    R._key_motion(arm, frame + hold)
    for name in ("arm_R", "paw_front_R", "arm_L"):
        _set_bone_rot(arm, name, (0, 0, 0), frame + hold + 4)
    R.move_to(arm, frame + hold + 4, target, -18.0)
    R.motion_rest(arm, frame + hold + 4)
    R.move_to(arm, frame + hold + 16, home, 0.0)


def final_flop(arm, body, frame, final_glare, side="left", angle=88, total_frames=1800):
    """Final fact: the biggest flopping slam onto the bedding, long deadpan hold, slow squashed
    sit-up and a held, slightly deformed final Butcher Glare straight down the lens."""
    sgn = 1.0 if side == "left" else -1.0
    R.motion_rest(arm, frame - 16)
    R._root(arm, rot=(0, D(-10 * sgn), 0), loc=(0.04 * sgn, 0.0, 0.06))
    R._key_motion(arm, frame - 10)
    R._root(arm, rot=(0, D(6 * sgn), 0), loc=(0.0, 0.0, 0.04))
    R._key_motion(arm, frame - 5)
    # slam down onto the bedding
    R._root(arm, rot=(0, D(angle * sgn), 0), loc=(-0.44 * sgn, 0.0, 0.09), scale=(1.0, 1.0, 1.0))
    R._key_motion(arm, frame)
    # heavy bedding bounce / jiggle
    R._root(arm, rot=(0, D((angle + 7) * sgn), 0), loc=(-0.48 * sgn, 0.0, 0.055))
    R._key_motion(arm, frame + 5)
    R._root(arm, rot=(0, D((angle - 2) * sgn), 0), loc=(-0.45 * sgn, 0.0, 0.075))
    R._key_motion(arm, frame + 10)
    R._root(arm, rot=(0, D(angle * sgn), 0), loc=(-0.44 * sgn, 0.0, 0.07))
    R._key_motion(arm, frame + 16)
    lie_end = max(frame + 16, final_glare - 12)
    R._key_motion(arm, lie_end)
    # sit up, squashed and grumpy; stays a touch deformed through the final deadpan glare
    R._root(arm, loc=(0.0, 0.0, 0.0), rot=(0, 0, 0), scale=(1.12, 1.12, 0.86))
    R._key_motion(arm, final_glare)
    R._root(arm, loc=(0.0, 0.0, 0.012), rot=(0, 0, 0), scale=(1.065, 1.065, 0.92))
    R._key_motion(arm, final_glare + 6)
    R._key_motion(arm, final_glare + 16)
    R._key_motion(arm, total_frames)


# ------------------------------------------------------------------ main
def disable_non_proxy_collisions():
    """Soft Body Guardrail: collide only against the simple hidden low-poly CageCol_* boxes."""
    off = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith("CageCol_"):
            continue
        for m in o.modifiers:
            if m.type == "COLLISION":
                m.show_viewport = False
                m.show_render = False
                off.append(o.name)
    return off


def measure_deformation(body, frames):
    """Return per-frame evaluated body height/width so we can audit pancaking numerically."""
    sc = bpy.context.scene
    out = {}
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = body.evaluated_get(dg)
        me = ev.to_mesh()
        zs = [v.co.z for v in me.vertices]
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        out[str(f)] = {
            "zmin": round(min(zs), 3), "zmax": round(max(zs), 3),
            "height": round(max(zs) - min(zs), 3), "width": round(max(xs) - min(xs), 3),
            "depth": round(max(ys) - min(ys), 3),
        }
        ev.to_mesh_clear()
    return out


def bake_softbody_full(body, total):
    """Bake the Soft Body cache from frame 1 in a single forward pass.
    Falls back to the library's step-then-bake helper if the direct operator does not bake."""
    sc = bpy.context.scene
    sb = body.modifiers["Softbody"]
    R.free_bake(body)
    pc = sb.point_cache
    pc.frame_start = 1
    pc.frame_end = total
    sb.show_viewport = True
    sb.show_render = True
    sc.frame_set(1)
    bpy.context.view_layer.update()
    try:
        with bpy.context.temp_override(scene=sc, active_object=body, object=body, point_cache=pc):
            bpy.ops.ptcache.bake(bake=True)
    except Exception as exc:
        print("DIRECT BAKE exception:", exc, flush=True)
    if pc.is_baked:
        print(f"DIRECT BAKE ok baked={pc.is_baked} range={pc.frame_start}..{pc.frame_end}", flush=True)
        return True
    print("DIRECT BAKE did not bake; falling back to library bake_softbody", flush=True)
    return R.bake_softbody(body, 1, total)


def main():
    os.makedirs(WORK, exist_ok=True)
    with open(TIMELINE_PATH) as fh:
        tl = json.load(fh)
    total = int(tl["total_frames"])
    segments = tl["segments"]
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = total
    sc.render.fps = 30
    sc.render.fps_base = 1.0
    arm, body = R.get_rig(), R.get_body()
    arm.location = (0.0, 0.0, 0.0)
    arm.rotation_euler = (0, 0, 0)

    # Locked Soft Body configuration + simple-box-only collision guardrail.
    R.configure_softbody(body, 1, total)
    off = disable_non_proxy_collisions()
    colliders = sorted(o.name for o in bpy.data.objects if any(m.type == "COLLISION" and m.show_viewport for m in o.modifiers))
    print("SOFTBODY colliders:", colliders, "disabled:", off, flush=True)
    assert colliders == ["CageCol_Back", "CageCol_Floor", "CageCol_Front", "CageCol_Left", "CageCol_Right", "CageCol_Roof"], colliders

    # Clear any old animation on the rig/body/prop objects from previous runs.
    for o in (arm, body):
        o.animation_data_clear()
    if body.data.shape_keys:
        if body.data.shape_keys.animation_data:
            body.data.shape_keys.animation_data_clear()
        for kb in body.data.shape_keys.key_blocks:
            kb.value = 0.0

    # Continuous alive idle for the whole episode (first, so reactions key on top).
    R.idle_alive_bob(arm, 1, total)

    # Expressions: snap at each cut, held for the whole beat.
    R.key_expression_hold(segments[0]["expression"], 1, arm, body)
    for i, seg in enumerate(segments[1:], 1):
        prev = segments[i - 1]["expression"]
        if prev != seg["expression"]:
            R.key_expression_hold(prev, seg["seg_start"] - 1, arm, body)
        R.key_expression_hold(seg["expression"], seg["seg_start"], arm, body)
    R.key_expression_hold(segments[-1]["expression"], total, arm, body)

    # Reactions, one clear beat per fact, driven by timeline.json.
    for seg in segments:
        for ev in seg["events"]:
            typ, f = ev["type"], int(ev["frame"])
            print(f"REACTION {seg['name']} {typ} frame={f}", flush=True)
            if typ == "jiggle_shake":
                R.jiggle_shake(arm, body, f, cycles=ev.get("cycles", 5), expression=None,
                               amplitude=ev.get("amplitude", 0.07))
            elif typ == "squash_slam":
                R.squash_slam(arm, body, f, height=ev.get("height", 0.55), expression=None,
                              settle=ev.get("settle", 22))
            elif typ == "stretch_pop":
                R.stretch_pop(arm, body, f, height=ev.get("height", 0.42), expression=None,
                              settle=ev.get("settle", 20))
            elif typ == "flop_side":
                R.flop_side(arm, body, f, side=ev.get("side", "left"), angle=ev.get("angle", 82),
                            expression=None, hold=ev.get("hold", 18), settle=ev.get("settle", 16))
            elif typ == "dig_bedding":
                R.dig_bedding(arm, start=f, kicks=ev.get("kicks", 5), expression=None)
            elif typ == "lean_recoil":
                lean_recoil(arm, body, f)
            elif typ == "drink_water":
                R.drink_water(arm, start=f, sips=ev.get("sips", 4), expression=None, travel=12)
            elif typ == "slow_stretch":
                slow_stretch(arm, body, f)
            elif typ == "bar_twist":
                bar_twist(arm, body, f, hold=ev.get("hold", 14))
            elif typ == "final_flop":
                final_flop(arm, body, f, final_glare=int(ev["final_glare"]), side=ev.get("side", "left"),
                           angle=ev.get("angle", 88), total_frames=total)
            else:
                raise ValueError(f"Unknown reaction {typ}")

    # Guarantee the final squashed glare hold is not overwritten by idle keys, and the rig is home.
    R.move_to(arm, total - 2, (0.0, 0.0, 0.0), 0.0)
    R.move_to(arm, total, (0.0, 0.0, 0.0), 0.0)
    R._root(arm, loc=(0.0, 0.0, 0.012), rot=(0, 0, 0), scale=(1.065, 1.065, 0.92))
    R._key_motion(arm, total - 1)
    R._key_motion(arm, total)
    R.key_expression_hold(segments[-1]["expression"], total, arm, body)

    # Bake the Soft Body simulation. Collision is limited to the six simple CageCol_* boxes.
    # Bake the full cache in one forward pass from frame 1 against those simple box proxies.
    t0 = time.time()
    sc.frame_set(1)
    ok = bake_softbody_full(body, total)
    print(f"SOFTBODY BAKE ok={ok} seconds={time.time() - t0:.1f}", flush=True)
    if not ok:
        raise RuntimeError("Soft Body bake failed")

    # Per-beat deformation audit (also used by the preflight check report).
    audit_frames = []
    for cf in tl["check_frames"]:
        audit_frames += cf["frames"]
    audit_frames = sorted(set(audit_frames + [1, total]))
    stats = measure_deformation(body, audit_frames)
    with open(os.path.join(WORK, "bake_stats.json"), "w") as fh:
        json.dump({"colliders": colliders, "disabled_colliders": off, "frames": stats}, fh, indent=2)

    # Back to frame 1 and save the animated, baked episode file.
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=EPISODE_BLEND, compress=True)
    print("SAVED", EPISODE_BLEND, "bytes", os.path.getsize(EPISODE_BLEND), flush=True)


if __name__ == "__main__":
    main()
