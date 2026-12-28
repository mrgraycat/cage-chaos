"""Composite dialogue-period cards onto the parallel stills and pack the audit artifact."""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import ROOT

work = Path(sys.argv[1]).resolve()
frames = Path(sys.argv[2]).resolve()
out = Path(sys.argv[3]).resolve()
out.mkdir(parents=True, exist_ok=True)
plan = json.loads((work / 'visual-audit-plan.json').read_text())
cards = json.loads((work / 'cards.json').read_text())
assert plan['lines'] == 14 and round(plan['duration_seconds'], 1) == 119.6
assert len(cards) == 11 and cards[0].get('citation') is None
assert sum(bool(card.get('citation')) for card in cards) == 10

font_path = ROOT / 'episodes/ep01_ai_facts/fonts/Anton-Regular.ttf'
thumb_w, thumb_h, cols, label_h = 270, 480, 3, 54
font = ImageFont.truetype(str(font_path), 20)
contact = Image.new('RGB', (cols * thumb_w, math.ceil(len(plan['samples']) / cols) * (thumb_h + label_h)), (245,240,232))
contact_draw = ImageDraw.Draw(contact)
rendered = []

for index, sample in enumerate(plan['samples']):
    source = frames / f"{sample['clip']}__{sample['label']}.png"
    assert source.is_file(), f'missing visual-audit still: {source}'
    image = Image.open(source).convert('RGBA')
    matching = next((c for c in cards if c['start'] <= sample['global_frame'] <= c['end']), None)
    if matching:
        overlay_path = work / 'overlays' / f"fact_{matching['index']:02d}.png"
        overlay = Image.open(overlay_path).convert('RGBA').resize(image.size, Image.Resampling.LANCZOS)
        image = Image.alpha_composite(image, overlay)
    filename = f"{index+1:02d}_{sample['label']}.png"
    image.convert('RGB').save(out / filename, optimize=True)
    thumb = image.convert('RGB').resize((thumb_w,thumb_h), Image.Resampling.LANCZOS)
    x, y = (index % cols) * thumb_w, (index // cols) * (thumb_h + label_h)
    contact.paste(thumb, (x,y))
    contact_draw.text((x+6,y+thumb_h+5), sample['label'], font=font, fill=(35,24,18))
    rendered.append(dict(file=filename, **sample, card=matching['index'] if matching else None))

contact.save(out / 'visual-audit-contact-sheet.png', optimize=True)
card_contact = Image.new('RGB', (cols * thumb_w, math.ceil(len(cards) / cols) * (thumb_h + label_h)), (245,240,232))
card_draw = ImageDraw.Draw(card_contact)
for index, card in enumerate(cards):
    overlay = Image.open(work / 'overlays' / f"fact_{card['index']:02d}.png").convert('RGBA')
    background = Image.new('RGBA', overlay.size, (48,43,37,255))
    card_image = Image.alpha_composite(background, overlay).convert('RGB').resize((thumb_w,thumb_h),Image.Resampling.LANCZOS)
    x, y = (index % cols) * thumb_w, (index // cols) * (thumb_h + label_h)
    card_contact.paste(card_image,(x,y))
    title = 'TITLE / no citation' if card['index'] == 0 else f"FACT {card['index']} / cited"
    card_draw.text((x+6,y+thumb_h+5),title,font=font,fill=(35,24,18))
card_contact.save(out / 'citation-card-check.png', optimize=True)

report = dict(status='ready for Director review', lines=plan['lines'], duration_seconds=plan['duration_seconds'],
              samples=rendered, title_citation=None, fact_citations=sum(bool(c.get('citation')) for c in cards),
              softbody_bake=False, full_episode_render=False, review_mp4_created=False)
(out / 'visual-audit-report.json').write_text(json.dumps(report, indent=2))
print('[visual audit ready]', json.dumps(dict(samples=len(rendered), lines=plan['lines'], seconds=plan['duration_seconds'],
      title_citation=False, fact_citations=report['fact_citations'])), flush=True)
