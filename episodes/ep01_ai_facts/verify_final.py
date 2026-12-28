#!/usr/bin/env python3
"""Verify the final Episode 1 MP4 against the platform spec and compose a check sheet."""
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TL = os.path.join(HERE, "timeline.json")
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def measure_loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                        "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    txt = r.stderr
    m = re.findall(r"\{\s*\"input_i\".*?\}", txt, flags=re.S)
    if not m:
        return {}
    return json.loads(m[-1])


def main():
    path = sys.argv[1]
    with open(TL) as fh:
        tl = json.load(fh)
    fps = int(tl["fps"])
    total = int(tl["total_frames"])
    dur_expected = total / fps
    pr = probe(path)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
    size = os.path.getsize(path)
    loud = measure_loudness(path)
    vfr = v.get("avg_frame_rate") or v.get("r_frame_rate")
    out = {
        "file": path, "size_bytes": size, "size_mb": round(size / 1024 / 1024, 2),
        "width": v["width"], "height": v["height"], "video_codec": v["codec_name"], "pix_fmt": v["pix_fmt"],
        "fps": vfr, "nb_frames": int(v.get("nb_frames", 0)), "duration_s": float(pr["format"]["duration"]),
        "video_bitrate": v.get("bit_rate"), "audio_codec": a["codec_name"], "audio_sample_rate": int(a["sample_rate"]),
        "audio_channels": a["channels"], "audio_bitrate": a.get("bit_rate"),
        "loudness": loud,
    }
    checks = {
        "resolution_1080x1920": (v["width"], v["height"]) == (1080, 1920),
        "fps_30": vfr in ("30/1", "30.0"),
        "h264": v["codec_name"] == "h264",
        "yuv420p": v["pix_fmt"] == "yuv420p",
        "aac": a["codec_name"] == "aac",
        "audio_44100": int(a["sample_rate"]) == 44100,
        "audio_192k": 170000 <= int(a.get("bit_rate", 0)) <= 220000,
        "duration_ok": abs(float(pr["format"]["duration"]) - dur_expected) < 0.35,
        "frames_ok": int(v.get("nb_frames", total)) == total,
        "under_50mb": size < 50 * 1024 * 1024,
    }
    try:
        li = float(loud.get("input_i", 0))
        checks["loudness_minus16"] = -17.2 <= li <= -14.8
    except Exception:
        checks["loudness_minus16"] = False
    out["checks"] = checks
    out["ok"] = all(checks.values())
    with open(os.path.join(HERE, "final_report.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(out, indent=2), flush=True)

    # Check sheet from the actual encoded MP4 (4x3): hook + 10 punchlines + final glare.
    frames = [tl["segments"][0]["punch_frame"]]
    for seg in tl["segments"][1:10]:
        frames.append(seg["punch_frame"])
    last = tl["segments"][10]
    frames.append(last["seg_end"] - 2)
    previews = os.path.join(ROOT, "work", "ep01", "final_preview")
    os.makedirs(previews, exist_ok=True)
    tw, th, cols = 360, 640, 4
    rows = 3
    sheet = Image.new("RGB", (cols * tw, rows * (th + 34)), (245, 240, 232))
    dr = ImageDraw.Draw(sheet)
    lf = ImageFont.truetype(FONT, 22)
    labels = [f"{s['name'].upper()} punch" for s in tl["segments"][:10]] + ["FACT10 FINAL GLARE"]
    for i, f in enumerate(frames):
        t = max(0.0, (f - 0.5) / fps)
        p = os.path.join(previews, f"final_{i:02d}.jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path,
                        "-frames:v", "1", "-q:v", "2", p], check=True)
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + 34)
        sheet.paste(im, (x, y + 34))
        dr.text((x + 8, y + 5), f"{labels[i]}  f{f}", font=lf, fill=(45, 28, 18))
    outdir = os.path.join(ROOT, "previews")
    os.makedirs(outdir, exist_ok=True)
    sheet_path = os.path.join(outdir, "ep01_final_check.png")
    sheet.save(sheet_path)
    out["check_sheet"] = sheet_path
    with open(os.path.join(HERE, "final_report.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    print("CHECK_SHEET", sheet_path)
    if not out["ok"]:
        print("FINAL_VERIFY_FAILED", [k for k, ok in checks.items() if not ok])
        sys.exit(1)
    print("FINAL_VERIFY_OK")


if __name__ == "__main__":
    main()
