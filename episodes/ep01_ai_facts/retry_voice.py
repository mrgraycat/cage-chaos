#!/usr/bin/env python3
"""Generate / re-roll Episode 1 voice lines until every line passes the locked voice checks.

Calls the repo's voice/generate_voice.py with the locked voice_config.json settings and
reference clip. Only the per-line seed changes when a line is outside the target median F0
range (162-182 Hz) or has hot/clipped peaks (as voice/generate_voice.py itself advises).
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from verify_voice import analyze  # noqa: E402

VOICE_DIR = os.path.join(HERE, "voice")
LINES_JSON = os.path.join(HERE, "lines.json")
GEN = os.path.join(ROOT, "voice", "generate_voice.py")
WORK = os.path.join(ROOT, "work", "voice_retry")
NAMES = ["hook"] + [f"fact{i:02d}" for i in range(1, 11)]
TARGET_LO, TARGET_HI, TARGET_MID = 162.0, 182.0, 172.0
MAX_ROUNDS = 10


def load_lines():
    with open(LINES_JSON) as fh:
        data = json.load(fh)
    lines = data["lines"] if isinstance(data, dict) else data
    return {ln["name"]: ln["text"] for ln in lines}


def load_seeds():
    seeds = {n: 21 for n in NAMES}
    p = os.path.join(VOICE_DIR, "voice_report.json")
    if os.path.exists(p):
        try:
            with open(p) as fh:
                for row in json.load(fh):
                    if row.get("name") in seeds and "seed" in row:
                        seeds[row["name"]] = int(row["seed"])
        except Exception:
            pass
    return seeds


def acceptable(info):
    f0 = info.get("median_f0_hz")
    return (
        f0 is not None and TARGET_LO <= f0 <= TARGET_HI
        and info["clipped_samples"] <= 10
        and info["peak_dbfs"] <= -0.5
        and 1.2 <= info["duration_s"] <= 8.0
    )


def score(info):
    f0 = info.get("median_f0_hz")
    s = abs((f0 if f0 is not None else TARGET_MID - 80) - TARGET_MID) / 8.0
    s += max(0.0, info["peak_dbfs"] + 0.5) * 4.0
    s += max(0, info["clipped_samples"] - 10) * 0.05
    s += max(0.0, info["duration_s"] - 7.2) * 1.5
    return s


def main():
    os.makedirs(VOICE_DIR, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    texts = load_lines()
    seeds = load_seeds()
    best = {}   # name -> (score, tmp_path, info, seed)

    # Seed round 0: generate any missing lines with the starting seed.
    missing = [n for n in NAMES if not os.path.exists(os.path.join(VOICE_DIR, f"{n}.wav"))]
    if missing:
        lines = [{"name": n, "text": texts[n], "seed": seeds[n]} for n in missing]
        p = os.path.join(WORK, "round0.json")
        with open(p, "w") as fh:
            json.dump({"lines": lines}, fh, indent=2)
        subprocess.run([sys.executable, GEN, p, "--out", VOICE_DIR, "--device", "cpu", "--threads", "4"], check=True)

    final_info = {}
    pending = []
    for n in NAMES:
        wav = os.path.join(VOICE_DIR, f"{n}.wav")
        info = analyze(wav)
        if acceptable(info):
            final_info[n] = info
            print(f"OK    {n} seed={seeds[n]} f0={info['median_f0_hz']} peak={info['peak_dbfs']} dur={info['duration_s']}", flush=True)
        else:
            pending.append(n)
            best[n] = (score(info), wav, info, seeds[n])
            print(f"RETRY {n} seed={seeds[n]} f0={info['median_f0_hz']} peak={info['peak_dbfs']} flags pending", flush=True)

    for rnd in range(1, MAX_ROUNDS + 1):
        if not pending:
            break
        print(f"=== Re-roll round {rnd}: {len(pending)} line(s): {pending} ===", flush=True)
        outdir = os.path.join(WORK, f"round{rnd}")
        os.makedirs(outdir, exist_ok=True)
        lines = []
        round_seeds = {}
        for n in pending:
            seeds[n] += 1
            round_seeds[n] = seeds[n]
            lines.append({"name": n, "text": texts[n], "seed": seeds[n]})
        p = os.path.join(WORK, f"round{rnd}.json")
        with open(p, "w") as fh:
            json.dump({"lines": lines}, fh, indent=2)
        subprocess.run([sys.executable, GEN, p, "--out", outdir, "--device", "cpu", "--threads", "4"], check=True)
        still = []
        for n in pending:
            cand = os.path.join(outdir, f"{n}.wav")
            info = analyze(cand)
            sc = score(info)
            print(f"  {n} seed={round_seeds[n]} f0={info['median_f0_hz']} peak={info['peak_dbfs']} "
                  f"clip={info['clipped_samples']} dur={info['duration_s']} score={sc:.2f}", flush=True)
            if sc < best[n][0]:
                # keep a private copy so later rounds don't overwrite the best candidate
                keep = os.path.join(WORK, f"best_{n}.wav")
                shutil.copyfile(cand, keep)
                best[n] = (sc, keep, info, round_seeds[n])
            if acceptable(info):
                shutil.copyfile(cand, os.path.join(VOICE_DIR, f"{n}.wav"))
                final_info[n] = info
                seeds[n] = round_seeds[n]
                print(f"  ACCEPT {n} seed={round_seeds[n]}", flush=True)
            else:
                still.append(n)
        pending = still
        # persist progress after every round
        for n in NAMES:
            if n in final_info and os.path.exists(os.path.join(VOICE_DIR, f"{n}.wav")):
                pass
        report = []
        for n in NAMES:
            info = final_info.get(n) or best.get(n, (None, None, None, seeds[n]))[2]
            if info is None:
                info = analyze(os.path.join(VOICE_DIR, f"{n}.wav"))
            report.append({"name": n, "file": f"episodes/ep01_ai_facts/voice/{n}.wav", "seed": seeds[n],
                           "median_f0_hz": info.get("median_f0_hz"), "duration_s": info.get("duration_s")})
        with open(os.path.join(VOICE_DIR, "voice_report.json"), "w") as fh:
            json.dump(report, fh, indent=2)

    # Any line still pending after max rounds: keep its best candidate so output is complete.
    for n in pending:
        sc, src, info, sd = best[n]
        shutil.copyfile(src, os.path.join(VOICE_DIR, f"{n}.wav"))
        seeds[n] = sd
        final_info[n] = info
        print(f"BEST  {n} seed={sd} f0={info['median_f0_hz']} peak={info['peak_dbfs']} (still outside target)", flush=True)

    # Rewrite report with the final chosen seeds and run the official verify + check sheet.
    report = []
    for n in NAMES:
        info = final_info.get(n) or analyze(os.path.join(VOICE_DIR, f"{n}.wav"))
        report.append({"name": n, "file": f"episodes/ep01_ai_facts/voice/{n}.wav", "seed": seeds[n],
                       "median_f0_hz": info.get("median_f0_hz"), "duration_s": info.get("duration_s")})
    with open(os.path.join(VOICE_DIR, "voice_report.json"), "w") as fh:
        json.dump(report, fh, indent=2)
    with open(os.path.join(HERE, "voice_seeds.json"), "w") as fh:
        json.dump({"seeds": seeds, "locked": {"exaggeration": 0.62, "cfg_weight": 0.72, "temperature": 0.65}}, fh, indent=2)
    rc = subprocess.run([sys.executable, os.path.join(HERE, "verify_voice.py")]).returncode
    print("FINAL PENDING:", pending, "VERIFY_RC:", rc, flush=True)
    sys.exit(rc)


if __name__ == "__main__":
    main()
