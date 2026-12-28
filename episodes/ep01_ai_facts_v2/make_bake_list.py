"""Emit the per-clip bake matrix and the manifest used by render workers."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import clips, load_timeline
work = Path(sys.argv[1]).resolve()
cs = clips(load_timeline(work))
manifest = dict(fps=30, total_frames=cs[-1]['end'],
                clips=[dict(id=c['id'], kind=c['kind'], start=c['start'], end=c['end'], blend=c['id']+'.blend') for c in cs])
(work/'manifest.json').write_text(json.dumps(manifest, indent=2))
print('matrix=' + json.dumps([dict(clip=c['id']) for c in cs]))
print(f'[bake matrix] {len(cs)} short clips', file=sys.stderr)
