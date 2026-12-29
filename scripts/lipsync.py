"""
lipsync.py - real WAV-driven lip-sync + eye/brow reactions for Hamedes (Cage Chaos).

Hamedes's mouth is a small filled patch on the front of his face (material ``Hamedes_Mouth``,
a 9x9 grid, front + back shell = 162 vertices) driven by the body shape keys
``mouth_deadpan``, ``mouth_open_dumb``, ``mouth_manic_grin`` and ``mouth_shock_o``.

NOTE: in the original rig files those four mouth keys were EMPTY (identical to Basis) because the
mouth's Solidify modifier was applied before the keys were transferred. ``repair_mouth_shape_keys``
rebuilds them from the original outline formulas in ``scripts/build_hamedes.py``. The repo copies of
``rigs/hamedes.blend`` and ``templates/cage_chaos_master.blend`` are already repaired;
``apply_wav_lipsync`` also repairs automatically if it ever finds flat mouth keys.

Usage (inside Blender, headless or UI):
    import sys; sys.path.insert(0, "/path/to/cage-chaos/scripts")
    import lipsync
    info = lipsync.apply_wav_lipsync(body, arm, "episodes/ep01_ai_facts/voice/hook.wav",
                                     start_frame=1, fps=30, intensity=1.0)
    # apply_wav_lipsync also runs apply_eye_reactions for the same line (eyes="auto").

Mouth rules (quality bar: mouth must fit the talking perfectly):
  * loudness envelope -> open on every syllable, closed in every pause
  * each syllable gets ONE distinct shape: round "O" (mouth_shock_o) for dark/rounded vowels,
    wide open (mouth_open_dumb) for bright vowels; shapes hold for the whole syllable (no flicker)
  * snappy 1-2 frame open/close transitions; open = fully open (no mushy half-open hovering)
  * pauses / silences close cleanly to mouth_deadpan (the Butcher flat mouth)
  * slight head talk-nods on syllable onsets + cheek bounce on loud syllables

Eye rules:
  * natural blinks every ~2-4 s (3-frame blink), never during an accent pop
  * accent pops on vocal emphasis peaks: eyes widen / pop bigger, brows shoot up,
    quick and snappy, returning to the locked expression
  * everything is ADDITIVE on top of the keyed expression pose, so the 4 locked expressions stay.

Only stdlib (wave) + numpy (bundled with Blender) are used.
Command line test:
    blender -b templates/cage_chaos_master.blend -P scripts/lipsync.py -- \\
        --wav episodes/ep01_ai_facts/voice/hook.wav --start 1 --report /tmp/lipsync_report.json
"""
import json
import math
import os
import random
import sys
import wave

import bpy
import numpy as np

BODY_NAME = "Hamedes_Body"
RIG_NAME = "Hamedes_Rig"
MOUTH_KEYS = ["mouth_deadpan", "mouth_open_dumb", "mouth_manic_grin", "mouth_shock_o"]
MOUTH_MATERIAL = "Hamedes_Mouth"
MOUTH_FORWARD = {"mouth_deadpan": 0.003, "mouth_open_dumb": 0.009, "mouth_manic_grin": 0.009, "mouth_shock_o": 0.011}
D = math.radians


# ------------------------------------------------------------------ mouth shape key repair
def _mouth_outline(kind, cx, sy):
    """Original mouth outlines from scripts/build_hamedes.py (local x, z around MOUTH_C)."""
    if kind == "mouth_neutral":
        x = 0.074 * cx
        t = abs(cx)
        zline = -0.020 + 0.017 * t ** 1.5 - 0.015 * math.sin(math.pi * t) ** 1.2
        return x, zline + sy * 0.0072
    if kind == "mouth_deadpan":
        x = 0.066 * cx
        return x, -0.024 - 0.003 * (1 - cx * cx) + sy * 0.0058
    if kind == "mouth_open_dumb":
        return 0.040 * cx, -0.036 + 0.034 * sy
    if kind == "mouth_manic_grin":
        x = 0.128 * cx
        if sy >= 0:
            z = -0.006 + 0.008 * sy
        else:
            z = -0.006 + 0.062 * sy * (0.6 + 0.4 * (1 - cx * cx))
        z += 0.020 * cx * cx
        return x, z
    if kind == "mouth_shock_o":
        # enlarged vs the original build outline (0.046 / 0.050) so the round "O" reads clearly
        # on camera at medium / wide framing; still a distinct round shape vs mouth_open_dumb.
        return 0.060 * cx, -0.040 + 0.064 * sy
    raise ValueError(kind)


def _mouth_grid_params(n=8):
    pts = []
    for j in range(n + 1):
        v = -1 + 2 * j / n
        for i in range(n + 1):
            u = -1 + 2 * i / n
            cx = u * math.sqrt(max(0.0, 1 - v * v / 2))
            sy = v * math.sqrt(max(0.0, 1 - u * u / 2))
            pts.append((cx, sy))
    return pts


def mouth_vertex_indices(body):
    me = body.data
    slots = [i for i, m in enumerate(me.materials) if m and m.name == MOUTH_MATERIAL]
    if not slots:
        return []
    vs = set()
    for p in me.polygons:
        if p.material_index in slots:
            vs.update(p.vertices)
    return sorted(vs)


def mouth_keys_are_flat(body, tol=1e-5):
    sk = body.data.shape_keys
    if not sk:
        return True
    basis = sk.key_blocks["Basis"]
    idx = mouth_vertex_indices(body)
    for name in MOUTH_KEYS:
        kb = sk.key_blocks.get(name)
        if kb is None:
            return True
        if any((kb.data[i].co - basis.data[i].co).length > tol for i in idx):
            return False
    return True


def repair_mouth_shape_keys(body=None, force=False, verbose=True):
    """Rebuild the four mouth shape keys if they are flat (no vertex movement).
    The mouth patch is a 9x9 grid (front shell) followed by its solidified back shell; both shells
    get the same (x, z) displacement from the neutral outline to each target outline, keeping their
    original depth offset. Returns True if a repair was written."""
    body = body or bpy.data.objects[BODY_NAME]
    sk = body.data.shape_keys
    if sk is None:
        body.shape_key_add(name="Basis")
        sk = body.data.shape_keys
    if not force and not mouth_keys_are_flat(body):
        return False
    idx = mouth_vertex_indices(body)
    grid = _mouth_grid_params(8)
    n_grid = len(grid)
    if len(idx) != 2 * n_grid or idx != list(range(idx[0], idx[-1] + 1)):
        raise RuntimeError(f"Unexpected mouth topology: {len(idx)} verts (expected {2 * n_grid})")
    basis = sk.key_blocks["Basis"]
    for name in MOUTH_KEYS:
        kb = sk.key_blocks.get(name) or body.shape_key_add(name=name)
        kb.value = 0.0
        for shell in (0, 1):
            for k, (cx, sy) in enumerate(grid):
                vid = idx[shell * n_grid + k]
                nx, nz = _mouth_outline("mouth_neutral", cx, sy)
                tx, tz = _mouth_outline(name, cx, sy)
                co = basis.data[vid].co.copy()
                co.x += tx - nx
                co.z += tz - nz
                # push the mouth patch slightly toward camera (-Y) so opened shapes never sink
                # into the curved fur surface (the round "O" extends well below the neutral mouth)
                co.y -= MOUTH_FORWARD.get(name, 0.0)
                kb.data[vid].co = co
    if verbose:
        print(f"[lipsync] repaired flat mouth shape keys on {body.name}: {MOUTH_KEYS}")
    return True


LIVE_MOUTH_NAME = "Hamedes_MouthLive"
MOUTH_HIDE_GROUP = "MouthHide"


def ensure_live_mouth(body=None, arm=None):
    """Make mouth shape keys survive the Soft Body modifier.

    Blender's Soft Body outputs its simulated mesh and ignores shape-key changes made after the
    simulation starts, so mouth keys animated on Hamedes_Body never show once Soft Body is on
    (verified: with Soft Body enabled the mouth stays the neutral "w" on every frame). Fix: add a
    lightweight copy of the mouth patch, Hamedes_MouthLive (162 verts, same material), that
    follows the head bone through an Armature modifier (no Soft Body) and whose shape keys are
    driven by the body's mouth keys. The original mouth faces on the body are hidden with a Mask
    modifier (vertex group MouthHide). Idempotent; returns the live mouth object.
    """
    body = body or bpy.data.objects[BODY_NAME]
    arm = arm or bpy.data.objects[RIG_NAME]
    idx = mouth_vertex_indices(body)
    hv = body.vertex_groups.get(MOUTH_HIDE_GROUP) or body.vertex_groups.new(name=MOUTH_HIDE_GROUP)
    hv.add(idx, 1.0, 'REPLACE')
    mask = body.modifiers.get(MOUTH_HIDE_GROUP)
    if mask is None:
        mask = body.modifiers.new(MOUTH_HIDE_GROUP, 'MASK')
    mask.vertex_group = MOUTH_HIDE_GROUP
    mask.invert_vertex_group = True

    existing = bpy.data.objects.get(LIVE_MOUTH_NAME)
    if existing is not None:
        return existing

    me = body.data
    idxset = set(idx)
    remap = {v: i for i, v in enumerate(idx)}
    verts = [tuple(me.vertices[v].co) for v in idx]
    faces = [tuple(remap[v] for v in p.vertices) for p in me.polygons if all(v in idxset for v in p.vertices)]
    mme = bpy.data.meshes.new(LIVE_MOUTH_NAME)
    mme.from_pydata(verts, [], faces)
    mme.update()
    for poly in mme.polygons:
        poly.use_smooth = True
    mat = bpy.data.materials.get(MOUTH_MATERIAL)
    if mat:
        mme.materials.append(mat)
    mo = bpy.data.objects.new(LIVE_MOUTH_NAME, mme)
    for c in body.users_collection:
        c.objects.link(mo)
    mo.shape_key_add(name="Basis")
    src = me.shape_keys
    for k in MOUTH_KEYS:
        kb = mo.shape_key_add(name=k)
        for v in idx:
            kb.data[remap[v]].co = src.key_blocks[k].data[v].co
        fc = kb.driver_add("value")
        d = fc.driver
        d.type = 'AVERAGE'
        var = d.variables.new()
        var.name = "v"
        var.type = 'SINGLE_PROP'
        var.targets[0].id_type = 'KEY'
        var.targets[0].id = src
        var.targets[0].data_path = 'key_blocks["%s"].value' % k
    vg = mo.vertex_groups.new(name="head")
    vg.add(list(range(len(verts))), 1.0, 'REPLACE')
    am = mo.modifiers.new("Armature", 'ARMATURE')
    am.object = arm
    mo.parent = body.parent
    mo.matrix_parent_inverse = body.matrix_parent_inverse.copy()
    mo.matrix_basis = body.matrix_basis.copy()
    print("[lipsync] created", LIVE_MOUTH_NAME, "(Soft Body-proof mouth overlay)")
    return mo


def move_mouth_animation_to_live(body=None, live=None):
    """Keep animated mouth shape keys OFF Hamedes_Body while Soft Body is active.

    Keyframing mouth_* shape keys on Hamedes_Body underneath its Soft Body modifier makes the
    Soft Body solver explode (vertices go to ~1e15, then NaN), so the whole body disappears while
    Hamedes_MouthLive keeps talking in mid-air. Fix: copy every mouth_* fcurve from the body's
    shape keys onto Hamedes_MouthLive (dropping the drivers that read the body keys), then delete
    the body's mouth_* fcurves and hold those keys at 0.0. cheeks_stuffed stays on the body.
    Call after all lip-sync / expression keying and before the Soft Body bake. Idempotent.
    """
    body = body or bpy.data.objects[BODY_NAME]
    live = live or bpy.data.objects.get(LIVE_MOUTH_NAME)
    if live is None or body.data.shape_keys is None or live.data.shape_keys is None:
        return {"moved": 0, "live": live is not None}
    src = body.data.shape_keys
    dst = live.data.shape_keys
    for k in MOUTH_KEYS:
        if k in dst.key_blocks:
            try:
                dst.key_blocks[k].driver_remove("value")
            except (TypeError, RuntimeError):
                pass
    moved = 0
    sad = src.animation_data
    if sad and sad.action:
        dad = dst.animation_data or dst.animation_data_create()
        for fc in list(sad.action.fcurves):
            dp = fc.data_path
            if not (dp.startswith('key_blocks["mouth_') and dp.endswith('"].value')):
                continue
            name = dp[len('key_blocks["'):-len('"].value')]
            if name not in dst.key_blocks:
                sad.action.fcurves.remove(fc)
                continue
            if dad.action is None:
                dad.action = bpy.data.actions.new(LIVE_MOUTH_NAME + "MouthAction")
            for old in [c for c in dad.action.fcurves if c.data_path == dp and c.array_index == fc.array_index]:
                dad.action.fcurves.remove(old)
            new = dad.action.fcurves.new(dp, index=fc.array_index)
            new.keyframe_points.add(len(fc.keyframe_points))
            for a, b in zip(fc.keyframe_points, new.keyframe_points):
                b.co = a.co
                b.interpolation = a.interpolation
                b.handle_left_type = a.handle_left_type
                b.handle_right_type = a.handle_right_type
                b.handle_left = a.handle_left
                b.handle_right = a.handle_right
            new.update()
            sad.action.fcurves.remove(fc)
            moved += 1
        # Blender 4.4+ slotted actions: bind the slot or the copied curves never evaluate.
        if moved and hasattr(dad, "action_slot") and dad.action_slot is None and len(dad.action.slots):
            dad.action_slot = dad.action.slots[0]
    for kb in src.key_blocks:
        if kb.name.startswith("mouth_"):
            kb.value = 0.0
    for kb in dst.key_blocks:
        if kb.name in MOUTH_KEYS and not (dst.animation_data and dst.animation_data.action and
                                          any(c.data_path == 'key_blocks["%s"].value' % kb.name for c in dst.animation_data.action.fcurves)):
            kb.value = 1.0 if kb.name == "mouth_deadpan" else 0.0
    print("[lipsync] moved %d mouth fcurves from %s to %s (body mouth keys held at 0)" % (moved, body.name, live.name), flush=True)
    return {"moved": moved, "live": True}


# ------------------------------------------------------------------ WAV analysis
def read_wav_mono(path):
    """Read a PCM WAV (8/16/24/32-bit, any channel count) -> (float32 mono samples in [-1, 1], sample_rate)."""
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sw == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 3:
        a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        data = v.astype(np.float32) / float(1 << 23)
    elif sw == 4:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float32) / float(1 << 31)
    else:
        raise ValueError(f"Unsupported WAV sample width {sw} in {path}")
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data, sr


def analyze_wav(path, fps=30, silence_db=-34.0):
    """Per-video-frame features: loudness (0..1), zero-crossing rate, spectral centroid (Hz)."""
    data, sr = read_wav_mono(path)
    hop = sr / float(fps)
    n_frames = max(1, int(math.ceil(len(data) / hop)))
    win = int(hop * 1.2)
    rms = np.zeros(n_frames)
    zcr = np.zeros(n_frames)
    cen = np.zeros(n_frames)
    for f in range(n_frames):
        c = int(round((f + 0.5) * hop))
        a, b = max(0, c - win // 2), min(len(data), c + win // 2)
        seg = data[a:b]
        if len(seg) < 16:
            continue
        rms[f] = float(np.sqrt(np.mean(seg * seg)))
        s = np.signbit(seg - seg.mean())
        zcr[f] = float(np.mean(s[1:] != s[:-1]))
        sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        fr = np.fft.rfftfreq(len(seg), 1.0 / sr)
        cen[f] = float((sp * fr).sum() / max(sp.sum(), 1e-9))
    peak = float(np.percentile(rms, 97)) if n_frames else 0.0
    peak = max(peak, 1e-6)
    db = 20 * np.log10(np.maximum(rms, 1e-9) / peak)
    loud = np.clip((db - silence_db) / (0.0 - silence_db), 0.0, 1.0)
    sm = loud.copy()
    for i in range(1, n_frames - 1):
        sm[i] = 0.25 * loud[i - 1] + 0.5 * loud[i] + 0.25 * loud[i + 1]
    return dict(fps=fps, sr=sr, frames=n_frames, duration=len(data) / float(sr), rms=rms, db=db,
                loud=loud, smooth_loud=sm, zcr=zcr, centroid=cen)


def _segments(mask):
    """[(start, end_inclusive)] runs of True."""
    segs, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            segs.append((start, i - 1))
            start = None
    if start is not None:
        segs.append((start, len(mask) - 1))
    return segs


def syllable_plan(an, open_thresh=0.16, min_sep=3):
    """Split speech into syllable units using loudness nuclei (envelope peaks).

    Each voiced run is split at the loudness minimum between consecutive nuclei, so every
    syllable gets its own open -> close cycle even inside a continuous phrase.
    Returns (list of dict(start, end, nucleus, shape, peak, centroid), smoothed loudness).
    """
    sm = an["smooth_loud"]
    n = len(sm)
    voiced = sm > open_thresh
    cen = an.get("centroid")
    runs = _segments(voiced)
    sylls = []
    for a, b in runs:
        nuclei = []
        for i in range(a, b + 1):
            lo, hi = max(a, i - 2), min(b + 1, i + 3)
            if sm[i] >= sm[lo:hi].max() - 1e-9:
                if nuclei and i - nuclei[-1] < min_sep:
                    if sm[i] > sm[nuclei[-1]]:
                        nuclei[-1] = i
                    continue
                nuclei.append(i)
        if not nuclei:
            nuclei = [a + int(np.argmax(sm[a:b + 1]))]
        # boundaries between nuclei = loudness minimum between them
        bounds = [a]
        for k in range(len(nuclei) - 1):
            p, q = nuclei[k], nuclei[k + 1]
            m = p + 1 + int(np.argmin(sm[p + 1:q])) if q > p + 1 else p + 1
            bounds.append(m)
        bounds.append(b + 1)
        for k, nuc in enumerate(nuclei):
            s0, s1 = bounds[k], bounds[k + 1] - 1
            if s1 < s0:
                s1 = s0
            sylls.append(dict(start=int(s0), end=int(s1), nucleus=int(nuc),
                              peak=round(float(sm[s0:s1 + 1].max()), 3),
                              centroid=float(np.median(cen[s0:s1 + 1])) if cen is not None else 0.0))
    # shape per syllable: dark / rounded (low spectral centroid) -> round O, brighter -> wide open
    if sylls:
        cs = np.array([s["centroid"] for s in sylls])
        split = float(np.percentile(cs, 40))
        for s in sylls:
            s["shape"] = "mouth_shock_o" if s["centroid"] <= split else "mouth_open_dumb"
        run = 1
        for k in range(1, len(sylls)):
            if sylls[k]["shape"] == sylls[k - 1]["shape"]:
                run += 1
                if run >= 4:  # never 4 identical shapes in a row -> keep it visually varied
                    sylls[k]["shape"] = "mouth_shock_o" if sylls[k]["shape"] == "mouth_open_dumb" else "mouth_open_dumb"
                    run = 1
            else:
                run = 1
    return sylls, sm


def mouth_track(path, fps=30, intensity=1.0):
    """Per-frame mouth shape-key values from a WAV.

    Snappy syllable open/close, fully open on syllables, clean mouth_deadpan closures in pauses
    and between syllables (1-frame close at each syllable boundary inside a phrase)."""
    an = analyze_wav(path, fps=fps)
    syls, sm = syllable_plan(an)
    n = an["frames"]
    track = [dict(values={k: 0.0 for k in MOUTH_KEYS}, loud=float(sm[i]), open=False, onset=False)
             for i in range(n)]
    for k, s in enumerate(syls):
        a, b = s["start"], s["end"]
        # close on the last frame of a syllable if another syllable follows immediately
        nxt = syls[k + 1] if k + 1 < len(syls) else None
        b_open = b - 1 if (nxt is not None and nxt["start"] == b + 1 and b - a >= 2) else b
        peak = max(s["peak"], 0.2)
        for i in range(a, b_open + 1):
            amt = 0.88 + 0.12 * min(1.0, float(sm[i]) / peak)
            amt = min(1.0, amt * max(0.6, intensity))
            track[i]["values"][s["shape"]] = amt
            track[i]["open"] = True
        track[a]["onset"] = True
    for i in range(n):
        if not track[i]["open"] and max(track[i]["values"].values()) < 0.2:
            track[i]["values"] = {k: 0.0 for k in MOUTH_KEYS}
            track[i]["values"]["mouth_deadpan"] = 1.0
    an["syllables"] = len(syls)
    an["syllable_list"] = syls
    return track, an


# ------------------------------------------------------------------ keyframing helpers
def _action_fcurves(id_block):
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    try:
        if len(act.fcurves):
            return list(act.fcurves)
    except Exception:
        pass
    fcs = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                fcs.extend(cb.fcurves)
    return fcs


def _set_interp(id_block, pred, f_start, f_end, interp="LINEAR"):
    for fc in _action_fcurves(id_block):
        if pred(fc.data_path):
            for kp in fc.keyframe_points:
                if f_start - 0.5 <= kp.co.x <= f_end + 0.5:
                    kp.interpolation = interp


def _base_pose(arm, bones, frames):
    """Evaluate the current (already keyed) pose of bones at each frame."""
    scene = bpy.context.scene
    out = {}
    for f in frames:
        scene.frame_set(int(f))
        out[f] = {}
        for b in bones:
            pb = arm.pose.bones.get(b)
            if pb:
                out[f][b] = (tuple(pb.rotation_euler), tuple(pb.location), tuple(pb.scale))
    return out


# ------------------------------------------------------------------ main lip-sync API
def apply_wav_lipsync(body_obj, arm_obj, wav_path, start_frame, fps=None, intensity=1.0,
                      head_nod_deg=4.5, cheek_bounce=1.0, eyes="auto", repair=True,
                      restore_mouth=True):
    """Keyframe WAV-driven lip-sync on Hamedes (and, by default, eye/brow reactions).

    body_obj   : Hamedes_Body (mesh with mouth shape keys)
    arm_obj    : Hamedes_Rig (armature; head / cheek bones get talk-nods and cheek bounce)
    wav_path   : any PCM WAV of the spoken line
    start_frame: scene frame where this WAV starts playing
    fps        : scene fps (defaults to scene render fps)
    intensity  : scales mouth opening (1.0 = normal, 1.15 = extra cartoony)
    eyes       : "auto" also applies apply_eye_reactions() for this line; None skips eyes.
    Returns a dict summary (end_frame, frames, syllables, value ranges...).
    """
    body = body_obj or bpy.data.objects[BODY_NAME]
    arm = arm_obj or bpy.data.objects[RIG_NAME]
    scene = bpy.context.scene
    fps = fps or (scene.render.fps / scene.render.fps_base)
    if repair:
        repair_mouth_shape_keys(body)
    ensure_live_mouth(body, arm)
    sk = body.data.shape_keys
    start_frame = int(start_frame)

    scene.frame_set(max(scene.frame_start, start_frame - 1))
    before = {k: float(sk.key_blocks[k].value) for k in MOUTH_KEYS}

    track, an = mouth_track(wav_path, fps=fps, intensity=intensity)
    n = len(track)
    end_frame = start_frame + n - 1

    frames = list(range(start_frame - 1, end_frame + 4))
    base = _base_pose(arm, ["head", "cheek_L", "cheek_R"], frames)
    head = arm.pose.bones.get("head")

    for k in MOUTH_KEYS:
        sk.key_blocks[k].value = 1.0 if k == "mouth_deadpan" else 0.0
        sk.key_blocks[k].keyframe_insert("value", frame=start_frame - 1)

    ranges = {k: [1.0, 0.0] for k in MOUTH_KEYS}
    for i, t in enumerate(track):
        f = start_frame + i
        for k in MOUTH_KEYS:
            v = float(max(0.0, min(1.0, t["values"][k])))
            sk.key_blocks[k].value = v
            sk.key_blocks[k].keyframe_insert("value", frame=f)
            ranges[k][0] = min(ranges[k][0], v)
            ranges[k][1] = max(ranges[k][1], v)
        if head is not None:
            cur = base[f]["head"][0]
            nod = D(head_nod_deg) * (0.35 * t["loud"] + (0.8 if t["onset"] else 0.0))
            head.rotation_euler = (cur[0] + nod, cur[1], cur[2])
            head.keyframe_insert("rotation_euler", frame=f)
        for bn in ("cheek_L", "cheek_R"):
            c = arm.pose.bones.get(bn)
            if c is None:
                continue
            bs = base[f][bn][2]
            b = 1.0 + 0.05 * cheek_bounce * t["loud"] * (1.0 if t["open"] else 0.0)
            c.scale = (bs[0] * b, bs[1] * b, bs[2] * b)
            c.keyframe_insert("scale", frame=f)

    for k in MOUTH_KEYS:
        sk.key_blocks[k].value = 1.0 if k == "mouth_deadpan" else 0.0
        sk.key_blocks[k].keyframe_insert("value", frame=end_frame + 1)
        if restore_mouth:
            sk.key_blocks[k].value = before[k]
            sk.key_blocks[k].keyframe_insert("value", frame=end_frame + 3)
    if head is not None:
        f = end_frame + 2
        head.rotation_euler = base[f]["head"][0]
        head.keyframe_insert("rotation_euler", frame=f)

    _set_interp(sk, lambda p: p.startswith('key_blocks["mouth_'), start_frame - 1, end_frame + 3, "LINEAR")

    info = dict(
        wav=os.path.abspath(wav_path), start_frame=start_frame, end_frame=end_frame,
        frames=n, fps=fps, duration_s=round(an["duration"], 3), syllables=int(an["syllables"]),
        shapes=[s["shape"] for s in an["syllable_list"]],
        value_ranges={k: [round(v[0], 3), round(v[1], 3)] for k, v in ranges.items()},
    )
    if eyes == "auto":
        info["eyes"] = apply_eye_reactions(arm, wav_path, start_frame, fps=fps, body_obj=body)
    return info


# ------------------------------------------------------------------ eye / brow reactions
def emphasis_peaks(an, min_gap_frames=14, prominence=0.18):
    """Frames of vocal emphasis: local loudness maxima that stand out above neighbours."""
    sm = an.get("smooth_loud", an["loud"])
    n = len(sm)
    peaks = []
    for i in range(2, n - 2):
        if sm[i] >= sm[i - 1] and sm[i] >= sm[i + 1] and sm[i] > 0.55:
            left = sm[max(0, i - 8):i].min()
            right = sm[i + 1:min(n, i + 9)].min()
            if sm[i] - max(left, right) >= prominence or sm[i] > 0.9:
                if not peaks or i - peaks[-1] >= min_gap_frames:
                    peaks.append(i)
                elif sm[i] > sm[peaks[-1]]:
                    peaks[-1] = i
    return peaks


def apply_eye_reactions(arm_obj, wav_path, start_frame, end_frame=None, fps=None, body_obj=None,
                        blink_every=(55, 110), accent=1.0, seed=7):
    """Automatic natural blinks + eye/brow accent pops synced to vocal emphasis peaks.

    Additive on top of the currently keyed expression (glare lids stay half-lowered, etc.).
    """
    arm = arm_obj or bpy.data.objects[RIG_NAME]
    scene = bpy.context.scene
    fps = fps or (scene.render.fps / scene.render.fps_base)
    start_frame = int(start_frame)
    an = analyze_wav(wav_path, fps=fps)
    _, sm = syllable_plan(an)
    an["smooth_loud"] = sm
    n = an["frames"]
    end_frame = int(end_frame) if end_frame is not None else start_frame + n - 1
    peaks = emphasis_peaks(an)
    rng = random.Random(seed + start_frame)

    bones = ["lid_upper_L", "lid_upper_R", "lid_lower_L", "lid_lower_R",
             "brow_L", "brow_R", "eye_L", "eye_R"]
    frames = list(range(start_frame - 1, end_frame + 3))
    base = _base_pose(arm, bones, frames)

    blinks = []
    f = rng.randint(int(blink_every[0] * 0.5), blink_every[0])
    while f < n - 4:
        if all(abs(f - p) > 6 for p in peaks):
            blinks.append(f)
        f += rng.randint(*blink_every)
    blinks.append(n + 1)

    lid_close = D(62)
    for f in frames:
        r = f - start_frame
        blink = 0.0
        for b in blinks:
            d = r - b
            if d == 0:
                blink = max(blink, 0.7)
            elif d == 1:
                blink = max(blink, 1.0)
            elif d == 2:
                blink = max(blink, 0.6)
        pop = 0.0
        for p in peaks:
            d = r - p
            if d == -1:
                pop = max(pop, 0.4)
            elif d in (0, 1, 2):
                pop = max(pop, 1.0)
            elif d in (3, 4):
                pop = max(pop, 0.5)
        pop *= accent
        if blink > 0:
            pop = 0.0
        for side in ("L", "R"):
            lu = arm.pose.bones.get(f"lid_upper_{side}")
            ll = arm.pose.bones.get(f"lid_lower_{side}")
            br = arm.pose.bones.get(f"brow_{side}")
            ey = arm.pose.bones.get(f"eye_{side}")
            if lu:
                rot = list(base[f][f"lid_upper_{side}"][0])
                rot[0] += lid_close * blink - D(9) * pop
                lu.rotation_euler = rot
                lu.keyframe_insert("rotation_euler", frame=f)
            if ll:
                rot = list(base[f][f"lid_lower_{side}"][0])
                rot[0] += -D(14) * blink
                ll.rotation_euler = rot
                ll.keyframe_insert("rotation_euler", frame=f)
            if br:
                loc = list(base[f][f"brow_{side}"][1])
                loc[2] += 0.028 * pop - 0.006 * blink
                br.location = loc
                br.keyframe_insert("location", frame=f)
            if ey:
                sc = list(base[f][f"eye_{side}"][2])
                k = 1.0 + 0.10 * pop
                ey.scale = (sc[0] * k, sc[1] * k, sc[2] * k)
                ey.keyframe_insert("scale", frame=f)
    return dict(blinks=[start_frame + b for b in blinks], accent_peaks=[start_frame + p for p in peaks],
                blink_count=len(blinks), accent_count=len(peaks))


def lipsync_variation_report(body_obj, start_frame, end_frame):
    """Evaluate keyed mouth values on every frame in [start_frame, end_frame] and report variation."""
    body = body_obj or bpy.data.objects[BODY_NAME]
    sk = body.data.shape_keys
    scene = bpy.context.scene
    series = {k: [] for k in MOUTH_KEYS}
    openness = []
    for f in range(int(start_frame), int(end_frame) + 1):
        scene.frame_set(f)
        vals = {k: float(sk.key_blocks[k].value) for k in MOUTH_KEYS}
        for k in MOUTH_KEYS:
            series[k].append(vals[k])
        openness.append(max(vals["mouth_open_dumb"], vals["mouth_shock_o"], vals["mouth_manic_grin"]))
    rep = {}
    for k, s in series.items():
        a = np.array(s)
        rep[k] = dict(min=round(float(a.min()), 3), max=round(float(a.max()), 3),
                      std=round(float(a.std()), 3), changes=int(np.sum(np.abs(np.diff(a)) > 0.05)))
    o = np.array(openness)
    state = o > 0.5
    rep["open_close_transitions"] = int(np.sum(state[1:] != state[:-1]))
    rep["openness_std"] = round(float(o.std()), 3)
    rep["half_open_frames"] = int(np.sum((o > 0.2) & (o < 0.6)))
    return rep


def _cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav", required=True)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--intensity", type=float, default=1.0)
    ap.add_argument("--report", default=None)
    ap.add_argument("--save", default=None)
    a = ap.parse_args(argv)
    body = bpy.data.objects[BODY_NAME]
    arm = bpy.data.objects[RIG_NAME]
    flat_before = mouth_keys_are_flat(body)
    info = apply_wav_lipsync(body, arm, a.wav, a.start, intensity=a.intensity)
    info["mouth_keys_flat_before"] = flat_before
    info["variation"] = lipsync_variation_report(body, info["start_frame"], info["end_frame"])
    print("LIPSYNC", json.dumps(info, indent=1))
    if a.report:
        with open(a.report, "w") as fh:
            json.dump(info, fh, indent=1)
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=a.save)


if __name__ == "__main__":
    _cli()
