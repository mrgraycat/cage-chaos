"""Build review audio and a 1-based, inclusive frame timeline from the locked script."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

root = Path(__file__).resolve().parents[2]
ref = root / 'episodes/ref_10s_showcase'
sys.path.insert(0, str(ref))
import make_audio as audio

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
audio.VOICE_DIR = str(out)
script = json.loads((root / 'episodes/ep01_ai_facts_script.json').read_text())
facts = script['facts']
assert [x['index'] for x in facts] == list(range(11))
parts = [facts[0]['cameo_opener'], *facts, facts[-1]['cameo_outro'], facts[-1]['outro_snapback']]
lines = []
for i, part in enumerate(parts):
    benny = i in (0, 12)
    text = part['dialogue']
    if benny:
        assert ('Hamborghini' if i == 0 else 'Hambone') in text
    else:
        assert not any(name in text for name in script['wrong_name_gags_used'])
    lines.append(dict(audio.LINES[2 if benny else 0], id=f'line{i:02}', text=text, seed=31+i))
assert lines[-1]['text'].endswith('before—')
audio.LINES = lines
voices = audio.generate_voices()
frame_samples = audio.SR // 30
chunks = []
beats = []
start = 1
for i, line in enumerate(lines):
    wav = voices[line['id']]['path']
    x, sr = sf.read(wav)
    assert sr == 44100 and x.ndim == 1 and np.isfinite(x).all() and np.max(abs(x)) > .02
    if i == 13:
        x = x[:np.flatnonzero(abs(x) > .004)[-1]+1]
    n = math.ceil(len(x)/frame_samples) + (18 if i in (6,12) else 0 if i == 13 else 3)
    y = np.zeros(n*frame_samples)
    y[:len(x)] = x * (.76 / np.max(abs(x)))
    bark = None
    effects = {2:'bar_rattle',3:'wheel_whirr',4:'squish_thud',5:'nut_crunch',6:'bar_rattle',8:'bar_rattle',9:'bar_rattle',10:'nut_crunch',11:'bar_rattle'}
    def mix(name, offset, gain):
        fx, rate = sf.read(ref / f'audio/sfx/sfx_{name}.wav')
        assert rate == sr
        pos = offset*frame_samples
        if pos < len(y):
            y[pos:pos+len(fx)] += gain*fx[:len(y)-pos]
    if i in effects:
        mix(effects[i], 14, .23)
    if i in (6,12):
        bark = start+n-16
        mix('bark', n-16, .55)
    chunks.append(y)
    count = max(1, round(n/82))
    cuts = [start+round(k*n/count) for k in range(count)]
    beats.append(dict(i=i, start=start, end=start+n-1, cuts=cuts, bark=bark,
                      file=Path(wav).name, **parts[i]))
    start += n
assert start-1 >= 1800
mixdown = np.concatenate(chunks)
sf.write(out/'mix.wav', mixdown/max(1, np.max(abs(mixdown))/.96), sr)
(out/'timeline.json').write_text(json.dumps(beats, indent=2, ensure_ascii=False))
print('Natural cut seconds:', (start-1)/30, 'Opener:', beats[1]['end']/30)
