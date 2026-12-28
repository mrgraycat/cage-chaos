"""Split the natural-timed render into balanced contiguous GitHub Actions shards."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_timeline
work = Path(sys.argv[1]).resolve()
total = load_timeline(work)[-1]['end']
shards = min(20, max(1, (total + 99)//100))
q, r = divmod(total, shards)
chunks = []
a = 1
for k in range(shards):
    b = a + q - 1 + (1 if k < r else 0)
    chunks.append(dict(shard=k, first=a, last=b))
    a = b + 1
assert a - 1 == total and all(1 <= c['first'] <= c['last'] <= total for c in chunks)
(work/'matrix.json').write_text(json.dumps(chunks, indent=2))
print('matrix=' + json.dumps(chunks))
print(f'[matrix] {total} frames in {len(chunks)} shards', file=sys.stderr)
