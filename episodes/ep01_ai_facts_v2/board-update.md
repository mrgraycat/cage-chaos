[Freemilk] Episode 1 v2 pipeline dry-run update:

- Prepare stage passed in Actions run `52381621527` on `preview/ep01-v2` at commit `e843a55`.
- The audited `natural-dialogue` artifact downloaded cleanly; generated 11 bold fact cards with all 10 citation pills included.
- Natural un-sped timing is 3,589 frames at 30 fps (119.6 seconds), so it is longer than the 68–72 s target as Ben authorized to preserve every line verbatim.
- Planned 15 short Soft Body bake clips and 20 parallel frame-range render workers (~180 frames each).
- Lint passed; bake/render/mux were intentionally skipped in this dry run. The full matrix render has NOT been started and remains gated on the preflight stills/audio audit.
- Preflight Blender stills are still rendering. `main` is untouched.
