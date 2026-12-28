# Cage Chaos — Production Playbook (for Ben & Freemilk)

> **Freemilk: start with [`START_HERE_FREEMILK.md`](START_HERE_FREEMILK.md).** It is the single master guide for the Episode 1 v2 remake: Git workflow, file map, every locked rule, the reference pipeline, and the mandatory audit checklist. If an older section below disagrees with it, `START_HERE_FREEMILK.md` and the **Permanent Locked Rules** (section 16) win.

Vertical **"Crazy 10 facts"** shorts (**60+ seconds, target 68–72 s**) starring **Hamedes**, a cute stylized 3D hamster who lives in one locked cage and delivers every fact in his locked Butcher-style voice. This repo holds everything needed so both of us make 100% consistent episodes.

Locked brief: [`PRODUCTION_BRIEF.md`](PRODUCTION_BRIEF.md)

---

## 1. What's in the repo

| Path | What it is |
|---|---|
| `rigs/hamedes.blend` | Locked Hamedes character rig (collection `Hamedes`: `Hamedes_Rig` + `Hamedes_Body`) |
| `sets/cage.blend` | Modular collision cage set, lighting, cameras (no hamster) |
| `templates/cage_chaos_master.blend` | **Master template**: Hamedes + cage + lighting + cameras + locked Soft Body, unbaked. Duplicate this per episode. |
| `scripts/build_hamedes.py` | Rebuilds the Hamedes rig from scratch (do not run unless you mean to overwrite the rig) |
| `scripts/hamedes_poses.py` | The 4 locked expressions |
| `scripts/softbody_reactions.py` | Soft Body setup/bake + reusable reaction & prop-interaction library |
| `scripts/build_cage.py` | Rebuilds `sets/cage.blend` |
| `scripts/build_master_template.py` | Rebuilds `templates/cage_chaos_master.blend` from the cage + rig |
| `scripts/render_previews.py` | Renders the cage master preview and the reactions sheet |
| `voice/` | Locked Butcher voice reference, config, and `generate_voice.py` |
| `previews/` | Locked reference sheets + cage previews |
| `rigs/benny.blend`, `rigs/lorenza.blend`, `rigs/barkimedes.blend` | Cameo rigs: Benny (talks occasionally), Lorenza (silent), Barkimedes (barks/reactions only) |
| `sets/living_room.blend` | Living-room set for the zoomed-out cameo shots (collection `living_room`) |
| `scripts/lipsync.py` | WAV-driven lip-sync + blinks + eye/brow pops (section 13.1) |
| `scripts/camera_cuts.py` | The 6 fast-cut cameras (section 13.2) |
| `scripts/build_benny.py`, `scripts/build_lorenza.py`, `scripts/cast_lowpoly_lib.py` | Cameo build scripts + shared low-poly library |
| `voice/benny-ref.wav` | Ben's real voice reference for Benny's short cameo lines |
| `episodes/ep01_ai_facts_script.json` | **Episode 1 v2 script** (68–72 s, all locked rules built in) |
| `episodes/hamedes_wrong_names.json` | 20 wrong names; marks Episode 1's reserved names (Hamborghini, Hambone) |
| `episodes/ref_10s_showcase/` | Working all-cast reference pipeline + `HOW_TO_BUILD_AND_UPLOAD.md` |
| `exports/ready-to-publish/` | Finished MP4s (reference video + legacy v1 Episode 1) |
| `START_HERE_FREEMILK.md` | **Master onboarding + Episode 1 v2 build guide for Freemilk** |
| `episodes/` | One folder per episode (e.g. the legacy v1 folder `episodes/ep01_ai_facts/`) |

---

## 2. Install Blender 4.5 LTS

1. Download **Blender 4.5 LTS** (4.5.18 or newer 4.5.x) from <https://www.blender.org/download/lts/4-5/>.
2. Rendering uses **EEVEE Next** (`BLENDER_EEVEE_NEXT`), which works on Windows, Linux and macOS. No GPU is required, but a GPU is faster.
3. Check the version:
   ```bash
   blender --version
   ```
   On this Linux box Blender lives at `/workspace/tools/blender/blender`.

Locked output spec (already set in the master): **1080×1920**, **30 fps**, EEVEE Next, PNG frames.

Headless render of an episode file:
```bash
blender -b episodes/<episode_folder>/ep01.blend -o //render/frame_#### -F PNG -s 1 -e 1800 -a
```
Headless Python (animation / baking):
```bash
blender -b episodes/<episode_folder>/ep01.blend -P episodes/<episode_folder>/animate.py
```

---

## 3. Start a new episode (always duplicate the master)

Never edit `templates/cage_chaos_master.blend` directly.

```bash
mkdir -p episodes/<episode_folder>
cp templates/cage_chaos_master.blend episodes/<episode_folder>/ep01.blend
```

The master opens at frame 1, cute neutral, Soft Body **unbaked**, frames 1–1800 (60 s at 30 fps; for a 68–72 s episode extend `scene.frame_end` to about 2040–2160), active camera `Cam_Wide` (plus `Cam_Medium`, `Cam_CloseUp`, `Cam_LowAngle`, `Cam_Wheel`, `Cam_Bottle`; see section 13).

Episode structure (**60+ seconds, target 68–72 s**, 10 facts). This is the permanent locked rhythm (full detail in section 16):

| Time | Beat |
|---|---|
| 0–5 s | Zoomed-out living-room cameo (cage fully barred on all 4 sides): Benny calls Hamedes **Wrong Name #1**; Hamedes Butcher snapback + hook |
| Facts 1–4 | Non-stop cage chaos, fast 2–3.5 s cuts, verified citation on every fact |
| Fact 5 | Mid-episode roast of Barkimedes (the only one who understands him): huge shocked eyes + indignant bark; Benny & Lorenza oblivious |
| Facts 6–9 | More chaos + verified citations |
| Fact 10 + outro | Biggest escape attempt, latch cracks open; Benny calls **Wrong Name #2**; overconfident **"when"** cliffhanger CTA, hard cut seamlessly back to 0 s |

---

## 4. Expressions — `scripts/hamedes_poses.py`

Four locked expressions (see `previews/hamedes_expressions.png`):

| Name | Look |
|---|---|
| `neutral` | Cute Neutral (default) |
| `glare` | Butcher Glare |
| `chaotic` | Chaotic / Unhinged |
| `stupid` | Stupid / Blank |

```python
import sys; sys.path.insert(0, "/path/to/cage-chaos/scripts")
import hamedes_poses as P
P.apply_expression("glare")
P.set_mouth("mouth_shock_o")   # mouth_neutral | mouth_deadpan | mouth_open_dumb | mouth_manic_grin | mouth_shock_o
```

For animation, prefer `R.key_expression_hold(name, frame)` from the reaction library: it keys only the face bones and mouth shape keys, so it never wipes body motion.

---

## 5. Reactions & prop interactions — `scripts/softbody_reactions.py`

```python
import sys, bpy
sys.path.insert(0, "/path/to/cage-chaos/scripts")
import softbody_reactions as R

arm, body = R.get_rig(), R.get_body()
R.configure_softbody(body)            # locked settings, unbaked
R.idle_alive_bob(arm, 1, 1800)        # continuous light breathing / weight shift for the whole video
R.key_expression_hold("neutral", 1)

R.squash_slam(arm, body, 150)        # pancake squash + jiggle (shocking fact), impact on frame 150
R.stretch_pop(arm, body, 320)        # upward hop + stretch, chaotic
R.flop_side(arm, body, 480)          # sideways flop onto bedding, stupid
R.jiggle_shake(arm, body, 650)       # rapid shake, Butcher glare
R.bar_slam(arm, body, 820, side="left")

# interactive props
R.run_wheel(arm, bpy.data.objects["Wheel_Spin_Pivot"], 980, 1100)              # steps into the wheel and runs
R.run_wheel(arm, bpy.data.objects["Wheel_Spin_Pivot"], 980, 1100, chaos=True)  # frantic spin-out
R.wheel_chaos(arm, bpy.data.objects["Wheel_Spin_Pivot"], 980, 1100)            # in-place frantic wheel beat
R.drink_water(arm, 1160)             # walks under the sipper, head up, bobbing sips
R.dig_bedding(arm, 1320)             # head-down digging, tufts kicked up
R.eat_from_bowl(arm, 1440)           # walks to the food bowl and munches
R.climb_bars(arm, 1560, side="back") # grabs and climbs the bars ("back" | "left" | "right")
R.open_door_escape(arm, bpy.data.objects["Cage_Door_Pivot"], 1640)  # door opens, climbs, squeezes out

R.bake_softbody(body, 1, 1800)
```

Rules:
- Call `idle_alive_bob` first for the whole timeline, then add reactions. Reactions return to rest, so they chain in any order, and the idle keeps him gently alive between punchlines.
- Reactions key motion bones (`root`, `pelvis`, `belly`, `chest`). Travel to props keys the **rig object** location. Expressions key face bones only.
- Frame numbers are 30 fps scene frames.

---

## 6. Interactive props & pivots

Every prop has a clean pivot/root empty. Animate the pivot, not the mesh.

| Pivot / object | Collection | How to animate | Interaction helper |
|---|---|---|---|
| `Wheel_Spin_Pivot` | `Cage_Wheel` | Rotate **local Y** to spin the running drum. Low floor stand, back-left, open front, real drum depth so Hamedes stands inside on the track. Marker `Wheel_Run_Spot`. | `run_wheel`, `wheel_chaos` |
| `WaterBottle_Root` | `Cage_WaterBottle` | Origin at bottle centre; move/rotate to wobble the bottle. Lowered on the back-right bars so the sipper tip (~z 0.83) is reachable when he stretches up. Marker `Water_Drink_Spot`. | `drink_water` |
| `Bedding_Tufts` | `Cage_Bedding` | Parent of loose clumps `Bedding_Tuft_01` … `Bedding_Tuft_10` and `Bedding_Mound`. Keyframe the children to fly/kick. | `dig_bedding` |
| `Cage_Door_Pivot` | `Cage_Door` | Rotate **local Z**: 0 = closed, **+105° = open outward**. Hinged door in the right side wall, so the front camera view stays clean. Marker `Door_Escape_Spot` outside. | `open_door_escape` |
| `FoodBowl_Root` | `Cage_FoodBowl` | Origin at bowl base, front-right bedding. | `eat_from_bowl` |
| `PropSlot_Center`, `PropSlot_Left`, `PropSlot_Right` | `Cage_PropSlots` | Drop episode props here (parent the prop to the empty). | — |
| `Hamedes_Home` | `Cage_PropSlots` | Hamedes's default spot (origin). | — |

Collections you can toggle per episode: `Cage_Base`, `Cage_Bedding`, `Cage_Bars`, `Cage_Wheel`, `Cage_WaterBottle`, `Cage_Door`, `Cage_FoodBowl`, `Cage_PropSlots`, `Cage_Collision`, `Cage_Lighting`, `Cage_Cameras`, `Hamedes`.

Cameras: `Cage_Camera` (locked main 9:16 framing, upper area kept for bold fact text, Hamedes front and centre in the lower/middle) and `Cage_Camera_Close` (optional punchline push).

---

## 7. Soft Body settings (locked)

Set by `R.configure_softbody()`. Modifier order on `Hamedes_Body`: **Armature → Softbody → Subdivision**.

| Setting | Value |
|---|---|
| Goal | On, vertex group `SoftBody_Goal`, Goal Strength (`goal_default`) **0.55**, Goal Stiffness 0.55 |
| Edges | Stiffness (`pull`/`push`) **0.55**, Damping **1.2**, Bending (`bend`) **0.35**, Plasticity 0 |
| Friction | 0.9 |
| Mass | 0.9 |
| Collision | On, against the hidden low-poly proxies only |
| Self Collision | **Off** (it made bakes ~7× slower; turn on only for a special shot) |
| Solver | Min steps 4, Max steps 100, Error limit 0.1 |

`SoftBody_Goal` weights (see `previews/hamedes_softbody_test.png`):
- Firm (blue): head / face / eyes / lids / brows 0.94–0.95, ears 0.95, front paws 0.94, back feet 0.96
- Squishy (coral): chubby belly / mid-body 0.32–0.44; underside ~0.70; tail 0.60

**Collision:** only the six hidden simple boxes in `Cage_Collision` have Collision enabled (`CageCol_Floor`, `CageCol_Back`, `CageCol_Left`, `CageCol_Right`, `CageCol_Front`, `CageCol_Roof`, thickness 0.02). The detailed bars, bedding, tray, wheel, bottle and door have no collision, which keeps bakes fast. `open_door_escape` switches off `CageCol_Right` so he can pass through the doorway.

For extra chaos, temporarily lower Goal Strength / Edge Stiffness and key them back:
```python
R.set_chaos(body, frame=140, goal=0.35, stiffness=0.4)
R.set_chaos(body, frame=170, goal=0.55, stiffness=0.55)
```

### Baking cleanly
1. Finish all keyframes first.
2. `R.bake_softbody(body, 1, 1800)` frees any old bake, steps forward and bakes. Or in the UI: select `Hamedes_Body` → Physics Properties → Soft Body → Cache → **Bake**.
3. Soft Body only evaluates forward. If you scrub backwards or jump frames on an unbaked sim, you see the undeformed pose. Always bake before rendering.
4. After changing any keyframe or setting, free the bake and bake again (`R.free_bake(body)`).
5. Speed reference on the production box: ~7 s per 30 frames without self collision.
6. Save the episode file with the bake if you want to re-render without re-simulating; keep the master itself unbaked.

---

## 8. Voice — `voice/generate_voice.py`

```
voice/
  hamedes-butcher-ref.wav   locked reference clip (copy of Ben's Butcher reference; never modify)
  voice_config.json         locked settings
  generate_voice.py         Chatterbox TTS generator -> 44.1 kHz mono WAV
  lines_example.json        example input
```

Locked settings: `exaggeration=0.62`, `cfg_weight=0.72`, `temperature=0.65`, seed 21, target median F0 **162–182 Hz**, no pitch shift, **no atempo**, output 44.1 kHz mono 16-bit WAV.

Install (once) in a Python 3.11 environment:
```bash
python3 -m venv .venv
.venv/bin/pip install chatterbox-tts soundfile librosa
```

Write the episode lines to JSON:
```json
{"lines": [
  {"name": "hook", "text": "Oi, listen here. Ten facts, and every one of 'em is proper diabolical."},
  {"name": "fact01", "text": "Fact one, mate. ..."}
]}
```

Generate:
```bash
.venv/bin/python voice/generate_voice.py episodes/<episode_folder>/lines.json --out episodes/<episode_folder>/voice
```
The script prints each line's median F0 and warns if it is outside 162–182 Hz; re-roll that line with a different `seed`.

---

## 9. On-screen text, SFX and final export

- **Bold 10-facts text** in the upper safe area (top ~30% of the frame), one fact at a time, big bold sans-serif with a dark outline. Keep it clear of Hamedes's face.
- **Audio:** dry Butcher voice, **no music**, only light punchline SFX (boing, thud, squeak, wheel whir) timed to reactions.
- Put frames, voice and SFX together and export H.264/AAC at **-16 LUFS**:
```bash
ffmpeg -y -framerate 30 -i episodes/<episode_folder>/render/frame_%04d.png \
  -i episodes/<episode_folder>/audio/mix.wav \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -ar 44100 -shortest -movflags +faststart \
  episodes/<episode_folder>/ep01_final.mp4
```
Check loudness:
```bash
ffmpeg -i episodes/<episode_folder>/ep01_final.mp4 -af loudnorm=I=-16:TP=-1.5:print_format=summary -f null -
```

---

## 10. Hamedes Personality, Accent & Writing Style Guide

- **Who he is:** real name **Hamedes**. His owner calls him ridiculous nicknames like **Hamercules**, **Hamonculus**, **Hamdaddy**.
- **Running gag — wrong names.** Benny calls Hamedes ridiculous "Ham-" nicknames, and Hamedes snaps back with his real name. **Hamedes is the ONLY character who ever gets his own name right**: he always calls himself **Hamedes** and never a wrong name. Benny uses exactly **two different wrong names per episode**, picked from `episodes/hamedes_wrong_names.json` and never repeated (see section 16).
- **Demeanor:** dry, swaggering, blunt, witty, unsoftened **Butcher-style** attitude with a **Cockney-tinged** accent. Signature words: *"mate"*, *"bloody"*, *"proper"*, *"bollocks"*, *"diabolical"*, *"sunshine"*, *"oi"*, *"listen here"*, *"ya"*.
- **Rhythm:** short, punchy **5–6 second** fact deliveries with a sharp comedic bite. Setup, fact, sting.
- **Original character:** inspired by that demeanor and cadence only. Never soften him into a generic cute cartoon hamster, and keep scripts original with **no references to The Boys**.
- **Real facts only:** every fact must be true and traceable to a source. The comedy comes from delivery and reactions, not made-up facts.

Example 10-facts lines (match this rhythm and delivery):

1. *"Oi, listen here, sunshine. Fact one: a day on Venus is longer than a bloody year on Venus. Think about that while ya sit there."*
2. *"Fact four, mate. Wombats poop cubes. Actual cubes. Nature's proper diabolical, innit?"*
3. *"Right, fact seven. Sharks existed before trees. Before. Trees. Let that sink in, ya walnut."*
4. *"Fact ten, and this one's bollocks-level mad: honey found in ancient tombs is still edible. Meanwhile my sunflower seeds go stale by Tuesday."*

---

## 11. Consistency checklist (every episode)

- [ ] Started from a fresh duplicate of `templates/cage_chaos_master.blend`
- [ ] Hamedes matches `previews/hamedes_turnaround.png` and only uses the 4 locked expressions (`previews/hamedes_expressions.png`)
- [ ] Same cage, same `Cage_Lighting`, same `Cage_Camera` framing; upper area left for bold fact text
- [ ] 1080×1920, 30 fps, EEVEE Next
- [ ] Soft Body settings match section 7; baked before rendering; no explosions or clipping through the tray/walls
- [ ] `idle_alive_bob` running so he never goes stiff; one clear reaction on each fact's punch
- [ ] Props animated through their pivots (`Wheel_Spin_Pivot`, `WaterBottle_Root`, `Bedding_Tufts`, `Cage_Door_Pivot`, `FoodBowl_Root`)
- [ ] Every line in the locked Butcher voice (section 8) and written in his style (section 10)
- [ ] Bold fact text, no music, light punchline SFX, final export H.264/AAC at -16 LUFS
- [ ] 60+ seconds (target 68–72 s) following the locked rhythm in section 16, plus every box in the mandatory audit checklist there

---

## 12. Rebuilding assets

```bash
blender -b --factory-startup -P scripts/build_cage.py             # -> sets/cage.blend
blender -b --factory-startup -P scripts/build_master_template.py  # -> templates/cage_chaos_master.blend
blender -b --factory-startup -P scripts/render_previews.py        # -> previews/cage_master_preview.png + panels
python3 scripts/compose_reactions_sheet.py                        # -> previews/cage_reactions_sheet.png
```

---

## Episode 1 Script & Ready-to-Publish Exports

- **Episode 1 v2 script:** `episodes/ep01_ai_facts_script.json` (*10 Crazy Facts About AI Doing Things It Shouldn't*, 68–72 s). Benny uses Wrong Name #1 **Hamborghini** in the opener and Wrong Name #2 **Hambone** in the outro; Hamedes always says his own name correctly.
- **Legacy v1 (do not reuse):** `episodes/ep01_ai_facts/` and `exports/ready-to-publish/ep01_ai_facts_1080x1920_30fps.mp4` (62 s) are the first Episode 1 render Ben reviewed. Its voice lines include Hamedes saying *"they call me Hamageddon"*, which breaks the Hamedes-only-real-name rule. Use it only to see what to improve.
- **Where to drop finished videos:** `exports/ready-to-publish/` — follow `exports/ready-to-publish/README.md` for the exact TikTok / YouTube Shorts FFmpeg encoding command (`1080x1920`, `30 fps`, H.264 `yuv420p`, `-crf 20`, AAC `44100 Hz`, `-16 LUFS`, `-movflags +faststart`, keep each MP4 under ~35–40 MB; GitHub warns above 50 MB and hard-rejects above 100 MB).
- **Strict separation rule:** This repository is 100% standalone. Never mix assets, scripts, voices, or commits with `Frog-Swamp` or `swampbossfrog`.


---

## 13. Non-Stop Cage Chaos upgrade (mandatory for every episode)

Ben's review of Episode 1: the hamster "just stands there and the mouth barely follows when he talks", and the video "needs fast camera angles switches and zooms in to keep it engaging fast paced and should always show citations for every fact". He also wants "more chaos": different ways of trying to escape and failing, running on the wheel and getting tired, needing water, cuts to him eating nuts — fast, engaging, a lot going on while he recites the facts in his cheeky Butcher accent and talks to the watcher.

### 13.1 Lip-sync — `scripts/lipsync.py` (REQUIRED on every speaking line)
```python
import sys; sys.path.insert(0, "/path/to/cage-chaos/scripts")
import lipsync
lipsync.apply_wav_lipsync(body, arm, "episodes/ep01_ai_facts/voice/fact01.wav", start_frame=120, fps=30, intensity=1.0)
# ^ also applies eye/brow accent pops + natural blinks (eyes="auto")
lipsync.apply_eye_reactions(arm, "episodes/ep01_ai_facts/voice/fact01.wav", start_frame=120)  # if you need eyes separately
```
- Reads the WAV (stdlib `wave` + numpy), computes per-frame loudness and spectral brightness, splits speech into syllables, and keys the mouth every frame.
- Every syllable opens the mouth fully: wide `mouth_open_dumb` or round `mouth_shock_o`. Pauses close cleanly to `mouth_deadpan`. Snappy 1-frame transitions, no mushy half-open hovering.
- Head talk-nods on syllable onsets, cheek bounce on loud syllables.
- Eyes: blinks every ~2–4 s, eye/brow accent pops on emphasis peaks, added on top of the locked expression.
- **Mouth shape key fix:** the four mouth keys in the original rig were empty (no vertex movement). They are repaired in `rigs/hamedes.blend` and the master template; `apply_wav_lipsync` repairs them automatically if needed.
- **Soft Body fix:** Soft Body ignores mouth shape-key animation on `Hamedes_Body`. `apply_wav_lipsync` creates `Hamedes_MouthLive`, a copy of the mouth patch that follows the head bone (Armature only, no Soft Body) and is driven by the body mouth keys, and hides the original mouth patch with a Mask modifier. Keep it.
- Order: key expressions and acting first, then run lip-sync per line (it layers nods/eyes on top of the current pose). Bake Soft Body after all keyframes.

### 13.2 Cameras — `scripts/camera_cuts.py` (REQUIRED)
Six cameras in `templates/cage_chaos_master.blend` (see `previews/camera_angles_sheet.png`):

| Camera | Shot |
|---|---|
| `Cam_Wide` | full-cage establishing shot |
| `Cam_Medium` | waist-up energetic talking shot |
| `Cam_CloseUp` | tight face shot for Butcher Glares and punchlines |
| `Cam_LowAngle` | low angle looking slightly up at Hamedes |
| `Cam_Wheel` | three-quarter angle toward the wheel (left) |
| `Cam_Bottle` | three-quarter angle toward the water bottle / food bowl (right) |

```python
import camera_cuts as C
C.cut_to_camera(scene, "Cam_Wide", 1)          # hard cut via timeline camera marker
C.cut_to_camera(scene, "Cam_Medium", 70)
C.punch_zoom(bpy.data.objects["Cam_Medium"], 84, duration=6, zoom_factor=1.22)
C.camera_shake(bpy.data.objects["Cam_CloseUp"], 150, duration=8, strength=0.015)
C.plan_fast_cuts(scene, 1, scene.frame_end)    # automatic cuts every 2-3.5 s
```
Hard-cut to a different angle every **2–3.5 s**, punch-zoom on punchlines, micro-shake on big slams/flops. Keep fact text and citations readable across cuts.

### 13.3 Continuous acting + chaos presets — `scripts/softbody_reactions.py`
```python
R.talk_gestures(arm, 120, 270, energy=1.0)                 # paw waves, weight shifts, ear twitches through the line
R.waddle_to(arm, 275, 295, "wheel")                       # bouncy waddle; spots: center, front, front_rim, left, right, wheel, bottle, bowl, door, back_bars
R.escape_fail_bars(arm, body, 300)                        # climbs bars, loses grip, flops/squishes down
R.escape_fail_door(arm, bpy.data.objects["Cage_Door_Pivot"], 380)  # rattles orange door, bounced backward
R.wheel_sprint_exhausted(arm, bpy.data.objects["Wheel_Spin_Pivot"], 460, 500)  # frantic sprint, flung out exhausted
R.drink_water_desperate(arm, 540, 580)                     # scrambles to bottle, desperate gulps
R.munch_nuts_stuffed(arm, body, 600, 640)                  # food dish, cheeks_stuffed, rapid chomps, glance to camera
```
`dig_bedding` now kicks tufts backward/sideways and clamps them inside the mint tray walls (no more clumps outside the front rim).

Every fact needs a non-stop chaotic action, a camera plan and a citation. Episode 1 mapping lives in `episodes/ep01_ai_facts_script.json` (`action`, `camera_plan`, `citation`, `source_url`, `sfx`).

### 13.4 Citations (REQUIRED)
Show the `citation` string (e.g. `Source: Apollo Research (2024)`) on screen for **every** fact, small but readable, inside the bottom safe area away from TikTok/Shorts UI. Only use real, verified sources.

### 13.5 SFX
Use varied punchline SFX and don't repeat the same squish/boing on consecutive beats. No background music.


## 14. Cage Chaos Universe Cast & Cameos (Benny, Lorenza & Barkimedes)

**Hamedes is always the undisputed star.** Every video revolves around Hamedes delivering his facts with his cheeky Butcher-like accent, chaos in the cage, and talking directly to the viewer. Everyone else is strictly a **background extra / cameo** seen from far-out views outside Hamedes's cage:

- **Benny** (`rigs/benny.blend`, collection `Benny`, armature `Benny_Rig`, build script `scripts/build_benny.py`)
  - Faceted low-poly human owner (broad athletic build, shoulder-length wavy brown hair, full beard, cream rolled-sleeve button-up, gold watch on right wrist, dark slate trousers, white sneakers).
  - Speaks **only occasionally** for short remarks or answering Hamedes, using Ben's real voice (`voice/benny-ref.wav`).
  - Has talking mouth shape keys (`talk_open`, `talk_wide`, `talk_o`, `smile_big`, `smirk`, `deadpan`, `shock`) and cameo reaction presets.
- **Lorenza** (`rigs/lorenza.blend`, collection `Lorenza`, armature `Lorenza_Rig`, build script `scripts/build_lorenza.py`)
  - Faceted low-poly human owner (long voluminous wavy brown hair, dark-brown sleeveless romper, tan heeled ankle boots).
  - **Stays quiet** — never speaks, just chills in the background looking cute and reacting visually.
- **Barkimedes** (`rigs/barkimedes.blend`, collection `barkimedes`, armature `barkimedes_rig`)
  - Their little French Bulldog (approved white-snout heterochromia 3D rig — keep untouched).
  - **Cannot talk in the Cage Chaos universe** — only makes occasional barks (SFX) and cute/shocked face reactions in background cameos.
- **Far-Out Cameo Staging**: For wide/far-away shots showing Benny, Lorenza, or Barkimedes reacting outside the cage, place Hamedes's cage on a cute stand inside the house/living-room background rather than overcrowding the cage close-ups.
- **Lived-in cameos (mandatory):** never leave Benny, Lorenza or Barkimedes stiffly standing. Benny and Lorenza sit on the couch, sip coffee or walk through the room; Barkimedes lies down chewing a bone or lounges. Use dynamic zoom-ins on Benny while he talks and on Barkimedes when he barks or reacts.
- **Front bars (mandatory):** every zoomed-out living-room shot shows the cage fully barred on all 4 sides with the front bars visible; close-ups keep the open front.
- **Living-room set:** `sets/living_room.blend` (collection `living_room`).
- **Previews**: `previews/benny_lorenza_turnaround.png` and `previews/cage_chaos_cast_lineup.png`.

---

## 15. All-Cast Reference Showcase & Easy Workflow Guide

- **Reference Showcase Video**: [`exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4`](exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4) (gold-standard target showing Hamedes lip-sync, Soft Body chaos, fast camera cuts, verified citation pill, and the 4-character living-room cameo).
- **Step-by-Step Build & GitHub Upload Guide**: [`episodes/ref_10s_showcase/HOW_TO_BUILD_AND_UPLOAD.md`](episodes/ref_10s_showcase/HOW_TO_BUILD_AND_UPLOAD.md) — exact copy-paste workflow for clean renders and effortless GitHub uploads.

---

## 16. Permanent Locked Episode Rules + Mandatory Audit (Ben, Dec 28, 2026)

These rules are permanent and override any older guidance that conflicts with them. The same rules and checklist are in [`START_HERE_FREEMILK.md`](START_HERE_FREEMILK.md) and `PRODUCTION_BRIEF.md`.

### 16.1 Length and 10-fact rhythm: 60+ seconds, target 68–72 s
Every 10-fact episode runs **60 seconds or longer (target 68–72 s)** and follows this exact rhythm:

| Beat | What happens |
|---|---|
| **0–5 s: living-room cameo opener** | Zoomed-out living-room shot (cage fully barred on all 4 sides, see 16.4). **Benny calls Hamedes Wrong Name #1**, Hamedes fires back with a cheeky **Butcher snapback**, and lands the **hook**. |
| **Facts 1–4** | Fast **2–3.5 s** hard cuts, **non-stop cage chaos**, a **verified citation** on screen for every fact. |
| **Fact 5: mid-episode roast of Barkimedes** | Barkimedes is **the only one who understands him**. He reacts with **huge shocked eyes + an indignant bark** and **never talks**, while **Benny & Lorenza stay oblivious** and Lorenza stays silent. |
| **Facts 6–9** | More chaos + verified citations, fast 2–3.5 s cuts. |
| **Fact 10 + outro: cliffhanger loop** | Biggest escape attempt where the **latch cracks open**, **Benny calls him Wrong Name #2**, and Hamedes explodes with the overconfident **"when"** cliffhanger CTA (never "if"): *"Follow to see when I finally break out of this godforsaken cage before—"*, **hard-cutting seamlessly back into 0 s** so the video loops. |

### 16.2 Names
- **Hamedes is the ONLY character who ever gets his own name right.** Hamedes always calls himself **Hamedes** and never calls himself a wrong name.
- **Benny calls Hamedes exactly two different wrong names per episode**: Wrong Name #1 in the opener, Wrong Name #2 in the outro.
- Pick them from `episodes/hamedes_wrong_names.json` and **never repeat a wrong name** within an episode or across episodes. That file records which names each episode used.
- **Episode 1** uses **Wrong Name #1 = Hamborghini** and **Wrong Name #2 = Hambone**. Both are marked reserved.
- **Legacy note:** the all-cast reference clip has an early line, *"Oi! Hamzilla here..."*, where Hamedes calls himself Hamzilla. It was recorded before this rule was locked. Copy the reference clip's animation, lip-sync, cameras and staging, **not** that line. The legacy v1 Episode 1 line *"they call me Hamageddon"* is off-limits for the same reason.

### 16.3 Lived-in cameos and dynamic zooms
- **No stiff standing around in living-room cameos.** Every time Benny, Lorenza or Barkimedes appears, give them lifelike everyday actions: Benny or Lorenza sitting on the couch, sipping coffee, or walking through the room; Barkimedes lying down chewing a bone or lounging naturally. Lorenza stays quiet and cute.
- **Dynamic cameo zooms:** don't hold one static wide shot through a cameo. Zoom or punch in on **Benny** while he delivers a line, and on **Barkimedes** when he barks or reacts.

### 16.4 Full 4-sided cage bars on zoomed-out shots
- **Close-up / interior cage shots:** the front bars stay hidden (open front) for an unobstructed view of Hamedes, as in all the existing up-close Hamedes shots.
- **Zoomed-out living-room / cameo shots:** the cage **MUST be fully barred on all 4 sides (front bars visible)** with Hamedes inside, so it never looks like the cage is missing its front.
- **How:** the master cage has an open front by design. `episodes/ref_10s_showcase/render_ref_showcase.py` → `add_front_cage_bars()` adds matching front bars and front rails (`Cage_FrontBars`) in the living-room Pass B only.

### 16.5 Animation and audio quality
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
