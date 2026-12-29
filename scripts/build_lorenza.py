"""Build fresh, high-craft faceted low-poly 3D Blender rig for Lorenza v2 (Cage Chaos).

Upgrades over v1:
- Warm horizontal almond eyes with sleek dark winged upper lashline & relaxed upper lid
- Thicker softly arched dark-brown eyebrows sitting closer over the eyes
- Pretty heart-shaped face with soft cheeks, cute tapered chin, refined faceted nose, wider warm smile, shorter natural neck
- Sculpted hourglass curves (nipped waist, smooth athletic hip-to-thigh flow, shapely calves, feminine side-profile bust/glutes)
- Meshy parted, layered, wavy hair (center part, face-framing waves, shoulder drape, pointed back ends), decimated to 1,405 flat triangles
- Rich brown faceted romper with crisp shallow sweetheart/V-dip neckline & clean shorts hem
- Shorter chunkier tan heeled ankle boots with open cuffs, rounded toes, and distinct dark soles/block heels
- Sculpted feminine faceted hands with 4 fingers + forward-facing thumb, clearly readable from front & 100% mirror-symmetric
- Accurate 5'6" height scale relative to Benny v3's 6'3" (0.88x of Benny's 1.8012 m = ~1.585 m)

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
    build_smile_mouth,
    add_human_skeleton,
)

OUT_BLEND = "/workspace/cage-chaos/rigs/lorenza.blend"

PALETTE = {
    "skin":     "#D69D75",
    "nosec":    "#CE936A",
    "blush":    "#D89A7B",
    "romper":   "#5B3B2B",
    "hair":     "#5A3E2C",
    "brow":     "#4A3222",
    "lash":     "#160D09",
    "sclera":   {"hex_color": "#FAF8F4", "roughness": 0.40, "specular": 0.35},
    "iris":     "#4E2D16",
    "iris_d":   "#2C170B",
    "pupil":    {"hex_color": "#100906", "roughness": 0.25, "specular": 0.45},
    "glint":    {"hex_color": "#FFFFFF", "roughness": 0.10, "emission": 1.25},
    "lip":      "#C27567",
    "teeth":    {"hex_color": "#FAF8F4", "roughness": 0.38},
    "boot":     "#C39E76",
    "boot_in":  "#7A5B3C",
    "sole":     "#4E3525",
}

SD = (1, -1)
LR = {1: "L", -1: "R"}
X = lambda s, v: (s * v[0], v[1], v[2])


EYE_RECESS = 0.38  # larger = set deeper into the face (was 0.27: bulging)


def build_lorenza_eyes_and_brows(
    ch,
    head_sdf,
    eye_z=7.84,
    eye_x=0.202,
    eye_w=0.155,
    eye_h=0.098,
    iris_r=0.078,
    pupil_r=0.041,
    brow_z=8.015,
    brow_pts=None,
    lash_thick=0.020,
    lash_wing=0.048,
    tilt_deg=4.0,
):
    """Build warm, pretty horizontal almond eyes with sleek winged lashline & softly arched brows."""
    ys = np.linspace(-0.85, -0.20, 160)
    probe = np.stack([np.full_like(ys, eye_x), ys, np.full_like(ys, eye_z)], axis=-1)
    dvals = head_sdf(probe)
    surf_y = float(ys[int(np.argmin(np.abs(dvals)))])

    for s, side in ((1, "L"), (-1, "R")):
        cx = s * eye_x
        cy = surf_y + eye_w * EYE_RECESS
        cz = eye_z

        # 1. Warm horizontal almond eyeball
        bm_eye = bmesh.new()
        bmesh.ops.create_icosphere(bm_eye, subdivisions=2, radius=1.0)
        for v in bm_eye.verts:
            v.co.x *= eye_w
            v.co.y *= eye_w * 0.62
            v.co.z *= eye_h
            if tilt_deg:
                ang = math.radians(s * tilt_deg)
                x0, z0 = v.co.x, v.co.z
                v.co.x = x0 * math.cos(ang) - z0 * math.sin(ang)
                v.co.z = x0 * math.sin(ang) + z0 * math.cos(ang)
            v.co += Vector((cx, cy, cz))

        def radial_front(pts, cx=cx, cy=cy, cz=cz):
            dx = (pts[:, 0] - cx) / 1.0
            dz = (pts[:, 2] - cz + 0.004) / 1.02
            r = np.sqrt(dx * dx + dz * dz)
            return np.where(pts[:, 1] < cy, r, 9.0)

        cut_region(bm_eye, "iris_out", lambda p: iris_r * 1.12 - radial_front(p), snap=0.06)
        cut_region(bm_eye, "iris_in", lambda p: iris_r * 0.88 - radial_front(p), snap=0.06)
        cut_region(bm_eye, "pupil", lambda p: pupil_r - radial_front(p), snap=0.06)
        gx = cx - 0.021
        gz = cz + 0.019
        cut_region(
            bm_eye,
            "glint",
            lambda p, gx=gx, gz=gz, cy=cy: np.where(
                p[:, 1] < cy,
                0.019 - np.sqrt((p[:, 0] - gx) ** 2 + (p[:, 2] - gz) ** 2),
                -1.0,
            ),
            snap=0.04,
        )

        def eye_color(C, N, R):
            out = np.full(len(C), "sclera", dtype=object)
            out[R["iris_out"] > 0] = "iris_d"
            out[R["iris_in"] > 0] = "iris"
            out[R["pupil"] > 0] = "pupil"
            out[R["glint"] > 0] = "glint"
            return out

        ch.add_bone(f"eye_{side}", (cx, cy, cz), (cx, cy - 0.28, cz), "head")
        ch.add_mesh(f"eye_{side}", bm_eye, eye_color, f"eye_{side}", tone_jitter=0.0)

        # 2. Smooth relaxed upper lid + sleek dark winged lashline (gently overlaps top of iris)
        bm_lid = bmesh.new()
        n_seg = 10
        ring_bot, ring_mid, ring_top, ring_back = [], [], [], []
        for i in range(n_seg + 1):
            u = i / n_seg  # 0 = inner corner, 1 = outer corner
            arch = math.sin(u * math.pi)
            wing = lash_wing * (u ** 2.6)
            dx_local = -eye_w * 0.95 + u * (eye_w * 1.94 + wing)
            depth_t = max(-1.0, min(1.0, dx_local / (eye_w * 1.08)))
            dy_front = -eye_w * 0.63 * math.sqrt(max(0.06, 1.0 - 0.84 * depth_t * depth_t))
            dz_bot = eye_h * (-0.06 + 0.72 * arch) + wing * 0.36
            dz_mid = dz_bot + lash_thick * (0.55 + 0.45 * arch + (0.35 if u > 0.74 else 0.0))
            dz_top = dz_mid + eye_h * 0.30 * (0.45 + 0.55 * arch)

            def to_world(dx_l, dy_l, dz_l):
                x_l = s * dx_l
                z_l = dz_l
                if tilt_deg:
                    ta = math.radians(s * tilt_deg)
                    x_r = x_l * math.cos(ta) - z_l * math.sin(ta)
                    z_r = x_l * math.sin(ta) + z_l * math.cos(ta)
                    x_l, z_l = x_r, z_r
                return (cx + x_l, cy + dy_l, cz + z_l)

            ring_bot.append(bm_lid.verts.new(to_world(dx_local, dy_front - 0.014, dz_bot)))
            ring_mid.append(bm_lid.verts.new(to_world(dx_local, dy_front - 0.018, dz_mid)))
            ring_top.append(bm_lid.verts.new(to_world(dx_local, dy_front + 0.010, dz_top)))
            ring_back.append(bm_lid.verts.new(to_world(dx_local * 0.95, 0.04, dz_top - 0.012)))

        for i in range(n_seg):
            bm_lid.faces.new((ring_bot[i], ring_bot[i + 1], ring_mid[i + 1], ring_mid[i]))
            bm_lid.faces.new((ring_mid[i], ring_mid[i + 1], ring_top[i + 1], ring_top[i]))
            bm_lid.faces.new((ring_top[i], ring_top[i + 1], ring_back[i + 1], ring_back[i]))
        bmesh.ops.triangulate(bm_lid, faces=bm_lid.faces)
        bmesh.ops.recalc_face_normals(bm_lid, faces=bm_lid.faces)

        def lid_color(C, N, R, cz=cz, cy=cy, eye_h=eye_h, eye_w=eye_w, lash_thick=lash_thick):
            is_lash = (C[:, 1] < cy - eye_w * 0.22) & (C[:, 2] < cz + eye_h * 0.74 + lash_thick * 1.10)
            return np.where(is_lash, "lash", "skin").astype(object)

        ch.add_bone(f"eyelid_{side}", (cx, cy, cz), (cx, cy - 0.22, cz + 0.08), "head")
        ch.add_mesh(f"eyelid_{side}", bm_lid, lid_color, f"eyelid_{side}", tone_jitter=0.015)

        # 3. Fuller, warmly arched dark-brown faceted eyebrow
        bm_br = bmesh.new()
        front_verts, back_verts = [], []
        for (bx, bz) in brow_pts:
            px = cx + s * bx
            pz = brow_z + bz
            pr = np.stack([np.full_like(ys, px), ys, np.full_like(ys, pz)], axis=-1)
            sy = float(ys[int(np.argmin(np.abs(head_sdf(pr))))])
            front_verts.append(bm_br.verts.new((px, sy - 0.034, pz)))
            back_verts.append(bm_br.verts.new((px, sy + 0.026, pz)))

        n_b = len(brow_pts)
        bm_br.faces.new(front_verts if s == 1 else list(reversed(front_verts)))
        bm_br.faces.new(list(reversed(back_verts)) if s == 1 else back_verts)
        for i in range(n_b):
            j = (i + 1) % n_b
            quad = (front_verts[i], front_verts[j], back_verts[j], back_verts[i])
            bm_br.faces.new(quad if s == 1 else tuple(reversed(quad)))
        bmesh.ops.triangulate(bm_br, faces=bm_br.faces)
        bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)

        ch.add_bone(f"brow_{side}", (cx, surf_y - 0.02, brow_z), (cx, surf_y - 0.20, brow_z), "head")
        ch.add_mesh(f"brow_{side}", bm_br, "brow", f"brow_{side}", tone_jitter=0.035)


def build_feminine_hand(ch, side_sign, wrist_pos, dir_vec, hand_scale=0.90, skin_mat="skin"):
    """Build sculpted feminine faceted hand with 4 fingers + forward thumb, readable from front & 100% X-symmetric."""
    side = "L" if side_sign > 0 else "R"
    w = V(*wrist_pos)
    d = V(*dir_vec)
    d = d / max(float(np.linalg.norm(d)), 1e-6)
    # Explicit symmetric frame with subtle 22-deg inward turn so palm + thumb read gracefully in front view
    lat_raw = np.array([float(side_sign), 0.0, 0.0])
    lat = lat_raw - np.dot(lat_raw, d) * d
    lat = lat / max(float(np.linalg.norm(lat)), 1e-6)
    fwd = np.array([0.0, -1.0, 0.0])
    fwd = fwd - np.dot(fwd, d) * d - np.dot(fwd, lat) * lat
    fwd = fwd / max(float(np.linalg.norm(fwd)), 1e-6)

    # Rotate lat/fwd slightly around d so palm turns ~20 deg toward front/inward (symmetric across X!)
    ang = math.radians(20.0)
    lat_r = lat * math.cos(ang) + fwd * math.sin(ang)
    fwd_r = fwd * math.cos(ang) - lat * math.sin(ang)

    def pt(u_d, u_lat, u_fwd):
        return w + (d * u_d + lat_r * u_lat + fwd_r * u_fwd) * hand_scale

    def hand_sdf(p):
        # Smooth wrist blend + sculpted fuller palm (reads cleanly from front and side!)
        wrist_join = sd_capsule(p, pt(-0.06, 0.00, 0.00), pt(0.08, 0.00, 0.00), 0.125 * hand_scale, 0.122 * hand_scale)
        palm = sd_ellipsoid(p, pt(0.18, -0.01, 0.00), (0.122 * hand_scale, 0.155 * hand_scale, 0.190 * hand_scale))
        palm_core = sd_capsule(p, pt(0.01, 0.00, 0.00), pt(0.28, -0.02, 0.00), 0.122 * hand_scale, 0.132 * hand_scale)
        p_d = smin(0.045 * hand_scale, wrist_join, palm, palm_core)

        # 4 graceful tapered fingers gently curved inward
        f_specs = [
            ( 0.095, 0.56, 0.045, 0.030, -0.060),  # index
            ( 0.030, 0.60, 0.047, 0.031, -0.072),  # middle
            (-0.035, 0.56, 0.044, 0.029, -0.066),  # ring
            (-0.095, 0.48, 0.039, 0.026, -0.050),  # pinky
        ]
        f_list = []
        for f_fwd, f_len, r0, r1, lc in f_specs:
            p0 = pt(0.26, -0.01, f_fwd)
            p1 = pt(0.26 + (f_len - 0.26) * 0.55, lc * 0.45, f_fwd * 0.96)
            p2 = pt(f_len, lc, f_fwd * 0.88)
            s1 = sd_capsule(p, p0, p1, r0 * hand_scale, (r0 * 0.84) * hand_scale)
            s2 = sd_capsule(p, p1, p2, (r0 * 0.84) * hand_scale, r1 * hand_scale)
            f_list.append(smin(0.022 * hand_scale, s1, s2))

        fingers = f_list[0]
        for fd in f_list[1:]:
            fingers = smin(0.024 * hand_scale, fingers, fd)

        # Natural forward-and-slightly-inward thumb
        th0 = pt(0.07, -0.03, 0.10)
        th1 = pt(0.22, -0.07, 0.20)
        th2 = pt(0.36, -0.11, 0.22)
        thumb = smin(
            0.024 * hand_scale,
            sd_capsule(p, th0, th1, 0.056 * hand_scale, 0.044 * hand_scale),
            sd_capsule(p, th1, th2, 0.044 * hand_scale, 0.032 * hand_scale),
        )
        return smin(0.038 * hand_scale, smin(0.032 * hand_scale, p_d, fingers), thumb)

    c = pt(0.27, -0.03, 0.03)
    ext = 0.50 * hand_scale
    bm = sdf_to_bmesh(hand_sdf, c - ext, c + ext, target_tris=185, res=64, smooth_iters=1)
    ch.add_mesh(f"hand_{side}", bm, skin_mat, f"hand_{side}", tone_jitter=0.038)


def build():
    # Benny v3 height = 1.8012 m (6'3"). Lorenza = 5'6" = 66/75 = 0.880x Benny = 1.5851 m.
    ch = LowPolyChar("Lorenza", "Lorenza_Rig", scale=0.1818, palette=PALETTE)

    SH = (0.84, 0.02, 6.64)
    EL = (1.14, 0.06, 5.44)
    WR = (1.28, -0.06, 4.30)
    HIP = (0.48, 0.02, 4.50)
    KN = (0.44, -0.04, 2.52)
    AN = (0.44, 0.06, 0.80)
    TOE = (0.46, -0.56, 0.16)

    # 1. PRETTY HEART-SHAPED FACE (softer cheeks tapering to cute V-chin) & NATURAL SHORTER NECK
    def head_sdf(p):
        # Face pass 3: smooth cute soft oval (temples/forehead ~ as wide as cheeks, no lateral cheekbone bulges)
        cranium = sd_ellipsoid(p, (0.0, 0.06, 8.00), (0.478, 0.525, 0.505))
        lower_face = sd_ellipsoid(p, (0.0, -0.08, 7.66), (0.404, 0.405, 0.345))
        chin = sd_ellipsoid(p, (0.0, -0.33, 7.395), (0.176, 0.150, 0.118))
        neck = sd_capsule(p, (0.0, 0.06, 6.72), (0.0, 0.05, 7.46), 0.206, 0.188)
        d = smin(0.20, cranium, lower_face, chin)
        d = smin(0.10, d, neck)
        # very shallow eye sockets only (no under-eye shelf / cheekbone ridge)
        sockets = [sd_ellipsoid(p, (s * 0.196, -0.50, 7.84), (0.125, 0.070, 0.080)) for s in SD]
        d = ssub(0.030, d, np.minimum(sockets[0], sockets[1]))
        return d

    bm_head = sdf_to_bmesh(
        head_sdf, (-0.72, -0.72, 6.62), (0.72, 0.72, 8.74),
        target_tris=600, res=122, smooth_iters=2
    )
    for s in SD:
        cut_region(
            bm_head,
            f"blush_{s}",
            lambda pts, s=s: 0.070 - np.linalg.norm((pts - V(s * 0.275, -0.41, 7.675)) * V(0.80, 0.55, 1.35), axis=1),
            snap=0.05,
        )

    ch.add_mesh(
        "head",
        bm_head,
        lambda C, N, R: np.where((R["blush_1"] > 0) | (R["blush_-1"] > 0), "blush", "skin").astype(object),
        [("head", 0.90), ("neck", 0.42), ("chest", 0.32)],
        tone_jitter=0.026,
    )

    # Cute refined faceted nose
    def nose_sdf(p):
        bridge = sd_capsule(p, (0.0, -0.475, 7.855), (0.0, -0.535, 7.725), 0.020, 0.036)
        tip = sd_ellipsoid(p, (0.0, -0.540, 7.722), (0.034, 0.034, 0.029))
        wings = [sd_ellipsoid(p, (s * 0.036, -0.505, 7.705), (0.030, 0.034, 0.024)) for s in SD]
        return smin(0.034, bridge, tip, *wings)

    bm_nose = sdf_to_bmesh(nose_sdf, (-0.18, -0.72, 7.58), (0.18, -0.34, 8.02), target_tris=72, res=68, smooth_iters=1)
    ch.add_mesh("nose", bm_nose, "nosec", "head", tone_jitter=0.024)

    # 2. WARM ALMOND EYES, SLEEK WINGED LASHES, WARMLY ARCHED BROWS & CONFIDENT SMILE
    brow_shape = [
        (-0.150, -0.008),
        (-0.135,  0.026),
        (-0.010,  0.040),
        ( 0.110,  0.028),
        ( 0.182, -0.010),
        ( 0.115, -0.012),
        ( 0.000,  0.010),
        (-0.110, -0.006),
    ]
    build_lorenza_eyes_and_brows(
        ch,
        head_sdf,
        eye_z=7.84,
        eye_x=0.196,
        eye_w=0.116,
        eye_h=0.071,
        iris_r=0.057,
        pupil_r=0.030,
        brow_z=8.005,
        brow_pts=brow_shape,
        lash_thick=0.012,
        lash_wing=0.034,
        tilt_deg=4.0,
    )

    build_smile_mouth(
        ch,
        head_sdf,
        z_center=7.535,
        half_w=0.168,
        half_h=0.048,
        lip_mat="lip",
        teeth_mat="teeth",
        smile_lift=0.048,
        y_offset=-0.015,
        bone_name="head",
        add_talk_keys=False,
    )

    def body_sdf(p):
        ribcage = sd_ellipsoid(p, (0.0, 0.04, 6.10), (0.60, 0.39, 0.62))
        waist = sd_capsule(p, (0.0, 0.01, 5.84), (0.0, 0.02, 5.14), 0.455, 0.485, scale=(1.0, 0.72, 1.0))
        hips = sd_ellipsoid(p, (0.0, 0.06, 4.54), (0.86, 0.55, 0.68))
        bust = [sd_ellipsoid(p, (s * 0.27, -0.30, 6.08), (0.32, 0.30, 0.29)) for s in SD]
        glutes = [sd_ellipsoid(p, (s * 0.39, 0.30, 4.48), (0.44, 0.40, 0.46)) for s in SD]
        clav = [sd_capsule(p, (s * 0.14, 0.05, 6.76), (s * 0.77, 0.02, 6.64), 0.155, 0.190) for s in SD]
        neck_b = sd_capsule(p, (0.0, 0.06, 6.56), (0.0, 0.06, 7.05), 0.206, 0.192)

        d = smin(0.38, ribcage, waist, hips)
        d = smin(0.14, d, *bust, *glutes)
        d = smin(0.17, d, *clav, neck_b)

        for s in SD:
            hip_p = X(s, HIP)
            kn_p = X(s, KN)
            an_p = (s * 0.44, 0.06, 0.90)
            thigh = sd_capsule(p, hip_p, kn_p, 0.515, 0.315)
            outer_thigh = sd_ellipsoid(p, (s * 0.58, 0.02, 3.96), (0.36, 0.39, 0.76))
            inner_thigh = sd_ellipsoid(p, (s * 0.31, -0.02, 3.74), (0.24, 0.31, 0.62))
            knee_cap = sd_ellipsoid(p, (s * 0.44, -0.08, 2.55), (0.24, 0.22, 0.26))
            shin = sd_capsule(p, kn_p, an_p, 0.295, 0.178)
            calf = sd_ellipsoid(p, (s * 0.45, 0.13, 1.88), (0.290, 0.320, 0.56))
            leg = smin(0.17, thigh, outer_thigh, inner_thigh, knee_cap, shin, calf)

            delt = sd_ellipsoid(p, X(s, SH), (0.235, 0.240, 0.255))
            u_arm = sd_capsule(p, X(s, SH), X(s, EL), 0.230, 0.178)
            l_arm = sd_capsule(p, X(s, EL), X(s, WR), 0.178, 0.126)
            arm = smin(0.10, delt, u_arm, l_arm)

            d = smin(0.08, smin(0.12, d, leg), arm)
        return d

    # 3. MESHY PARTED, LAYERED, WAVY HAIR (extracted from the Meshy GLB, decimated to 1,405 flat triangles)
    # Stored in model units, already fitted to the Lorenza v2 head. No dependency on the source GLB.
    import base64
    import zlib
    _MESHY_HAIR_BLOB = (
    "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"
    "WyrnozYVnnTw+X5a7BHFnniepzb7NGSxWmImdh7IdxbT19oY9uXrWeQ4/anHx2i2ZuMZmjz0Ar0UonX9Zxc6kr9WZjf8zlPh"
    "fVNyP/OA/blxAeeGlaLPszTmeuMs+C+Rto3NYh3bX6Jz3xy1ZjPzmUHleSqamgluL1noPDd64mkmci4lLKfTRXyvTmLMttfM"
    "r+gyVbc/gj0liilnrw/Tu5NHYTTOEZeVPVe0tYpW/l4PbtPE2A8xbMfmi5gzNer9gTHMpZEnjRSPYa7IrCbfXcnNRMf5Saz3"
    "E0/k4CO1eZUSK7F2Rx5+E/lPDPK0yxiv7tLKm/HIl7xo2h9rabFBKvIBhU9vKfJPOtZ8b/i3EbxzWH3BF9/ZIrGl3hP2rfsl"
    "Ghu2HPvpc+RCnpR0+ouYsaiI9Su8REOPx6nj0orYo43uSk6uXrT+NWuc4kmTr7Ui5+6vWUu9y8oaiHN3OdYub+yZS9UpPWLY"
    "rG1+WNO2I0eMYcrvi49fXhGju0XjDKucEf9D/qTFunGVvG/dEU+XxmCPuEIh708iFvFYw6+Qch5Q1qV/Hf3J6L4ZDe8czwx/"
    "XkEecV4bpErCGcoX+XZXsXM+9oXdV7C2fxbHjEvFt++N/TdC3FGcipz2Bp1cV65tUpXDApJDsC55i96WL1jyej/sL0/V+6qi"
    "2PPF13C+mUnq3jHYl30wjuYYAy17r+dHyhmsmW00u7PmGuZmsVg0NRo5lT/hXCwqMV+36ypy2Go1JUs6mxO8DlEjoyTmdegy"
    "9qZj2vXlKazVdE8y/HmMlP8HaPvAiwKSRyCnzWP3pl2kfhtei7PjCtiIouvYW2fje5CZQ8UN5CeMTPyjMe7X8V2Y0zTnOOSl"
    "gVhTZ9HtO4nIl4Ko75krMT9mJjDlb5IrFhVY2vWLx3d9h1o36CAmrEhmw8/eIpePBTiTJrMP0wNwrhwjblYnY63wp9zBG7W1"
    "R9PY6DV36e+oIzinpTHl97xmv9Mtm/1+iP00gBBf0ffsI+TPN5H/T0N+8Iz9Tg+kmPMdsI4kYF7dol4tmqpXfU9knfPvYX2y"
    "s+RfJrO4tHuk/Haj/P/SqlVhdCF6Fc6N6dAD8T22p02Lc5jr8HvgyZCf5LCXwg0d/x4fn2PfDKftri1oBJ/AkH/jfCqQiV0i"
    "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"
    "G38="
    )

    def _load_meshy_hair():
        raw = zlib.decompress(base64.b64decode(_MESHY_HAIR_BLOB))
        nv, nf = np.frombuffer(raw[:8], dtype="<u4")
        verts = np.frombuffer(raw[8:8 + int(nv) * 12], dtype="<f4").reshape(int(nv), 3)
        faces = np.frombuffer(raw[8 + int(nv) * 12:], dtype="<u2").reshape(int(nf), 3)
        return verts.astype(np.float64), faces.astype(np.int32)

    def hair_weights(pts):
        t = np.clip((7.35 - pts[:, 2]) / 1.15, 0.0, 1.0)
        return {"head": 1.0 - t, "hair_back": t}

    hv, hf = _load_meshy_hair()
    bm_hair = bmesh.new()
    bm_verts = [bm_hair.verts.new((float(x), float(y), float(z))) for x, y, z in hv]
    bm_hair.verts.ensure_lookup_table()
    for face in hf:
        bm_hair.faces.new([bm_verts[int(i)] for i in face])
    bm_hair.normal_update()
    hair_tone_rng_state = ch.rng.bit_generator.state
    ch.add_mesh("hair", bm_hair, "hair", hair_weights, tone_jitter=0.072)
    # Preserve the original facet colors of every subsequent, unchanged mesh.
    ch.rng.bit_generator.state = hair_tone_rng_state
    ch.rng.uniform(-0.072, 0.072, size=1500)


    # 4. SCULPTED ATHLETIC HOURGLASS BODY (smooth hip-to-thigh curve, shapely calves, real side-profile curves)
    bm_body = sdf_to_bmesh(
        body_sdf, (-1.75, -0.88, 0.75), (1.75, 0.98, 7.18),
        target_tris=2150, res=160, smooth_iters=2, facet_ripple=0.0
    )

    arm_sep = lambda pts: np.interp(pts[:, 2], [4.2, 4.8, 5.4, 6.0, 6.4, 6.8], [1.14, 1.08, 0.88, 0.72, 0.64, 0.58])
    cut_region(bm_body, "arm", lambda pts: arm_sep(pts) - np.abs(pts[:, 0]), snap=0.08)
    cut_region(bm_body, "hem", lambda pts: pts[:, 2] - (3.70 + 0.04 * np.abs(pts[:, 0])), snap=0.08)
    # Crisp shallow sweetheart / V-dip neckline matching clean faceted ref
    cut_region(
        bm_body,
        "neck",
        lambda pts: np.where(
            pts[:, 1] < 0.06,
            6.34 + 0.28 * np.minimum(np.abs(pts[:, 0]), 0.38),
            6.46,
        ) - pts[:, 2],
        snap=0.08,
    )
    cut_region(bm_body, "strap_in", lambda pts: np.abs(pts[:, 0]) - 0.30, snap=0.06)
    cut_region(bm_body, "strap_out", lambda pts: 0.52 - np.abs(pts[:, 0]), snap=0.06)

    def body_col(C, N, R):
        in_strap = (R["strap_in"] > 0) & (R["strap_out"] > 0) & (C[:, 2] > 6.18)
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
    ch.add_mesh("body", bm_body, body_col, body_weights, tone_jitter=0.042)

    # Sculpted feminine hands (readable from front & 100% mirror-symmetric)
    for s in SD:
        build_feminine_hand(ch, s, X(s, WR), V(*X(s, WR)) - V(*X(s, EL)), hand_scale=0.90, skin_mat="skin")

    # 5. SHORTER CHUNKIER TAN FACETED HEELED ANKLE BOOTS (true ankle-boot height, wider cuff & toe, clear dark heel)
    for s in SD:
        side = LR[s]
        ax = s * 0.44

        def boot_sdf(p, ax=ax, s=s):
            # True ankle-boot height (z=1.08) with chunky open cuff & rounded toe
            shaft = sd_capsule(p, (ax, 0.06, 1.12), (ax, 0.06, 0.46), 0.288, 0.248)
            vamp = sd_capsule(p, (ax, 0.05, 0.46), (ax + s * 0.03, -0.46, 0.20), 0.248, 0.205, scale=(1.0, 1.0, 0.86))
            toe = sd_ellipsoid(p, (ax + s * 0.04, -0.56, 0.18), (0.225, 0.225, 0.155))
            heel = sd_box(p, (ax, 0.16, 0.23), (0.175, 0.165, 0.23), radius=0.03)
            d = smin(0.08, shaft, vamp, toe)
            d = smin(0.035, d, heel)
            arch_cut = sd_box(p, (ax, -0.08, 0.085), (0.32, 0.115, 0.105), radius=0.02)
            d = ssub(0.02, d, arch_cut)
            cuff_top = 1.08 + 0.05 * (p[..., 1] - 0.06)
            return smax(0.02, d, p[..., 2] - cuff_top, 0.0 - p[..., 2])

        bm_boot = sdf_to_bmesh(
            boot_sdf, (ax - 0.42, -0.88, -0.04), (ax + 0.42, 0.46, 1.22),
            target_tris=285, res=84, smooth_iters=1
        )
        cut_region(bm_boot, "sole", lambda pts: 0.095 - pts[:, 2], snap=0.05)
        cut_region(bm_boot, "heel_blk", lambda pts: np.minimum(pts[:, 1] - 0.01, 0.34 - pts[:, 2]), snap=0.05)

        def boot_col(C, N, R):
            out = np.full(len(C), "boot", dtype=object)
            out[(R["sole"] > 0) | (R["heel_blk"] > 0)] = "sole"
            out[(C[:, 2] > 1.02) & (N[:, 2] > 0.58)] = "boot_in"
            return out

        ch.add_mesh(f"boot_{side}", bm_boot, boot_col, f"foot_{side}", tone_jitter=0.045)

    # 6. FULL-BODY ARMATURE (all 27 bones preserved) & CHILL CAMEO REACTION PRESETS
    add_human_skeleton(
        ch,
        pelvis_z=4.50,
        spine_z=5.30,
        chest_z=6.08,
        neck_z=6.78,
        head_top_z=8.50,
        sh=SH,
        el=EL,
        wr=WR,
        hip=HIP,
        kn=KN,
        an=AN,
        toe=TOE,
        hair_back_seg=((0.0, 0.32, 7.50), (0.0, 0.36, 6.20)),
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
    print(f"[Lorenza v2] Saved {OUT_BLEND} | bones={len(arm.data.bones)} | meshes={len(ch.objects)}")


if __name__ == "__main__":
    build()
