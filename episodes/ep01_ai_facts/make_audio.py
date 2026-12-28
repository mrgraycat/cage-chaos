#!/usr/bin/env python3
"""Build the Episode 1 final audio mix: polished dry Butcher voice + subtle punchline SFX only.

No music, no voice time-stretching. Voice WAVs are placed using the real WAV durations in
timeline.json. Output: work/ep01/audio/final_mix.wav (44.1 kHz stereo 16-bit, 62.0 s).
"""
import json
import os
import subprocess

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(ROOT, "work", "ep01", "audio")
TL = os.path.join(HERE, "timeline.json")
SR = 44100
FPS = 30
rng = np.random.default_rng(2101)


def bandnoise(n, lo, hi, sr=SR):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    mask = np.clip((f - lo) / max(1.0, lo * 0.25), 0, 1) * np.clip((hi - f) / max(1.0, hi * 0.25), 0, 1)
    y = np.fft.irfft(X * mask, n=n)
    m = np.max(np.abs(y)) + 1e-9
    return y / m


def env_ar(n, attack, decay_tau, sr=SR):
    t = np.arange(n) / sr
    a = np.clip(t / max(1e-4, attack), 0, 1)
    return a * np.exp(-np.maximum(0, t - attack) / decay_tau)


def fade(y, fin=0.004, fout=0.02, sr=SR):
    n = len(y)
    a = min(n // 2, int(fin * sr))
    b = min(n // 2, int(fout * sr))
    if a > 0:
        y[:a] *= np.linspace(0, 1, a)
    if b > 0:
        y[-b:] *= np.linspace(1, 0, b)
    return y


def synth_thud():
    n = int(0.30 * SR)
    t = np.arange(n) / SR
    f = 46 + 55 * np.exp(-t / 0.045)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.075)
    knock = bandnoise(n, 120, 700) * np.exp(-t / 0.035) * 0.5
    return fade(np.tanh(1.5 * (body + knock)) * 0.9)


def synth_squish():
    n = int(0.34 * SR)
    t = np.arange(n) / SR
    env = env_ar(n, 0.008, 0.075)
    f = 95 + 260 * np.exp(-t / 0.055)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) * 0.55
    wet = bandnoise(n, 180, 1700) * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * t)) * 0.55
    return fade(np.tanh(1.2 * (tone + wet) * env) * 0.9)


def synth_boing():
    n = int(0.46 * SR)
    t = np.arange(n) / SR
    base = 165 + 120 * np.exp(-t / 0.10)
    f = base * (1 + 0.16 * np.exp(-t / 0.16) * np.sin(2 * np.pi * 11.5 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * np.exp(-t / 0.15) * np.clip(t / 0.008, 0, 1)
    return fade(np.tanh(1.2 * y) * 0.85)


def synth_pop():
    n = int(0.10 * SR)
    t = np.arange(n) / SR
    f = 340 + 680 * (t / 0.10) ** 0.6
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t / 0.022) + bandnoise(n, 1200, 4200) * np.exp(-t / 0.006) * 0.35
    return fade(np.tanh(1.4 * y) * 0.8)


def synth_squeak():
    n = int(0.26 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for start, dur, f0, f1 in ((0.0, 0.075, 1550, 2350), (0.105, 0.10, 2150, 1500)):
        i0, i1 = int(start * SR), min(n, int((start + dur) * SR))
        tt = np.arange(i1 - i0) / SR
        f = f0 + (f1 - f0) * (tt / dur)
        ph = 2 * np.pi * np.cumsum(f) / SR
        seg = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph))
        seg *= np.sin(np.pi * tt / dur) ** 0.5
        y[i0:i1] += seg * 0.45
    return fade(np.tanh(1.1 * y) * 0.8)


def synth_rustle():
    n = int(0.62 * SR)
    t = np.arange(n) / SR
    env = np.zeros(n)
    for center, width, amp in ((0.06, 0.05, 0.55), (0.19, 0.06, 0.85), (0.33, 0.07, 0.7), (0.46, 0.08, 0.5)):
        env += amp * np.exp(-((t - center) / width) ** 2)
    nz = bandnoise(n, 900, 5200) * env
    low = bandnoise(n, 150, 700) * env * 0.45
    return fade(np.tanh(1.2 * (nz + low)) * 0.75, fin=0.02, fout=0.08)


def synth_sip():
    n = int(0.55 * SR)
    y = np.zeros(n)
    for k, (start, f0, f1) in enumerate(((0.04, 520, 760), (0.18, 560, 840), (0.33, 600, 920))):
        dur = 0.075
        i0, i1 = int(start * SR), min(n, int((start + dur) * SR))
        tt = np.arange(i1 - i0) / SR
        f = f0 + (f1 - f0) * (tt / dur)
        ph = 2 * np.pi * np.cumsum(f) / SR
        seg = np.sin(ph) * np.sin(np.pi * tt / dur) ** 0.7
        seg += bandnoise(len(tt), 700, 2600) * np.sin(np.pi * tt / dur) * 0.25
        y[i0:i1] += seg * 0.5
    slurp = bandnoise(n, 350, 2400) * np.exp(-((np.arange(n) / SR - 0.26) / 0.13) ** 2) * 0.18
    return fade(np.tanh(1.1 * (y + slurp)) * 0.8, fin=0.015, fout=0.05)


SYNTHS = {"thud": synth_thud, "squish": synth_squish, "boing": synth_boing, "pop": synth_pop,
          "squeak": synth_squeak, "rustle": synth_rustle, "sip": synth_sip}


def polish_voice(src, dst):
    filt = ("highpass=f=85,equalizer=f=3100:t=q:w=1.1:g=1.8,"
            "acompressor=threshold=0.12:ratio=2.5:attack=8:release=120:makeup=1")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", filt,
                    "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", dst], check=True)


def main():
    os.makedirs(WORK, exist_ok=True)
    with open(TL) as fh:
        tl = json.load(fh)
    total_frames = int(tl["total_frames"])
    n_total = int(round(total_frames / FPS * SR))
    mix = np.zeros(n_total, dtype=np.float32)
    report = {"voice": [], "sfx": [], "total_samples": n_total, "duration_s": total_frames / FPS}

    # 1) Dry Butcher voice, placed on the exact timeline frames, with the locked light polish chain.
    intervals = []
    for seg in tl["segments"]:
        src = os.path.join(ROOT, seg["wav"])
        proc = os.path.join(WORK, f"voice_{seg['name']}.wav")
        polish_voice(src, proc)
        y, sr = sf.read(proc, dtype="float32")
        assert sr == SR and y.ndim == 1
        start = int(round(seg["voice_frame"] / FPS * SR))
        end = start + len(y)
        if end > n_total:
            y = y[: n_total - start]
            end = n_total
        mix[start:end] += y * 0.92
        intervals.append((start, end, seg["name"]))
        report["voice"].append({"name": seg["name"], "start_frame": seg["voice_frame"],
                                "start_s": round(start / SR, 3), "dur_s": round(len(y) / SR, 3),
                                "peak": round(float(np.max(np.abs(y))), 3)})

    # 2) Subtle punchline SFX only, generated locally and timed to the reaction beats.
    for seg in tl["segments"]:
        for ev in seg["sfx"]:
            name = ev["name"]
            if name not in SYNTHS:
                raise ValueError(name)
            y = SYNTHS[name]().astype(np.float32)
            gain = float(ev.get("gain", 0.6)) * 0.55
            start = int(round(max(0, ev["frame"] - 1) / FPS * SR))
            end = min(n_total, start + len(y))
            mix[start:end] += y[: end - start] * gain
            report["sfx"].append({"beat": seg["name"], "name": name, "frame": ev["frame"],
                                  "start_s": round(start / SR, 3), "gain": ev["gain"]})

    # Overlap sanity check
    intervals.sort()
    for (s0, e0, n0), (s1, e1, n1) in zip(intervals, intervals[1:]):
        if s1 < e0:
            print(f"WARNING voice overlap {n0} ends {e0 / SR:.3f}s > {n1} starts {s1 / SR:.3f}s")

    # Leave headroom for the final loudnorm pass; no clipping in the mix.
    peak = float(np.max(np.abs(mix))) + 1e-9
    if peak > 0.94:
        mix *= 0.94 / peak
    stereo = np.stack([mix, mix], axis=1)
    out = os.path.join(WORK, "final_mix.wav")
    sf.write(out, stereo, SR, subtype="PCM_16")
    report["pre_loudnorm_peak"] = round(peak, 4)
    report["pre_loudnorm_rms_dbfs"] = round(float(20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)), 2)
    with open(os.path.join(WORK, "audio_report.json"), "w") as fh:
        json.dump(report, fh, indent=2)
    print("MIXED", out, f"duration={n_total / SR:.2f}s peak={peak:.3f} rms={report['pre_loudnorm_rms_dbfs']}dBFS")
    for v in report["voice"]:
        print(" VOICE", v)
    for s in report["sfx"]:
        print(" SFX", s)


if __name__ == "__main__":
    main()
