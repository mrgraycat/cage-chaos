"""Build fresh, high-craft faceted low-poly 3D Blender rig for Benny (Cage Chaos).

Outputs: /workspace/cage-chaos/rigs/benny.blend
Collection: Benny
Armature:   Benny_Rig
"""

import math
import os
import sys
import numpy as np
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from cast_lowpoly_lib import (
    V,
    sd_ellipsoid,
    sd_capsule,
    sd_box,
    smin,
    smax,
    ssub,
    make_wave_strand,
    sd_strands,
    sdf_to_bmesh,
    cut_region,
    LowPolyChar,
    build_almond_eyes_and_brows,
    build_smile_mouth,
    build_faceted_hand,
    add_human_skeleton,
)

OUT_BLEND = "/workspace/cage-chaos/rigs/benny.blend"

PALETTE = {
    "skin":      "#C4885C",
    "nosec":     "#BE8155",
    "shirt":     "#EAE2D6",
    "shirt_d":   "#DCD3C4",
    "collar":    "#F0E9DE",
    "button":    "#CDC2B1",
    "pants":     "#434A53",
    "hair":      "#4C3528",
    "beard":     "#3A271D",
    "brow":      "#2E1D15",
    "lash":      "#20130D",
    "sclera":    {"hex_color": "#F8F6F2", "roughness": 0.42, "specular": 0.35},
    "iris":      "#613A1F",
    "iris_d":    "#3C2111",
    "pupil":     {"hex_color": "#130C09", "roughness": 0.28, "specular": 0.45},
    "glint":     {"hex_color": "#FFFFFF", "roughness": 0.10, "emission": 1.15},
    "lip":       "#965A46",
    "teeth":     {"hex_color": "#F6F4EF", "roughness": 0.42},
    "shoe":      "#F2EFE8",
    "sole":      "#DFD9CE",
    "lace":      "#D0C9BC",
    "gold":      {"hex_color": "#D9AC40", "roughness": 0.34, "metallic": 0.68, "specular": 0.58},
    "gold_face": {"hex_color": "#E8CA74", "roughness": 0.26, "metallic": 0.55, "specular": 0.60},
}

SD = (1, -1)
LR = {1: "L", -1: "R"}
X = lambda s, v: (s * v[0], v[1], v[2])


def build():
    # 9.18 design units * 0.20 = 1.836 m tall
    ch = LowPolyChar("Benny", "Benny_Rig", scale=0.20, palette=PALETTE)

    SH = (1.16, 0.02, 6.80)
    EL = (1.54, 0.04, 5.48)
    WR = (1.76, -0.10, 4.26)
    HIP = (0.44, 0.02, 4.52)
    KN = (0.48, -0.04, 2.52)
    AN = (0.50, 0.08, 0.68)
    TOE = (0.54, -0.68, 0.18)

    # 1. HEAD & NECK
    def head_sdf(p):
        cranium = sd_ellipsoid(p, (0.0, 0.05, 8.44), (0.52, 0.58, 0.56))
        jaw = sd_ellipsoid(p, (0.0, -0.10, 7.98), (0.42, 0.45, 0.40))
        chin = sd_ellipsoid(p, (0.0, -0.34, 7.74), (0.20, 0.19, 0.15))
        neck = sd_capsule(p, (0.0, 0.06, 7.05), (0.0, 0.03, 7.82), 0.31, 0.28)
        d = smin(0.20, cranium, jaw, chin, neck)
        cheeks = [sd_ellipsoid(p, (s * 0.25, -0.36, 8.15), (0.17, 0.15, 0.13)) for s in SD]
        brow_ridge = sd_ellipsoid(p, (0.0, -0.45, 8.48), (0.31, 0.10, 0.07))
        ears = [sd_ellipsoid(p, (s * 0.52, 0.04, 8.24), (0.07, 0.11, 0.16)) for s in SD]
        d = smin(0.08, d, *cheeks, brow_ridge)
        d = smin(0.04, d, *ears)
        sockets = [sd_ellipsoid(p, (s * 0.21, -0.51, 8.31), (0.15, 0.10, 0.10)) for s in SD]
        d = ssub(0.045, d, np.minimum(sockets[0], sockets[1]))
        return d

    bm_head = sdf_to_bmesh(head_sdf, (-0.75, -0.78, 6.90), (0.75, 0.78, 9.15), target_tris=580, res=118, smooth_iters=2)
    ch.add_mesh("head", bm_head, "skin", [("head", 0.95), ("neck", 0.45), ("chest", 0.35)], tone_jitter=0.035)

    def nose_sdf(p):
        bridge = sd_capsule(p, (0.0, -0.48, 8.38), (0.0, -0.64, 8.14), 0.042, 0.076)
        wings = [sd_ellipsoid(p, (s * 0.068, -0.55, 8.12), (0.052, 0.062, 0.048)) for s in SD]
        return smin(0.045, bridge, *wings)

    bm_nose = sdf_to_bmesh(nose_sdf, (-0.22, -0.82, 7.95), (0.22, -0.32, 8.55), target_tris=90, res=70, smooth_iters=1)
    ch.add_mesh("nose", bm_nose, "nosec", "head", tone_jitter=0.03)

    # 2. SCULPTED FULL BEARD & MUSTACHE
    def beard_sdf(p):
        ax = np.abs(p[..., 0])
        y = p[..., 1]
        z = p[..., 2]
        cheek_top = np.interp(ax, [0.0, 0.14, 0.24, 0.36, 0.48, 0.56],
                              [8.05, 8.05, 7.98, 8.02, 8.14, 8.30])
        shell = smin(0.16, head_sdf(p) - 0.055, sd_ellipsoid(p, (0.0, -0.22, 7.77), (0.37, 0.38, 0.31)))
        d = smax(0.04, shell, z - cheek_top, y - (0.06 + 0.22 * (z - 7.9)), 7.48 - z)
        mouth_cut = sd_ellipsoid(p, (0.0, -0.55, 7.915), (0.175, 0.13, 0.062))
        d = ssub(0.025, d, mouth_cut)
        return d

    bm_beard = sdf_to_bmesh(beard_sdf, (-0.75, -0.85, 7.36), (0.75, 0.45, 8.50), target_tris=430, res=118, smooth_iters=1)
    ch.add_mesh("beard", bm_beard, "beard", [("head", 0.90), ("jaw", 0.35)], tone_jitter=0.065)

    # 3. HANDSOME ALMOND EYES, BOLD BROWS & CONFIDENT SMILE
    brow_shape = [
        (-0.160, -0.015),
        (-0.145,  0.050),
        (-0.015,  0.072),
        ( 0.125,  0.048),
        ( 0.180, -0.015),
        ( 0.100, -0.008),
        (-0.015,  0.004),
        (-0.115, -0.018),
    ]
    build_almond_eyes_and_brows(
        ch,
        head_sdf,
        eye_z=8.31,
        eye_x=0.205,
        eye_w=0.154,
        eye_h=0.104,
        iris_r=0.076,
        pupil_r=0.040,
        brow_z=8.47,
        brow_pts=brow_shape,
        lash_thick=0.022,
        lash_wing=0.010,
        tilt_deg=1.5,
    )

    build_smile_mouth(
        ch,
        lambda p: np.minimum(head_sdf(p), beard_sdf(p)),
        z_center=7.915,
        half_w=0.160,
        half_h=0.058,
        lip_mat="lip",
        teeth_mat="teeth",
        smile_lift=0.040,
        y_offset=-0.018,
        bone_name="jaw",
        add_talk_keys=True,
    )

    # 4. THICK SCULPTED WAVY HAIR (jaw/collar-length framing, swept crown)
    rng = np.random.default_rng(19)
    strands = []
    for start_deg, count, rad, z_end, r0 in (
        (58, 13, 0.72, 7.64, 0.185),
        (82, 10, 0.62, 7.50, 0.165),
    ):
        for i in range(count):
            az = math.radians(start_deg + (360.0 - 2.0 * start_deg) * i / max(count - 1, 1))
            sx, sy = math.sin(az), -math.cos(az)
            dz = float(rng.uniform(-0.08, 0.10))
            strands.append(
                make_wave_strand(
                    [
                        (sx * 0.18 + 0.05, 0.05 + sy * 0.22, 8.98),
                        (sx * 0.52 + 0.03, 0.08 + sy * 0.52, 8.80),
                        (sx * rad * 0.94,  0.10 + sy * rad * 0.85, 8.34),
                        (sx * rad * 0.96,  0.12 + sy * rad * 0.86, 7.92),
                        (sx * rad * 0.88,  0.14 + sy * rad * 0.84, z_end + dz),
                    ],
                    r0=r0,
                    r1=0.052,
                    steps=13,
                    wave_amp=0.068,
                    wave_freq=10.5,
                    phase=float(rng.random() * 6.28),
                )
            )

    for s in SD:
        for k, (yy, zz) in enumerate(((-0.34, 8.90), (-0.12, 9.02), (0.14, 9.02))):
            strands.append(
                make_wave_strand(
                    [
                        (0.08 + s * 0.04, yy, zz),
                        (0.08 + s * 0.36, yy - 0.08, zz + 0.01),
                        (s * 0.62, yy + 0.02, zz - 0.26),
                        (s * 0.72, yy + 0.12, zz - 0.64),
                    ],
                    r0=0.170,
                    r1=0.072,
                    steps=9,
                    wave_amp=0.045,
                    wave_freq=9.0,
                    phase=k * 1.8 + s,
                )
            )

    def hair_sdf(p):
        forehead_cut = -(p[..., 1] + 0.36 + 2.6 * np.maximum(p[..., 2] - 8.70 + 0.28 * np.abs(p[..., 0] - 0.08), 0.0))
        cap = smax(0.06, sd_ellipsoid(p, (0.0, 0.12, 8.52), (0.60, 0.64, 0.60)), forehead_cut)
        back_vol = sd_ellipsoid(p, (0.0, 0.36, 7.98), (0.56, 0.32, 0.46))
        return smin(0.055, cap, back_vol, sd_strands(p, strands, blend_k=0.035))

    bm_hair = sdf_to_bmesh(hair_sdf, (-1.15, -0.95, 7.20), (1.15, 1.25, 9.45), target_tris=1050, res=115, smooth_iters=1)
    ch.add_mesh("hair", bm_hair, "hair", "head", tone_jitter=0.075)

    # 5. TAILORED OFF-WHITE BUTTON-UP SHIRT (crisp V-taper + rolled cuffs)
    def shirt_sdf(p):
        upper_chest = sd_ellipsoid(p, (0.0, 0.02, 6.36), (1.02, 0.56, 0.80))
        torso_taper = sd_capsule(p, (0.0, 0.02, 6.18), (0.0, 0.02, 4.55), 0.86, 0.72, scale=(1.0, 0.64, 1.0))
        traps = [sd_capsule(p, (s * 0.22, 0.05, 7.20), (s * 1.06, 0.02, 6.84), 0.26, 0.28) for s in SD]
        pecs = [sd_ellipsoid(p, (s * 0.42, -0.34, 6.46), (0.44, 0.24, 0.30)) for s in SD]
        d = smin(0.28, upper_chest, torso_taper, *traps)
        d = smin(0.14, d, *pecs)

        for s in SD:
            sh_p = X(s, SH)
            el_p = X(s, EL)
            roll_p = tuple(V(*el_p) + (V(*X(s, WR)) - V(*el_p)) * 0.16)
            delt = sd_ellipsoid(p, (s * 1.14, 0.02, 6.76), (0.34, 0.35, 0.36))
            sleeve = sd_capsule(p, sh_p, roll_p, 0.34, 0.27)
            # Crisp visible rolled sleeve cuff
            cuff = sd_capsule(p, el_p, roll_p, 0.325, 0.315)
            arm_s = smin(0.14, delt, sleeve)
            arm_s = smin(0.04, arm_s, cuff)
            d = smin(0.14, d, arm_s)

        hem_z = 4.62 - 0.15 * np.cos(np.clip(np.abs(p[..., 0]), 0.0, 1.0) * 3.0)
        d = smax(0.04, d, np.where(np.abs(p[..., 0]) < 1.15, hem_z - p[..., 2], -9.0))
        return d

    bm_shirt = sdf_to_bmesh(
        shirt_sdf, (-2.15, -0.95, 4.25), (2.15, 0.95, 7.55),
        target_tris=1250, res=135, smooth_iters=2, facet_ripple=0.0
    )

    v_width = lambda pts: np.where(pts[:, 1] < 0.02, 0.38 * (pts[:, 2] - 6.08) / 1.15, -1.0)
    cut_region(bm_shirt, "va", lambda pts: v_width(pts) - pts[:, 0], snap=0.08)
    cut_region(bm_shirt, "vb", lambda pts: v_width(pts) + pts[:, 0], snap=0.08)
    cut_region(bm_shirt, "pa", lambda pts: 0.070 - pts[:, 0], snap=0.05)
    cut_region(bm_shirt, "pb", lambda pts: pts[:, 0] + 0.070, snap=0.05)

    def shirt_color(C, N, R):
        out = np.full(len(C), "shirt", dtype=object)
        placket = (R["pa"] > 0) & (R["pb"] > 0) & (C[:, 1] < 0.0) & (C[:, 2] < 6.18) & (N[:, 1] < -0.15)
        out[placket] = "shirt_d"
        vneck = (R["va"] > 0) & (R["vb"] > 0) & (C[:, 2] > 6.08)
        out[vneck] = "skin"
        return out

    shirt_weights = [
        ("chest", 0.95), ("spine", 0.85), ("pelvis", 0.70),
        ("shoulder_L", 0.48), ("shoulder_R", 0.48),
        ("upper_arm_L", 0.38), ("upper_arm_R", 0.38),
        ("lower_arm_L", 0.22), ("lower_arm_R", 0.22),
    ]
    ch.add_mesh("shirt", bm_shirt, shirt_color, shirt_weights, tone_jitter=0.05)

    # Crisp raised folded pointed shirt collar (stands out clearly around neck & V-neck!)
    def collar_sdf(p):
        back_band = sd_capsule(p, (-0.40, 0.24, 7.32), (0.40, 0.24, 7.32), 0.195, 0.195)
        sides = [
            sd_capsule(p, (s * 0.38, 0.18, 7.36), (s * 0.46, -0.22, 7.16), 0.135, 0.115)
            for s in SD
        ]
        # Distinct pointed collar lapels framing the open V-neck
        lapels = [
            sd_capsule(p, (s * 0.44, -0.20, 7.16), (s * 0.56, -0.36, 6.92), 0.115, 0.055)
            for s in SD
        ]
        d = smin(0.05, back_band, *sides, *lapels)
        neck_clear = sd_capsule(p, (0.0, 0.02, 6.80), (0.0, 0.02, 7.70), 0.27, 0.26)
        return ssub(0.02, d, neck_clear)

    bm_collar = sdf_to_bmesh(collar_sdf, (-0.75, -0.60, 6.75), (0.75, 0.55, 7.65), target_tris=220, res=85, smooth_iters=1)
    ch.add_mesh("collar", bm_collar, "collar", [("chest", 0.60), ("neck", 0.45)], tone_jitter=0.045)

    bm_btns = bmesh.new()
    for bz in (5.92, 5.56, 5.20, 4.84):
        ys = np.linspace(-0.70, -0.20, 80)
        pr = np.stack([np.zeros_like(ys), ys, np.full_like(ys, bz)], axis=-1)
        sy = float(ys[int(np.argmin(np.abs(shirt_sdf(pr))))])
        ret = bmesh.ops.create_cone(
            bm_btns, cap_ends=True, cap_tris=True, segments=6,
            radius1=0.038, radius2=0.036, depth=0.024
        )
        for v in ret["verts"]:
            v.co = Vector((v.co.x, v.co.z + sy - 0.012, v.co.y + bz))
    bmesh.ops.recalc_face_normals(bm_btns, faces=bm_btns.faces)
    ch.add_mesh("buttons", bm_btns, "button", [("chest", 0.8), ("spine", 0.8)], tone_jitter=0.03)

    # 6. MUSCULAR FACETED FOREARMS, HANDS & GOLD WATCH
    for s in SD:
        side = LR[s]
        el_p = X(s, EL)
        wr_p = X(s, WR)
        mid_p = tuple(V(*el_p) * 0.62 + V(*wr_p) * 0.38)

        def forearm_sdf(p, el_p=el_p, mid_p=mid_p, wr_p=wr_p):
            upper = sd_capsule(p, el_p, mid_p, 0.268, 0.242)
            lower = sd_capsule(p, mid_p, wr_p, 0.242, 0.162)
            return smin(0.08, upper, lower)

        lo_a = np.minimum(V(*el_p), V(*wr_p)) - 0.38
        hi_a = np.maximum(V(*el_p), V(*wr_p)) + 0.38
        bm_fa = sdf_to_bmesh(forearm_sdf, lo_a, hi_a, target_tris=190, res=66, smooth_iters=1)
        ch.add_mesh(f"forearm_{side}", bm_fa, "skin", f"lower_arm_{side}", tone_jitter=0.04)

        build_faceted_hand(ch, s, wr_p, V(*wr_p) - V(*el_p), hand_scale=1.02, skin_mat="skin")

    # Gold watch on right wrist (s = -1)
    el_r = V(*X(-1, EL))
    wr_r = V(*X(-1, WR))
    watch_c = el_r * 0.15 + wr_r * 0.85
    arm_dir = wr_r - el_r
    arm_dir = arm_dir / np.linalg.norm(arm_dir)

    def watch_sdf(p):
        band = sd_capsule(p, watch_c - arm_dir * 0.085, watch_c + arm_dir * 0.085, 0.192, 0.186)
        dial_c = watch_c + np.array([-0.155, -0.080, 0.01])
        bezel = sd_ellipsoid(p, dial_c, (0.055, 0.130, 0.130), rot_deg=(0, 0, -24))
        return smin(0.02, band, bezel)

    bm_watch = sdf_to_bmesh(watch_sdf, watch_c - 0.34, watch_c + 0.34, target_tris=130, res=64, smooth_iters=1)
    dial_center = watch_c + np.array([-0.175, -0.090, 0.01])
    cut_region(
        bm_watch,
        "face",
        lambda pts: 0.098 - np.linalg.norm((pts - dial_center) * np.array([1.6, 1.0, 1.0]), axis=1),
        snap=0.06,
    )
    ch.add_mesh(
        "gold_watch",
        bm_watch,
        lambda C, N, R: np.where(R["face"] > 0, "gold_face", "gold").astype(object),
        "lower_arm_R",
        tone_jitter=0.05,
    )

    # 7. CRISP SLIM DARK SLATE-GREY TROUSERS (zero horizontal banding!)
    def pants_sdf(p):
        pelvis = sd_ellipsoid(p, (0.0, 0.03, 4.54), (0.82, 0.51, 0.54))
        glutes = [sd_ellipsoid(p, (s * 0.35, 0.20, 4.38), (0.39, 0.33, 0.39)) for s in SD]
        d = smin(0.16, pelvis, *glutes)
        for s in SD:
            thigh = sd_capsule(p, X(s, HIP), X(s, KN), 0.45, 0.305)
            calf = sd_capsule(p, X(s, KN), (s * 0.50, 0.08, 0.72), 0.295, 0.200)
            calf_muscle = sd_ellipsoid(p, (s * 0.49, 0.10, 1.92), (0.25, 0.27, 0.54))
            leg = smin(0.12, thigh, calf, calf_muscle)
            d = smin(0.10, d, leg)
        return smax(0.03, d, 0.70 - p[..., 2])

    bm_pants = sdf_to_bmesh(
        pants_sdf, (-1.15, -0.75, 0.62), (1.15, 0.75, 5.15),
        target_tris=950, res=135, smooth_iters=2, facet_ripple=0.0
    )
    pants_weights = [
        ("pelvis", 0.90), ("spine", 0.45),
        ("thigh_L", 0.50), ("thigh_R", 0.50),
        ("shin_L", 0.34), ("shin_R", 0.34),
    ]
    ch.add_mesh("pants", bm_pants, "pants", pants_weights, tone_jitter=0.065)

    # 8. CRISP WHITE LOW-TOP SNEAKERS
    for s in SD:
        side = LR[s]
        ax = s * 0.50

        def shoe_sdf(p, ax=ax, s=s):
            ankle = sd_capsule(p, (ax, 0.08, 0.76), (ax, 0.06, 0.32), 0.185, 0.215)
            upper = sd_capsule(p, (ax, 0.12, 0.26), (ax + s * 0.05, -0.56, 0.20), 0.225, 0.205, scale=(1.0, 1.0, 0.78))
            toe = sd_ellipsoid(p, (ax + s * 0.06, -0.66, 0.18), (0.215, 0.23, 0.15))
            d = smin(0.10, ankle, upper, toe)
            return smax(0.025, d, 0.0 - p[..., 2])

        bm_shoe = sdf_to_bmesh(
            shoe_sdf, (ax - 0.38, -1.00, -0.04), (ax + 0.38, 0.45, 0.86),
            target_tris=240, res=74, smooth_iters=1
        )
        cut_region(bm_shoe, "sole", lambda pts: 0.115 - pts[:, 2], snap=0.06)
        cut_region(bm_shoe, "sock", lambda pts: pts[:, 2] - 0.66, snap=0.06)

        def shoe_col(C, N, R):