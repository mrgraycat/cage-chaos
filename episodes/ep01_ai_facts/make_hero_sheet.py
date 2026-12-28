#!/usr/bin/env python3
"""Compose the Soft Body hero check sheet and copy individual hero stills for commit."""
import json
import os
import shutil

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(ROOT, "work", "ep01")
HERO = os.path.join(WORK, "hero")
OUT = os.path.join(ROOT, "previews", "ep01_preflight")
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")


def label_for(tl, f):
    for seg in tl["segments"]:
        if seg["seg_start"] <= f <= seg["seg_end"]:
            evs = seg["events"]
            if seg["index"] == 10 and f >= seg["seg_end"] - 3:
                tag = "final glare"
            elif seg["index"] == 3 and f > evs[0]["frame"] + 10:
                tag = "dig_bedding"
            elif seg["index"] == 6 and f < seg["seg_start"] + 60:
                tag = "drink_water"
            elif seg["index"] == 10 and f < evs[0]["frame"] + 14:
                tag = "flop"
            else:
                tag = evs[0]["type"] if evs else "idle"
            return f"{seg['name'].upper()}  {tag}  f{f}"
    return f"f{f}"


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(HERE, "timeline.json")) as fh:
        tl = json.load(fh)
    frames = json.load(open(os.path.join(HERO, "hero_frames.json")))
    font = ImageFont.truetype(FONT, 28)
    cols, tw, th, pad = 4, 360, 640, 38
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + pad)), (245, 240, 232))
    dr = ImageDraw.Draw(sheet)
    for i, f in enumerate(frames):
        src = os.path.join(HERO, f"hero_{f:04d}.png")
        if not os.path.exists(src):
            continue
        shutil.copyfile(src, os.path.join(OUT, f"hero_{f:04d}.png"))
        im = Image.open(src).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + pad)
        sheet.paste(im, (x, y + pad))
        dr.text((x + 8, y + 5), label_for(tl, f), font=font, fill=(45, 28, 18))
    sheet.save(os.path.join(OUT, "hero_contact_sheet.png"))
    print("HERO_SHEET", os.path.join(OUT, "hero_contact_sheet.png"), sheet.size)


if __name__ == "__main__":
    main()
