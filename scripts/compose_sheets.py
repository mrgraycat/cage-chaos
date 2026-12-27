"""Compose labelled Hamedes preview sheets."""
from PIL import Image, ImageDraw, ImageFont
import os

P = "/workspace/cage-chaos/work/panels"
OUT = "/workspace/cage-chaos/previews"
os.makedirs(OUT, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
INK = (92, 58, 34)
BG = (250, 240, 226)

def font(sz):
    return ImageFont.truetype(FONT, sz)

def label(draw, text, cx, y, sz=30, fill=INK):
    f = font(sz)
    bb = draw.textbbox((0, 0), text, font=f)
    draw.text((cx - (bb[2] - bb[0]) / 2, y), text, font=f, fill=fill)

def sheet(panels, title, out, subtitle=None, footer=None):
    ims = [Image.open(p).convert("RGB") for p, _ in panels]
    w, h = ims[0].size
    gap = 14
    top = 92 if not subtitle else 124
    bottom = 70
    foot_h = 46 if footer else 0
    W = gap + len(ims) * (w + gap)
    H = top + h + bottom + foot_h
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    label(d, title, W / 2, 22, 40)
    if subtitle:
        label(d, subtitle, W / 2, 76, 24, (140, 100, 66))
    for i, (im, lab) in enumerate(zip(ims, [l for _, l in panels])):
        x = gap + i * (w + gap)
        canvas.paste(im, (x, top))
        label(d, lab, x + w / 2, top + h + 16, 28)
    if footer:
        label(d, footer, W / 2, top + h + bottom, 22, (140, 100, 66))
    canvas.save(out)
    print(out, canvas.size)

sheet(
    [(f"{P}/turn_front.png", "Front"), (f"{P}/turn_three_quarter.png", "3/4"),
     (f"{P}/turn_side.png", "Side"), (f"{P}/turn_back.png", "Back")],
    "HAMEDES  -  Turnaround", f"{OUT}/hamedes_turnaround.png",
    subtitle="Cute neutral default  |  Cage Chaos",
)
sheet(
    [(f"{P}/expr_neutral.png", "1  Cute Neutral"), (f"{P}/expr_glare.png", "2  Butcher Glare"),
     (f"{P}/expr_chaotic.png", "3  Chaotic / Unhinged"), (f"{P}/expr_stupid.png", "4  Stupid / Blank")],
    "HAMEDES  -  Expressions", f"{OUT}/hamedes_expressions.png",
)
sheet(
    [(f"{P}/sb_midair.png", "Mid-air (frame 7)"), (f"{P}/sb_impact.png", "Impact squash (frame 13)"),
     (f"{P}/sb_rebound.png", "Rebound stretch (frame 18)"), (f"{P}/sb_goalwire.png", "Quad wire + SoftBody_Goal")],
    "HAMEDES  -  Soft Body Drop Test", f"{OUT}/hamedes_softbody_test.png",
    subtitle="Baked 30-frame soft body simulation, 24 fps",
    footer="Goal weights:  coral = squishy chubby body (0.28-0.55)      blue = firm head, face, ears and paws (0.92-0.98)",
)
