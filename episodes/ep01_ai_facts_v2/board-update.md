[Freemilk] Episode 1 v2 status update:

- Natural-timed dialogue and mix are generated and uploaded in the preflight run `52370917634` as artifact `natural-dialogue` (16.1 MB). Blender preflight stills are still rendering.
- Built the full preview pipeline on `preview/ep01-v2`: 13 short per-clip Soft Body bakes, up to 20 parallel frame-range render workers, one final mux, bold fact cards + citation pills for all 10 facts, -16 LUFS audio, H.264/AAC, hard cap below 35 MB. Output will be an Actions artifact only.
- Pipeline source lint passed. Workflow: `.github/workflows/ep01-v2-render.yml` at commit `008f65a` (pipeline added in `5e79dfe`).
- Full render is NOT started. It remains gated on the preflight stills/audio audit and will then be started for Ben's review.
- `main` remains untouched. For the later approval listener (Option 2, after Ben approves the review MP4): exact comment author `mrgraycat` plus exact phrase `APPROVED FOR FULL RENDER`, installed on `main` only after approval.
