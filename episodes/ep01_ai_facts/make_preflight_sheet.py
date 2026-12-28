#!/usr/bin/env python3
"""Compose the Soft Body preflight check sheets and save one hero still per beat."""
import json
import os
import shutil

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(ROOT, "work", "ep01")
PRE = os.path.join(WORK, "preflight")
OUT = os.path.join(ROOT, "previews", "ep01_preflight")
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")


def pick_frames(seg, check_frames):
    picks = []
    fs = check_frames
    if seg["index"] == 0:
        picks = [fs[0], fs[-1]]
    elif seg["index"] == 10:
        picks = [fs[0], seg["events"][0]["frame"], seg["events"][0]["final_glare"], seg["seg_end"] - 1]
    elif seg["index"] == 3:
        picks = [fs[0], seg["events"][0]["frame"], seg["events"][1]["frame"] + 8, fs[-1]]
    elif seg["index"] == 6:
        picks = [fs[0], seg["events"][0]["frame"] + 16, seg["events"][-1]["frame"], fs[-1]]
    else:
        picks = [fs[0], seg["events"][0]["frame"], min(seg["seg_end"] - 1, seg["events"][0]["frame"] + 6), fs[-1]]
    out = []
    for p in picks:
        if p not in out:
            out.append(p)
    return out[:4]


def hero_frame(seg):
    if seg["index"] == 3:
        return seg["events"][1]["frame"] + 9
    if seg["index"] == 6:
        return seg["events"][0]["frame"] + 18
    if seg["index"] == 10:
        return seg["seg_end"] - 6
    return seg["events"][0]["frame"]


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(HERE, "timeline.json")) as fh:
        tl = json.load(fh)
    check_by_index = {c["index"]: c["frames"] for c in tl["check_frames"]}
    font = ImageFont.truetype(FONT, 34)
    font_small = ImageFont.truetype(FONT, 25)

    # Hero still per beat (copied at 432x768)
    for seg in tl["segments"]:
        f = hero_frame(seg)
        src = os.path.join(PRE, f"check_{f:04d}.png")
        if os.path.exists(src):
            name = f"beat_{seg['index']:02d}_{seg['name']}_{seg['reaction']}.png"
            shutil.copyfile(src, os.path.join(OUT, name))
            print("HERO", name, "frame", f)

    # Two 4-column contact sheets (beats 0-5 and 6-10), every check frame per beat.
    TW, TH = 300, 533
    groups = [("check_sheet_1_hook_facts1-5.png", tl["segments"][:6]),
              ("check_sheet_2_facts6-10.png", tl["segments"][6:])]
    for fname, segs in groups:
        max_cols = max(len(check_by_index[s["index"]]) for s in segs)
        W = max_cols * TW + 24
        row_h = TH + 58
        H = row_h * len(segs) + 20
        sheet = Image.new("RGB", (W, H), (245, 240, 232))
        dr = ImageDraw.Draw(sheet)
        for r, seg in enumerate(segs):
            y = 12 + r * row_h
            label = f"{seg['name'].upper()}  {seg['reaction']}  [{seg['expression']}]  frames {seg['seg_start']}-{seg['seg_end']}"
            dr.text((14, y + 2), label, fill=(50, 30, 20), font=font)
            for c, f in enumerate(check_by_index[seg["index"]]):
                p = os.path.join(PRE, f"check_{f:04d}.png")
                if not os.path.exists(p):
                    continue
                im = Image.open(p).convert("RGB").resize((TW - 4, TH), Image.LANCZOS)
                x = 10 + c * TW
                sheet.paste(im, (x, y + 44))
                dr.rectangle([x, y + 44, x + 96, y + 76], fill=(0, 0, 0))
                dr.text((x + 6, y + 47), f"f{f}", fill=(255, 224, 75), font=font_small)
        out = os.path.join(OUT, fname)
        sheet.save(out)
        print("SHEET", out, sheet.size)


if __name__ == "__main__":
    main()
