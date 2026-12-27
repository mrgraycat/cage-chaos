"""
hamedes_poses.py - pose / expression helper for the Hamedes rig.

Usage inside Blender (or blender -b rigs/hamedes.blend -P scripts/hamedes_poses.py -- --expr glare):
    import sys; sys.path.insert(0, "/workspace/cage-chaos/scripts")
    import hamedes_poses as P
    P.apply_expression("glare")          # neutral | glare | chaotic | stupid
    P.set_mouth("mouth_manic_grin")      # mouth_neutral | mouth_deadpan | mouth_open_dumb | mouth_manic_grin | mouth_shock_o
    P.key_expression("glare", frame=12)  # keyframe the expression

Bone axes (pose rotation_euler, radians, XYZ):
  head/chest/belly/pelvis : local Y points up. rot X = nod ( + tips nose down ), rot Z = turn, rot Y = tilt.
  root                    : location moves the whole character (local Z = world up).
  lid_upper_L/R           : +X lowers the lid (closes), -X retracts it upward (wide eyes).
  lid_lower_L/R           : -X raises the lower lid.
  brow_L/R                : rot Y tilts the brow (see EXPRESSIONS), location Z raises/lowers.
  eye_L/R                 : rotation aims the gaze, uniform scale = eye-pop.
  ear_L/R                 : rot X / rot Y flare or droop the ears.
  cheek_L/R               : scale / location puff the cheeks (or use body shape key 'cheeks_stuffed').
"""
import bpy
import math

RIG_NAME = "Hamedes_Rig"
BODY_NAME = "Hamedes_Body"
MOUTHS = ["mouth_neutral", "mouth_deadpan", "mouth_open_dumb", "mouth_manic_grin", "mouth_shock_o"]

def rig():
    return bpy.data.objects[RIG_NAME]

def body():
    return bpy.data.objects[BODY_NAME]

def reset_pose():
    r = rig()
    for pb in r.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    b = body()
    if b.data.shape_keys:
        for kb in b.data.shape_keys.key_blocks:
            if kb.name != "Basis":
                kb.value = 0.0

def set_mouth(name):
    b = body()
    if not b.data.shape_keys:
        return
    for kb in b.data.shape_keys.key_blocks:
        if kb.name in MOUTHS:
            kb.value = 1.0 if kb.name == name else 0.0

def _set(bone, rot=None, loc=None, scale=None):
    pb = rig().pose.bones.get(bone)
    if pb is None:
        return
    if rot is not None:
        pb.rotation_euler = rot
    if loc is not None:
        pb.location = loc
    if scale is not None:
        pb.scale = scale

D = math.radians

# Expression definitions. Values tuned visually on the production rig.
EXPRESSIONS = {
    "neutral": {
        "mouth": "mouth_neutral",
        "bones": {},
        "keys": {},
    },
    "glare": {
        # furrowed tough swagger: inner brow ends driven down, lids half-lowered, flat mouth
        "mouth": "mouth_deadpan",
        "bones": {
            "lid_upper_L": dict(rot=(D(24), 0, 0)),
            "lid_upper_R": dict(rot=(D(24), 0, 0)),
            "brow_L": dict(rot=(0, 0, D(34)), loc=(0, 0, -0.012)),
            "brow_R": dict(rot=(0, 0, D(-34)), loc=(0, 0, -0.012)),
            "head": dict(rot=(D(5), 0, 0)),
        },
        "keys": {},
    },
    "chaotic": {
        # asymmetric wild eyes, one brow shot up, ears flared unevenly, manic grin
        "mouth": "mouth_manic_grin",
        "bones": {
            "lid_upper_L": dict(rot=(D(-12), 0, 0)),
            "lid_upper_R": dict(rot=(D(14), 0, 0)),
            "eye_L": dict(scale=(1.24, 1.24, 1.24), rot=(0, 0, D(14))),
            "eye_R": dict(scale=(0.84, 0.84, 0.84), rot=(0, 0, D(-20))),
            "brow_L": dict(rot=(0, 0, D(-30)), loc=(0, 0, 0.035)),
            "brow_R": dict(rot=(0, 0, D(-14)), loc=(0, 0, -0.012)),
            "ear_L": dict(rot=(0, D(-38), 0)),
            "ear_R": dict(rot=(D(20), D(22), 0)),
            "head": dict(rot=(D(-4), 0, D(-8))),
        },
        "keys": {},
    },
    "stupid": {
        # derpy wall-eyed stare, heavy lids, puffed cheeks, dumb little open mouth
        "mouth": "mouth_open_dumb",
        "bones": {
            "eye_L": dict(rot=(0, 0, D(-32))),
            "eye_R": dict(rot=(0, 0, D(32))),
            "lid_upper_L": dict(rot=(D(18), 0, 0)),
            "lid_upper_R": dict(rot=(D(18), 0, 0)),
            "brow_L": dict(rot=(0, 0, D(-12)), loc=(0, 0, 0.02)),
            "brow_R": dict(rot=(0, 0, D(6)), loc=(0, 0, 0.0)),
            "ear_L": dict(rot=(D(16), 0, 0)),
            "ear_R": dict(rot=(D(16), 0, 0)),
        },
        "keys": {"cheeks_stuffed": 1.0},
    },
}

def apply_expression(name, reset=True):
    if reset:
        reset_pose()
    ex = EXPRESSIONS[name]
    for bone, vals in ex["bones"].items():
        _set(bone, **vals)
    set_mouth(ex["mouth"])
    b = body()
    if b.data.shape_keys:
        for k, v in ex["keys"].items():
            b.data.shape_keys.key_blocks[k].value = v
    bpy.context.view_layer.update()

def key_expression(name, frame):
    apply_expression(name)
    r = rig()
    for pb in r.pose.bones:
        pb.keyframe_insert("location", frame=frame)
        pb.keyframe_insert("rotation_euler", frame=frame)
        pb.keyframe_insert("scale", frame=frame)
    b = body()
    if b.data.shape_keys:
        for kb in b.data.shape_keys.key_blocks:
            if kb.name != "Basis":
                kb.keyframe_insert("value", frame=frame)

if __name__ == "__main__":
    import sys
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--expr" in args:
        apply_expression(args[args.index("--expr") + 1])
        print("applied", args[args.index("--expr") + 1])
