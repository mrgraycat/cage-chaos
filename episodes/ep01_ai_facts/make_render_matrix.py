#!/usr/bin/env python3
"""Emit GitHub Actions matrix lines for Episode 1 render shards."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TL = os.path.join(HERE, "timeline.json")
PER = int(sys.argv[1]) if len(sys.argv) > 1 else 124

with open(TL) as fh:
    total = int(json.load(fh)["total_frames"])
n = math.ceil(total / PER)
items = [{"start": i * PER + 1, "end": min(total, (i + 1) * PER)} for i in range(n)]
lines = [f"matrix={json.dumps({'include': items})}", f"total={total}", f"shards={n}"]
for ln in lines:
    print(ln)
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write(ln + "\n")
