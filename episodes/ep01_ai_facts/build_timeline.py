#!/usr/bin/env python3
"""Build the Episode 1 frame-accurate timeline from real voice WAV durations.

Reads episodes/ep01_ai_facts_script.json + the generated WAVs in ep01_ai_facts/voice/
and writes episodes/ep01_ai_facts/timeline.json. Every cut, reaction, SFX and on-screen
text change is driven by this timeline.
"""
import json
import math
import os

import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPT = os.path.join(ROOT, "episodes", "ep01_ai_facts_script.json")
VOICE_DIR = os.path.join(HERE, "voice")
OUT = os.path.join(HERE, "timeline.json")

FPS = 30
TOTAL_FRAMES = 1860  # 62.0 s: real voice WAV speech already totals ~56.3 s
LEAD = 5             # frames from cut to WAV start (WAV has 0.10 s pad, then speech)
LEAD_MIN = 4
PAD_FRAMES = 3       # generate_voice.py adds 0.10 s (3 frames) silence at each end of every WAV
POST_BASE = {0: 12, 10: 26}   # hook / final fact base hold after speech
POST_BASE_FACT = 13
POST_MIN = {0: 6, 10: 18}
POST_MIN_FACT = 6
EXTRA_WEIGHT = [0.8] + [1.0] * 9 + [1.8]

WAV_NAMES = ["hook"] + [f"fact{i:02d}" for i in range(1, 11)]
PUNCH_FRAC = {0: 0.55, 1: 0.86, 2: 0.88, 3: 0.90, 4: 0.85, 5: 0.86,
              6: 0.88, 7: 0.88, 8: 0.86, 9: 0.87, 10: 0.86}


def clamp(v, lo, hi):
    return max(lo, min(v, hi))


def distribute_extra(extra, weights):
    total_w = sum(weights)
    raw = [extra * w / total_w for w in weights]
    alloc = [int(math.floor(x)) for x in raw]
    rem = extra - sum(alloc)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - alloc[i], reverse=True)
    for i in order[:rem]:
        alloc[i] += 1
    return alloc


def main():
    with open(SCRIPT) as fh:
        script = json.load(fh)
    facts = script["facts"]
    assert len(facts) == 11, f"expected 11 beats, got {len(facts)}"

    durs, wav_frames_actual, wav_frames = [], [], []
    for name in WAV_NAMES:
        p = os.path.join(VOICE_DIR, f"{name}.wav")
        if not os.path.exists(p):
            raise SystemExit(f"Missing voice WAV: {p}")
        info = sf.info(p)
        durs.append(info.frames / info.samplerate)
        wav_frames_actual.append(int(math.ceil(info.frames / info.samplerate * FPS)))
        # Speech duration only: the generator pads 0.10 s of silence on each end.
        active_s = max(0.2, info.frames / info.samplerate - 2 * 0.10)
        wav_frames.append(int(math.ceil(active_s * FPS)))

    post_base = [POST_BASE.get(i, POST_BASE_FACT) for i in range(11)]
    post_min = [POST_MIN.get(i, POST_MIN_FACT) for i in range(11)]
    lead = LEAD

    def slot_total(ld, post):
        return sum(ld + wav_frames[i] + post[i] for i in range(11))

    post = list(post_base)
    total = slot_total(lead, post)
    note = ""
    if total <= TOTAL_FRAMES:
        extra = TOTAL_FRAMES - total
        add = distribute_extra(extra, EXTRA_WEIGHT)
        post = [post[i] + add[i] for i in range(11)]
        total = slot_total(lead, post)
        note = f"distributed {extra} extra hold frames across beats"
    else:
        # Tighten holds evenly first, then lead-in, so the cut lands on the target length.
        overflow = total - TOTAL_FRAMES
        for post_minimum in range(99, -1, -1):
            if overflow <= 0:
                break
            for i in range(11):
                if overflow <= 0:
                    break
                if post[i] > max(post_min[i], post_minimum):
                    post[i] -= 1
                    overflow -= 1
        if overflow > 0:
            lead = LEAD_MIN
            total = slot_total(lead, post)
            overflow = max(0, total - TOTAL_FRAMES)
        if overflow > 0:
            for i in range(11):
                if overflow <= 0:
                    break
                take = min(overflow, max(0, post[i] - 4))
                post[i] -= take
                overflow -= take
        total = slot_total(lead, post)
        if total > TOTAL_FRAMES:
            # Last resort: keep real durations and let the episode run a few frames long.
            total_frames = int(math.ceil(total / FPS) * FPS)
            note = f"WARNING: voice lines + minimum holds need {total} frames ({total / FPS:.2f}s); extended to {total_frames}"
        else:
            total_frames = TOTAL_FRAMES
            note = "tightened holds to hit 60.0 s"
    total_frames = TOTAL_FRAMES if slot_total(lead, post) == TOTAL_FRAMES else int(math.ceil(slot_total(lead, post) / FPS) * FPS)

    slots = [lead + wav_frames[i] + post[i] for i in range(11)]
    # If we ended up slightly short due to clamping (shouldn't), put the remainder on the outro.
    short = total_frames - sum(slots)
    if short > 0:
        post[10] += short
        slots[10] += short

    segments = []
    cur = 1
    for i, fact in enumerate(facts):
        S = cur
        E = cur + slots[i] - 1
        D = wav_frames[i]
        VF = S + lead
        P0 = VF + PAD_FRAMES + int(round(D * PUNCH_FRAC[i]))
        ev, sfx = [], []

        if i == 0:
            f = clamp(P0, S + 8, E - 22)
            ev += [{"type": "jiggle_shake", "frame": f, "cycles": 3, "amplitude": 0.05}]
            sfx += [{"name": "squish", "frame": f, "gain": 0.30}]
            punch = f
        elif i == 1:
            f = clamp(P0, S + 20, E - 28)
            ev += [{"type": "squash_slam", "frame": f, "height": 0.24, "settle": 22}]
            sfx += [{"name": "thud", "frame": f, "gain": 0.75},
                    {"name": "squish", "frame": f + 1, "gain": 0.55}]
            punch = f
        elif i == 2:
            f = clamp(P0, S + 14, E - 28)
            ev += [{"type": "stretch_pop", "frame": f, "height": 0.38, "settle": 10}]
            wob = f + 14
            if wob + 10 <= E - 2:
                ev += [{"type": "jiggle_shake", "frame": wob, "cycles": 1, "amplitude": 0.04}]
            sfx += [{"name": "pop", "frame": f - 2, "gain": 0.55},
                    {"name": "boing", "frame": f, "gain": 0.65}]
            punch = f
        elif i == 3:
            fl = S + 22
            ev += [{"type": "flop_side", "frame": fl, "side": "left", "angle": 78, "hold": 6, "settle": 10}]
            dig = max(S + 42, E - 44)
            ev += [{"type": "dig_bedding", "frame": dig, "kicks": 4}]
            sfx += [{"name": "thud", "frame": fl, "gain": 0.55},
                    {"name": "rustle", "frame": dig + 8, "gain": 0.75}]
            punch = dig + 8
        elif i == 4:
            f = clamp(P0, S + 8, E - 35)
            ev += [{"type": "jiggle_shake", "frame": f, "cycles": 7, "amplitude": 0.07}]
            sfx += [{"name": "boing", "frame": f, "gain": 0.45},
                    {"name": "squish", "frame": f + 3, "gain": 0.35}]
            punch = f
        elif i == 5:
            f = clamp(P0, S + 28, E - 30)
            ev += [{"type": "lean_recoil", "frame": f}]
            sfx += [{"name": "squish", "frame": f, "gain": 0.65}]
            punch = f
        elif i == 6:
            dr = S + 12
            ev += [{"type": "drink_water", "frame": dr, "sips": 2}]
            drink_end = dr + 46
            jig = min(max(P0, drink_end + 16), E - 24)
            jig = max(jig, drink_end + 10)
            if jig - 4 <= E - 22:
                ev += [{"type": "jiggle_shake", "frame": jig, "cycles": 4, "amplitude": 0.045}]
            sfx += [{"name": "sip", "frame": dr + 16, "gain": 0.85},
                    {"name": "squish", "frame": jig, "gain": 0.35}]
            punch = jig
        elif i == 7:
            f = clamp(P0, S + 22, E - 42)
            ev += [{"type": "slow_stretch", "frame": f}]
            sfx += [{"name": "boing", "frame": f, "gain": 0.55},
                    {"name": "pop", "frame": f + 2, "gain": 0.35}]
            punch = f
        elif i == 8:
            f = clamp(P0, S + 30, E - 34)
            ev += [{"type": "bar_twist", "frame": f, "hold": 14}]
            sfx += [{"name": "squeak", "frame": f - 4, "gain": 0.55},
                    {"name": "squish", "frame": f + 2, "gain": 0.50}]
            punch = f
        elif i == 9:
            f = clamp(P0, S + 8, E - 24)
            ev += [{"type": "jiggle_shake", "frame": f, "cycles": 4, "amplitude": 0.04}]
            sfx += [{"name": "squish", "frame": f, "gain": 0.38}]
            punch = f
        else:
            fl = min(max(P0, S + 26), E - 42)
            final_glare = E - 26
            ev += [{"type": "final_flop", "frame": fl, "final_glare": final_glare,
                    "side": "left", "angle": 88}]
            sfx += [{"name": "thud", "frame": fl, "gain": 0.9},
                    {"name": "squish", "frame": fl + 2, "gain": 0.5},
                    {"name": "squish", "frame": final_glare + 4, "gain": 0.35}]
            punch = fl

        seg = {
            "index": i,
            "name": WAV_NAMES[i],
            "kind": "hook" if i == 0 else "fact",
            "fact_number": None if i == 0 else i,
            "on_screen_text": fact["on_screen_text"],
            "dialogue": fact["dialogue"],
            "expression": fact["expression"],
            "seg_start": S,
            "seg_end": E,
            "frames": slots[i],
            "voice_frame": VF,
            "voice_frames": D,
            "wav_frames_actual": wav_frames_actual[i],
            "voice_duration_s": round(durs[i], 3),
            "post_frames": post[i],
            "punch_frame": punch,
            "reaction": ev[0]["type"] if ev else "none",
            "events": ev,
            "sfx": sfx,
            "wav": f"episodes/ep01_ai_facts/voice/{WAV_NAMES[i]}.wav",
        }
        segments.append(seg)
        cur = E + 1

    assert segments[-1]["seg_end"] == total_frames, (segments[-1]["seg_end"], total_frames)

    # Key frames for the preflight visual inspection (eyes / ears / paws + reaction poses)
    check_frames = []
    for seg in segments:
        picks = [seg["seg_start"] + 4]
        for e in seg["events"]:
            f = e["frame"]
            picks += [max(seg["seg_start"], f - 5), f, min(seg["seg_end"], f + 5)]
            if e["type"] == "dig_bedding":
                picks.append(min(seg["seg_end"], f + 8))
            elif e["type"] == "drink_water":
                picks.append(min(seg["seg_end"], f + 16))
            elif e["type"] == "final_flop":
                picks += [int(e["final_glare"]), int(e["final_glare"]) + 6, seg["seg_end"] - 6]
        if seg["index"] == 10:
            picks += [seg["seg_end"] - 12, seg["seg_end"]]
        seen = []
        for p in picks:
            p = clamp(p, seg["seg_start"], seg["seg_end"])
            if p not in seen:
                seen.append(p)
        check_frames.append({"index": seg["index"], "name": seg["name"], "frames": seen})

    timeline = {
        "episode_id": script["episode_id"],
        "title": script["title"],
        "fps": FPS,
        "total_frames": total_frames,
        "duration_s": round(total_frames / FPS, 2),
        "lead_frames": lead,
        "note": note,
        "voice_durations_s": {WAV_NAMES[i]: round(durs[i], 3) for i in range(11)},
        "segments": segments,
        "check_frames": check_frames,
    }
    with open(OUT, "w") as fh:
        json.dump(timeline, fh, indent=2)

    print(f"TIMELINE total_frames={total_frames} ({total_frames / FPS:.2f}s) lead={lead} note={note}")
    for s in segments:
        print(f"{s['name']:7s} {s['seg_start']:4d}-{s['seg_end']:4d} ({s['frames']:3d}f) "
              f"wav={s['voice_frames']:3d}f ({s['voice_duration_s']:.2f}s) post={s['post_frames']:3d}f "
              f"punch={s['punch_frame']} expr={s['expression']} react={s['reaction']}")


if __name__ == "__main__":
    main()
