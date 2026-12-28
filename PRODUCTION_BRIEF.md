# Cage Chaos – Locked Production Brief (10-Facts Format)

> **Freemilk: start with [`START_HERE_FREEMILK.md`](START_HERE_FREEMILK.md)**, the single master guide for the Episode 1 v2 remake. If any older line in this brief disagrees with the **Permanent Locked Rules** below, the locked rules win.

## Series Overview
- Vertical short-form videos of **60 seconds or longer (target 68–72 s)** (`9:16`, `1080x1920`, `30 fps`, Blender EEVEE).
- Cute stylized 3D hamster **Hamedes** (owner nicknames: Hamercules, Hamonculus, Hamdaddy, etc.) stays inside his consistent locked cage the entire video.
- Format focus: **"Crazy 10 facts"** videos on viral topics.
- Hamedes delivers every fact himself in the exact locked Butcher voice (`voice/hamedes-butcher-ref.wav` in this repo, an identical copy of Ben's locked Butcher reference clip), accent, cadence, and unsoftened personality.
- Soft Body physics is the main tool for visual chaos and reactions.

## Official Character Reference
- Rig: `rigs/hamedes.blend`
- Locked reference sheets in `previews/`:
  - `hamedes_turnaround.png` (Cute Neutral default)
  - `hamedes_expressions.png` (Cute Neutral, Butcher Glare, Chaotic/Unhinged, Stupid/Blank)
  - `hamedes_softbody_test.png` (SoftBody_Goal weights: coral squishy body 0.28–0.55, blue firm head/face/ears/paws 0.92–0.98)

## Animation Approach for 10-Facts Videos
- Hamedes stays in the cage the entire video.
- Strong hook in the 0–5 s living-room cameo opener (see Permanent Locked Rules).
- Per fact (~5–6 seconds): bold on-screen text appears, Hamedes delivers the line in exact Butcher style, and his body performs one clear soft-body reaction (squash, stretch, flop, jiggle, bounce, slam, etc.) timed to the punch of the fact.
- Never fully resets to stiff — light ongoing soft-body deformation stays alive throughout.
- Camera: fast hard cuts every 2–3.5 s across the 6 cameras plus punch-in zooms (see Non-Stop Cage Chaos below; this replaces the original "camera mostly locked" idea).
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
- **Lived-in cameos:** never leave the cameo cast stiffly standing. Benny and Lorenza sit on the couch, sip coffee or walk; Barkimedes lies down chewing a bone or lounges. Zoom in on Benny while he talks and on Barkimedes when he barks or reacts.
- **Living-room set:** `sets/living_room.blend`.

---

## PERMANENT LOCKED RULES — Ben, Dec 28, 2026 (apply to EVERY 10-fact episode)

These rules are permanent and override any older guidance that conflicts with them. The same rules and checklist are in [`START_HERE_FREEMILK.md`](START_HERE_FREEMILK.md) and `README.md` section 16.

### 1. Length and 10-fact rhythm: 60+ seconds, target 68–72 s
Every 10-fact episode runs **60 seconds or longer (target 68–72 s)** and follows this exact rhythm:

| Beat | What happens |
|---|---|
| **0–5 s: living-room cameo opener** | Zoomed-out living-room shot (cage fully barred on all 4 sides, see 16.4). **Benny calls Hamedes Wrong Name #1**, Hamedes fires back with a cheeky **Butcher snapback**, and lands the **hook**. |
| **Facts 1–4** | Fast **2–3.5 s** hard cuts, **non-stop cage chaos**, a **verified citation** on screen for every fact. |
| **Fact 5: mid-episode roast of Barkimedes** | Barkimedes is **the only one who understands him**. He reacts with **huge shocked eyes + an indignant bark** and **never talks**, while **Benny & Lorenza stay oblivious** and Lorenza stays silent. |
| **Facts 6–9** | More chaos + verified citations, fast 2–3.5 s cuts. |
| **Fact 10 + outro: cliffhanger loop** | Biggest escape attempt where the **latch cracks open**, **Benny calls him Wrong Name #2**, and Hamedes explodes with the overconfident **"when"** cliffhanger CTA (never "if"): *"Follow to see when I finally break out of this godforsaken cage before—"*, **hard-cutting seamlessly back into 0 s** so the video loops. |

### 2. Names
- **Hamedes is the ONLY character who ever gets his own name right.** Hamedes always calls himself **Hamedes** and never calls himself a wrong name.
- **Benny calls Hamedes exactly two different wrong names per episode**: Wrong Name #1 in the opener, Wrong Name #2 in the outro.
- Pick them from `episodes/hamedes_wrong_names.json` and **never repeat a wrong name** within an episode or across episodes. That file records which names each episode used.
- **Episode 1** uses **Wrong Name #1 = Hamborghini** and **Wrong Name #2 = Hambone**. Both are marked reserved.
- **Legacy note:** the all-cast reference clip has an early line, *"Oi! Hamzilla here..."*, where Hamedes calls himself Hamzilla. It was recorded before this rule was locked. Copy the reference clip's animation, lip-sync, cameras and staging, **not** that line. The legacy v1 Episode 1 line *"they call me Hamageddon"* is off-limits for the same reason.

### 3. Lived-in cameos and dynamic zooms
- **No stiff standing around in living-room cameos.** Every time Benny, Lorenza or Barkimedes appears, give them lifelike everyday actions: Benny or Lorenza sitting on the couch, sipping coffee, or walking through the room; Barkimedes lying down chewing a bone or lounging naturally. Lorenza stays quiet and cute.
- **Dynamic cameo zooms:** don't hold one static wide shot through a cameo. Zoom or punch in on **Benny** while he delivers a line, and on **Barkimedes** when he barks or reacts.

### 4. Full 4-sided cage bars on zoomed-out shots
- **Close-up / interior cage shots:** the front bars stay hidden (open front) for an unobstructed view of Hamedes, as in all the existing up-close Hamedes shots.
- **Zoomed-out living-room / cameo shots:** the cage **MUST be fully barred on all 4 sides (front bars visible)** with Hamedes inside, so it never looks like the cage is missing its front.
- **How:** the master cage has an open front by design. `episodes/ref_10s_showcase/render_ref_showcase.py` → `add_front_cage_bars()` adds matching front bars and front rails (`Cage_FrontBars`) in the living-room Pass B only.

### 5. Animation and audio quality
- **Crisp WAV-driven lip-sync** on every speaking line: `scripts/lipsync.py` + the Soft Body-proof `Hamedes_MouthLive` overlay.
- **Soft Body jiggle** stays alive throughout, and Hamedes never stands still. Use **exaggerated cartoony eye/expression pops** (for example huge shocked eyes).
- **Fast 2–3.5 s cuts across the 6 cameras** (`Cam_Wide`, `Cam_Medium`, `Cam_CloseUp`, `Cam_LowAngle`, `Cam_Wheel`, `Cam_Bottle`) plus the living-room cameo camera.
- **Locked Butcher voice** for Hamedes with **zero `atempo`**: never speed up or slow down the voice.
- **Zero background music**: dry voices + punchline SFX only. No subtitles, only the citation pills.
- **Verified real citations** on screen for every fact.
- **File size:** keep final MP4s under ~35–40 MB. GitHub warns above 50 MB and hard-rejects above 100 MB.

---

## Mandatory Pre-Render & Pre-Upload Audit Checklist (Freemilk, every episode)

Run this audit **before rendering** (script/animatic stage) and again **before uploading**. Every box must pass.

**Rhythm (60+ s, target 68–72 s)**
- [ ] Total runtime is **≥ 60 s** (target **68–72 s**); 1080×1920, 30 fps.
- [ ] **0–5 s**: zoomed-out living-room cameo opener; Benny calls **Wrong Name #1**; Hamedes Butcher snapback + hook.
- [ ] **Facts 1–4**: fast 2–3.5 s cuts, non-stop cage chaos, verified citation on each fact.
- [ ] **Fact 5**: mid-episode roast of **Barkimedes**; Barkimedes reacts with huge shocked eyes + an indignant bark and never talks; Benny & Lorenza oblivious; Lorenza silent.
- [ ] **Facts 6–9**: more chaos + verified citations.
- [ ] **Fact 10 + outro**: biggest escape attempt, latch cracks open, Benny calls **Wrong Name #2**, Hamedes's overconfident **"when"** cliffhanger CTA (*"Follow to see when I finally break out of this godforsaken cage before—"*), hard cut seamlessly back to 0 s.

**Names**
- [ ] **Hamedes-only real name:** Hamedes calls himself *Hamedes* and never a wrong name.
- [ ] Exactly **two different** wrong names this episode, both from `episodes/hamedes_wrong_names.json`, and neither used before in this episode or any earlier episode.

**Cameo life and cage bars**
- [ ] **Lived-in cameo cast:** Benny, Lorenza and Barkimedes do lifelike actions (sitting, walking, sipping coffee, Barkimedes lying down chewing a bone) and never stand stiffly.
- [ ] **Dynamic zooms** on Benny while he talks and on Barkimedes when he barks or reacts.
- [ ] Every close-up / interior cage shot: front open, Hamedes unobstructed.
- [ ] Every zoomed-out living-room / cameo shot: cage **fully barred on all 4 sides, front bars visible**, Hamedes inside.

**Animation, audio and citations**
- [ ] Crisp WAV-driven lip-sync (`scripts/lipsync.py` + `Hamedes_MouthLive`) on every speaking line; mouth visibly moves.
- [ ] Soft Body jiggle present and baked; exaggerated cartoony eye/expression pops on reactions.
- [ ] Fast 2–3.5 s cuts across the 6 cameras.
- [ ] Hamedes in the locked Butcher voice; **no `atempo`** anywhere in the audio chain.
- [ ] **Zero background music**; punchline SFX only; no subtitles.
- [ ] Every fact has a **verified real citation** on screen.
- [ ] Final export 1080×1920, 30 fps, H.264/AAC, -16 LUFS, under ~35–40 MB; contact sheet inspected.

**Delivery**
- [ ] **Show Ben the finished video and get his approval before** committing or pushing to GitHub.
- [ ] Commit only scripts, JSON, docs, the preview sheet and the final MP4 in `exports/ready-to-publish/`. Never commit frames, bakes or temp files.

### GitHub Actions Parallel Render & 100 MB Cap Rule (Mandatory)
- **Always split full episode renders across parallel GitHub Actions matrix workers:** Never render a full 60+ second episode (2,000+ frames) on one single CPU runner. Split frame chunks across parallel matrix jobs so nothing stalls or times out, then run a final mux job to assemble the single MP4.
- **Stay well under GitHub's 100 MB single-file cap:** Compress every final H.264 MP4 cleanly to **under 35–40 MB** (GitHub warns at 50 MB and hard-rejects at 100 MB). Never commit raw PNG frames, `.blend` physics caches, or scratch WAVs.
- **Review via GitHub Actions artifact first:** Upload the review MP4 as a GitHub Actions workflow artifact on a preview branch (`preview/...`) so Ben can watch and approve it first — keep `main` untouched and the MP4 out of Git until Ben gives the green light.

