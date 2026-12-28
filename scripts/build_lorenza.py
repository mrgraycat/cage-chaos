"""Build fresh, high-craft faceted low-poly 3D Blender rig for Lorenza (Cage Chaos).

Outputs: /workspace/cage-chaos/rigs/lorenza.blend
Collection: Lorenza
Armature:   Lorenza_Rig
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

OUT_BLEND = "/workspace/cage-chaos/rigs/lorenza.blend"

PALETTE = {
    "skin":     "#D29870",
    "nosec":    "#CC9068",
    "blush":    "#DC8C74",
    "romper":   "#523528",
    "hair":     "#583E2F",
    "brow":     "#3A251A",
    "lash":     "#180E0B",
    "sclera":   {"hex_color": "#FAF8F4", "roughness": 0.40, "specular": 0.35},
    "iris":     "#52311A",
    "iris_d":   "#311C0E",
    "pupil":    {"hex_color": "#110A07", "roughness": 0.25, "specular": 0.45},
    "glint":    {"hex_color": "#FFFFFF", "roughness": 0.10, "emission": 1.20},
    "lip":      "#B25E53",
    "teeth":    {"hex_color": "#F8F6F2", "roughness": 0.40},
    "boot":     "#BC9970",
    "boot_in":  "#785A3B",
    "sole":     "#573D2D",
}

SD = (1, -1)
LR = {1: "L", -1: "R"}
X = lambda s, v: (s * v[0], v[1], v[2])


def build():
    # 9.06 design units * 0.184 = 1.667 m tall
    ch = LowPolyChar("Lorenza", "Lorenza_Rig", scale=0.184, palette=PALETTE)

    SH = (0.88, 0.02, 6.76)
    EL = (1.18, 0.05, 5.52)
    WR = (1.36, -0.08, 4.38)
    HIP = (0.44, 0.02, 4.56)
    KN = (0.42, -0.03, 2.58)
    AN = (0.43, 0.07, 0.88)
    TOE = (0.46, -0.56, 0.18)

    # 1. PRETTY HEART-SHAPED STYLIZED FACE & GRACEFUL NECK
    def head_sdf(p):
        cranium = sd_ellipsoid(p, (0.0, 0.06, 8.18), (0.49, 0.54, 0.53))
        lower_face = sd_ellipsoid(p, (0.0, -0.10, 7.79), (0.37, 0.40, 0.34))
        chin = sd_ellipsoid(p, (0.0, -0.35, 7.50), (0.145, 0.135, 0.105))
        cheeks = [sd_ellipsoid(p, (s * 0.23, -0.31, 7.86), (0.19, 0.18, 0.16)) for s in SD]
        neck = sd_capsule(p, (0.0, 0.07, 6.86), (0.0, 0.05, 7.64), 0.198, 0.182)
        d = smin(0.18, cranium, lower_face, chin, *cheeks)
        d = smin(0.10, d, neck)
        sockets = [sd_ellipsoid(p, (s * 0.198, -0.48, 8.01), (0.155, 0.095, 0.115)) for s in SD]
        d = ssub(0.045, d, np.minimum(sockets[0], sockets[1]))
        return d

    bm_head = sdf_to_bmesh(head_sdf, (-0.70, -0.72, 6.76), (0.70, 0.72, 8.90), target_tris=560, res=118, smooth_iters=2)
    for s in SD:
        cut_region(
            bm_head,
            f"blush_{s}",
            lambda pts, s=s: 0.112 - np.linalg.norm((pts - V(s * 0.30, -0.42, 7.81)) * V(0.85, 0.55, 1.25), axis=1),
            snap=0.05,
        )

    ch.add_mesh(
        "head",
        bm_head,
        lambda C, N, R: np.where((R["blush_1"] > 0) | (R["blush_-1"] > 0), "blush", "skin").astype(object),
        [("head", 0.90), ("neck", 0.42), ("chest", 0.32)],
        tone_jitter=0.028,
    )

    def nose_sdf(p):
        bridge = sd_capsule(p, (0.0, -0.47, 8.01), (0.0, -0.575, 7.86), 0.026, 0.050)
        wings = [sd_ellipsoid(p, (s * 0.044, -0.515, 7.845), (0.036, 0.044, 0.032)) for s in SD]
        return smin(0.038, bridge, *wings)

    bm_nose = sdf_to_bmesh(nose_sdf, (-0.18, -0.72, 7.72), (0.18, -0.32, 8.18), target_tris=70, res=68, smooth_iters=1)
    ch.add_mesh("nose", bm_nose, "nosec", "head", tone_jitter=0.025)

    # 2. BIG GORGEOUS ALMOND DOE EYES, WINGED LASHES, ARCHED BROWS & WARM SMILE
    brow_shape = [
        (-0.145, -0.015),
        (-0.120,  0.024),
        ( 0.005,  0.050),
        ( 0.120,  0.028),
        ( 0.175, -0.018),
        ( 0.095,  0.004),
        ( 0.000,  0.014),
        (-0.095, -0.008),
    ]
    build_almond_eyes_and_brows(
        ch,
        head_sdf,
        eye_z=8.01,
        eye_x=0.198,
        eye_w=0.165,
        eye_h=0.122,
        iris_r=0.090,
        pupil_r=0.048,
        brow_z=8.24,
        brow_pts=brow_shape,
        lash_thick=0.032,
        lash_wing=0.050,
        tilt_deg=5.0,
    )

    build_smile_mouth(
        ch,
        head_sdf,
        z_center=7.675,
        half_w=0.152,
        half_h=0.058,
        lip_mat="lip",
        teeth_mat="teeth",
        smile_lift=0.044,
        y_offset=-0.016,
        bone_name="head",
        add_talk_keys=False,
    )

    # 3. GLAMOROUS LONG VOLUMINOUS CASCADING WAVY FACETED HAIR
    rng = np.random.default_rng(27)
    strands = []
    for start_deg, count, rad, z_end, r0, w_amp, w_freq in (
        (46, 12, 0.94, 5.75, 0.210, 0.095, 16.5),
        (72,  9, 0.84, 5.55, 0.195, 0.085, 15.5),
        (106, 7, 0.72, 5.45, 0.180, 0.075, 14.5),
    ):
        for i in range(count):
            az = math.radians(start_deg + (360.0 - 2.0 * start_deg) * i / max(count - 1, 1))
            sx, sy = math.sin(az), -math.cos(az)
            dz = float(rng.uniform(-0.14, 0.22))
            is_front = (i in (0, 1, count - 2, count - 1)) and start_deg < 80
            def y_at(q, sy=sy, is_front=is_front):
                val = 0.12 + sy * q * 0.68
                return min(val, -0.22) if is_front else val
            strands.append(
                make_wave_strand(
                    [
                        (sx * 0.18 + 0.03, 0.02 + sy * 0.26, 8.76),
                        (sx * 0.54,        0.08 + sy * 0.48, 8.50),
                        (sx * 0.74,        0.10 + sy * 0.56, 7.92),
                        (sx * rad * 0.92,  y_at(rad * 0.90), 7.22),
                        (sx * (rad + 0.06), y_at(rad),       6.52),
                        (sx * (rad + 0.02), y_at(rad) + 0.04, z_end + dz),
                    ],
                    r0=r0,
                    r1=0.045,
                    steps=18,
                    wave_amp=w_amp,
                    wave_freq=w_freq,
                    phase=float(rng.random() * 6.28),
                    side_amp_ratio=0.62,
                )
            )

    def hair_sdf(p):
        dz = np.maximum(p[..., 2] - 8.50 + 0.42 * np.abs(p[..., 0] - 0.03), 0.0)
        cap = smax(
            0.055,
            sd_ellipsoid(p, (0.0, 0.11, 8.26), (0.62, 0.68, 0.62)),
            -(p[..., 1] + 0.28 + 3.0 * dz),
            7.45 - p[..., 2],
        )
        back_cascade = sd_ellipsoid(p, (0.0, 0.42, 7.05), (0.72, 0.28, 1.05))
        return smin(0.055, cap, back_cascade, sd_strands(p, strands, blend_k=0.035))

    def hair_weights(pts):
        t = np.clip((7.45 - pts[:, 2]) / 1.45, 0.0, 1.0)
        return {"head": 1.0 - t, "hair_back": t}

    bm_hair = sdf_to_bmesh(hair_sdf, (-1.45, -1.05, 5.20), (1.45, 1.25, 9.20), target_tris=1550, res=125, smooth_iters=1)
    ch.add_mesh("hair", bm_hair, "hair", hair_weights, tone_jitter=0.075)

    # 4. SMOOTH CURVY HOURGLASS BODY + FITTED DARK-BROWN ROMPER
    def body_sdf(p):
        # Smooth continuous hourglass taper (no hip shelf!)
        ribcage = sd_ellipsoid(p, (0.0, 0.03, 6.24), (0.62, 0.40, 0.66))
        waist = sd_capsule(p, (0.0, 0.03, 6.02), (0.0, 0.03, 5.10), 0.51, 0.56, scale=(1.0, 0.70, 1.0))
        hips = sd_ellipsoid(p, (0.0, 0.04, 4.62), (0.81, 0.54, 0.66))
        bust = [sd_ellipsoid(p, (s * 0.27, -0.28, 6.22), (0.31, 0.28, 0.28)) for s in SD]
        glutes = [sd_ellipsoid(p, (s * 0.37, 0.26, 4.54), (0.41, 0.36, 0.44)) for s in SD]
        clav = [sd_capsule(p, (s * 0.14, 0.05, 6.92), (s * 0.80, 0.02, 6.76), 0.155, 0.195) for s in SD]
        neck_b = sd_capsule(p, (0.0, 0.07, 6.72), (0.0, 0.07, 7.22), 0.198, 0.186)

        d = smin(0.40, ribcage, waist, hips)
        d = smin(0.14, d, *bust, *glutes)
        d = smin(0.18, d, *clav, neck_b)

        for s in SD:
            hip_p = X(s, HIP)
            kn_p = X(s, KN)
            an_p = (s * 0.43, 0.07, 1.05)
            # Smooth continuous athletic curves from hip -> thigh -> knee -> calf
            thigh = sd_capsule(p, hip_p, kn_p, 0.465, 0.305)
            outer_thigh = sd_ellipsoid(p, (s * 0.51, 0.01, 3.88), (0.33, 0.36, 0.70))
            shin = sd_capsule(p, kn_p, an_p, 0.288, 0.168)
            calf = sd_ellipsoid(p, (s * 0.43, 0.10, 1.94), (0.255, 0.275, 0.56))
            leg = smin(0.18, thigh, outer_thigh, shin, calf)

            # Toned, graceful feminine arms (no spindly sticks!)
            delt = sd_ellipsoid(p, X(s, SH), (0.245, 0.250, 0.265))
            u_arm = sd_capsule(p, X(s, SH), X(s, EL), 0.240, 0.185)
            l_arm = sd_capsule(p, X(s, EL), X(s, WR), 0.185, 0.132)
            arm = smin(0.11, delt, u_arm, l_arm)

            d = smin(0.08, smin(0.12, d, leg), arm)
        return d

    bm_body = sdf_to_bmesh(
        body_sdf, (-1.80, -0.85, 0.85), (1.80, 0.95, 7.35),
        target_tris=1850, res=155, smooth_iters=2, facet_ripple=0.0
    )

    arm_sep = lambda pts: np.interp(pts[:, 2], [4.3, 4.9, 5.5, 6.1, 6.5, 7.0], [1.18, 1.12, 0.92, 0.74, 0.66, 0.60])
    cut_region(bm_body, "arm", lambda pts: arm_sep(pts) - np.abs(pts[:, 0]), snap=0.08)
    cut_region(bm_body, "hem", lambda pts: pts[:, 2] - (3.88 + 0.06 * np.abs(pts[:, 0])), snap=0.08)
    cut_region(
        bm_body,
        "neck",
        lambda pts: np.where(
            pts[:, 1] < 0.06,
            6.44 + 0.42 * np.minimum(np.abs(pts[:, 0]), 0.36),
            6.58,
        ) - pts[:, 2],
        snap=0.08,
    )
    cut_region(bm_body, "strap_in", lambda pts: np.abs(pts[:, 0]) - 0.32, snap=0.06)
    cut_region(bm_body, "strap_out", lambda pts: 0.56 - np.abs(pts[:, 0]), snap=0.06)

    def body_col(C, N, R):
        in_strap = (R["strap_in"] > 0) & (R["strap_out"] > 0) & (C[:, 2] > 6.30)
        in_romper = (R["hem"] > 0) & (R["arm"] > 0) & ((R["neck"] > 0) | in_strap)
        return np.where(in_romper, "romper", "skin").astype(object)

    body_weights = [
        ("chest", 0.72), ("spine", 0.70), ("pelvis", 0.82),
        ("shoulder_L", 0.32), ("shoulder_R", 0.32),
        ("upper_arm_L", 0.24), ("upper_arm_R", 0.24),
        ("lower_arm_L", 0.18), ("lower_arm_R", 0.18),
        ("thigh_L", 0.46), ("thigh_R", 0.46),
        ("shin_L", 0.28), ("shin_R", 0.28),
    ]
    ch.add_mesh("body", bm_body, body_col, body_weights, tone_jitter=0.045)

    for s in SD:
        build_faceted_hand(ch, s, X(s, WR), V(*X(s, WR)) - V(*X(s, EL)), hand_scale=0.88, skin_mat="skin")

    # 5. STYLISH TAN FACETED HEELED ANKLE BOOTS (structured ankle cuff + block heel)
    for s in SD:
        side = LR[s]
        ax = s * 0.43

        def boot_sdf(p, ax=ax, s=s):
            shaft = sd_capsule(p, (ax, 0.07, 1.48), (ax, 0.07, 0.56), 0.238, 0.208)
            vamp = sd_capsule(p, (ax, 0.06, 0.52), (ax + s * 0.04, -0.48, 0.17), 0.210, 0.165, scale=(1.0, 1.0, 0.84))
            toe = sd_ellipsoid(p, (ax + s * 0.05, -0.58, 0.16), (0.175, 0.19, 0.132))
            heel = sd_box(p, (ax, 0.16, 0.26), (0.145, 0.145, 0.26), radius=0.03)
            d = smin(0.08, shaft, vamp, toe)
            d = smin(0.04, d, heel)
            arch_cut = sd_box(p, (ax, -0.07, 0.07), (0.28, 0.11, 0.095), radius=0.02)
            d = ssub(0.02, d, arch_cut)
            cuff_top = 1.46 + 0.045 * (p[..., 1] - 0.07)
            return smax(0.02, d, p[..., 2] - cuff_top, 0.0 - p[..., 2])

        bm_boot = sdf_to_bmesh(
            boot_sdf, (ax - 0.36, -0.86, -0.04), (ax + 0.36, 0.44, 1.58),
            target_tris=250, res=80, smooth_iters=1
        )
        cut_region(bm_boot, "sole", lambda pts: 0.075 - pts[:, 2], snap=0.05)

        def boot_col(C, N, R):
            out = np.full(len(C), "boot", dtype=object)
            out[R["sole"] > 0] = "sole"
            out[(C[:, 2] > 1.40) & (N[:, 2] > 0.65)] = "boot_in"
            return out

        ch.add_mesh(f"boot_{side}", bm_boot, boot_col, f"foot_{side}", tone_jitter=0.048)

    # 6. FULL-BODY ARMATURE & CHILL CAMEO REACTION PRESETS
    add_human_skeleton(
        ch,
        pelvis_z=4.56,
        spine_z=5.38,
        chest_z=6.18,
        neck_z=6.92,
        head_top_z=8.70,
        sh=SH,
        el=EL,
        wr=WR,
        hip=HIP,
        kn=KN,
        an=AN,
        toe=TOE,
        hair_back_seg=((0.0, 0.32, 7.60), (0.0, 0.36, 5.80)),
    )

    presets = {
        "neutral": {},
        "chill_smile": {
            "head": {"rot_deg": [4, 7, -8]},
            "mouth_keys": {"smile_big": 0.65},
        },
        "head_tilt": {
            "head": {"rot_deg": [5, 14, -6]},
            "hair_back": {"rot_deg": [0, -8, 0]},
            "brow_L": {"loc": [0, 0, 0.008]},
            "brow_R": {"loc": [0, 0, 0.008]},
        },
        "glance_cage": {
            "head": {"rot_deg": [5, 4, 22]},
            "eye_L": {"rot_deg": [4, 0, 14]},
            "eye_R": {"rot_deg": [4, 0, 14]},
        },
        "amused": {
            "head": {"rot_deg": [3, -8, 10]},
            "eyelid_L": {"rot_deg": [18, 0, 0]},
            "eyelid_R": {"rot_deg": [18, 0, 0]},
            "mouth_keys": {"smirk": 0.75},
        },
        "blink": {
            "eyelid_L": {"rot_deg": [78, 0, 0]},
            "eyelid_R": {"rot_deg": [78, 0, 0]},
        },
    }

    arm = ch.finalize(OUT_BLEND, pose_presets=presets)
    print(f"[Lorenza] Saved {OUT_BLEND} | bones={len(arm.data.bones)} | meshes={len(ch.objects)}")


if __name__ == "__main__":
    build()
