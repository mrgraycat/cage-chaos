"""Plan a compact parallel set of visual-audit stills from approved dialogue timing."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import clips, load_timeline

work = Path(sys.argv[1]).resolve()
timeline = load_timeline(work)
assert len(timeline) == 14, f'expected 14 approved dialogue lines, got {len(timeline)}'
total = timeline[-1]['end']
assert round(total / 30, 1) == 119.6, f'unexpected approved dialogue duration: {total / 30:.3f}s'
by_id = {clip['id']: clip for clip in clips(timeline)}
samples = []


def add(clip_id, label, local_frame):
    clip = by_id[clip_id]
    duration = clip['end'] - clip['start'] + 1
    local_frame = max(1, min(duration, int(local_frame)))
    samples.append(dict(clip=clip_id, label=label, local_frame=local_frame,
                       global_frame=clip['start'] + local_frame - 1))


add('room_00', 'opener-wide', 1)
add('room_00', 'opener-wide-late', 6)
add('room_00', 'opener-benny-punch-in', 24)
for i in (*range(1,12), 13):
    add(f'cage_{i:02}', f'line-{i:02}-start', 1)

# The dig-bedding beat starts on LowAngle and cuts to CloseUp on its second camera change.
closeup_clip = by_id['cage_04']
assert closeup_clip['beat']['action'] == 'dig_bedding'
assert len(closeup_clip['beat']['cuts']) > 1
closeup_frame = closeup_clip['beat']['cuts'][1] - closeup_clip['start'] + 1
add('cage_04', 'interior-closeup-open-front', closeup_frame)

room_fact5 = by_id['room_06']
bark = room_fact5['beat']['bark'] - room_fact5['start'] + 1
add('room_06', 'fact-05-wide-chewing', 1)
add('room_06', 'fact-05-mid-chew', bark - 18)
add('room_06', 'fact-05-before-bark', bark - 10)
add('room_06', 'fact-05-after-bark-punch-in', bark + 2)
add('room_06', 'fact-05-barkimedes-front-punch-in', bark + 4)
add('room_12', 'line-12-wide', 1)
add('room_12', 'line-12-wide-late', 7)
add('room_12', 'line-12-benny-punch-in', 24)

clip_ids = list(dict.fromkeys(sample['clip'] for sample in samples))
plan = dict(fps=30, duration_frames=total, duration_seconds=round(total / 30, 3),
            lines=len(timeline), samples=samples, clips=clip_ids)
(work / 'visual-audit-plan.json').write_text(json.dumps(plan, indent=2))
print('matrix=' + json.dumps(dict(clip=clip_ids)))
print('[visual audit plan]', json.dumps(dict(lines=len(timeline), seconds=plan['duration_seconds'],
      clips=clip_ids, samples=len(samples))), flush=True)
