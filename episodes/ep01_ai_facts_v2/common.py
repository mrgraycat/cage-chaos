"""Shared timeline mapping for the Episode 1 v2 review render."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROOM_TAIL = 84


def load_timeline(work):
    return json.loads((Path(work) / 'timeline.json').read_text())


def clips(timeline):
    result = []
    for b in timeline:
        i, start, end = b['i'], b['start'], b['end']
        n = end - start + 1
        if i in (0, 12):
            result.append(dict(id=f'room_{i:02}', kind='room', beat=b, start=start, end=end, voice=b['file']))
        elif i == 6:
            assert n > ROOM_TAIL + 30
            result.append(dict(id=f'cage_{i:02}', kind='cage', beat=b, start=start, end=end-ROOM_TAIL, voice=b['file']))
            result.append(dict(id=f'room_{i:02}', kind='room', beat=b, start=end-ROOM_TAIL+1, end=end, voice=b['file']))
        else:
            result.append(dict(id=f'cage_{i:02}', kind='cage', beat=b, start=start, end=end, voice=b['file']))
    result.sort(key=lambda c: c['start'])
    for prev, cur in zip(result, result[1:]):
        assert cur['start'] == prev['end'] + 1
    assert result[0]['start'] == 1 and result[-1]['end'] == timeline[-1]['end']
    return result
