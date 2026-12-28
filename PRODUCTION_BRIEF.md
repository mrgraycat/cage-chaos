# Cage Chaos – Locked Production Brief (10-Facts Format)

## Series Overview
- Vertical short-form videos around ~60 seconds (`9:16`, `1080x1920`, `30 fps`, Blender EEVEE).
- Cute stylized 3D hamster **Hamedes** (owner nicknames: Hamercules, Hamonculus, Hamdaddy, etc.) stays inside his consistent locked cage the entire video.
- Format focus: **"Crazy 10 facts"** videos on viral topics.
- Hamedes delivers every fact himself in the exact locked Butcher voice (`/workspace/barkimedes-voice/ben-barkimedes-ref-clip.wav`), accent, cadence, and unsoftened personality.
- Soft Body physics is the main tool for visual chaos and reactions.

## Official Character Reference
- Rig: `/workspace/cage-chaos/rigs/hamedes.blend`
- Locked reference sheets in `/workspace/cage-chaos/previews/`:
  - `hamedes_turnaround.png` (Cute Neutral default)
  - `hamedes_expressions.png` (Cute Neutral, Butcher Glare, Chaotic/Unhinged, Stupid/Blank)
  - `hamedes_softbody_test.png` (SoftBody_Goal weights: coral squishy body 0.28–0.55, blue firm head/face/ears/paws 0.92–0.98)

## Animation Approach for 10-Facts Videos
- Hamedes stays in the cage the entire video.
- Strong visual/verbal hook in the first 3 seconds.
- Per fact (~5–6 seconds): bold on-screen text appears, Hamedes delivers the line in exact Butcher style, and his body performs one clear soft-body reaction (squash, stretch, flop, jiggle, bounce, slam, etc.) timed to the punch of the fact.
- Never fully resets to stiff — light ongoing soft-body deformation stays alive throughout.
- Camera mostly locked or one simple push.
- Use the 4 locked expressions + a reusable library of soft-body reactions across videos.

## Soft Body Physics Starting Point
- Goal Strength: `0.5–0.7` with `SoftBody_Goal` vertex group (firm head/face/ears/paws `0.92–0.98`, squishy body `0.28–0.55`)
- Edges: Stiffness `0.5–0.7`, Damping `1.0–1.5`, Bending `0.2–0.4`
- Friction: `0.7–1.2`, Mass: `0.8–1.5`
- Collision and Self Collision enabled; bake simulations.

## Viral Topics That Fit
- AI doing things it shouldn't
- Black holes and extreme space
- Animals that break the rules
- Your brain is lying to you
- Scale that doesn't make sense
- Things that sound fake but are real

## Production Pipeline
- Build locked modular cage + bright even lighting + Hamedes + Soft Body settings into a Master `.blend` template and duplicate per episode.


## Non-Stop Cage Chaos — Mandatory Quality Bar (Ben, Dec 28, 2026)
Episode 1 review: Hamedes "just stands there and the mouth barely follows when he talks". These rules override any older "camera mostly locked" guidance.

1. **Real WAV-driven lip-sync on every speaking line** — `scripts/lipsync.py` → `apply_wav_lipsync(body, arm, wav_path, start_frame, fps=30, intensity=1.0)`. The mouth opens on every syllable (wide `mouth_open_dumb` or round `mouth_shock_o`), closes cleanly to `mouth_deadpan` in pauses, with head talk-nods and cheek bounce. It also runs automatic eye/brow accent pops on vocal emphasis and natural blinks (`apply_eye_reactions`).
   - The original mouth shape keys were empty; they are repaired in `rigs/hamedes.blend` and `templates/cage_chaos_master.blend` (auto-repair also runs inside `apply_wav_lipsync`).
   - Soft Body ignores mouth shape-key changes on `Hamedes_Body`, so `apply_wav_lipsync` automatically adds the Soft Body-proof mouth overlay `Hamedes_MouthLive` (driven by the body mouth keys) and hides the original mouth patch. Do not delete it.
2. **Continuous lively acting — never stand still.** `talk_gestures(arm, start, end)` on every line (paw waves, weight shifts, ear twitches), `waddle_to(arm, start, end, spot)` between cage spots, plus prop play.
3. **Non-Stop Cage Chaos actions while he recites the facts**: different escape attempts that fail miserably, wheel sprints that end exhausted, desperate water-bottle gulps, nut munching with stuffed cheeks, digging, bar climbing — lots going on, fast and funny, while he talks to the viewer in the cheeky Butcher accent.
   Presets: `escape_fail_bars`, `escape_fail_door`, `wheel_sprint_exhausted`, `drink_water_desperate`, `munch_nuts_stuffed` (plus `dig_bedding`, `climb_bars`, `run_wheel`, `drink_water`, `eat_from_bowl`).
4. **Fast camera angle switches every 2–3.5 s + punch-in zooms** — `scripts/camera_cuts.py`: `cut_to_camera`, `punch_zoom`, `camera_shake`, `plan_fast_cuts`. Six cameras in the master: `Cam_Wide`, `Cam_Medium`, `Cam_CloseUp`, `Cam_LowAngle`, `Cam_Wheel`, `Cam_Bottle` (see `previews/camera_angles_sheet.png`).
5. **Verified on-screen citation for every single fact** — small readable `Source: ...` label (bottom safe area) for each fact, from a real paper/report. Episode 1 citations are in `episodes/ep01_ai_facts_script.json` (`citation`, `source_url`).
6. **Varied punchline SFX** — rotate different sounds (thud, squish, boing, squeak, rustle, sip, crunch, door rattle...); never loop one squish/boing on every beat. Still no background music.
7. Mouth, eyes/brows, body acting and Soft Body jiggle must work together as one lively performance.


## Universe Cast & Cameos (Locked 2026-12-28)
- **Star**: Hamedes — every video revolves around him, his facts, his cheeky Butcher accent, and non-stop cage chaos.
- **Cameos (far-out background shots only, cage on a cute stand in the house)**:
  - **Benny** (`rigs/benny.blend`, voice `voice/benny-ref.wav`): occasional short remarks or replies to Hamedes.
  - **Lorenza** (`rigs/lorenza.blend`): quiet, just chilling and being cute.
  - **Barkimedes** (`rigs/barkimedes.blend`): cannot talk in this universe; barks and face reactions only.
