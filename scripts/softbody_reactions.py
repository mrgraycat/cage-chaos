"""
softbody_reactions.py - reusable Soft Body + expression reaction library for Cage Chaos 10-facts episodes.

Run inside Blender (Text Editor) or from a headless script:
    import sys; sys.path.insert(0, "/workspace/cage-chaos/scripts")
    import softbody_reactions as R
    arm, body = R.get_rig(), R.get_body()
    R.configure_softbody(body)                 # locked production-brief settings
    R.idle_alive_bob(arm, 1, 1800)             # continuous alive motion for the whole video
    R.key_expression_hold("neutral", 1)
    R.squash_slam(arm, body, 150)             # impact frame 150
    R.stretch_pop(arm, body, 320)
    R.flop_side(arm, body, 480)
    R.jiggle_shake(arm, body, 650)
    R.bar_slam(arm, body, 820, side="left")
    R.wheel_chaos(arm, bpy.data.objects["Wheel_Spin_Pivot"], 980, 1100)
    R.bake_softbody(body, 1, 1800)

Design rules
------------
* Reactions only key the MOTION bones (root, pelvis, belly, chest) and, where noted, the wheel pivot.
  Expressions only key the FACE bones (head, ears, eyes, lids, brows, cheeks) + mouth shape keys,
  so a reaction never wipes an expression and vice versa.
* Every reaction starts from and returns to the rest pose of the motion bones, so reactions can be
  chained in any order. Between reactions, idle_alive_bob keeps a light continuous bob so the
  Soft Body never fully resets to stiff.
* Soft Body follows the armature (modifier order Armature -> Softbody -> Subdivision), so the
  keyed motion is the "goal" and the chubby body lags, squashes and jiggles behind it.
* Root bone local axes: local Z = world up, local +Y = world -Y (toward camera), local +X = world -X.
  Root local rotation Y = sideways roll (flop), local rotation Z = turn, local rotation X = lean fwd/back.

All frame numbers are scene frames at 30 fps. Timings below are in frames (30 = 1 second).
"""
import bpy
import math
from mathutils import Euler

RIG_NAME = "Hamedes_Rig"
BODY_NAME = "Hamedes_Body"
MOTION_BONES = ["root", "pelvis", "belly", "chest"]
FACE_BONES = ["head", "ear_L", "ear_R", "cheek_L", "cheek_R", "eye_L", "eye_R",
              "lid_upper_L", "lid_upper_R", "lid_lower_L", "lid_lower_R", "brow_L", "brow_R"]
MOUTHS = ["mouth_neutral", "mouth_deadpan", "mouth_open_dumb", "mouth_manic_grin", "mouth_shock_o"]
D = math.radians

# Locked Soft Body settings (PRODUCTION_BRIEF.md starting point, values fixed for the master template)
SOFTBODY_SETTINGS = dict(
    vertex_group_goal="SoftBody_Goal",
    use_goal=True,
    goal_default=0.7,      # Goal Strength (approved drop-test value; 0.55 sagged him ~20%)
    goal_min=0.0,
    goal_max=1.0,
    goal_spring=0.55,      # Goal Stiffness
    goal_friction=6.0,
    pull=0.55,             # Edge Stiffness (pull)
    push=0.55,             # Edge Stiffness (push)
    damping=0.8,           # Edge Damping (approved drop-test value)
    bend=1.2,              # Bending (approved drop-test value; keeps his round shape)
    plastic=0,
    friction=0.5,          # approved drop-test value
    mass=0.35,             # approved drop-test value
    use_edges=True,
    use_stiff_quads=True,
    use_self_collision=False,   # self collision made bakes ~7x slower; off for speed
    ball_size=0.045,       # self collision ball size (brief: 0.03-0.06)
    ball_stiff=0.75,       # self collision stiffness (brief: 0.6-0.9)
    ball_damp=0.5,
    use_face_collision=False,
    use_edge_collision=False,
    use_auto_step=True,
    step_min=4,            # Solver min steps
    step_max=100,           # Solver max steps (kept high so bakes stay fast)
    error_threshold=0.1,   # Solver error limit
    choke=1,
    gravity=9.81,
)


def get_rig():
    return bpy.data.objects[RIG_NAME]


def get_body():
    return bpy.data.objects[BODY_NAME]


# ------------------------------------------------------------------ soft body setup / bake
def configure_softbody(body=None, frame_start=1, frame_end=None, collision_collection="Cage_Collision"):
    """Apply the locked Soft Body settings and leave the cache UNBAKED."""
    body = body or get_body()
    sb = body.modifiers.get("Softbody")
    if sb is None:
        sb = body.modifiers.new("Softbody", 'SOFT_BODY')
    s = sb.settings
    for k, v in SOFTBODY_SETTINGS.items():
        setattr(s, k, v)
    # keep modifier order Armature -> Softbody -> Subdivision
    names = [m.type for m in body.modifiers]
    if "ARMATURE" in names and names.index("ARMATURE") > names.index("SOFT_BODY"):
        body.modifiers.move(names.index("SOFT_BODY"), names.index("ARMATURE"))
    sb.show_viewport = True
    sb.show_render = True
    pc = sb.point_cache
    if pc.is_baked:
        free_bake(body)
    pc.frame_start = frame_start
    pc.frame_end = frame_end or bpy.context.scene.frame_end
    return sb


def free_bake(body=None):
    body = body or get_body()
    sb = body.modifiers["Softbody"]
    if sb.point_cache.is_baked:
        with bpy.context.temp_override(scene=bpy.context.scene, active_object=body, object=body,
                                       point_cache=sb.point_cache):
            bpy.ops.ptcache.free_bake()


def bake_softbody(body=None, frame_start=1, frame_end=None):
    """Free any old bake, step the sim forward once, then bake. Returns True if baked."""
    body = body or get_body()
    sc = bpy.context.scene
    sb = body.modifiers["Softbody"]
    free_bake(body)
    frame_end = frame_end or sc.frame_end
    sb.point_cache.frame_start = frame_start
    sb.point_cache.frame_end = frame_end
    sb.show_viewport = True
    for f in range(frame_start, frame_end + 1):
        sc.frame_set(f)
    with bpy.context.temp_override(scene=sc, active_object=body, object=body, point_cache=sb.point_cache):
        bpy.ops.ptcache.bake(bake=True)
    print("SOFTBODY BAKED", sb.point_cache.is_baked, frame_start, frame_end, flush=True)
    return sb.point_cache.is_baked


def set_chaos(body=None, frame=None, goal=None, stiffness=None, key=True):
    """Temporarily loosen the body for extra chaos (lower Goal Strength / Edge Stiffness),
    then call again with the locked values to key them back. Values are keyed at 'frame'."""
    body = body or get_body()
    s = body.modifiers["Softbody"].settings
    if goal is not None:
        s.goal_default = goal
    if stiffness is not None:
        s.pull = stiffness
        s.push = stiffness
    if key and frame is not None:
        s.keyframe_insert("goal_default", frame=frame)
        s.keyframe_insert("pull", frame=frame)
        s.keyframe_insert("push", frame=frame)


# ------------------------------------------------------------------ keying helpers
def _pb(arm, name):
    return arm.pose.bones[name]


def _key_motion(arm, frame, interp="BEZIER"):
    for n in MOTION_BONES:
        pb = _pb(arm, n)
        pb.keyframe_insert("location", frame=frame)
        pb.keyframe_insert("rotation_euler", frame=frame)
        pb.keyframe_insert("scale", frame=frame)


def _rest_motion(arm):
    for n in MOTION_BONES:
        pb = _pb(arm, n)
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)


def _root(arm, loc=None, rot=None, scale=None):
    pb = _pb(arm, "root")
    if loc is not None:
        pb.location = loc
    if rot is not None:
        pb.rotation_euler = rot
    if scale is not None:
        pb.scale = scale


def motion_rest(arm, frame):
    """Key the rest pose of all motion bones at 'frame'."""
    _rest_motion(arm)
    _key_motion(arm, frame)


# ------------------------------------------------------------------ expressions (face only)
def _poses():
    import sys, os
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "/workspace/cage-chaos/scripts"
    if here not in sys.path:
        sys.path.insert(0, here)
    import hamedes_poses as P
    return P


def key_expression_hold(name, frame, arm=None, body=None):
    """Keyframe one of the 4 locked expressions (neutral | glare | chaotic | stupid) on the FACE bones
    and mouth shape keys only. Does not touch root/pelvis/belly/chest motion."""
    P = _poses()
    arm = arm or get_rig()
    body = body or get_body()
    ex = P.EXPRESSIONS[name]
    for n in FACE_BONES:
        pb = _pb(arm, n)
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    for bone, vals in ex["bones"].items():
        if bone not in FACE_BONES:
            continue
        pb = _pb(arm, bone)
        if "rot" in vals:
            pb.rotation_euler = vals["rot"]
        if "loc" in vals:
            pb.location = vals["loc"]
        if "scale" in vals:
            pb.scale = vals["scale"]
    for n in FACE_BONES:
        pb = _pb(arm, n)
        pb.keyframe_insert("location", frame=frame)
        pb.keyframe_insert("rotation_euler", frame=frame)
        pb.keyframe_insert("scale", frame=frame)
    if body.data.shape_keys:
        for kb in body.data.shape_keys.key_blocks:
            if kb.name in MOUTHS:
                kb.value = 1.0 if kb.name == ex["mouth"] else 0.0
            elif kb.name != "Basis":
                kb.value = float(ex["keys"].get(kb.name, 0.0))
            if kb.name != "Basis":
                kb.keyframe_insert("value", frame=frame)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ alive idle
def idle_alive_bob(arm, start, end, amplitude=0.018, period=36, sway=0.012, step=3):
    """Subtle continuous breathing / weight shift on root + belly from start to end.
    Call this FIRST for the whole video, then add reactions on top (reactions overwrite the
    idle keys only inside their own short window, and return to rest)."""
    root = _pb(arm, "root")
    belly = _pb(arm, "belly")
    f = start
    while f <= end:
        t = (f - start) / period * 2 * math.pi
        root.location = (sway * math.sin(t * 0.5), 0.0, amplitude * (0.5 - 0.5 * math.cos(t)))
        root.rotation_euler = (0, D(1.2) * math.sin(t * 0.5 + 0.8), D(1.5) * math.sin(t * 0.33))
        b = 1.0 + 0.012 * math.sin(t)
        belly.scale = (b, b, 1.0 + 0.018 * math.sin(t + 0.4))
        root.keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
        belly.keyframe_insert("scale", frame=f)
        f += step
    _rest_motion(arm)


# ------------------------------------------------------------------ reactions
def squash_slam(arm, body=None, frame=60, height=0.55, expression="chaotic", settle=22):
    """Big pancake squash: anticipation dip, launch up, slam down on 'frame', jiggle, settle.
    Impact happens on 'frame'."""
    body = body or get_body()
    motion_rest(arm, frame - 16)
    _root(arm, loc=(0, 0, -0.05), scale=(1.04, 1.04, 0.94))
    _key_motion(arm, frame - 12)
    _root(arm, loc=(0, 0, height), scale=(0.97, 0.97, 1.05))
    _key_motion(arm, frame - 6)
    _root(arm, loc=(0, 0, height * 0.9), scale=(1, 1, 1))
    _key_motion(arm, frame - 3)
    _root(arm, loc=(0, 0, 0.0), scale=(1.0, 1.0, 1.0))
    _key_motion(arm, frame)
    # small rebound hop so the jiggle reads
    _root(arm, loc=(0, 0, 0.06))
    _key_motion(arm, frame + 6)
    _root(arm, loc=(0, 0, 0.0))
    _key_motion(arm, frame + 11)
    motion_rest(arm, frame + settle)
    if expression:
        key_expression_hold("neutral", frame - 14, arm, body)
        key_expression_hold(expression, frame - 4, arm, body)
        key_expression_hold(expression, frame + 12, arm, body)
        key_expression_hold("glare", frame + settle, arm, body)


def stretch_pop(arm, body=None, frame=60, height=0.42, expression="chaotic", settle=20):
    """Sudden upward hop + stretch with the chaotic expression. Launch starts ~6 frames before 'frame',
    peak stretch at 'frame'."""
    body = body or get_body()
    motion_rest(arm, frame - 10)
    # crouch anticipation
    _root(arm, loc=(0, 0, -0.06), scale=(1.06, 1.06, 0.90))
    _pb(arm, "belly").scale = (1.05, 1.05, 0.92)
    _key_motion(arm, frame - 6)
    # launch: stretch tall
    _root(arm, loc=(0, 0, height * 0.55), scale=(0.94, 0.94, 1.12))
    _pb(arm, "belly").scale = (0.95, 0.95, 1.08)
    _key_motion(arm, frame - 3)
    _root(arm, loc=(0, 0, height), scale=(0.95, 0.95, 1.10))
    _key_motion(arm, frame)
    _root(arm, loc=(0, 0, height * 0.6), scale=(1, 1, 1))
    _key_motion(arm, frame + 4)
    _root(arm, loc=(0, 0, 0.0))
    _key_motion(arm, frame + 8)
    motion_rest(arm, frame + settle)
    if expression:
        key_expression_hold("neutral", frame - 10, arm, body)
        key_expression_hold(expression, frame - 2, arm, body)
        key_expression_hold(expression, frame + 12, arm, body)
        key_expression_hold("neutral", frame + settle + 4, arm, body)


def flop_side(arm, body=None, frame=60, side="left", angle=82, expression="stupid", hold=18, settle=16):
    """Sideways soft-body flop onto the bedding with the stupid/blank expression.
    Falls during the ~8 frames before 'frame', lies there 'hold' frames, then gets back up."""
    body = body or get_body()
    sgn = 1.0 if side == "left" else -1.0   # root local +Y rotation rolls toward world -Y axis; sign chosen visually
    # root local Y axis = world -Y, so rotation about local Y by +angle rolls the body toward world +X? verified in previews
    motion_rest(arm, frame - 12)
    _root(arm, rot=(0, D(-8 * sgn), 0), loc=(0.03 * sgn, 0, 0.02))
    _key_motion(arm, frame - 8)
    _root(arm, rot=(0, D(angle * sgn), 0), loc=(-0.42 * sgn, 0, 0.10))
    _key_motion(arm, frame)
    _root(arm, rot=(0, D((angle + 6) * sgn), 0), loc=(-0.46 * sgn, 0, 0.06))
    _key_motion(arm, frame + 4)
    _root(arm, rot=(0, D(angle * sgn), 0), loc=(-0.44 * sgn, 0, 0.08))
    _key_motion(arm, frame + 8)
    _root(arm, rot=(0, D(angle * sgn), 0), loc=(-0.44 * sgn, 0, 0.08))
    _key_motion(arm, frame + hold)
    motion_rest(arm, frame + hold + settle)
    if expression:
        key_expression_hold("neutral", frame - 12, arm, body)
        key_expression_hold(expression, frame + 2, arm, body)
        key_expression_hold(expression, frame + hold, arm, body)
        key_expression_hold("glare", frame + hold + settle, arm, body)


def jiggle_shake(arm, body=None, frame=60, cycles=5, expression="glare", amplitude=0.07):
    """Rapid head/body shake with the Butcher glare, starting at 'frame' (~0.8 s long)."""
    body = body or get_body()
    motion_rest(arm, frame - 4)
    f = frame
    for i in range(cycles * 2):
        s = 1 if i % 2 == 0 else -1
        damp = 1.0 - 0.5 * (i / (cycles * 2))
        _root(arm, loc=(s * amplitude * damp, 0, 0.01), rot=(0, D(-7 * s * damp), D(9 * s * damp)))
        _key_motion(arm, f)
        f += 2
    motion_rest(arm, f + 4)
    if expression:
        key_expression_hold(expression, frame - 4, arm, body)
        key_expression_hold(expression, f + 4, arm, body)


def bar_slam(arm, body=None, frame=60, side="left", distance=0.62, expression="chaotic", settle=18):
    """Lunge sideways into the cage bars / side wall and bounce off squishily. Hits on 'frame'."""
    body = body or get_body()
    sgn = 1.0 if side == "left" else -1.0    # left = world -X = root local +X
    motion_rest(arm, frame - 14)
    # wind up away from the bars
    _root(arm, loc=(-0.12 * sgn, 0, 0.0), rot=(0, D(-10 * sgn), 0))
    _key_motion(arm, frame - 9)
    # lunge
    _root(arm, loc=(distance * sgn, -0.05, 0.12), rot=(0, D(22 * sgn), 0))
    _key_motion(arm, frame - 3)
    _root(arm, loc=((distance + 0.08) * sgn, -0.05, 0.02), rot=(0, D(30 * sgn), 0), scale=(1.0, 1.0, 0.96))
    _key_motion(arm, frame)
    # bounce back
    _root(arm, loc=((distance - 0.35) * sgn, 0.0, 0.10), rot=(0, D(-12 * sgn), 0), scale=(1, 1, 1))
    _key_motion(arm, frame + 6)
    _root(arm, loc=(0.05 * sgn, 0, 0.0), rot=(0, D(5 * sgn), 0))
    _key_motion(arm, frame + 11)
    motion_rest(arm, frame + settle)
    if expression:
        key_expression_hold("glare", frame - 14, arm, body)
        key_expression_hold(expression, frame - 2, arm, body)
        key_expression_hold("stupid", frame + 6, arm, body)
        key_expression_hold("glare", frame + settle, arm, body)


def wheel_chaos(arm, wheel_pivot, start, end, turns=6, hop=0.05, expression="chaotic"):
    """Frantic wheel spin beat: wheel pivot spins 'turns' revolutions from start to end while
    Hamedes does fast little running hops in place. Wheel spins around its local Y axis."""
    wheel_pivot.rotation_mode = 'XYZ'
    wheel_pivot.rotation_euler = (0, 0, 0)
    wheel_pivot.keyframe_insert("rotation_euler", frame=start)
    wheel_pivot.rotation_euler = (0, D(360 * turns), 0)
    wheel_pivot.keyframe_insert("rotation_euler", frame=end)
    if wheel_pivot.animation_data and wheel_pivot.animation_data.action:
        for fc in wheel_pivot.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    motion_rest(arm, start - 4)
    f = start
    i = 0
    while f <= end:
        up = hop if i % 2 == 0 else 0.0
        _root(arm, loc=(0, 0.0, up), rot=(D(-6 if i % 2 == 0 else 4), 0, 0))
        _key_motion(arm, f)
        f += 3
        i += 1
    motion_rest(arm, end + 6)
    if expression:
        key_expression_hold(expression, start, arm)
        key_expression_hold("glare", end + 6, arm)


REACTIONS = {
    "squash_slam": squash_slam,
    "stretch_pop": stretch_pop,
    "flop_side": flop_side,
    "jiggle_shake": jiggle_shake,
    "bar_slam": bar_slam,
    "wheel_chaos": wheel_chaos,
}


def _head_pitch(arm, angle, frame, _unused=0):
    """Key head pitch. Head bone local +X tips the nose DOWN."""
    pb = _pb(arm, "head")
    pb.rotation_euler.x = angle
    pb.keyframe_insert("rotation_euler", frame=frame)


# ------------------------------------------------------------------ interactive props
# Prop pivots (see README):
#   Wheel_Spin_Pivot  rotate local Y  -> wheel drum spins
#   WaterBottle_Root  bottle assembly (origin at bottle centre)
#   Bedding_Tufts     parent of Bedding_Tuft_01..10 + Bedding_Mound (animate the children)
#   Cage_Door_Pivot   rotate local Z  -> side door swings open (+105 deg = fully open outward)
#   FoodBowl_Root     food bowl (origin at bowl base)
#
# Travel uses the RIG OBJECT location (world axes, rig scale 1) so moves are intuitive.
# Rig object keys and root-bone keys are independent.

def _rig_key(arm, frame):
    arm.keyframe_insert("location", frame=frame)
    arm.keyframe_insert("rotation_euler", frame=frame)


def move_to(arm, frame, location, turn_deg=0.0):
    """Key the whole rig object at a world location (and Z turn in degrees) on 'frame'."""
    arm.location = location
    arm.rotation_euler = (0, 0, D(turn_deg))
    _rig_key(arm, frame)


def _spot(name, fallback):
    o = bpy.data.objects.get(name)
    return tuple(o.location) if o else fallback


def _spin_wheel(wheel_pivot, start, end, turns, reverse=False):
    wheel_pivot.rotation_mode = 'XYZ'
    sgn = -1 if reverse else 1
    base = wheel_pivot.rotation_euler.y
    wheel_pivot.rotation_euler.y = base
    wheel_pivot.keyframe_insert("rotation_euler", frame=start)
    wheel_pivot.rotation_euler.y = base + sgn * D(360 * turns)
    wheel_pivot.keyframe_insert("rotation_euler", frame=end)
    if wheel_pivot.animation_data and wheel_pivot.animation_data.action:
        for fc in wheel_pivot.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


def run_wheel(arm, wheel_pivot=None, start=60, end=150, turns=5, chaos=False, expression="glare", travel=12):
    """Hamedes walks into the low running wheel (Wheel_Run_Spot), runs inside the drum while
    Wheel_Spin_Pivot spins, then hops back home. chaos=True: frantic spin, manic expression,
    bigger bounces (spinning out)."""
    wheel_pivot = wheel_pivot or bpy.data.objects["Wheel_Spin_Pivot"]
    spot = _spot("Wheel_Run_Spot", (-0.64, 0.60, 0.0))
    home = tuple(arm.location)
    move_to(arm, start - travel, home)
    move_to(arm, start, (spot[0], spot[1], 0.0))
    hop = 0.07 if chaos else 0.035
    f, i = start, 0
    step = 2 if chaos else 3
    while f <= end:
        up = hop if i % 2 == 0 else 0.0
        _root(arm, loc=(0, 0, up), rot=(D(-5 if i % 2 == 0 else 3), 0, D(4 if (chaos and i % 2) else 0)))
        _key_motion(arm, f)
        f += step
        i += 1
    motion_rest(arm, end + 4)
    _spin_wheel(wheel_pivot, start, end, turns * (2 if chaos else 1))
    move_to(arm, end + 6, (spot[0], spot[1], 0.0))
    move_to(arm, end + 6 + travel, home)
    if expression:
        key_expression_hold("chaotic" if chaos else expression, start, arm)
        key_expression_hold("chaotic" if chaos else expression, end, arm)
        key_expression_hold("neutral", end + 6 + travel, arm)


def drink_water(arm, start=60, sips=4, expression="neutral", travel=12):
    """Hamedes walks to Water_Drink_Spot under the lowered sipper, tilts his head up and
    bobs/jiggles while drinking. Returns home after."""
    spot = _spot("Water_Drink_Spot", (1.02, 0.51, 0.0))
    home = tuple(arm.location)
    move_to(arm, start - travel, home)
    move_to(arm, start, (spot[0], spot[1], 0.0))
    head = _pb(arm, "head")
    # rear up slightly on hind legs and look up at the spout
    _root(arm, rot=(D(-10), 0, 0), loc=(0, 0, 0.03))
    _key_motion(arm, start + 6)
    _head_pitch(arm, 0, start, 0)
    _head_pitch(arm, D(-32), start + 6, 0)
    f = start + 8
    for i in range(sips * 2):
        bob = 0.025 if i % 2 == 0 else 0.0
        _root(arm, rot=(D(-14), 0, 0), loc=(0, 0, 0.02 + bob), scale=(1.0 + 0.015 * (i % 2), 1.0, 1.0 - 0.01 * (i % 2)))
        _key_motion(arm, f)
        f += 4
    _root(arm, rot=(D(-14), 0, 0), loc=(0, 0, 0.02))
    _key_motion(arm, f + 2)
    motion_rest(arm, f + 8)
    _head_pitch(arm, 0, f + 8, 0)
    move_to(arm, f + 10, (spot[0], spot[1], 0.0))
    move_to(arm, f + 10 + travel, home)
    if expression:
        key_expression_hold(expression, start, arm)
        key_expression_hold(expression, f + 10 + travel, arm)
    return f + 10 + travel


def dig_bedding(arm, start=60, kicks=5, expression="glare", tuft_prefix="Bedding_Tuft_"):
    """Head-down digging: Hamedes leans forward, bobs his body, and nearby bedding tufts
    fly up and land behind him."""
    motion_rest(arm, start - 4)
    _root(arm, rot=(D(-24), 0, 0), loc=(0, 0.10, -0.05))
    _key_motion(arm, start + 4)
    _head_pitch(arm, D(28), start - 4, 0)
    _head_pitch(arm, D(28), start + 4, 28)
    f = start + 6
    for i in range(kicks * 2):
        k = i % 2
        _root(arm, rot=(D(-24 - 9 * k), 0, D(3 if k else -3)), loc=(0, 0.10 + 0.04 * k, -0.05 - 0.02 * k))
        _key_motion(arm, f)
        f += 3
    motion_rest(arm, f + 8)
    _head_pitch(arm, 0, f + 8, 0)
    # kick tufts: pick the ones in front of / beside him
    tufts = sorted([o for o in bpy.data.objects if o.name.startswith(tuft_prefix)], key=lambda o: o.name)
    for j, t in enumerate(tufts[:6]):
        base = t.location.copy()
        t0 = start + 6 + j * 3
        t.location = base
        t.keyframe_insert("location", frame=t0)
        t.location = (base.x + (0.25 if base.x >= 0 else -0.25), base.y - 0.35, base.z + 0.55 + 0.08 * (j % 3))
        t.keyframe_insert("location", frame=t0 + 5)
        t.location = (base.x + (0.45 if base.x >= 0 else -0.45), base.y - 0.6, base.z)
        t.keyframe_insert("location", frame=t0 + 11)
    mound = bpy.data.objects.get("Bedding_Mound")
    if mound:
        mound.keyframe_insert("scale", frame=start + 4)
        mound.scale = (1.15, 1.15, 0.7)
        mound.keyframe_insert("scale", frame=start + 12)
        mound.scale = (1.0, 1.0, 1.0)
        mound.keyframe_insert("scale", frame=f + 8)
    if expression:
        key_expression_hold(expression, start, arm)
        key_expression_hold("chaotic", start + 8, arm)
        key_expression_hold("glare", f + 8, arm)
    return f + 8


def climb_bars(arm, start=60, side="back", height=1.35, expression="chaotic", hold=12):
    """Hamedes grabs the bars and climbs up: moves to the back (or side) bars, turns to face them,
    and shimmies upward with little paw-over-paw bobs. Ends clinging at 'height'."""
    home = tuple(arm.location)
    if side == "back":
        target, turn = (0.0, 0.78, 0.0), 180
    elif side == "left":
        target, turn = (-0.85, 0.2, 0.0), -90
    else:
        target, turn = (0.85, 0.2, 0.0), 90
    move_to(arm, start, home)
    move_to(arm, start + 12, target, turn)
    f = start + 14
    steps = 5
    for i in range(steps + 1):
        z = height * i / steps
        sway = 0.03 if i % 2 else -0.03
        _root(arm, loc=(sway, 0.0, z), rot=(D(-8), D(6 if i % 2 else -6), 0))
        for pb_name in ("arm_L", "arm_R"):
            pb = _pb(arm, pb_name)
            pb.rotation_euler = (D(-70 if (i % 2 == (0 if pb_name == "arm_L" else 1)) else -30), 0, 0)
            pb.keyframe_insert("rotation_euler", frame=f)
        _key_motion(arm, f)
        f += 5
    _key_motion(arm, f + hold)
    if expression:
        key_expression_hold(expression, start + 12, arm)
        key_expression_hold(expression, f + hold, arm)
    return f + hold


def open_door_escape(arm, door_pivot=None, start=60, expression="chaotic"):
    """Escape scene: the right-side door swings open on Cage_Door_Pivot, Hamedes climbs the
    right bars, squeezes out through the doorway and drops outside. Disables the hidden right
    collision proxy is NOT needed because the proxy stays; the escape is keyframed above/through
    the doorway, so for a clean exit the helper turns off CageCol_Right collision during the exit."""
    door_pivot = door_pivot or bpy.data.objects["Cage_Door_Pivot"]
    door_pivot.rotation_mode = 'XYZ'
    door_pivot.rotation_euler.z = 0
    door_pivot.keyframe_insert("rotation_euler", frame=start)
    door_pivot.rotation_euler.z = D(105)   # positive Z swings the door OUTWARD
    door_pivot.keyframe_insert("rotation_euler", frame=start + 14)
    proxy = bpy.data.objects.get("CageCol_Right")
    if proxy is not None:
        for m in proxy.modifiers:
            if m.type == 'COLLISION':
                m.show_viewport = False
                m.show_render = False
    top = climb_bars(arm, start + 6, side="right", height=0.75, expression=expression, hold=4)
    # squeeze through the doorway and drop outside
    move_to(arm, top, (0.85, 0.2, 0.0), 90)
    _root(arm, loc=(0, 0, 0.75))
    _key_motion(arm, top)
    move_to(arm, top + 10, (1.75, 0.1, 0.0), 90)
    _root(arm, loc=(0, 0, 0.55))
    _key_motion(arm, top + 10)
    move_to(arm, top + 18, (2.35, -0.1, 0.0), 40)
    motion_rest(arm, top + 18)
    if expression:
        key_expression_hold("chaotic", top + 10, arm)
        key_expression_hold("glare", top + 20, arm)
    return top + 20


def eat_from_bowl(arm, start=60, bites=4, expression="neutral", travel=12):
    """Hamedes walks to the food bowl (FoodBowl_Root), leans down and bobs while munching."""
    bowl = _spot("FoodBowl_Root", (0.98, -0.78, 0.0))
    home = tuple(arm.location)
    target = (bowl[0] - 0.55, bowl[1] + 0.1, 0.0)
    move_to(arm, start - travel, home)
    move_to(arm, start, target, 60)
    f = start + 4
    for i in range(bites * 2):
        k = i % 2
        _root(arm, rot=(D(18 * k), 0, 0), loc=(0, -0.03 * k, -0.02 * k))
        _key_motion(arm, f)
        f += 4
    motion_rest(arm, f + 4)
    move_to(arm, f + 6, target, 60)
    move_to(arm, f + 6 + travel, home, 0)
    if expression:
        key_expression_hold(expression, start, arm)
    return f + 6 + travel


REACTIONS.update({
    "run_wheel": run_wheel,
    "drink_water": drink_water,
    "dig_bedding": dig_bedding,
    "climb_bars": climb_bars,
    "open_door_escape": open_door_escape,
    "eat_from_bowl": eat_from_bowl,
})
