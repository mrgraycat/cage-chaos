"""Compose previews/cage_reactions_sheet.png from work/preview_panels/react_*.png."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = "/workspace/cage-chaos"
PANELS = f"{ROOT}/work/preview_panels"
OUT = f"{ROOT}/previews/cage_reactions_sheet.png"
items = [
    ("glare_jiggle", "Butcher Glare jiggle"),
    ("chaotic_stretch", "Chaotic stretch-pop"),
    ("stupid_flop", "Stupid / Blank side-flop"),
    ("wheel_run", "Running the wheel"),
    ("drink_water", "Drinking from the bottle"),
    ("dig_bedding", "Digging the bedding"),
]
PW, PH = 540, 960
GAP, TOP, LABEL = 16, 110, 64
cols, rows = 3, 2
W = GAP + cols * (PW + GAP)
H = TOP + rows * (PH + LABEL + GAP)
sheet = Image.new("RGB", (W, H), (246, 236, 222))
draw = ImageDraw.Draw(sheet)

def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

title = "HAMEDES - Cage Chaos Reaction Library"
f_title, f_lab = font(44), font(30)
tw = draw.textlength(title, font=f_title)
draw.text(((W - tw) / 2, 32), title, fill=(92, 58, 38), font=f_title)
for i, (name, label) in enumerate(items):
    im = Image.open(f"{PANELS}/react_{name}.png").convert("RGB").resize((PW, PH))
    c, r = i % cols, i // cols
    x = GAP + c * (PW + GAP)
    y = TOP + r * (PH + LABEL + GAP)
    sheet.paste(im, (x, y))
    lw = draw.textlength(label, font=f_lab)
    draw.text((x + (PW - lw) / 2, y + PH + 14), label, fill=(92, 58, 38), font=f_lab)
sheet.save(OUT)
print("SAVED", OUT, sheet.size)
