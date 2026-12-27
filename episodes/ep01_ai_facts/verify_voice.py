#!/usr/bin/env python3
"""Verify Episode 1 voice lines: durations, pitch, clipping, and a visual check sheet."""
import json
import os
import sys

import numpy as np
import soundfile as sf
import librosa

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "episodes", "ep01_ai_facts", "voice")
REF = os.path.join(ROOT, "voice", "hamedes-butcher-ref.wav")
TARGET_LO, TARGET_HI = 162.0, 182.0
NAMES = ["hook"] + [f"fact{i:02d}" for i in range(1, 11)]


def analyze(path):
    y, sr = sf.read(path, dtype="float32")
    if y.ndim > 1:
        y = y.mean(axis=1)
    rms = float(np.sqrt(np.mean(y * y) + 1e-12))
    peak = float(np.max(np.abs(y)))
    clipped = int(np.sum(np.abs(y) >= 0.999))
    # median F0 over voiced frames (same estimator family as generate_voice.py, faster to run)
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=400, sr=sr, frame_length=2048)
    vals = f0[~np.isnan(f0)]
    med = float(np.median(vals)) if len(vals) else None
    # speech-active duration (trim silence)
    yt, idx = librosa.effects.trim(y, top_db=35)
    return {
        "sr": int(sr), "channels": 1, "duration_s": round(len(y) / sr, 2),
        "active_s": round(len(yt) / sr, 2), "peak_dbfs": round(20 * np.log10(peak + 1e-12), 1),
        "rms_dbfs": round(20 * np.log10(rms + 1e-12), 1), "clipped_samples": clipped,
        "median_f0_hz": None if med is None else round(med, 1),
        "voiced_ratio": round(float(np.mean(~np.isnan(f0))), 2),
    }


def main():
    ref = analyze(REF)
    print("REFERENCE:", json.dumps(ref), flush=True)
    rows = []
    ok = True
    for name in NAMES:
        p = os.path.join(OUT, f"{name}.wav")
        if not os.path.exists(p):
            print("MISSING", p)
            ok = False
            continue
        info = analyze(p)
        info["name"] = name
        f0 = info["median_f0_hz"]
        flags = []
        if f0 is None or not (TARGET_LO <= f0 <= TARGET_HI):
            flags.append("F0_OUT_OF_RANGE")
        if info["clipped_samples"] > 10:
            flags.append("CLIPPED")
        if info["peak_dbfs"] > -0.5:
            flags.append("HOT_PEAK")
        if info["duration_s"] < 1.2:
            flags.append("TOO_SHORT")
        info["flags"] = flags
        if flags:
            ok = False
        rows.append(info)
        print(f"{name}: {info['duration_s']:.2f}s active={info['active_s']:.2f}s "
              f"f0={f0} peak={info['peak_dbfs']}dB clipped={info['clipped_samples']} "
              f"voiced={info['voiced_ratio']} {' '.join(flags)}", flush=True)

    # visual sheet: waveform + log-mel spectrogram per line
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplconfig")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(NAMES), 2, figsize=(14, 1.15 * len(NAMES)), sharex="col")
    for i, name in enumerate(NAMES):
        p = os.path.join(OUT, f"{name}.wav")
        if not os.path.exists(p):
            continue
        y, sr = sf.read(p, dtype="float32")
        if y.ndim > 1:
            y = y.mean(axis=1)
        t = np.arange(len(y)) / sr
        axes[i, 0].plot(t, y, lw=0.4, color="#2f6fb5")
        axes[i, 0].set_ylabel(name, rotation=0, ha="right", va="center", fontsize=8)
        axes[i, 0].set_ylim(-1, 1)
        axes[i, 0].set_xlim(0, 8.5)
        S = librosa.feature.melspectrogram(y=y, sr=sr, n_fft=1024, hop_length=256, n_mels=64)
        Sdb = librosa.power_to_db(S, ref=np.max)
        axes[i, 1].imshow(Sdb, aspect="auto", origin="lower", extent=[0, len(y) / sr, 0, sr / 2],
                           cmap="magma", vmin=-70, vmax=0)
        axes[i, 1].set_xlim(0, 8.5)
        axes[i, 1].set_ylim(0, 8000)
        if i < len(NAMES) - 1:
            axes[i, 0].set_xticklabels([])
            axes[i, 1].set_xticklabels([])
    axes[-1, 0].set_xlabel("seconds")
    axes[-1, 1].set_xlabel("seconds")
    fig.suptitle("Cage Chaos Ep01 - Hamedes voice check (locked Butcher reference)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(os.path.join(OUT, "voice_check.png"), dpi=110)
    summary = {"reference": ref, "lines": rows, "ok": ok}
    with open(os.path.join(OUT, "verify_report.json"), "w") as fh:
        json.dump(summary, fh, indent=2)
    print("VERIFY_OK", ok, flush=True)
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
