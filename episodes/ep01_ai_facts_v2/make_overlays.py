"""Draw bold safe-area fact cards with a verified citation pill."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import ROOT, load_timeline

work = Path(sys.argv[1]).resolve()
out = work / 'overlays'
out.mkdir(exist_ok=True)
font_path = ROOT / 'episodes/ep01_ai_facts/fonts/Anton-Regular.ttf'
script = json.loads((ROOT / 'episodes/ep01_ai_facts_script.json').read_text())
timeline = load_timeline(work)
W, H = 1080, 1920
M = 76
YELLOW, WHITE = (255, 224, 75, 255), (255, 255, 255, 255)
BLACK, SHADOW = (18, 14, 12, 255), (10, 8, 6, 180)


def wrap(draw, text, font, width):
    rows, row = [], ''
    for word in text.split():
        trial = f'{row} {word}'.strip()
        if not row or draw.textlength(trial, font=font) <= width:
            row = trial
        else:
            rows.append(row)
            row = word
    return rows + ([row] if row else [])


def fit(draw, text, width, hi, lo, max_lines, max_h):
    for size in range(hi, lo - 1, -2):
        font = ImageFont.truetype(str(font_path), size)
        rows = wrap(draw, text, font, width)
        lh = round(size * 1.08)
        if len(rows) <= max_lines and len(rows) * lh <= max_h:
            return font, rows, lh
    raise ValueError(f'Card does not fit: {text}')


def stroke_text(draw, xy, text, font, fill, stroke):
    draw.text((xy[0], xy[1] + 8), text, font=font, fill=SHADOW, anchor='ma', stroke_width=stroke+2, stroke_fill=SHADOW)
    draw.text(xy, text, font=font, fill=fill, anchor='ma', stroke_width=stroke, stroke_fill=BLACK)


cards = []
for idx, fact in enumerate(script['facts']):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    is_hook = idx == 0
    if is_hook:
        badge = 'CAGE CHAOS  /  10 AI FACTS'
    else:
        badge = f'FACT {idx:02d} / 10'
    bf = ImageFont.truetype(str(font_path), 54)
    bw = int(d.textlength(badge, font=bf))
    y = 155
    d.rounded_rectangle([W//2-bw//2-26, y, W//2+bw//2+26, y+70], radius=16, fill=(20, 15, 12, 225))
    d.text((W//2, y+33), badge, font=bf, fill=YELLOW, anchor='mm')
    y += 104
    headline = fact['on_screen_text'].upper()
    font, rows, lh = fit(d, headline, W-2*M, 132 if is_hook else 116, 76, 4, 440)
    if is_hook:
        # The title is a hook, not a transcription of the dialogue.
        shown = ['10 CRAZY FACTS', "AI DID WHAT IT SHOULDN'T"]
        font, rows, lh = fit(d, "AI DID WHAT IT SHOULDN'T", W-2*M, 108, 76, 3, 340)
        stroke_text(d, (W//2, y), shown[0], font, YELLOW, 10)
        y += lh + 8
        for row in wrap(d, shown[1], font, W-2*M):
            stroke_text(d, (W//2, y), row, font, WHITE, 9)
            y += lh
    else:
        for row in rows:
            stroke_text(d, (W//2, y), row, font, WHITE, max(8, font.size//9))
            y += lh
    # The hook/title is not a fact; only Facts 1-10 carry source pills.
    citation = None if is_hook else fact['citation']
    if citation:
        cfont = ImageFont.truetype(str(font_path), 38)
        assert d.textlength(citation, font=cfont) <= W - 2*M - 56, citation
        cw = int(d.textlength(citation, font=cfont))
        cy = y + 20 if idx == 5 else 1210
        d.rounded_rectangle([W//2-cw//2-30, cy, W//2+cw//2+30, cy+64], radius=30, fill=(18, 15, 13, 232), outline=(255, 255, 255, 170), width=3)
        d.text((W//2, cy+30), citation, font=cfont, fill=WHITE, anchor='mm')
    path = out / f'fact_{idx:02d}.png'
    im.save(path)
    if idx == 0:
        seg_start = timeline[0]['start']
        seg_end = timeline[1]['end']
    else:
        seg_start, seg_end = timeline[idx+1]['start'], timeline[idx+1]['end']
    cards.append(dict(index=idx, png=str(path), start=seg_start, end=seg_end, citation=citation))

(out.parent / 'cards.json').write_text(json.dumps(cards, indent=2))
assert len(cards) == 11 and sum(bool(card['citation']) for card in cards) == 10
print(f'Generated {len(cards)} cards and 10 citation pills')
