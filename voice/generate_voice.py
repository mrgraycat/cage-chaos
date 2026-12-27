#!/usr/bin/env python3
"""
generate_voice.py - generate Hamedes's locked Butcher voice lines with Chatterbox TTS.

Usage (from the repo root, using a Python env that has chatterbox-tts installed):
    python voice/generate_voice.py voice/lines_example.json --out episodes/ep01/voice

Input JSON: either a list of lines, or {"lines": [...]}.
Each line is either a string, or an object:
    {"name": "fact01", "text": "...", "seed": 21}
Optional per-line overrides: "exaggeration", "cfg_weight", "temperature".

Defaults come from voice/voice_config.json (locked):
    exaggeration 0.62, cfg_weight 0.72, temperature 0.65, seed 21
    reference: voice/hamedes-butcher-ref.wav

Output: one 44.1 kHz mono 16-bit WAV per line, trimmed, with short silence pads.
No pitch shift and no atempo. The script prints the median F0 of each line and warns
if it falls outside the target range 162-182 Hz (re-roll with a different seed if so).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "voice_config.json")
TARGET_SR = 44100


def load_config():
    with open(CONFIG) as fh:
        return json.load(fh)


def load_lines(path):
    with open(path) as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        data = data.get("lines", [])
    lines = []
    for i, item in enumerate(data, 1):
        if isinstance(item, str):
            item = {"text": item}
        item.setdefault("name", f"line{i:02d}")
        lines.append(item)
    return lines


def median_f0(audio, sr):
    try:
        import librosa
        import numpy as np
        f0, voiced, _ = librosa.pyin(audio, fmin=70, fmax=400, sr=sr)
        vals = f0[~np.isnan(f0)]
        return float(np.median(vals)) if len(vals) else None
    except Exception as exc:  # pitch check is informative only
        print("  (F0 check skipped:", exc, ")")
        return None


def main():
    ap = argparse.ArgumentParser(description="Generate Hamedes Butcher voice lines")
    ap.add_argument("lines", help="JSON file with the lines")
    ap.add_argument("--out", default=os.path.join(HERE, "out"), help="output folder")
    ap.add_argument("--device", default="cpu", help="cpu or cuda")
    ap.add_argument("--threads", type=int, default=8)
    args = ap.parse_args()

    import numpy as np
    import soundfile as sf
    import librosa
    import torch
    from chatterbox.tts import ChatterboxTTS

    cfg = load_config()
    cb = cfg["chatterbox"]
    ref = os.path.join(HERE, cfg["reference_clip"])
    if not os.path.exists(ref):
        sys.exit(f"Reference clip not found: {ref}")
    lo, hi = cfg.get("target_median_f0_hz", [162, 182])

    torch.set_num_threads(args.threads)
    model = ChatterboxTTS.from_pretrained(device=args.device)
    os.makedirs(args.out, exist_ok=True)

    report = []
    for line in load_lines(args.lines):
        seed = int(line.get("seed", cb.get("seed", 21)))
        torch.manual_seed(seed)
        wav = model.generate(
            line["text"],
            audio_prompt_path=ref,
            exaggeration=float(line.get("exaggeration", cb["exaggeration"])),
            cfg_weight=float(line.get("cfg_weight", cb["cfg_weight"])),
            temperature=float(line.get("temperature", cb["temperature"])),
        )
        a = wav.squeeze().detach().cpu().numpy().astype("float32")
        a, _ = librosa.effects.trim(a, top_db=40)
        if model.sr != TARGET_SR:
            a = librosa.resample(a, orig_sr=model.sr, target_sr=TARGET_SR)
        pad = np.zeros(int(0.10 * TARGET_SR), dtype="float32")
        a = np.concatenate([pad, a, pad])
        out = os.path.join(args.out, f"{line['name']}.wav")
        sf.write(out, a, TARGET_SR, subtype="PCM_16")
        f0 = median_f0(a, TARGET_SR)
        flag = "" if f0 is None or lo <= f0 <= hi else f"  <-- outside {lo}-{hi} Hz, try another seed"
        print(f"{line['name']}: {len(a)/TARGET_SR:.2f}s seed {seed} median F0 "
              f"{'-' if f0 is None else round(f0, 1)} Hz{flag}", flush=True)
        report.append({"name": line["name"], "file": out, "seed": seed, "median_f0_hz": f0,
                       "duration_s": round(len(a) / TARGET_SR, 2)})

    with open(os.path.join(args.out, "voice_report.json"), "w") as fh:
        json.dump(report, fh, indent=2)


if __name__ == "__main__":
    main()
