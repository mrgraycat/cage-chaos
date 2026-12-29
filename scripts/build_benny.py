"""Build high-craft, likeness-faithful faceted low-poly 3D Blender rig for Benny (Cage Chaos v3).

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
    add_human_skeleton,
)

OUT_BLEND = "/workspace/cage-chaos/rigs/benny.blend"

PALETTE = {
    "skin":      {"hex_color": "#CD8E60", "roughness": 0.72, "specular": 0.24},
    "skin_sh":   {"hex_color": "#BC7E52", "roughness": 0.74, "specular": 0.22},
    "nosec":     {"hex_color": "#BE7E52", "roughness": 0.72, "specular": 0.24},
    "shirt":     {"hex_color": "#E2D8C9", "roughness": 0.80, "specular": 0.16},
    "shirt_d":   {"hex_color": "#D1C5B3", "roughness": 0.82, "specular": 0.14},
    "collar":    {"hex_color": "#EAE1D3", "roughness": 0.78, "specular": 0.18},
    "cuff":      {"hex_color": "#E7DDD0", "roughness": 0.78, "specular": 0.18},
    "button":    {"hex_color": "#BFB49F", "roughness": 0.55, "specular": 0.32},
    "pants":     {"hex_color": "#454D57", "roughness": 0.84, "specular": 0.16},
    "hair":      {"hex_color": "#39281E", "roughness": 0.82, "specular": 0.20},
    "beard":     {"hex_color": "#2E1F16", "roughness": 0.85, "specular": 0.16},
    "brow":      {"hex_color": "#261810", "roughness": 0.82, "specular": 0.18},
    "lash":      {"hex_color": "#1C1009", "roughness": 0.70, "specular": 0.22},
    "sclera":    {"hex_color": "#F7F5F0", "roughness": 0.36, "specular": 0.38},
    "iris":      {"hex_color": "#3A1E0D", "roughness": 0.30, "specular": 0.44},
    "iris_d":    {"hex_color": "#261206", "roughness": 0.28, "specular": 0.46},
    "pupil":     {"hex_color": "#100906", "roughness": 0.20, "specular": 0.50},
    "glint":     {"hex_color": "#FFFFFF", "roughness": 0.08, "emission": 1.25},
    "lip":       {"hex_color": "#9E6049", "roughness": 0.62, "specular": 0.28},
    "teeth":     {"hex_color": "#F8F6F2", "roughness": 0.36, "specular": 0.35},
    "shoe":      {"hex_color": "#EDE7DC", "roughness": 0.78, "specular": 0.20},
    "sole":      {"hex_color": "#D9D2C4", "roughness": 0.84, "specular": 0.16},
    "lace":      {"hex_color": "#BEB6A7", "roughness": 0.78, "specular": 0.18},
    "gold":      {"hex_color": "#CFA030", "roughness": 0.28, "metallic": 0.76, "specular": 0.64},
    "gold_face": {"hex_color": "#F2D87C", "roughness": 0.20, "metallic": 0.64, "specular": 0.70},
}

SD = (1, -1)
LR = {1: "L", -1: "R"}
X = lambda s, v: (s * v[0], v[1], v[2])


def build_sculpted_hand(ch, side_sign, wrist_pos, dir_vec, hand_scale=1.10, skin_mat="skin"):
    """Build a strong, compact, relaxed masculine A-pose faceted hand."""
    side = "L" if side_sign > 0 else "R"
    w = V(*wrist_pos)
    d = V(*dir_vec)
    d = d / max(float(np.linalg.norm(d)), 1e-6)
    fwd = np.array([0.0, -1.0, 0.0])
    lat = np.cross(fwd, d)
    if np.linalg.norm(lat) < 1e-4:
        lat = np.array([side_sign, 0.0, 0.0])
    lat = lat / np.linalg.norm(lat) * (1.0 if (lat[0] * side_sign) >= 0 else -1.0)
    fwd = np.cross(d, lat)
    if fwd[1] > 0:
        fwd = -fwd
    fwd = fwd / np.linalg.norm(fwd)

    def pt(u_d, u_lat, u_fwd):
        return w + (d * u_d + lat * u_lat + fwd * u_fwd) * hand_scale

    def hand_sdf(p):
        palm_a = sd_capsule(p, pt(0.02, 0.00, 0.00), pt(0.29, 0.02, 0.00), 0.150 * hand_scale, 0.172 * hand_scale)
        palm_b = sd_ellipsoid(p, pt(0.18, 0.02, 0.00), (0.165 * hand_scale, 0.194 * hand_scale, 0.212 * hand_scale))
        palm = smin(0.06 * hand_scale, palm_a, palm_b)

        th_base = sd_capsule(p, pt(0.09, -0.05, 0.10), pt(0.24, -0.11, 0.16), 0.072 * hand_scale, 0.060 * hand_scale)
        th_tip  = sd_capsule(p, pt(0.24, -0.11, 0.16), pt(0.36, -0.16, 0.14), 0.058 * hand_scale, 0.044 * hand_scale)
        thumb = smin(0.032 * hand_scale, th_base, th_tip)

        f_specs = [
            ( 0.088, 0.03, 0.19, 0.14, 0.056, 0.042),
            ( 0.029, 0.04, 0.21, 0.15, 0.057, 0.043),
            (-0.031, 0.04, 0.19, 0.14, 0.054, 0.040),
            (-0.088, 0.03, 0.15, 0.11, 0.048, 0.036),
        ]
        fingers = None
        for fo, lk, l1, l2, rb, rt in f_specs:
            p0 = pt(0.27, lk, fo)
            p1 = pt(0.27 + l1, lk - 0.05, fo - 0.01)
            p2 = pt(0.27 + l1 + l2, lk - 0.18, fo - 0.02)
            seg1 = sd_capsule(p, p0, p1, rb * hand_scale, (rb * 0.88) * hand_scale)
            seg2 = sd_capsule(p, p1, p2, (rb * 0.88) * hand_scale, rt * hand_scale)
            fg = smin(0.028 * hand_scale, seg1, seg2)
            fingers = fg if fingers is None else smin(0.028 * hand_scale, fingers, fg)

        return smin(0.046 * hand_scale, smin(0.036 * hand_scale, palm, fingers), thumb)

    c = pt(0.31, -0.02, 0.02)
    ext = 0.55 * hand_scale
    bm = sdf_to_bmesh(hand_sdf, c - ext, c + ext, target_tris=185, res=74, smooth_iters=1)
    ch.add_mesh(f"hand_{side}", bm, skin_mat, f"hand_{side}", tone_jitter=0.05)


def build():
    # ~9.00 design units * 0.20 = 1.80 m tall (exact natural heroic proportion!)
    ch = LowPolyChar("Benny", "Benny_Rig", scale=0.20, palette=PALETTE)

    # Head vertical shift vs v3 Pass 1 (-0.18) so neck is strong/proportionate & hair sits right above collar!
    HZ = -0.18

    # Balanced heroic athletic proportions: smooth downward-sloping shoulders + sleek tailored hips!
    SH  = (1.12, 0.02, 6.62)   # Clean natural downward-sloping broad athletic shoulders
    EL  = (1.40, 0.05, 5.48)   # Confident athletic arm line
    WR  = (1.44, -0.06, 4.26)  # Hands hang naturally beside tailored hips
    HIP = (0.40, 0.02, 4.54)   # Sleek tailored athletic hip line (zero pear flare!)
    KN  = (0.45, -0.04, 2.52)  # Clean athletic knee alignment
    AN  = (0.49, 0.06, 0.66)   # Natural confident stance
    TOE = (0.60, -0.74, 0.16)  # Slight outward sneaker angle

    # =========================================================================
    # 1. WARM HANDSOME MASCULINE HEAD WITH SOFTENED CHEEKBONES & STRONG NOSE
    # =========================================================================
    def head_sdf(p):
        cranium = sd_ellipsoid(p, (0.0, 0.05, 8.46 + HZ), (0.47, 0.54, 0.54))
        forehead = sd_ellipsoid(p, (0.0, -0.14, 8.56 + HZ), (0.39, 0.34, 0.30))
        # Smooth, warm midface & jaw — softened cheekbones (zero harsh cheek ledges!)
        midface = sd_ellipsoid(p, (0.0, -0.14, 8.15 + HZ), (0.41, 0.42, 0.33))
        jaw = sd_ellipsoid(p, (0.0, -0.09, 7.93 + HZ), (0.38, 0.43, 0.40))
        chin = sd_ellipsoid(p, (0.0, -0.31, 7.68 + HZ), (0.19, 0.19, 0.15))
        neck = sd_capsule(p, (0.0, 0.06, 6.68), (0.0, 0.03, 7.82 + HZ), 0.32, 0.275)
        upper_chest_skin = sd_ellipsoid(p, (0.0, -0.16, 6.76), (0.44, 0.36, 0.44))

        d = smin(0.22, cranium, forehead, midface, jaw, chin, neck, upper_chest_skin)

        brow_ridge = sd_ellipsoid(p, (0.0, -0.43, 8.46 + HZ), (0.30, 0.085, 0.055))
        # Subtle warm ears peeking cleanly under the temple locks
        ears = [sd_ellipsoid(p, (s * 0.48, 0.01, 8.17 + HZ), (0.072, 0.105, 0.155)) for s in SD]
        d = smin(0.10, d, brow_ridge)
        d = smin(0.035, d, *ears)

        # Clean eye sockets sized for expressive horizontal almond eyes
        sockets = [sd_ellipsoid(p, (s * 0.184, -0.495, 8.30 + HZ), (0.138, 0.066, 0.066)) for s in SD]
        d = ssub(0.042, d, np.minimum(sockets[0], sockets[1]))
        return d

    bm_head = sdf_to_bmesh(
        head_sdf, (-0.72, -0.76, 6.30), (0.72, 0.76, 9.14 + HZ),
        target_tris=520, res=128, smooth_iters=3
    )
    ch.add_mesh("head", bm_head, "skin", [("head", 0.95), ("neck", 0.48), ("chest", 0.38)], tone_jitter=0.048)

    # Bold, straight, sculpted faceted nose with clear bridge & trapezoidal tip (matches 28103b & real photo!)
    def nose_sdf(p):
        bridge = sd_capsule(p, (0.0, -0.45, 8.39 + HZ), (0.0, -0.64, 8.055 + HZ), 0.045, 0.070)
        tip = sd_ellipsoid(p, (0.0, -0.64, 8.05 + HZ), (0.072, 0.064, 0.050))
        wings = [sd_ellipsoid(p, (s * 0.072, -0.55, 8.045 + HZ), (0.048, 0.052, 0.040)) for s in SD]
        return smin(0.028, bridge, tip, *wings)

    bm_nose = sdf_to_bmesh(
        nose_sdf, (-0.22, -0.78, 7.90 + HZ), (0.22, -0.34, 8.52 + HZ),
        target_tris=66, res=78, smooth_iters=1
    )
    ch.add_mesh("nose", bm_nose, "nosec", "head", tone_jitter=0.055)

    # =========================================================================
    # 2. SCULPTED FACETED FULL BEARD, FLUSH ON THE FACE, CLEAN MOUTH OPENING (NO SOUL PATCH)
    # =========================================================================
    def beard_sdf(p):
        ax = np.abs(p[..., 0])
        y = p[..., 1]
        z = p[..., 2]
        # Clean, lower-swept cheek line matching 28103b & 5dfee2 (not climbing too high toward eyes!)
        cheek_top = np.interp(
            ax,
            [0.0, 0.15, 0.22, 0.30, 0.39, 0.48],
            [8.00 + HZ, 8.00 + HZ, 7.94 + HZ, 7.94 + HZ, 8.06 + HZ, 8.18 + HZ],
        )
        # Chiseled flat-bottomed hexagonal masculine jaw & chin
        chin_taper = sd_ellipsoid(p, (0.0, -0.25, 7.70 + HZ), (0.26, 0.28, 0.25))
        chin_tip = sd_ellipsoid(p, (0.0, -0.33, 7.55 + HZ), (0.165, 0.168, 0.135))
        jaw_hug = head_sdf(p) - 0.035
        shell = smin(0.09, jaw_hug, chin_taper, chin_tip)

        # Crisp, strong sculpted mustache following upper lip & framing smile corners cleanly
        stache_top = [
            sd_capsule(p, (0.0, -0.510, 7.984 + HZ), (s * 0.198, -0.435, 7.938 + HZ), 0.046, 0.042)
            for s in SD
        ]
        stache_side = [
            sd_capsule(p, (s * 0.198, -0.435, 7.938 + HZ), (s * 0.222, -0.395, 7.77 + HZ), 0.042, 0.044)
            for s in SD
        ]
        shell = smin(0.030, shell, *stache_top, *stache_side)

        # Clean flat-bottomed V-taper chin silhouette
        bottom_cut = (7.47 + HZ + 0.62 * (ax ** 1.48) + 0.22 * np.maximum(y + 0.22, 0.0)) - z
        d = smax(0.024, shell, z - cheek_top, y - (0.02 + 0.22 * (z - (7.86 + HZ))), bottom_cut)

        # Clean full-beard mouth opening: one smooth opening framing the smile/lower lip.
        # (Soul patch + W-shaped lower-lip skin cutouts removed per Ben: beard closes
        #  continuously under the lower lip and sits flush on the chin.)
        mouth_cut = sd_ellipsoid(p, (0.0, -0.538, 7.895 + HZ), (0.200, 0.168, 0.056))
        d = ssub(0.014, d, mouth_cut)
        # Re-clear mouth opening cleanly (upper lip / mustache side)
        d = ssub(0.010, d, sd_ellipsoid(p, (0.0, -0.542, 7.905 + HZ), (0.194, 0.158, 0.050)))
        return d

    bm_beard = sdf_to_bmesh(
        beard_sdf, (-0.64, -0.80, 7.32 + HZ), (0.64, 0.36, 8.40 + HZ),
        target_tris=295, res=134, smooth_iters=1
    )
    ch.add_mesh("beard", bm_beard, "beard", [("head", 0.90), ("jaw", 0.35)], tone_jitter=0.088)

    # =========================================================================
    # 3. EXPRESSIVE HORIZONTAL ALMOND EYES, BOLD ANGLED BROWS & WIDE WARM SMILE
    # =========================================================================
    # Bold, thick, tapered, confident dark-brown masculine brows (matching 28103b & 5dfee2!)
    brow_shape = [
        (-0.140, -0.004),
        (-0.132,  0.062),
        (-0.005,  0.064),
        ( 0.118,  0.042),
        ( 0.175, -0.024),
        ( 0.105, -0.014),
        (-0.005,  0.006),
        (-0.108, -0.006),
    ]
    build_almond_eyes_and_brows(
        ch,
        head_sdf,
        eye_z=8.300 + HZ,
        eye_x=0.184,
        eye_w=0.142,
        eye_h=0.068,
        iris_r=0.064,
        pupil_r=0.032,
        brow_z=8.408 + HZ,
        brow_pts=brow_shape,
        lash_thick=0.026,
        lash_wing=0.012,
        tilt_deg=1.0,
    )

    # Wider, warmer, confident charismatic smile (all 12 shape keys preserved!)
    mouth_ob = build_smile_mouth(
        ch,
        lambda p: np.minimum(head_sdf(p), beard_sdf(p)),
        z_center=7.895 + HZ,
        half_w=0.188,
        half_h=0.049,
        lip_mat="lip",
        teeth_mat="teeth",
        smile_lift=0.045,
        y_offset=-0.022,
        bone_name="jaw",
        add_talk_keys=True,
    )

    if mouth_ob and mouth_ob.data.shape_keys:
        kb = mouth_ob.data.shape_keys.key_blocks
        for alias, src in (("Mouth_Open", "talk_open"), ("Mouth_Wide", "talk_wide"),
                           ("Mouth_O", "talk_o"), ("Smile", "smile_big")):
            if src in kb and alias not in kb:
                sk = mouth_ob.shape_key_add(name=alias, from_mix=False)
                src_kb = kb[src]
                for i in range(len(sk.data)):
                    sk.data[i].co = src_kb.data[i].co

    # =========================================================================
    # 4. ROUNDED CROWN + CENTER-PARTED WAVE ARCH + JAGGED FACETED SIDE LOCKS
    # =========================================================================
    strands = []

    # Rounded central crown bridge with subtle center-part arch
    strands.append(
        make_wave_strand(
            [(0.0, -0.36, 8.66 + HZ), (0.0, -0.06, 9.04 + HZ), (0.0, 0.26, 8.98 + HZ)],
            r0=0.132, r1=0.145, steps=7, wave_amp=0.010, wave_freq=6.0, phase=0.0
        )
    )

    # (A) Lifted center-parted wave arches framing a sleeker forehead & curving down temples!
    for s in SD:
        for k, (x0, y0, z0, x1, y1, z1, x2, y2, z2, r0, r1) in enumerate((
            # Bold front temple-framing wave (hugs forehead corners inward to X=±0.34!)
            (s * 0.02, -0.37, 8.68 + HZ,  s * 0.24, -0.41, 8.86 + HZ,  s * 0.45, -0.26, 8.54 + HZ, 0.145, 0.088),
            # Full domed mid-crown wave
            (s * 0.05, -0.16, 9.02 + HZ,  s * 0.34, -0.12, 9.04 + HZ,  s * 0.58,  0.12, 8.70 + HZ, 0.155, 0.088),
            # Rear crown wave feeding smoothly into back dome
            (s * 0.05,  0.10, 9.00 + HZ,  s * 0.35,  0.20, 8.90 + HZ,  s * 0.50,  0.42, 8.58 + HZ, 0.152, 0.085),
        )):
            strands.append(
                make_wave_strand(
                    [(x0, y0, z0), (x1, y1, z1), (x2, y2, z2)],
                    r0=r0, r1=r1, steps=8, wave_amp=0.028, wave_freq=8.0, phase=k * 1.5 + s
                )
            )

    # (B) 4 bold jagged outward-curling faceted side wave tiers on each side (28103b silhouette!)
    for s in SD:
        side_tiers = [
            ((s * 0.40, -0.28, 8.74 + HZ), (s * 0.62, -0.14, 8.56 + HZ), (s * 0.74,  0.00, 8.38 + HZ), 0.138, 0.048),
            ((s * 0.42, -0.18, 8.48 + HZ), (s * 0.66, -0.04, 8.24 + HZ), (s * 0.80,  0.06, 8.06 + HZ), 0.140, 0.048),
            ((s * 0.42, -0.06, 8.18 + HZ), (s * 0.63,  0.06, 7.92 + HZ), (s * 0.74,  0.16, 7.78 + HZ), 0.132, 0.046),
            ((s * 0.40,  0.04, 7.92 + HZ), (s * 0.57,  0.16, 7.72 + HZ), (s * 0.66,  0.26, 7.58 + HZ), 0.120, 0.044),
        ]
        for k, (p0, p1, p2, r0, r1) in enumerate(side_tiers):
            strands.append(
                make_wave_strand(
                    [p0, p1, p2],
                    r0=r0, r1=r1, steps=8, wave_amp=0.036, wave_freq=9.5, phase=k * 1.9 + s
                )
            )

    # (C) Back & rear-side stacked chunky low-poly curl tufts sitting cleanly above the collar
    back_rows = [
        (8.64 + HZ, 0.49, 5, 118, 0.138, 0.16, 0.0),
        (8.35 + HZ, 0.55, 6, 140, 0.134, 0.18, 0.5),
        (8.05 + HZ, 0.56, 7, 152, 0.128, 0.20, 0.0),
        (7.76 + HZ, 0.51, 6, 136, 0.118, 0.20, 0.5),
    ]
    for row_z, row_r, n_tufts, az_span, r_tuft, curl_drop, p_off in back_rows:
        for j in range(n_tufts):
            u = (j + 0.5 * p_off) / max(n_tufts - 1 + 0.5 * p_off, 1)
            ang = math.radians(-az_span * 0.5 + az_span * u)
            sx, cy = math.sin(ang), math.cos(ang)
            tx = sx * row_r
            ty = 0.06 + cy * row_r
            strands.append(
                make_wave_strand(
                    [
                        (tx * 0.80, ty * 0.80, row_z + 0.12),
                        (tx * 1.06, ty * 1.06, row_z),
                        (tx * 1.12, ty * 1.10, row_z - curl_drop),
                    ],
                    r0=r_tuft,
                    r1=0.048,
                    steps=6,
                    wave_amp=0.015,
                    wave_freq=7.0,
                    phase=j * 1.3,
                )
            )

    def hair_sdf(p):
        forehead_cut = -(
            p[..., 1] + 0.35 + 2.4 * np.maximum(p[..., 2] - (8.55 + HZ) + 0.24 * np.abs(p[..., 0]), 0.0)
        )
        cap = smax(0.050, sd_ellipsoid(p, (0.0, 0.09, 8.58 + HZ), (0.50, 0.56, 0.54)), forehead_cut)
        back_vol = sd_ellipsoid(p, (0.0, 0.28, 8.15 + HZ), (0.46, 0.28, 0.38))
        d = smin(0.040, cap, back_vol, sd_strands(p, strands, blend_k=0.024))
        return smax(0.030, d, (7.50 + HZ) - p[..., 2])

    bm_hair = sdf_to_bmesh(
        hair_sdf, (-1.06, -0.88, 7.40 + HZ), (1.06, 1.10, 9.42 + HZ),
        target_tris=990, res=130, smooth_iters=1
    )
    ch.add_mesh("hair", bm_hair, "hair", "head", tone_jitter=0.095)

    # =========================================================================
    # 5. TAILORED CREAM BUTTON-UP SHIRT (CLEAN SLOPED SHOULDERS + HEROIC V-TAPER!)
    # =========================================================================
    def shirt_sdf(p):
        upper_chest = sd_ellipsoid(p, (0.0, 0.02, 6.38), (1.03, 0.60, 0.72))
        torso_taper = sd_capsule(p, (0.0, 0.02, 6.22), (0.0, 0.02, 4.72), 0.86, 0.68, scale=(1.0, 0.68, 1.0))
        waist_flare = sd_ellipsoid(p, (0.0, 0.02, 4.74), (0.74, 0.48, 0.32))
        # Smooth natural downward athletic shoulder slope from collar (7.22) down to shoulder (6.64)!
        traps = [sd_capsule(p, (s * 0.22, 0.05, 7.22), (s * 1.06, 0.02, 6.64), 0.22, 0.24) for s in SD]
        pecs = [sd_ellipsoid(p, (s * 0.42, -0.38, 6.44), (0.42, 0.26, 0.28)) for s in SD]
        upper_back = sd_ellipsoid(p, (0.0, 0.26, 6.50), (0.84, 0.30, 0.50))
        lats = [sd_ellipsoid(p, (s * 0.68, 0.14, 6.06), (0.30, 0.30, 0.46)) for s in SD]
        d = smin(0.24, upper_chest, torso_taper, waist_flare, *traps)
        d = smin(0.14, d, *pecs, upper_back, *lats)

        for s in SD:
            sh_p = X(s, SH)
            el_p = X(s, EL)
            wr_p = X(s, WR)
            sleeve_end = tuple(V(*el_p) + (V(*wr_p) - V(*el_p)) * 0.06)

            delt = sd_ellipsoid(p, (s * 1.10, 0.02, 6.56), (0.32, 0.33, 0.35))
            bicep = sd_ellipsoid(p, tuple(V(*sh_p) * 0.45 + V(*el_p) * 0.55), (0.32, 0.32, 0.40))
            sleeve = sd_capsule(p, sh_p, sleeve_end, 0.325, 0.275)
            arm_s = smin(0.13, delt, bicep, sleeve)
            d = smin(0.15, d, arm_s)

        ax = np.abs(p[..., 0])
        is_front = np.clip((-p[..., 1] + 0.10) / 0.28, 0.0, 1.0)
        front_hem = np.interp(ax, [0.0, 0.40, 0.78, 1.04], [4.90, 4.48, 4.62, 4.74])
        back_hem = 4.64 + 0.05 * np.clip(ax, 0.0, 1.0)
        hem_z = front_hem * is_front + back_hem * (1.0 - is_front)
        d = smax(0.028, d, np.where(ax < 1.04, hem_z - p[..., 2], -9.0))
        return d

    bm_shirt = sdf_to_bmesh(
        shirt_sdf, (-1.98, -0.96, 4.30), (1.98, 0.96, 7.56),
        target_tris=720, res=138, smooth_iters=2, facet_ripple=0.010, ripple_wl=0.72
    )

    v_width = lambda pts: np.where(pts[:, 1] < 0.04, 0.31 * (pts[:, 2] - 6.36) / 0.90, -1.0)
    cut_region(bm_shirt, "va", lambda pts: v_width(pts) - pts[:, 0], snap=0.08)
    cut_region(bm_shirt, "vb", lambda pts: v_width(pts) + pts[:, 0], snap=0.08)
    cut_region(bm_shirt, "pa", lambda pts: 0.062 - pts[:, 0], snap=0.05)
    cut_region(bm_shirt, "pb", lambda pts: pts[:, 0] + 0.062, snap=0.05)

    def shirt_color(C, N, R):
        out = np.full(len(C), "shirt", dtype=object)
        placket = (R["pa"] > 0) & (R["pb"] > 0) & (C[:, 1] < 0.0) & (C[:, 2] < 6.40) & (N[:, 1] < -0.15)
        out[placket] = "shirt_d"
        vneck = (R["va"] > 0) & (R["vb"] > 0) & (C[:, 2] > 6.36) & (C[:, 1] < 0.04)
        out[vneck] = "skin"
        return out

    shirt_weights = [
        ("chest", 0.95), ("spine", 0.85), ("pelvis", 0.68),
        ("shoulder_L", 0.50), ("shoulder_R", 0.50),
        ("upper_arm_L", 0.42), ("upper_arm_R", 0.42),
        ("lower_arm_L", 0.22), ("lower_arm_R", 0.22),
    ]
    ch.add_mesh("shirt", bm_shirt, shirt_color, shirt_weights, tone_jitter=0.072)

    # Separate CRISP ROLLED 3/4 SLEEVE CUFFS
    for s in SD:
        side = LR[s]
        el_p = V(*X(s, EL))
        wr_p = V(*X(s, WR))
        cuff_top = el_p + (V(*X(s, SH)) - el_p) * 0.05 + np.array([s * 0.015, 0.0, 0.02])
        cuff_bot = el_p + (wr_p - el_p) * 0.15

        def cuff_sdf(p, ct=cuff_top, cb=cuff_bot):
            return sd_capsule(p, ct, cb, 0.345, 0.338)

        lo_c = np.minimum(cuff_top, cuff_bot) - 0.42
        hi_c = np.maximum(cuff_top, cuff_bot) + 0.42
        bm_cuff = sdf_to_bmesh(cuff_sdf, lo_c, hi_c, target_tris=88, res=64, smooth_iters=1)
        ch.add_mesh(f"cuff_{side}", bm_cuff, "cuff", [(f"upper_arm_{side}", 0.55), (f"lower_arm_{side}", 0.45)], tone_jitter=0.06)

    # Neat flat-folded shirt collar sitting cleanly right under the beard & back hair tufts!
    def collar_sdf(p):
        back_band = sd_capsule(p, (-0.36, 0.18, 7.28), (0.36, 0.18, 7.28), 0.165, 0.165)
        back_fill = sd_ellipsoid(p, (0.0, 0.24, 7.18), (0.41, 0.15, 0.19))
        sides = [
            sd_capsule(p, (s * 0.35, 0.16, 7.28), (s * 0.44, -0.22, 7.12), 0.118, 0.100)
            for s in SD
        ]
        lapels = [
            sd_capsule(p, (s * 0.42, -0.20, 7.12), (s * 0.58, -0.39, 6.88), 0.108, 0.046)
            for s in SD
        ]
        d = smin(0.045, back_band, back_fill, *sides, *lapels)
        neck_clear = sd_capsule(p, (0.0, 0.02, 6.76), (0.0, 0.02, 7.72), 0.27, 0.26)
        return ssub(0.02, d, neck_clear)

    bm_collar = sdf_to_bmesh(
        collar_sdf, (-0.74, -0.60, 6.72), (0.74, 0.56, 7.56),
        target_tris=195, res=90, smooth_iters=1
    )
    ch.add_mesh("collar", bm_collar, "collar", [("chest", 0.60), ("neck", 0.45)], tone_jitter=0.055)

    # Shirt buttons (4 on placket + 2 unbuttoned collar buttons on V-neck edge)
    bm_btns = bmesh.new()
    btn_coords = [
        (0.0, 6.14), (0.0, 5.78), (0.0, 5.42), (0.0, 5.06),
        (-0.09, 6.48), (-0.16, 6.74),
    ]
    for bx, bz in btn_coords:
        ys = np.linspace(-0.78, -0.20, 90)
        pr = np.stack([np.full_like(ys, bx), ys, np.full_like(ys, bz)], axis=-1)
        sy = float(ys[int(np.argmin(np.abs(shirt_sdf(pr))))])
        ret = bmesh.ops.create_cone(
            bm_btns, cap_ends=True, cap_tris=True, segments=6,
            radius1=0.035, radius2=0.033, depth=0.026
        )
        for v in ret["verts"]:
            v.co = Vector((v.co.x + bx, v.co.z + sy - 0.014, v.co.y + bz))
    bmesh.ops.recalc_face_normals(bm_btns, faces=bm_btns.faces)
    ch.add_mesh("buttons", bm_btns, "button", [("chest", 0.8), ("spine", 0.8)], tone_jitter=0.03)

    # =========================================================================
    # 6. MUSCULAR FACETED FOREARMS, SCULPTED HANDS & CLASSIC ROUND GOLD WATCH
    # =========================================================================
    for s in SD:
        side = LR[s]
        el_p = X(s, EL)
        wr_p = X(s, WR)
        mid_p = tuple(V(*el_p) * 0.62 + V(*wr_p) * 0.38)
        bulge_p = tuple(V(*el_p) * 0.72 + V(*wr_p) * 0.28 + np.array([s * 0.025, -0.02, 0.0]))

        def forearm_sdf(p, el_p=el_p, mid_p=mid_p, wr_p=wr_p, bulge_p=bulge_p):
            upper = sd_capsule(p, el_p, mid_p, 0.295, 0.255)
            bulge = sd_ellipsoid(p, bulge_p, (0.262, 0.262, 0.32))
            lower = sd_capsule(p, mid_p, wr_p, 0.250, 0.170)
            return smin(0.08, upper, bulge, lower)

        lo_a = np.minimum(V(*el_p), V(*wr_p)) - 0.44
        hi_a = np.maximum(V(*el_p), V(*wr_p)) + 0.44
        bm_fa = sdf_to_bmesh(forearm_sdf, lo_a, hi_a, target_tris=170, res=70, smooth_iters=1)
        ch.add_mesh(f"forearm_{side}", bm_fa, "skin", f"lower_arm_{side}", tone_jitter=0.052)

        build_sculpted_hand(ch, s, wr_p, V(*wr_p) - V(*el_p), hand_scale=1.10, skin_mat="skin")

    # Classic chunky ROUND gold wristwatch on RIGHT wrist (s = -1, viewer's left!)
    el_r = V(*X(-1, EL))
    wr_r = V(*X(-1, WR))
    watch_c = el_r * 0.12 + wr_r * 0.88
    arm_dir = wr_r - el_r
    arm_dir = arm_dir / np.linalg.norm(arm_dir)

    def watch_sdf(p):
        band = sd_capsule(p, watch_c - arm_dir * 0.054, watch_c + arm_dir * 0.054, 0.196, 0.192)
        dial_c = watch_c + np.array([-0.176, -0.094, 0.005])
        bezel = sd_ellipsoid(p, dial_c, (0.060, 0.146, 0.146), rot_deg=(0, 0, -26))
        return smin(0.014, band, bezel)

    bm_watch = sdf_to_bmesh(watch_sdf, watch_c - 0.36, watch_c + 0.36, target_tris=145, res=74, smooth_iters=1)
    dial_center = watch_c + np.array([-0.202, -0.110, 0.005])
    cut_region(
        bm_watch,
        "face",
        lambda pts: 0.112 - np.linalg.norm((pts - dial_center) * np.array([1.5, 1.0, 1.0]), axis=1),
        snap=0.06,
    )
    ch.add_mesh(
        "gold_watch",
        bm_watch,
        lambda C, N, R: np.where(R["face"] > 0, "gold_face", "gold").astype(object),
        "lower_arm_R",
        tone_jitter=0.06,
    )

    # =========================================================================
    # 7. SLEEK TAILORED SLATE-GREY PANTS (TRIM HIPS — ZERO PEAR BULGE!)
    # =========================================================================
    def pants_sdf(p):
        pelvis = sd_ellipsoid(p, (0.0, 0.02, 4.56), (0.74, 0.49, 0.52))
        glutes = [sd_ellipsoid(p, (s * 0.33, 0.21, 4.38), (0.37, 0.34, 0.38)) for s in SD]
        d = smin(0.15, pelvis, *glutes)
        for s in SD:
            hip_p = X(s, HIP)
            kn_p = X(s, KN)
            an_p = (s * 0.49, 0.06, 0.68)
            thigh = sd_capsule(p, hip_p, kn_p, 0.415, 0.305)
            quad = sd_ellipsoid(p, (s * 0.43, -0.05, 3.58), (0.34, 0.38, 0.70))
            calf = sd_capsule(p, kn_p, an_p, 0.295, 0.205)
            calf_muscle = sd_ellipsoid(p, (s * 0.48, 0.10, 1.92), (0.26, 0.30, 0.54))
            leg = smin(0.12, thigh, quad, calf, calf_muscle)
            d = smin(0.10, d, leg)
        return smax(0.025, d, 0.64 - p[..., 2])

    bm_pants = sdf_to_bmesh(
        pants_sdf, (-1.12, -0.78, 0.56), (1.12, 0.78, 5.18),
        target_tris=560, res=138, smooth_iters=2, facet_ripple=0.008, ripple_wl=0.78
    )
    pants_weights = [
        ("pelvis", 0.90), ("spine", 0.42),
        ("thigh_L", 0.52), ("thigh_R", 0.52),
        ("shin_L", 0.36), ("shin_R", 0.36),
    ]
    ch.add_mesh("pants", bm_pants, "pants", pants_weights, tone_jitter=0.072)

    # =========================================================================
    # 8. CHUNKY STYLISH OFF-WHITE LOW-TOP SNEAKERS (WITH TAN ANKLE PEEK!)
    # =========================================================================
    for s in SD:
        side = LR[s]
        ax = s * 0.49

        def shoe_sdf(p, ax=ax, s=s):
            ankle = sd_capsule(p, (ax, 0.06, 0.72), (ax, 0.06, 0.40), 0.168, 0.190)
            collar = sd_ellipsoid(p, (ax, 0.04, 0.41), (0.245, 0.265, 0.17))
            tongue = sd_capsule(p, (ax + s * 0.03, -0.10, 0.37), (ax + s * 0.04, -0.15, 0.54), 0.165, 0.140)
            upper = sd_capsule(
                p,
                (ax, 0.14, 0.27),
                (ax + s * 0.12, -0.62, 0.21),
                0.275, 0.258,
                scale=(1.0, 1.0, 0.82),
            )
            toe = sd_ellipsoid(p, (ax + s * 0.14, -0.74, 0.19), (0.280, 0.270, 0.175))
            sole_pad = sd_capsule(
                p,
                (ax, 0.16, 0.10),
                (ax + s * 0.14, -0.74, 0.10),
                0.290, 0.278,
                scale=(1.0, 1.0, 0.48),
            )
            d = smin(0.08, ankle, collar, tongue, upper, toe)
            d = smin(0.032, d, sole_pad)
            return smax(0.018, d, 0.0 - p[..., 2])

        bm_shoe = sdf_to_bmesh(
            shoe_sdf, (ax - 0.50, -1.16, -0.04), (ax + 0.50, 0.54, 0.84),
            target_tris=245, res=80, smooth_iters=1
        )
        cut_region(bm_shoe, "sole", lambda pts: 0.155 - pts[:, 2], snap=0.06)
        cut_region(bm_shoe, "ankle_skin", lambda pts: pts[:, 2] - 0.51, snap=0.06)

        def shoe_col(C, N, R):
            out = np.full(len(C), "shoe", dtype=object)
            out[R["sole"] > 0] = "sole"
            out[R["ankle_skin"] > 0] = "skin"
            return out

        ch.add_mesh(f"shoe_{side}", bm_shoe, shoe_col, f"foot_{side}", tone_jitter=0.055)

        bm_lace = bmesh.new()
        for k in range(4):
            t = k / 3.0
            ly = -0.19 - t * 0.34
            lz = 0.44 - t * 0.14
            lx = ax + s * (0.03 + t * 0.07)
            ret = bmesh.ops.create_cube(bm_lace, size=1.0)
            for v in ret["verts"]:
                v.co = Vector((
                    v.co.x * 0.25 + lx,
                    v.co.y * 0.038 + ly,
                    v.co.z * 0.030 + lz,
                ))
        bmesh.ops.triangulate(bm_lace, faces=bm_lace.faces)
        bmesh.ops.recalc_face_normals(bm_lace, faces=bm_lace.faces)
        ch.add_mesh(f"laces_{side}", bm_lace, "lace", f"foot_{side}", tone_jitter=0.025)

    # =========================================================================
    # 9. SKELETON (EXACT SAME 27 BONES & HIERARCHY AS ORIGINAL BENNY_RIG!)
    # =========================================================================
    add_human_skeleton(
        ch,
        pelvis_z=4.54,
        spine_z=5.34,
        chest_z=6.22,
        neck_z=7.18,
        head_top_z=9.04 + HZ,
        sh=SH,
        el=EL,
        wr=WR,
        hip=HIP,
        kn=KN,
        an=AN,
        toe=TOE,
        jaw_pos=(0.0, -0.14, 7.86 + HZ),
    )

    ch.finalize(OUT_BLEND)
    print("Built Benny v3 (Pass 2) rig ->", OUT_BLEND)


if __name__ == "__main__":
    build()
