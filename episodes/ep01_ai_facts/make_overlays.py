#!/usr/bin/env python3
"""Create crisp bold on-screen text overlays for every beat of Episode 1.

1080x1920 transparent PNGs with safe margins for TikTok / YouTube Shorts UI, big Anton
lettering with dark outline + drop shadow. Output: work/ep01/overlays/overlay_XX.png
"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(ROOT, "work", "ep01")
OUT = os.path.join(WORK, "overlays")
TL = os.path.join(HERE, "timeline.json")
FONT_PATH = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
W, H = 1080, 1920
SAFE_L, SAFE_R, SAFE_TOP, SAFE_BOTTOM = 70, 70, 150, 720
MAX_W = W - SAFE_L - SAFE_R
YELLOW = (255, 224, 75, 255)
WHITE = (255, 255, 255, 255)
BLACK = (18, 14, 12, 255)
SHADOW = (10, 8, 6, 150)


def wrap(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for wd in words:
        cand = (cur + " " + wd).strip()
        if draw.textlength(cand, font=font) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def fit_text(draw, text, max_w, max_lines, max_h, hi, lo, step=2, line_factor=1.13):
    for size in range(hi, lo - 1, -step):
        font = ImageFont.truetype(FONT_PATH, size)
        lines = wrap(draw, text, font, max_w)
        lh = int(size * line_factor)
        if len(lines) <= max_lines and len(lines) * lh <= max_h:
            return font, lines, lh
    font = ImageFont.truetype(FONT_PATH, lo)
    lines = wrap(draw, text, font, max_w)
    return font, lines, int(lo * line_factor)


def draw_line(draw, cx, y, text, font, fill, stroke):
    # drop shadow first, then crisp outlined text
    draw.text((cx, y + 9), text, font=font, fill=SHADOW, anchor="mt",
              stroke_width=stroke + 2, stroke_fill=SHADOW)
    draw.text((cx, y), text, font=font, fill=fill, anchor="mt",
              stroke_width=stroke, stroke_fill=BLACK)


def make_hook(draw):
    cx = W // 2
    # big yellow title
    font, lines, lh = fit_text(draw, "10 CRAZY FACTS", MAX_W, 1, 190, 190, 120, line_factor=1.05)
    y = SAFE_TOP + 10
    for ln in lines:
        draw_line(draw, cx, y, ln, font, YELLOW, max(9, font.size // 9))
        y += lh
    y += 10
    font2, lines2, lh2 = fit_text(draw, "ABOUT AI DOING THINGS IT SHOULDN'T", MAX_W, 3, 290, 104, 68)
    for ln in lines2:
        draw_line(draw, cx, y, ln, font2, WHITE, max(7, font2.size // 10))
        y += lh2
    y += 22
    # nickname gag sticker
    bf = ImageFont.truetype(FONT_PATH, 56)
    label = "HAMAGEDDON"
    tw = int(draw.textlength(label, font=bf))
    pad_x, bh = 34, 70
    x0, x1 = cx - tw // 2 - pad_x, cx + tw // 2 + pad_x
    draw.rounded_rectangle([x0 + 4, y + 7, x1 + 4, y + bh + 7], radius=18, fill=SHADOW)
    draw.rounded_rectangle([x0, y, x1, y + bh], radius=18, fill=YELLOW, outline=BLACK, width=6)
    draw.text((cx, y + bh // 2 - 4), label, font=bf, fill=BLACK, anchor="mm")
    print(f"  hook text bottom y={y + bh}")


def make_fact(draw, seg):
    cx = W // 2
    num = seg["fact_number"]
    badge = f"FACT {num:02d} / 10"
    bf = ImageFont.truetype(FONT_PATH, 58)
    bw = int(draw.textlength(badge, font=bf))
    y = SAFE_TOP + 6
    draw.rounded_rectangle([cx - bw // 2 - 26, y - 6, cx + bw // 2 + 26, y + 66], radius=14,
                           fill=(20, 15, 12, 200))
    draw.text((cx, y + 28), badge, font=bf, fill=YELLOW, anchor="mm")
    y += 86
    text = seg["on_screen_text"].upper()
    font, lines, lh = fit_text(draw, text, MAX_W, 4, 430, 116, 70)
    for ln in lines:
        draw_line(draw, cx, y, ln, font, WHITE, max(8, font.size // 9))
        y += lh
    print(f"  {seg['name']} size={font.size} lines={len(lines)} bottom y={y}")


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(TL) as fh:
        tl = json.load(fh)
    overlays = []
    for seg in tl["segments"]:
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        print(f"OVERLAY {seg['name']}: {seg['on_screen_text']}")
        if seg["index"] == 0:
            make_hook(dr)
        else:
            make_fact(dr, seg)
        p = os.path.join(OUT, f"overlay_{seg['index']:02d}.png")
        im.save(p)
        overlays.append((seg, im))

    # Contact sheet over the real master preview so we can judge framing / safe areas.
    base = Image.open(os.path.join(ROOT, "previews", "cage_master_preview.png")).convert("RGBA")
    tw, th, cols = 360, 640, 4
    rows = (len(overlays) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 34)), (245, 240, 232))
    dr = ImageDraw.Draw(sheet)
    lf = ImageFont.truetype(FONT_PATH, 24)
    for i, (seg, ov) in enumerate(overlays):
        comp = Image.alpha_composite(base, ov).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + 34)
        sheet.paste(comp, (x, y + 34))
        dr.text((x + 8, y + 4), f"{seg['name'].upper()}  f{seg['seg_start']}-{seg['seg_end']}",
                font=lf, fill=(45, 28, 18))
    sp = os.path.join(WORK, "text_overlays_sheet.png")
    sheet.save(sp)
    print("OVERLAYS", len(overlays), "SHEET", sp)


if __name__ == "__main__":
    main()
