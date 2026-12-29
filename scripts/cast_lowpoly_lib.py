"""Fresh high-craft stylized faceted low-poly character toolkit for Cage Chaos.

Builds clean, flat-shaded triangulated low-poly characters from analytical SDFs
(OpenVDB -> Triangulate -> Decimate -> Crisp Region Cuts -> Full-Body Armature
+ Face Reaction Controls & Shape Keys).
"""

import math
import os
import bpy
import bmesh
import numpy as np
import openvdb
from mathutils import Vector, Matrix, Euler


def V(*vals):
    return np.array(vals, dtype=float)


def sd_ellipsoid(p, center, radii, rot_deg=None):
    q = p - V(*center)
    if rot_deg is not None:
        rm = np.array(Euler([math.radians(a) for a in rot_deg]).to_matrix())
        q = q @ rm
    r = V(*radii)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def sd_capsule(p, a, b, ra, rb, scale=None):
    a = V(*a)
    b = V(*b)
    q = p
    if scale is not None:
        inv = 1.0 / V(*scale)
        q = p * inv
        a = a * inv
        b = b * inv
    ab = b - a
    denom = max(float(ab @ ab), 1e-9)
    t = np.clip(((q - a) @ ab) / denom, 0.0, 1.0)
    return np.linalg.norm(q - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def sd_box(p, center, half_extents, radius=0.0, rot_deg=None):
    q = p - V(*center)
    if rot_deg is not None:
        rm = np.array(Euler([math.radians(a) for a in rot_deg]).to_matrix())
        q = q @ rm
    b = V(*half_extents)
    d = np.abs(q) - b
    outside = np.linalg.norm(np.maximum(d, 0.0), axis=-1)
    inside = np.minimum(np.maximum(d[..., 0], np.maximum(d[..., 1], d[..., 2])), 0.0)
    return outside + inside - radius


def smin(k, *ds):
    d = ds[0]
    for e in ds[1:]:
        h = np.maximum(k - np.abs(d - e), 0.0) / k
        d = np.minimum(d, e) - h * h * k * 0.25
    return d


def smax(k, *ds):
    return -smin(k, *[-d for d in ds])


def ssub(k, d_base, d_cut):
    return smax(k, d_base, -d_cut)


def make_wave_strand(pts, r0, r1, steps=16, wave_amp=0.08, wave_freq=14.0, phase=0.0,
                     side_amp_ratio=0.55, flat_y=1.0):
    P = np.array(pts, dtype=float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = max(cum[-1], 1e-6)
    out = []
    for i in range(steps):
        u = i / max(steps - 1, 1)
        s = u * total
        idx = int(np.clip(np.searchsorted(cum, s) - 1, 0, len(P) - 2))
        t = (s - cum[idx]) / max(seg[idx], 1e-6)
        c = P[idx] * (1.0 - t) + P[idx + 1] * t
        radial = np.array([c[0], c[1] * flat_y, 0.0])
        rn = np.linalg.norm(radial)
        radial = radial / rn if rn > 1e-4 else np.array([0.0, 1.0, 0.0])
        tangent = np.cross(radial, np.array([0.0, 0.0, 1.0]))
        envelope = math.sin(min(1.0, u * 1.4) * math.pi * 0.5) * (1.0 - 0.25 * u)
        w = math.sin(phase + u * wave_freq) * wave_amp * envelope
        w2 = math.cos(phase + u * wave_freq * 0.85) * wave_amp * side_amp_ratio * envelope
        pos = c + radial * w + tangent * w2
        rad = float(np.interp(u, [0.0, 0.18, 0.65, 1.0], [r0 * 0.82, r0, r0 * 0.84, r1]))
        rad *= 1.0 + 0.12 * math.sin(phase + u * wave_freq + 1.0)
        out.append((tuple(pos), rad))
    return out


def sd_strands(p, strands_list, blend_k=0.045):
    d = None
    for st in strands_list:
        e = np.minimum.reduce([
            sd_capsule(p, a, b, ra, rb)
            for (a, ra), (b, rb) in zip(st, st[1:])
        ])
        d = e if d is None else smin(blend_k, d, e)
    return d


def sdf_to_bmesh(sdf_fn, lo, hi, target_tris, res=115, smooth_iters=2,
                 facet_ripple=0.0, ripple_wl=0.65):
    lo_v = V(*lo)
    hi_v = V(*hi)
    vx = float((hi_v - lo_v).max()) / res
    n = np.ceil((hi_v - lo_v) / vx).astype(int) + 1
    grid_pts = np.stack(
        np.meshgrid(*[lo_v[i] + vx * np.arange(n[i]) for i in range(3)], indexing="ij"),
        axis=-1,
    )
    d = sdf_fn(grid_pts).astype(np.float32)
    if facet_ripple:
        k = 2.0 * math.pi / ripple_wl
        x, y, z = grid_pts[..., 0], grid_pts[..., 1], grid_pts[..., 2]
        d += (
            facet_ripple
            * (
                np.sin(k * (x + 0.29 * z) + 0.7) * np.sin(k * (z * 0.91 - 0.23 * y) + 1.9)
                + np.sin(k * (y + 0.25 * x)) * np.sin(k * (z * 1.17 + 0.28 * x) + 0.4)
            )
        ).astype(np.float32)

    for ax in range(3):
        for edge in (0, -1):
            sl = [slice(None)] * 3
            sl[ax] = edge
            d[tuple(sl)] = np.maximum(d[tuple(sl)], vx * 0.5)

    vdb = openvdb.FloatGrid(float(vx * 50.0))
    vdb.copyFromArray(d)
    pts, _, quads = vdb.convertToPolygons(isovalue=0.0)
    if len(quads) == 0:
        raise RuntimeError("Empty SDF isosurface!")

    me = bpy.data.meshes.new("_tmp_sdf")
    me.from_pydata((pts * vx + lo_v).tolist(), [], quads.tolist())
    me.update()
    ob = bpy.data.objects.new("_tmp_sdf", me)
    bpy.context.scene.collection.objects.link(ob)

    if smooth_iters > 0:
        ms = ob.modifiers.new("Smooth", "SMOOTH")
        ms.iterations = smooth_iters
        ms.factor = 0.5

    ob.modifiers.new("Tri", "TRIANGULATE")
    md = ob.modifiers.new("Dec", "DECIMATE")
    md.ratio = min(1.0, target_tris / max(2.0 * len(quads), 1.0))
    md.use_collapse_triangulate = True

    deps = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(deps)
    bm = bmesh.new()
    bm.from_mesh(ev.to_mesh())
    ev.to_mesh_clear()

    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me, do_unlink=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cut_region(bm, name, fn, snap=0.12):
    layer = bm.verts.layers.float.new(name)
    bm.verts.ensure_lookup_table()
    coords = np.array([v.co[:] for v in bm.verts])
    vals = fn(coords)
    for v, x in zip(bm.verts, vals):
        v[layer] = float(x) if abs(x) > 1e-6 else 1e-6

    for e in list(bm.edges):
        a, b = e.verts
        if a[layer] * b[layer] < 0.0:
            t = a[layer] / (a[layer] - b[layer])
            if t < snap:
                a.co = a.co.lerp(b.co, t)
                a[layer] = 0.0
            elif t > 1.0 - snap:
                b.co = a.co.lerp(b.co, t)
                b[layer] = 0.0

    for e in list(bm.edges):
        a, b = e.verts
        if a[layer] * b[layer] < 0.0:
            t = a[layer] / (a[layer] - b[layer])
            _, nv = bmesh.utils.edge_split(e, a, t)
            nv[layer] = 0.0

    for fc in list(bm.faces):
        zeros = [v for v in fc.verts if v[layer] == 0.0]
        if len(zeros) == 2 and not any(set(zeros) == set(e.verts) for e in fc.edges):
            bmesh.utils.face_split(fc, zeros[0], zeros[1])

    ngons = [f for f in bm.faces if len(f.verts) > 3]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)


def hex_to_linear(h):
    h = h.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]


def make_material(name, hex_color, roughness=0.78, specular=0.22, metallic=0.0,
                  emission=0.0):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = hex_to_linear(hex_color)
    m.diffuse_color = (*col, 1.0)

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "tone"
    scale_node = nt.nodes.new("ShaderNodeVectorMath")
    scale_node.operation = "SCALE"
    scale_node.inputs[0].default_value = col
    nt.links.new(attr.outputs["Fac"], scale_node.inputs["Scale"])
    nt.links.new(scale_node.outputs[0], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = specular
    bsdf.inputs["Metallic"].default_value = metallic
    if emission > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    return m


class LowPolyChar:
    def __init__(self, col_name, rig_name, scale, palette):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.col_name = col_name
        self.rig_name = rig_name
        self.scale = scale
        self.palette = dict(palette)
        self.rng = np.random.default_rng(42)
        self.objects = []
        self.bone_defs = {}

        self.col = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(self.col)

    def get_mat(self, key):
        spec = self.palette[key]
        if isinstance(spec, str):
            return make_material(f"{self.col_name}_{key}", spec)
        return make_material(f"{self.col_name}_{key}", **spec)

    def add_bone(self, name, head, tail, parent=None, roll=0.0):
        self.bone_defs[name] = (
            Vector(head) * self.scale,
            Vector(tail) * self.scale,
            parent,
            roll,
        )

    def add_mesh(self, name, bm, color_spec, weights_spec, tone_jitter=0.045):
        bm.normal_update()
        faces = list(bm.faces)
        if not faces:
            bm.free()
            return None

        centers = np.array([f.calc_center_median()[:] for f in faces])
        normals = np.array([f.normal[:] for f in faces])
        regions = {}
        for layer in bm.verts.layers.float:
            regions[layer.name] = np.array([
                sum(v[layer] for v in f.verts) / len(f.verts) for f in faces
            ])

        if callable(color_spec):
            face_mats = color_spec(centers, normals, regions)
        else:
            face_mats = np.full(len(faces), color_spec, dtype=object)

        bmesh.ops.scale(bm, vec=(self.scale, self.scale, self.scale), verts=bm.verts)
        bm.normal_update()

        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()

        unique_mats = []
        mat_index_map = {}
        for mname in face_mats:
            if mname not in mat_index_map:
                mat_index_map[mname] = len(unique_mats)
                unique_mats.append(mname)
                me.materials.append(self.get_mat(mname))

        for poly, mname in zip(me.polygons, face_mats):
            poly.material_index = mat_index_map[mname]
            poly.use_smooth = False

        tone_attr = me.attributes.new("tone", "FLOAT", "FACE")
        if tone_jitter > 0.0:
            tones = 1.0 + self.rng.uniform(-tone_jitter, tone_jitter, size=len(me.polygons))
            tones += np.clip(normals[:, 2], -1.0, 1.0) * (tone_jitter * 0.35)
        else:
            tones = np.ones(len(me.polygons), dtype=float)
        tone_attr.data.foreach_set("value", tones.tolist())
        me.update()

        ob = bpy.data.objects.new(name, me)
        self.col.objects.link(ob)
        self.objects.append((ob, weights_spec))
        return ob

    def add_shape_keys(self, obj, specs):
        obj.shape_key_add(name="Basis", from_mix=False)
        me = obj.data
        base = np.array([v.co[:] for v in me.vertices]) / self.scale
        for kname, fn in specs.items():
            sk = obj.shape_key_add(name=kname, from_mix=False)
            delta = fn(base)
            new_pts = (base + delta) * self.scale
            for i, co in enumerate(new_pts):
                sk.data[i].co = co

    def finalize(self, out_blend_path, pose_presets=None):
        arm_data = bpy.data.armatures.new(self.rig_name)
        arm_data.display_type = "STICK"
        arm_obj = bpy.data.objects.new(self.rig_name, arm_data)
        self.col.objects.link(arm_obj)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.mode_set(mode="EDIT")

        ebones = {}
        for bname, (head, tail, parent, roll) in self.bone_defs.items():
            eb = arm_data.edit_bones.new(bname)
            eb.head = head
            eb.tail = tail if (tail - head).length > 1e-4 else head + Vector((0, 0, 0.05))
            eb.roll = roll
            ebones[bname] = eb
        for bname, (_, _, parent, _) in self.bone_defs.items():
            if parent and parent in ebones:
                ebones[bname].parent = ebones[parent]
                ebones[bname].use_connect = False

        bone_segs = {}
        for bname, (head, tail, _, _) in self.bone_defs.items():
            bone_segs[bname] = (
                np.array(head[:]) / self.scale,
                np.array(tail[:]) / self.scale,
            )

        bpy.ops.object.mode_set(mode="OBJECT")

        for ob, wspec in self.objects:
            ob.parent = arm_obj
            mod = ob.modifiers.new("Armature", "ARMATURE")
            mod.object = arm_obj

            verts_d = np.array([v.co[:] for v in ob.data.vertices]) / self.scale
            n_v = len(verts_d)

            if isinstance(wspec, str):
                vg = ob.vertex_groups.new(name=wspec)
                vg.add(list(range(n_v)), 1.0, "REPLACE")
            elif callable(wspec):
                wdict = wspec(verts_d)
                for bname, arr in wdict.items():
                    vg = ob.vertex_groups.new(name=bname)
                    for i, val in enumerate(arr):
                        if val > 1e-4:
                            vg.add([i], float(val), "REPLACE")
            else:
                weights = {}
                total = np.zeros(n_v, dtype=float)
                for bname, rad in wspec:
                    a, b = bone_segs[bname]
                    ab = b - a
                    denom = max(float(ab @ ab), 1e-9)
                    t = np.clip(((verts_d - a) @ ab) / denom, 0.0, 1.0)
                    closest = a + t[:, None] * ab
                    dist = np.linalg.norm(verts_d - closest, axis=1)
                    w = np.exp(-((dist / max(rad, 1e-4)) ** 2.4))
                    weights[bname] = w
                    total += w
                total = np.maximum(total, 1e-9)
                for bname, w in weights.items():
                    wn = w / total
                    vg = ob.vertex_groups.new(name=bname)
                    for i, val in enumerate(wn):
                        if val > 0.01:
                            vg.add([i], float(val), "REPLACE")

        if pose_presets:
            import json
            arm_obj["pose_presets"] = json.dumps(pose_presets)

        os.makedirs(os.path.dirname(out_blend_path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out_blend_path)
        return arm_obj


def build_almond_eyes_and_brows(
    ch,
    head_sdf,
    eye_z,
    eye_x,
    eye_w,
    eye_h,
    iris_r,
    pupil_r,
    brow_z,
    brow_pts,
    lash_thick=0.024,
    lash_wing=0.0,
    tilt_deg=0.0,
    iris_mat="iris",
    iris_dark_mat="iris_d",
    lid_mat="skin",
    lash_mat="lash",
    brow_mat="brow",
):
    """Build expressive almond-shaped eyes with tight dark lash rim, catchlights & sculpted brows."""
    ys = np.linspace(-0.85, -0.20, 160)
    probe = np.stack([np.full_like(ys, eye_x), ys, np.full_like(ys, eye_z)], axis=-1)
    dvals = head_sdf(probe)
    surf_y = float(ys[int(np.argmin(np.abs(dvals)))])

    for s, side in ((1, "L"), (-1, "R")):
        cx = s * eye_x
        cy = surf_y + eye_w * 0.24
        cz = eye_z

        # 1. Almond ellipsoid eyeball
        bm_eye = bmesh.new()
        bmesh.ops.create_icosphere(bm_eye, subdivisions=2, radius=1.0)
        for v in bm_eye.verts:
            v.co.x *= eye_w
            v.co.y *= eye_w * 0.66
            v.co.z *= eye_h
            if tilt_deg:
                ang = math.radians(s * tilt_deg)
                x0, z0 = v.co.x, v.co.z
                v.co.x = x0 * math.cos(ang) - z0 * math.sin(ang)
                v.co.z = x0 * math.sin(ang) + z0 * math.cos(ang)
            v.co += Vector((cx, cy, cz))

        def radial_front(pts, cx=cx, cy=cy, cz=cz):
            dx = (pts[:, 0] - cx) / 1.0
            dz = (pts[:, 2] - cz) / 1.03
            r = np.sqrt(dx * dx + dz * dz)
            return np.where(pts[:, 1] < cy, r, 9.0)

        cut_region(bm_eye, "iris_out", lambda p: iris_r * 1.12 - radial_front(p), snap=0.06)
        cut_region(bm_eye, "iris_in", lambda p: iris_r * 0.88 - radial_front(p), snap=0.06)
        cut_region(bm_eye, "pupil", lambda p: pupil_r - radial_front(p), snap=0.06)
        gx = cx - 0.036
        gz = cz + 0.040
        cut_region(
            bm_eye,
            "glint",
            lambda p, gx=gx, gz=gz, cy=cy: np.where(
                p[:, 1] < cy,
                0.030 - np.sqrt((p[:, 0] - gx) ** 2 + (p[:, 2] - gz) ** 2),
                -1.0,
            ),
            snap=0.04,
        )

        def eye_color(C, N, R):
            out = np.full(len(C), "sclera", dtype=object)
            out[R["iris_out"] > 0] = iris_dark_mat
            out[R["iris_in"] > 0] = iris_mat
            out[R["pupil"] > 0] = "pupil"
            out[R["glint"] > 0] = "glint"
            return out

        ch.add_bone(f"eye_{side}", (cx, cy, cz), (cx, cy - 0.28, cz), "head")
        ch.add_mesh(f"eye_{side}", bm_eye, eye_color, f"eye_{side}", tone_jitter=0.0)

        # 2. Tight-hugging upper lash line + eyelid shell (no gap!)
        bm_lid = bmesh.new()
        n_seg = 10
        ring_bot = []
        ring_mid = []
        ring_top = []
        ring_back = []
        for i in range(n_seg + 1):
            u = i / n_seg  # 0 = inner corner, 1 = outer corner
            arch = math.sin(u * math.pi)
            wing = lash_wing * (u ** 2.4)
            # Tightly follow the upper contour of the almond eyeball
            dx_local = -eye_w * 0.96 + u * (eye_w * 1.96 + wing)
            depth_t = max(-1.0, min(1.0, dx_local / (eye_w * 1.05)))
            dy_front = -eye_w * 0.67 * math.sqrt(max(0.06, 1.0 - 0.85 * depth_t * depth_t))
            dz_bot = eye_h * (0.04 + 0.82 * arch) + wing * 0.35
            dz_mid = dz_bot + lash_thick * (0.65 + 0.60 * arch + (0.65 if u > 0.72 else 0.0))
            dz_top = dz_mid + eye_h * 0.26 * (0.45 + 0.55 * arch)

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
            ring_top.append(bm_lid.verts.new(to_world(dx_local, dy_front + 0.008, dz_top)))
            ring_back.append(bm_lid.verts.new(to_world(dx_local * 0.96, 0.04, dz_top - 0.015)))

        for i in range(n_seg):
            bm_lid.faces.new((ring_bot[i], ring_bot[i + 1], ring_mid[i + 1], ring_mid[i]))
            bm_lid.faces.new((ring_mid[i], ring_mid[i + 1], ring_top[i + 1], ring_top[i]))
            bm_lid.faces.new((ring_top[i], ring_top[i + 1], ring_back[i + 1], ring_back[i]))
        bmesh.ops.triangulate(bm_lid, faces=bm_lid.faces)
        bmesh.ops.recalc_face_normals(bm_lid, faces=bm_lid.faces)

        def lid_color(C, N, R, cz=cz, eye_h=eye_h, lash_thick=lash_thick):
            # Front lower band is rich dark lash line, upper cap is eyelid skin
            is_lash = (C[:, 1] < cy - eye_w * 0.25) & (C[:, 2] < cz + eye_h * 0.94 + lash_thick)
            return np.where(is_lash, lash_mat, lid_mat).astype(object)

        ch.add_bone(f"eyelid_{side}", (cx, cy, cz), (cx, cy - 0.22, cz + 0.08), "head")
        ch.add_mesh(f"eyelid_{side}", bm_lid, lid_color, f"eyelid_{side}", tone_jitter=0.015)

        # 3. Sculpted faceted eyebrow
        bm_br = bmesh.new()
        front_verts = []
        back_verts = []
        for (bx, bz) in brow_pts:
            px = cx + s * bx
            pz = brow_z + bz
            pr = np.stack([np.full_like(ys, px), ys, np.full_like(ys, pz)], axis=-1)
            sy = float(ys[int(np.argmin(np.abs(head_sdf(pr))))])
            front_verts.append(bm_br.verts.new((px, sy - 0.038, pz)))
            back_verts.append(bm_br.verts.new((px, sy + 0.028, pz)))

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
        ch.add_mesh(f"brow_{side}", bm_br, brow_mat, f"brow_{side}", tone_jitter=0.04)


def build_smile_mouth(ch, surface_sdf, z_center, half_w, half_h, lip_mat="lip",
                      teeth_mat="teeth", inner_mat="mouth_in", smile_lift=0.045,
                      y_offset=-0.022, bone_name="jaw", add_talk_keys=False):
    ys = np.linspace(-0.90, -0.25, 160)

    def surf_y_at(x, z):
        pr = np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], axis=-1)
        return float(ys[int(np.argmin(np.abs(surface_sdf(pr))))])

    n_seg = 10
    bm = bmesh.new()
    upper_outer, upper_inner, lower_inner, lower_outer = [], [], [], []
    teeth_top, teeth_bot = [], []

    for i in range(n_seg + 1):
        u = (i / n_seg) * 2.0 - 1.0
        x = u * half_w
        curve = smile_lift * (u * u)
        open_env = max(0.0, 1.0 - u * u) ** 0.72
        z_mid = z_center + curve
        bow = 0.008 * math.cos(u * math.pi * 2.0) * (1.0 - abs(u))
        z_uo = z_mid + half_h * (0.48 + 0.55 * open_env) + bow
        z_ui = z_mid + half_h * 0.42 * open_env
        z_li = z_mid - half_h * 0.56 * open_env
        z_lo = z_mid - half_h * (0.50 + 0.65 * open_env)

        sy = surf_y_at(x, z_mid) + y_offset
        upper_outer.append(bm.verts.new((x, sy + 0.015, z_uo)))
        upper_inner.append(bm.verts.new((x, sy - 0.016, z_ui)))
        lower_inner.append(bm.verts.new((x, sy - 0.014, z_li)))
        lower_outer.append(bm.verts.new((x, sy + 0.015, z_lo)))
        teeth_top.append(bm.verts.new((x * 0.96, sy + 0.002, z_ui + 0.003)))
        teeth_bot.append(bm.verts.new((x * 0.96, sy + 0.004, z_li - 0.003)))

    for i in range(n_seg):
        bm.faces.new((upper_outer[i], upper_outer[i + 1], upper_inner[i + 1], upper_inner[i]))
        bm.faces.new((lower_inner[i], lower_inner[i + 1], lower_outer[i + 1], lower_outer[i]))
        bm.faces.new((teeth_top[i], teeth_top[i + 1], teeth_bot[i + 1], teeth_bot[i]))

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    def mouth_col(C, N, R, z_center=z_center, half_h=half_h, half_w=half_w, smile_lift=smile_lift):
        u = np.clip(C[:, 0] / max(half_w, 1e-4), -1.0, 1.0)
        z_mid = z_center + smile_lift * (u * u)
        open_env = np.maximum(0.0, 1.0 - u * u) ** 0.72
        z_ui = z_mid + half_h * 0.42 * open_env
        z_li = z_mid - half_h * 0.56 * open_env
        is_teeth = (C[:, 2] < z_ui) & (C[:, 2] > z_li)
        return np.where(is_teeth, teeth_mat, lip_mat).astype(object)

    ob = ch.add_mesh("mouth", bm, mouth_col, bone_name, tone_jitter=0.015)

    specs = {
        "smile_big": lambda pts: np.column_stack([
            pts[:, 0] * 0.14,
            np.zeros(len(pts)),
            np.where(np.abs(pts[:, 0]) > half_w * 0.4, 0.032, 0.0),
        ]),
        "smirk": lambda pts: np.column_stack([
            np.zeros(len(pts)),
            np.zeros(len(pts)),
            np.clip(pts[:, 0] / max(half_w, 1e-4), 0.0, 1.0) * 0.048,
        ]),
        "deadpan": lambda pts: np.column_stack([
            -pts[:, 0] * 0.15,
            np.zeros(len(pts)),
            (z_center - pts[:, 2]) * 0.55,
        ]),
    }
    if add_talk_keys:
        specs.update({
            "talk_open": lambda pts: np.column_stack([
                -pts[:, 0] * 0.08,
                np.zeros(len(pts)),
                np.where(pts[:, 2] < z_center + 0.005, -0.095, 0.018),
            ]),
            "talk_wide": lambda pts: np.column_stack([
                pts[:, 0] * 0.18,
                np.zeros(len(pts)),
                np.where(pts[:, 2] < z_center + 0.005, -0.055, 0.020),
            ]),
            "talk_o": lambda pts: np.column_stack([
                -pts[:, 0] * 0.36,
                np.full(len(pts), -0.025),
                np.where(pts[:, 2] < z_center + 0.005, -0.080, 0.025),
            ]),
            "shock": lambda pts: np.column_stack([
                -pts[:, 0] * 0.25,
                np.zeros(len(pts)),
                np.where(pts[:, 2] < z_center + 0.005, -0.115, 0.035),
            ]),
        })
    ch.add_shape_keys(ob, specs)
    return ob


def build_faceted_hand(ch, side_sign, wrist_pos, dir_vec, hand_scale, skin_mat="skin"):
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
    fwd = fwd / np.linalg.norm(fwd)
    if fwd[1] > 0:
        fwd = -fwd

    def pt(u_d, u_lat, u_fwd):
        return w + (d * u_d + lat * u_lat + fwd * u_fwd) * hand_scale

    def hand_sdf(p):
        palm = sd_capsule(p, pt(0.02, 0.0, 0.0), pt(0.30, -0.02, 0.0), 0.145 * hand_scale, 0.155 * hand_scale)
        fingers = sd_capsule(p, pt(0.28, -0.02, -0.01), pt(0.58, -0.07, -0.04), 0.130 * hand_scale, 0.080 * hand_scale)
        thumb = sd_capsule(p, pt(0.08, -0.04, 0.09), pt(0.33, -0.06, 0.21), 0.070 * hand_scale, 0.048 * hand_scale)
        return smin(0.055 * hand_scale, smin(0.045 * hand_scale, palm, fingers), thumb)

    c = pt(0.29, -0.03, 0.03)
    ext = 0.52 * hand_scale
    bm = sdf_to_bmesh(hand_sdf, c - ext, c + ext, target_tris=125, res=58, smooth_iters=1)
    ch.add_mesh(f"hand_{side}", bm, skin_mat, f"hand_{side}", tone_jitter=0.04)


def add_human_skeleton(ch, pelvis_z, spine_z, chest_z, neck_z, head_top_z,
                       sh, el, wr, hip, kn, an, toe, jaw_pos=None, hair_back_seg=None):
    existing = dict(ch.bone_defs)
    ch.bone_defs.clear()

    ch.add_bone("root", (0, 0, 0), (0, 0.65, 0))
    ch.add_bone("pelvis", (0, 0, pelvis_z), (0, 0, spine_z), "root")
    ch.add_bone("spine", (0, 0, spine_z), (0, 0, chest_z), "pelvis")
    ch.add_bone("chest", (0, 0, chest_z), (0, 0, neck_z), "spine")
    ch.add_bone("neck", (0, 0.02, neck_z), (0, 0.02, neck_z + 0.48), "chest")
    ch.add_bone("head", (0, 0.02, neck_z + 0.48), (0, 0.02, head_top_z), "neck")

    if jaw_pos is not None:
        jx, jy, jz = jaw_pos
        ch.add_bone("jaw", (jx, jy, jz), (jx, jy - 0.35, jz - 0.08), "head")

    if hair_back_seg is not None:
        ch.add_bone("hair_back", hair_back_seg[0], hair_back_seg[1], "head")

    for s, side in ((1, "L"), (-1, "R")):
        X = lambda v: (s * v[0], v[1], v[2])
        sh_root = (s * 0.28, sh[1], sh[2] + 0.10)
        hand_tip = V(*X(wr)) + (V(*X(wr)) - V(*X(el))) * 0.36
        ch.add_bone(f"shoulder_{side}", sh_root, X(sh), "chest")
        ch.add_bone(f"upper_arm_{side}", X(sh), X(el), f"shoulder_{side}")
        ch.add_bone(f"lower_arm_{side}", X(el), X(wr), f"upper_arm_{side}")
        ch.add_bone(f"hand_{side}", X(wr), tuple(hand_tip), f"lower_arm_{side}")
        ch.add_bone(f"thigh_{side}", X(hip), X(kn), "pelvis")
        ch.add_bone(f"shin_{side}", X(kn), X(an), f"thigh_{side}")
        ch.add_bone(f"foot_{side}", X(an), X(toe), f"shin_{side}")

    ch.bone_defs.update(existing)
