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

---

## PERMANENT LOCKED RULES — Ben, Dec 28, 2026 (apply to EVERY 10-fact episode)

These rules are permanent and override any older guidance that conflicts with them.

### 1. Permanent 60+ second (68–72 s) 10-fact episode rhythm
Every 10-fact episode runs **60 seconds or longer (target 68–72 s)** and follows this exact rhythm:

| Beat | What happens |
|---|---|
| **0–5 s — Living-room cameo opener** | Zoomed-out living-room shot (cage fully barred, see rule 3). **Benny calls Hamedes Wrong Name #1**, Hamedes fires back with a cheeky **Butcher snapback**, and lands the **hook**. |
| **Facts 1–4** | Fast **2–3.5 s** hard cuts, **non-stop cage chaos**, a **verified citation** on screen for every fact. |
| **Fact 5 — Mid-episode roast of Barkimedes** | Barkimedes is **the only one who understands him**: Barkimedes reacts with **huge shocked eyes + an indignant bark**, while **Benny & Lorenza stay oblivious**. |
| **Facts 6–9** | More chaos + verified citations, fast 2–3.5 s cuts. |
| **Fact 10 + Outro — Cliffhanger loop** | Big escape attempt where the **latch cracks open**, **Benny calls him Wrong Name #2**, and Hamedes explodes with the overconfident **"when"** cliffhanger CTA: *"Follow to see when I finally break out of this godforsaken cage before—"*, **hard-cutting seamlessly back into 0 s** so the video loops. |

### 2. Two unique, never-repeated wrong names per episode
- Benny calls Hamedes **exactly two different wrong names** per episode (Wrong Name #1 in the opener, Wrong Name #2 in the outro).
- Draw them from `episodes/hamedes_wrong_names.json` and **never repeat a wrong name** within an episode or across episodes. Record which names each episode used so later episodes don't reuse them.
- Only Hamedes knows his real name; he always snaps back in the Butcher voice.

### 3. Full 4-sided cage bars on zoomed-out shots
- **Close-up / interior cage shots**: the front bars stay hidden (open front) for an unobstructed view of Hamedes — same as all the existing up-close Hamedes shots.
- **Zoomed-out living-room / cameo shots**: the cage **MUST keep all 4 sides fully barred up (front bars visible)** with Hamedes inside, so it never looks like the cage is missing its front.
- Implementation: the master cage has an open front by design; `render_ref_showcase.py` → `add_front_cage_bars()` adds matching front bars + front rails (`Cage_FrontBars`) in Pass B only.

### 4. Animation & audio quality
- **Crisp WAV-driven lip-sync** on every speaking line: `scripts/lipsync.py` + the Soft Body-proof `Hamedes_MouthLive` overlay.
- **Soft Body jiggle** alive throughout; **exaggerated cartoony eye/expression pops** (e.g. huge shocked eyes).
- **Fast 2–3.5 s cuts across the 6 cameras** (`Cam_Wide`, `Cam_Medium`, `Cam_CloseUp`, `Cam_LowAngle`, `Cam_Wheel`, `Cam_Bottle`) plus the living-room cameo camera.
- **Locked Butcher voice** for Hamedes with **zero `atempo`** (never speed up or slow down the voice).
- **Zero background music** — dry voices + punchline SFX only. No subtitles; only the citation pills.
- **Verified real citations** on screen for every fact.

---

## Mandatory Pre-Render & Pre-Upload Audit Checklist (Freemilk — every episode)

Run this audit **before rendering** (script/animatic stage) and again **before uploading**. Every box must pass.

**Rhythm (60+ s, 68–72 s)**
- [ ] Total runtime is **≥ 60 s** (target **68–72 s**).
- [ ] **0–5 s**: zoomed-out living-room cameo opener; Benny calls **Wrong Name #1**; Hamedes Butcher snapback + hook.
- [ ] **Facts 1–4**: fast 2–3.5 s cuts, non-stop cage chaos, verified citation on each fact.
- [ ] **Fact 5**: mid-episode roast of **Barkimedes**; Barkimedes = huge shocked eyes + indignant bark; Benny & Lorenza oblivious.
- [ ] **Facts 6–9**: more chaos + verified citations.
- [ ] **Fact 10 + Outro**: big escape attempt, latch cracks open, Benny calls **Wrong Name #2**, Hamedes's overconfident **"when"** cliffhanger CTA (*"Follow to see when I finally break out of this godforsaken cage before—"*), hard cut seamlessly back to 0 s.

**Wrong names**
- [ ] Exactly **two different** wrong names this episode, both from `episodes/hamedes_wrong_names.json`.
- [ ] Neither name was used before in this episode or in any earlier episode.

**Cage bars**
- [ ] Every close-up / interior cage shot: front open, Hamedes unobstructed.
- [ ] Every zoomed-out living-room / cameo shot: cage **fully barred on all 4 sides, front bars visible**, Hamedes inside.

**Animation & audio quality**
- [ ] Crisp WAV-driven lip-sync (`scripts/lipsync.py` + `Hamedes_MouthLive`) on every speaking line; mouth visibly moves.
- [ ] Soft Body jiggle present; exaggerated cartoony eye/expression pops on reactions.
- [ ] Fast 2–3.5 s cuts across the 6 cameras.
- [ ] Hamedes in the locked Butcher voice; **no `atempo`** anywhere in the audio chain.
- [ ] **Zero BGM**; punchline SFX only; no subtitles.
- [ ] Every fact has a **verified real citation** on screen.
- [ ] Final export 1080×1920, 30 fps, H.264/AAC; 6-frame contact sheet inspected.
- [ ] Show Ben the finished video **before** committing/pushing to GitHub.

### Cameo Life, Natural Actions & Dynamic Cameo Zooms (Mandatory)
- **Hamedes is the ONLY one who ever gets his own name right:** Hamedes ALWAYS calls himself **Hamedes** and never calls himself a wrong name (the early reference clip had a legacy "Hamzilla" line from before this lore was locked — never do that in real episodes).
- **No stiff standing around in living-room cameos:** Every time Benny, Lorenza, or Barkimedes appears, give them lifelike everyday actions — e.g., Benny or Lorenza walking through the room, sitting on the couch, or sipping coffee, and Barkimedes lying down chewing a bone or lounging naturally.
- **Dynamic cameo camera zooms:** Don't stay glued to one static wide shot during cameos — punch in/zoom onto **Benny** when he delivers a line, and zoom onto **Barkimedes** when he barks or reacts (especially when he's the only one who understands Hamedes's roasts).
- [ ] **Hamedes-only real name:** Hamedes calls himself *Hamedes* (never a wrong name); only Benny/humans get it wrong (two different never-repeated wrong names per episode).
- [ ] **Lived-in cameo cast & dynamic zooms:** Benny, Lorenza, and Barkimedes are doing lifelike actions (sitting, walking, sipping coffee, Barkimedes lying down chewing a bone — never stiffly standing), with camera zoom-ins on Benny when talking and Barkimedes when barking/reacting.
