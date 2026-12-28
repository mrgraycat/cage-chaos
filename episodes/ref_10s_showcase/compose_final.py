#!/usr/bin/env python3
"""
compose_final.py — Render crisp on-screen verified citation pill overlay,
normalize audio to -16 LUFS, encode publish-ready 1080x1920 30 fps H.264/AAC MP4
with +faststart, verify LUFS/specs, and build the 6-frame verification contact sheet.
"""
import json
import os
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root, wherever the repo is cloned
EP_DIR = os.path.join(REPO, "episodes", "ref_10s_showcase")
TIMELINE_PATH = os.path.join(EP_DIR, "timeline.json")
MIX_PATH = os.path.join(EP_DIR, "audio", "mix_raw.wav")
FRAMES_DIR = "/workspace/cc_ref10_frames"
OUT_MP4 = os.path.join(REPO, "exports", "ready-to-publish", "ref_10s_all_cast_showcase_1080x1920_30fps.mp4")
OUT_SHEET = os.path.join(REPO, "previews", "ref_10s_showcase_sheet.png")
PILL_PNG = os.path.join(FRAMES_DIR, "citation_pill.png")

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    os.path.join(REPO, "episodes", "ep01_ai_facts", "fonts", "Anton-Regular.ttf"),
]


def load_font(size):
    for fp in FONT_CANDIDATES:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def build_citation_pill(text, out_path):
    """Create a 1080x1920 transparent PNG with a clean, readable citation pill
    inside the bottom 9:16 vertical safe zone (y ~ 1540, clear of Shorts/TikTok UI)."""
    W, H = 1080, 1920
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    font = load_font(34)

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 32, 18
    pw, ph = tw + 2 * pad_x, th + 2 * pad_y
    x0 = (W - pw) // 2
    y0 = 1525  # Safe above bottom 20% Shorts/Reels/TikTok UI

    # Soft dark pill with subtle warm border
    draw.rounded_rectangle(
        [x0, y0, x0 + pw, y0 + ph],
        radius=ph // 2,
        fill=(14, 16, 22, 215),
        outline=(255, 226, 138, 225),
        width=3,
    )
    draw.text((x0 + pad_x - bbox[0], y0 + pad_y - bbox[1]), text, font=font, fill=(255, 255, 255, 255))
    im.save(out_path)
    print(f"Saved citation pill -> {out_path}")


def encode_mp4(tl):
    os.makedirs(os.path.dirname(OUT_MP4), exist_ok=True)
    cit = tl["citation"]
    build_citation_pill(cit["text"], PILL_PNG)

    enable_expr = f"between(t,{cit['start_s']},{cit['end_s']})"
    cmd = [
        "ffmpeg", "-y", "-hide_banner",
        "-framerate", str(tl["fps"]),
        "-i", os.path.join(FRAMES_DIR, "frame_%04d.png"),
        "-i", MIX_PATH,
        "-loop", "1", "-i", PILL_PNG,
        "-filter_complex", f"[0:v][2:v]overlay=0:0:enable='{enable_expr}':shortest=1[v]",
        "-map", "[v]", "-map", "1:a",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(tl["fps"]),
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-shortest", "-movflags", "+faststart",
        OUT_MP4,
    ]
    print("Encoding MP4...", flush=True)
    subprocess.run(cmd, check=True)
    size_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"Encoded {OUT_MP4} ({size_mb:.2f} MB)")

    # Verify loudness
    lufs = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", OUT_MP4, "-af", "loudnorm=I=-16:TP=-1.5:print_format=summary", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    for line in lufs.stderr.splitlines():
        if any(k in line for k in ("Input Integrated", "Input True Peak", "Output Integrated")):
            print("  [LUFS]", line.strip())

    # Verify stream specs via ffprobe
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height,r_frame_rate,sample_rate", "-of", "json", OUT_MP4],
        capture_output=True, text=True, check=True,
    )
    print("  [ffprobe]", probe.stdout.strip())


def build_contact_sheet(tl):
    os.makedirs(os.path.dirname(OUT_SHEET), exist_ok=True)
    b1 = tl["beats"]["beat1"]
    b2 = tl["beats"]["beat2"]
    b3 = tl["beats"]["beat3"]
    b4 = tl["beats"]["beat4"]

    # 6 key moments extracted straight from the final encoded MP4 (so citation pill is verified too!)
    picks = [
        ("Beat 1: CloseUp + Citation", (b1["start_s"] + 3.6)),
        ("Beat 2: Wheel Sprint", (b2["start_s"] + 0.85)),
        ("Beat 2: LowAngle Wipeout", (b2["cut_to_low_frame"] / 30.0 + 0.45)),
        ("Beat 3: 4-Cast Living Room", (b3["voice_start_s"] + 0.65)),
        ("Beat 3: Barkimedes Big-Eye Bark", (b3["bark_s"] + 0.08)),
        ("Beat 4: Nut-Stuffed / Glare", (b4["voice_start_s"] + 1.50)),
    ]

    w, h = 540, 960
    cols, rows = 3, 2
    sheet = Image.new("RGB", (cols * w, rows * h), (16, 18, 24))
    draw = ImageDraw.Draw(sheet)
    font = load_font(22)

    for idx, (label, t_s) in enumerate(picks):
        tmp = os.path.join(FRAMES_DIR, f"_sheet_{idx}.png")
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t_s:.2f}", "-i", OUT_MP4, "-frames:v", "1", tmp],
            check=True,
        )
        im = Image.open(tmp).resize((w, h), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        sheet.paste(im, (c * w, r * h))
        draw.rectangle([c * w + 8, r * h + 8, c * w + w - 8, r * h + 44], fill=(0, 0, 0))
        draw.text((c * w + 16, r * h + 14), f"{label} ({t_s:.1f}s)", font=font, fill=(255, 240, 170))
        os.remove(tmp)

    sheet.save(OUT_SHEET)
    print(f"Saved 6-frame verification sheet -> {OUT_SHEET}")


if __name__ == "__main__":
    with open(TIMELINE_PATH) as fh:
        tl = json.load(fh)
    encode_mp4(tl)
    build_contact_sheet(tl)
