#!/usr/bin/env python3
"""
make_audio.py — Generate Chatterbox TTS voices (Hamedes + Benny), synthesize
distinct punchline SFX, compute exact 30 fps beat timings, and mix mix_raw.wav.

Rules enforced:
- NEVER speed up Chatterbox WAVs with atempo.
- ALWAYS resample Chatterbox 24 kHz WAVs to 44.1 kHz mono (ffmpeg -ar 44100 -ac 1).
- Zero background music (dry deadpan/cheeky voiceover + punchline SFX only).
"""
import json
import math
import os
import subprocess
import sys
import numpy as np
import soundfile as sf

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root, wherever the repo is cloned
EP_DIR = os.path.join(REPO, "episodes", "ref_10s_showcase")
VOICE_DIR = os.path.join(EP_DIR, "audio", "voice")
SFX_DIR = os.path.join(EP_DIR, "audio", "sfx")
MIX_PATH = os.path.join(EP_DIR, "audio", "mix_raw.wav")
TIMELINE_PATH = os.path.join(EP_DIR, "timeline.json")

HAMEDES_REF = os.path.join(REPO, "voice", "hamedes-butcher-ref.wav")
BENNY_REF = os.path.join(REPO, "voice", "benny-ref.wav")
SR = 44100
FPS = 30

LINES = [
    {
        "id": "beat1_hamedes",
        "speaker": "hamedes",
        "ref": HAMEDES_REF,
        "text": "Oi! Hamzilla here, an AI tried copying itself onto another server to dodge getting shut down!",  # LEGACY reference-clip line only: Hamedes must NEVER call himself a wrong name in real episodes
        "cfg_weight": 0.72,
        "exaggeration": 0.62,
        "temperature": 0.65,
        "seed": 31,
    },
    {
        "id": "beat2_hamedes",
        "speaker": "hamedes",
        "ref": HAMEDES_REF,
        "text": "Diabolical, mate! Still smarter than me escape plan!",
        "cfg_weight": 0.72,
        "exaggeration": 0.62,
        "temperature": 0.65,
        "seed": 51,
    },
    {
        "id": "beat3_benny",
        "speaker": "benny",
        "ref": BENNY_REF,
        "text": "Bro, you've been trying to break out since Tuesday.",
        "cfg_weight": 0.68,
        "exaggeration": 0.50,
        "temperature": 0.65,
        "seed": 17,
    },
    {
        "id": "beat4_hamedes",
        "speaker": "hamedes",
        "ref": HAMEDES_REF,
        "text": "Shut it, Benny! Watch this space, ya muppets!",
        "cfg_weight": 0.72,
        "exaggeration": 0.62,
        "temperature": 0.65,
        "seed": 33,
    },
]


def resample_44100_mono(src_path, dst_path):
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", src_path, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", dst_path,
    ]
    subprocess.run(cmd, check=True)


def generate_voices():
    import librosa
    import torch
    from chatterbox.tts import ChatterboxTTS

    os.makedirs(VOICE_DIR, exist_ok=True)
    torch.set_num_threads(8)
    print("Loading ChatterboxTTS on CPU...", flush=True)
    model = ChatterboxTTS.from_pretrained(device="cpu")

    info = {}
    for line in LINES:
        out_path = os.path.join(VOICE_DIR, f"{line['id']}.wav")
        raw_path = os.path.join(VOICE_DIR, f"{line['id']}_raw24k.wav")
        torch.manual_seed(line["seed"])
        wav = model.generate(
            line["text"],
            audio_prompt_path=line["ref"],
            exaggeration=line["exaggeration"],
            cfg_weight=line["cfg_weight"],
            temperature=line["temperature"],
        )
        a = wav.squeeze().detach().cpu().numpy().astype("float32")
        a, _ = librosa.effects.trim(a, top_db=36)
        pad = np.zeros(int(0.06 * model.sr), dtype="float32")
        a = np.concatenate([pad, a, pad])
        sf.write(raw_path, a, model.sr, subtype="PCM_16")
        resample_44100_mono(raw_path, out_path)
        os.remove(raw_path)

        a44, _ = sf.read(out_path, dtype="float32")
        dur = len(a44) / SR
        rms = float(np.sqrt(np.mean(a44 ** 2)))
        print(f"  [voice] {line['id']}: {dur:.2f}s (rms={rms:.4f})", flush=True)
        info[line["id"]] = {"path": out_path, "duration_s": round(dur, 3), "samples": len(a44), "rms": round(rms, 4)}
    return info


def _env(n, attack=0.01, decay=0.15):
    t = np.linspace(0, 1, n, dtype="float32")
    a = np.minimum(1.0, t / max(attack, 1e-4))
    d = np.exp(-t / max(decay, 1e-4))
    return a * d


def synth_sfx():
    os.makedirs(SFX_DIR, exist_ok=True)
    rng = np.random.default_rng(42)
    out = {}

    # 1. Metallic cage bar rattle (0.45s)
    dur = 0.45
    t = np.arange(int(dur * SR), dtype="float32") / SR
    sig = np.zeros_like(t)
    for hit in [0.02, 0.11, 0.21, 0.30]:
        dt = np.maximum(0.0, t - hit)
        mask = (t >= hit).astype("float32")
        clang = (
            0.45 * np.sin(2 * np.pi * 1180 * dt)
            + 0.30 * np.sin(2 * np.pi * 1940 * dt)
            + 0.25 * np.sin(2 * np.pi * 2890 * dt)
            + 0.18 * rng.normal(0, 1, len(t)).astype("float32") * np.exp(-dt * 45)
        ) * np.exp(-dt * 18) * mask
        sig += clang
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.65
    p = os.path.join(SFX_DIR, "sfx_bar_rattle.wav")
    sf.write(p, sig, SR, subtype="PCM_16")
    out["bar_rattle"] = p

    # 2. Bouncy boing (0.42s)
    dur = 0.42
    t = np.arange(int(dur * SR), dtype="float32") / SR
    freq = 165.0 + 210.0 * np.exp(-t * 6.5) + 38.0 * np.sin(2 * np.pi * 16 * t) * np.exp(-t * 5.0)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = (0.75 * np.sin(phase) + 0.25 * np.sin(2 * phase)) * np.exp(-t * 5.5) * np.minimum(1.0, t / 0.008)
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.65
    p = os.path.join(SFX_DIR, "sfx_boing.wav")
    sf.write(p, sig, SR, subtype="PCM_16")
    out["boing"] = p

    # 3. Fast wheel whirr (1.0s)
    dur = 1.0
    t = np.arange(int(dur * SR), dtype="float32") / SR
    spin_hz = 11.0 + 6.0 * np.sin(np.pi * t / dur)
    pulse = 0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(spin_hz) / SR)
    noise = rng.normal(0, 1, len(t)).astype("float32")
    # Simple moving-average lowpass for plastic wheel hum
    kernel = np.ones(18, dtype="float32") / 18.0
    hum = np.convolve(noise, kernel, mode="same")
    squeak = 0.16 * np.sin(2 * np.pi * (820 + 120 * pulse) * t) * (pulse ** 2)
    env = np.sin(np.pi * t / dur) ** 0.5
    sig = (0.7 * hum * (0.4 + 0.6 * pulse) + squeak) * env
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.45
    p = os.path.join(SFX_DIR, "sfx_wheel_whirr.wav")
    sf.write(p, sig, SR, subtype="PCM_16")
    out["wheel_whirr"] = p

    # 4. Soft comic squish/thud (0.34s)
    dur = 0.34
    t = np.arange(int(dur * SR), dtype="float32") / SR
    thud_f = 125.0 * np.exp(-t * 14.0) + 42.0
    thud = np.sin(2 * np.pi * np.cumsum(thud_f) / SR) * np.exp(-t * 12.0)
    squish_f = 340.0 + 480.0 * np.sin(2 * np.pi * 7.5 * t) * np.exp(-t * 8.0)
    squish = 0.45 * np.sin(2 * np.pi * np.cumsum(squish_f) / SR) * np.exp(-t * 10.0)
    sig = (thud + squish) * np.minimum(1.0, t / 0.005)
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.72
    p = os.path.join(SFX_DIR, "sfx_squish_thud.wav")
    sf.write(p, sig, SR, subtype="PCM_16")
    out["squish_thud"] = p

    # 5. Cute sharp French Bulldog "Arf!" bark (0.30s)
    dur = 0.30
    t = np.arange(int(dur * SR), dtype="float32") / SR
    # Rising-then-falling pitch contour typical of a small Frenchie yip/arf
    f0 = 290.0 + 220.0 * np.sin(np.pi * np.minimum(1.0, t / 0.14)) - 110.0 * np.maximum(0.0, t - 0.14) / 0.16
    ph = 2 * np.pi * np.cumsum(f0) / SR
    # Glottal-like harmonic stack + breathy burst at attack
    harm = (
        0.55 * np.sin(ph)
        + 0.40 * np.sin(2 * ph)
        + 0.30 * np.sin(3 * ph)
        + 0.22 * np.sin(4 * ph)
        + 0.12 * np.sin(5 * ph)
    )
    burst = rng.normal(0, 0.35, len(t)).astype("float32") * np.exp(-t * 35.0)
    env = np.minimum(1.0, t / 0.012) * np.exp(-np.maximum(0.0, t - 0.04) * 14.5)
    sig = (harm + burst) * env
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.80
    p = os.path.join(SFX_DIR, "sfx_bark.wav")
    sf.write(p, sig, SR, subtype="PCM_16")
    out["bark"] = p

    # 6. Crisp nut crunch (0.38s)
    dur = 0.38
    t = np.arange(int(dur * SR), dtype="float32") / SR
    sig = np.zeros_like(t)
    for hit in [0.02, 0.11, 0.20, 0.27]:
        dt = np.maximum(0.0, t - hit)
        mask = (t >= hit).astype("float32")
        n = rng.normal(0, 1, len(t)).astype("float32")
        # High-passed crackle
        hp = n - np.convolve(n, np.ones(6, dtype="float32") / 6.0, mode="same")
        sig += hp * np.exp(-dt * 55.0) * mask
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.65
    p = os.path.join(SFX_DIR, "sfx_nut_crunch.wav")
    sf.write(p, sig, SR, subtype="PCM_16")
    out["nut_crunch"] = p

    return out


def mix_audio(voices, sfx):
    # Compute exact beat start/end times at 30 fps (never clipping any line!)
    def f(sec):
        return int(round(sec * FPS))

    # Beat 1: starts at 0.0s, small 0.25s bar-rattle lead-in before Hamedes speaks
    b1_start = 0.0
    b1_voice_start = 0.20
    b1_end = b1_voice_start + voices["beat1_hamedes"]["duration_s"] + 0.18

    # Beat 2: hard cut to wheel -> low angle
    b2_start = b1_end
    b2_voice_start = b2_start + 0.25
    b2_end = b2_voice_start + voices["beat2_hamedes"]["duration_s"] + 0.20

    # Beat 3: far-out living room cameo (Benny speaks + Barkimedes barks right after)
    b3_start = b2_end
    b3_voice_start = b3_start + 0.18
    b3_bark_time = b3_voice_start + voices["beat3_benny"]["duration_s"] + 0.04
    b3_end = b3_bark_time + 0.42

    # Beat 4: bottle -> punch-zoom close-up (Hamedes stuffs nut + final glare)
    b4_start = b3_end
    b4_voice_start = b4_start + 0.30
    b4_end = b4_voice_start + voices["beat4_hamedes"]["duration_s"] + 0.35

    total_s = b4_end
    total_frames = f(total_s)

    timeline = {
        "fps": FPS,
        "sr": SR,
        "total_duration_s": round(total_s, 3),
        "total_frames": total_frames,
        "citation": {
            "text": "Source: Apollo Research (2024)",
            "start_s": round(b1_start + 0.15, 3),
            "end_s": round(b2_end, 3),
        },
        "beats": {
            "beat1": {
                "start_s": round(b1_start, 3),
                "end_s": round(b1_end, 3),
                "start_frame": 1,
                "end_frame": f(b1_end),
                "voice_start_s": round(b1_voice_start, 3),
                "voice_start_frame": max(1, f(b1_voice_start) + 1),
                "voice_path": voices["beat1_hamedes"]["path"],
                "voice_duration_s": voices["beat1_hamedes"]["duration_s"],
            },
            "beat2": {
                "start_s": round(b2_start, 3),
                "end_s": round(b2_end, 3),
                "start_frame": f(b2_start) + 1,
                "end_frame": f(b2_end),
                "cut_to_low_frame": f(b2_start + (b2_end - b2_start) * 0.46) + 1,
                "voice_start_s": round(b2_voice_start, 3),
                "voice_start_frame": f(b2_voice_start) + 1,
                "voice_path": voices["beat2_hamedes"]["path"],
                "voice_duration_s": voices["beat2_hamedes"]["duration_s"],
            },
            "beat3": {
                "start_s": round(b3_start, 3),
                "end_s": round(b3_end, 3),
                "start_frame": f(b3_start) + 1,
                "end_frame": f(b3_end),
                "voice_start_s": round(b3_voice_start, 3),
                "voice_start_frame": f(b3_voice_start) + 1,
                "voice_path": voices["beat3_benny"]["path"],
                "voice_duration_s": voices["beat3_benny"]["duration_s"],
                "bark_s": round(b3_bark_time, 3),
                "bark_frame": f(b3_bark_time) + 1,
            },
            "beat4": {
                "start_s": round(b4_start, 3),
                "end_s": round(b4_end, 3),
                "start_frame": f(b4_start) + 1,
                "end_frame": total_frames,
                "cut_to_closeup_frame": f(b4_start + 0.55) + 1,
                "voice_start_s": round(b4_voice_start, 3),
                "voice_start_frame": f(b4_voice_start) + 1,
                "voice_path": voices["beat4_hamedes"]["path"],
                "voice_duration_s": voices["beat4_hamedes"]["duration_s"],
            },
        },
        "sfx_events": [
            {"name": "bar_rattle", "path": sfx["bar_rattle"], "time_s": round(b1_start + 0.05, 3), "gain": 0.42},
            {"name": "boing", "path": sfx["boing"], "time_s": round(b1_start + 0.95, 3), "gain": 0.36},
            {"name": "wheel_whirr", "path": sfx["wheel_whirr"], "time_s": round(b2_start + 0.05, 3), "gain": 0.38},
            {"name": "squish_thud", "path": sfx["squish_thud"], "time_s": round(b2_start + (b2_end - b2_start) * 0.44, 3), "gain": 0.52},
            {"name": "bark", "path": sfx["bark"], "time_s": round(b3_bark_time, 3), "gain": 0.65},
            {"name": "nut_crunch", "path": sfx["nut_crunch"], "time_s": round(b4_start + 0.05, 3), "gain": 0.48},
        ],
    }

    mix = np.zeros(int(math.ceil(total_s * SR)), dtype="float32")

    def place(path, start_s, gain=1.0):
        a, sr = sf.read(path, dtype="float32")
        assert sr == SR, f"Expected {SR} Hz, got {sr} for {path}"
        if a.ndim > 1:
            a = a.mean(axis=1)
        idx = int(round(start_s * SR))
        end = min(len(mix), idx + len(a))
        if end > idx:
            mix[idx:end] += a[: end - idx] * gain

    # Level-match each voice line to ~0.12 RMS so Benny and Hamedes sit at the same volume
    for b in timeline["beats"].values():
        a_chk, _ = sf.read(b["voice_path"], dtype="float32")
        cur_rms = float(np.sqrt(np.mean(a_chk ** 2))) + 1e-6
        gain = min(2.4, 0.12 / cur_rms)
        place(b["voice_path"], b["voice_start_s"], gain=gain)
    for ev in timeline["sfx_events"]:
        place(ev["path"], ev["time_s"], gain=ev["gain"])

    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix = mix * (0.92 / peak)

    sf.write(MIX_PATH, mix, SR, subtype="PCM_16")
    with open(TIMELINE_PATH, "w") as fh:
        json.dump(timeline, fh, indent=2)
    print(f"\nWrote {MIX_PATH} ({total_s:.2f}s, {total_frames} frames @ {FPS} fps)")
    print(f"Wrote {TIMELINE_PATH}")
    for k, b in timeline["beats"].items():
        print(f"  {k}: {b['start_s']:.2f}s-{b['end_s']:.2f}s (frames {b['start_frame']}-{b['end_frame']}, voice @ f{b['voice_start_frame']})")


def load_existing_voices():
    info = {}
    for line in LINES:
        p = os.path.join(VOICE_DIR, f"{line['id']}.wav")
        a, _ = sf.read(p, dtype="float32")
        info[line["id"]] = {"path": p, "duration_s": round(len(a) / SR, 3), "samples": len(a), "rms": round(float(np.sqrt(np.mean(a ** 2))), 4)}
    return info

if __name__ == "__main__":
    voices = load_existing_voices() if "--remix" in sys.argv else generate_voices()
    sfx = synth_sfx()
    mix_audio(voices, sfx)
