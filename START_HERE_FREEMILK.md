# START HERE, FREEMILK: Cage Chaos Master Guide (Episode 1 v2)

Welcome, Freemilk! **Read this one file top to bottom before you start.** It pulls together everything Ben locked for Cage Chaos, so you don't have to hunt across several files. The other docs are still there for deeper detail, and this guide links to each one where it matters.

> **Golden rule:** when anything in an older section of `README.md` or `PRODUCTION_BRIEF.md` disagrees with this guide, **this guide and the "Permanent Locked Rules" win.**

---

## 0. Your job

Remake **Cage Chaos Episode 1 v2**: *"10 Crazy Facts About AI Doing Things It Shouldn't"*.
- The old v1 (`exports/ready-to-publish/ep01_ai_facts_1080x1920_30fps.mp4`, 62 s) is the version Ben reviewed. Its problems: Hamedes "just stands there", the mouth barely moves, not enough camera cuts, and no citations. **Do not reuse v1's voice lines.** In v1 Hamedes says *"they call me Hamageddon"*, which breaks the rule that only Hamedes gets his own name right.
- Your script is **`episodes/ep01_ai_facts_script.json`** (v2, 68–72 s, all rules built in).
- Your visual/technical quality target is the all-cast reference video **`exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4`** (18.1 s). Copy its pipeline from `episodes/ref_10s_showcase/`.

---

## 1. Get the latest repo (clean Git workflow)

```bash
# First time only:
git clone https://github.com/mrgraycat/cage-chaos.git
cd cage-chaos

# If you already have it:
cd cage-chaos
git checkout main
git pull --rebase origin main
git status          # should say "nothing to commit, working tree clean" (or list only your own new work)
```

**Pushing your finished work (ONLY after Ben has watched and approved the video):**
```bash
git pull --rebase origin main
git add START_HERE_FREEMILK.md episodes/<your episode files> previews/<your_sheet>.png exports/ready-to-publish/<your_final>.mp4
git commit -m "Add Cage Chaos Episode 1 v2 final export"
git push origin main
```

**If GitHub rejects the push** (`! [rejected] ... fetch first` / `non-fast-forward`), someone pushed before you. Fix it like this:
```bash
git pull --rebase origin main
git push origin main
```

**Never commit scratch files:** no PNG frame sequences, no baked `.blend` caches, no `__pycache__`, no temp audio. Render frames into a folder **outside** the repo (for example `/workspace/cc_ep01v2_frames/`). Only commit scripts, JSON, docs, small preview sheets, and the final MP4 in `exports/ready-to-publish/`.

**File size:** GitHub warns above **50 MB** and hard-rejects files above **100 MB**. Keep each final MP4 **under ~35–40 MB** (the 30.9 MB reference video is fine). If a file is too big, raise `-crf` a little (for example 20 → 22). Never shrink it by speeding up audio.

---

## 2. Map of every file you need

| Path | What it is |
|---|---|
| `START_HERE_FREEMILK.md` | **This guide. Start here.** |
| `README.md` | Full production playbook: Blender setup, expressions, props, Soft Body settings, lip-sync, cameras. |
| `PRODUCTION_BRIEF.md` | Series bible and the permanent locked rules. |
| `episodes/ep01_ai_facts_script.json` | **Episode 1 v2 script**: every beat, line, action, camera plan, citation, source URL, cameo staging and SFX. |
| `episodes/hamedes_wrong_names.json` | The 20 wrong names. It marks Episode 1's two names (**Hamborghini**, **Hambone**) as reserved and lists the 18 still available. |
| `rigs/hamedes.blend` | Locked Hamedes rig (mouth shape keys already repaired). |
| `rigs/benny.blend` | Benny rig (talking mouth shape keys). |
| `rigs/lorenza.blend` | Lorenza rig (silent). |
| `rigs/barkimedes.blend` | Barkimedes the French Bulldog (white snout, heterochromia). Keep untouched; he never talks. |
| `templates/cage_chaos_master.blend` | Master template: Hamedes + cage + lights + 6 cameras + Soft Body, unbaked. **Duplicate it per episode and never edit it directly.** It ends at frame 1800 (60 s), so extend `scene.frame_end` to about 2040–2160 for 68–72 s. |
| `sets/cage.blend` | Cage set on its own. |
| `sets/living_room.blend` | Living-room set for the zoomed-out cameo shots (collection `living_room`). |
| `scripts/lipsync.py` | WAV-driven lip-sync + blinks + eye/brow pops (`apply_wav_lipsync`, creates `Hamedes_MouthLive`). |
| `scripts/camera_cuts.py` | 6 cameras + `cut_to_camera`, `punch_zoom`, `camera_shake`, `plan_fast_cuts`. |
| `scripts/softbody_reactions.py` | Soft Body setup/bake + acting and chaos presets (`talk_gestures`, `waddle_to`, `escape_fail_bars`, `escape_fail_door`, `wheel_sprint_exhausted`, `drink_water_desperate`, `munch_nuts_stuffed`, `dig_bedding`, `climb_bars`...). |
| `scripts/hamedes_poses.py` | The 4 locked expressions. |
| `scripts/build_benny.py`, `scripts/build_lorenza.py`, `scripts/cast_lowpoly_lib.py` | Cameo build scripts and their shared low-poly library. Don't rebuild unless Ben asks. |
| `voice/hamedes-butcher-ref.wav` | **Locked Butcher voice reference for Hamedes.** Never modify. |
| `voice/benny-ref.wav` | Ben's real voice, for Benny's short cameo lines. |
| `voice/generate_voice.py`, `voice/voice_config.json` | Chatterbox voice generator and locked settings. |
| `episodes/ref_10s_showcase/` | **Working reference pipeline:** `make_audio.py`, `render_ref_showcase.py` (includes `add_front_cage_bars()`), `compose_final.py`, `timeline.json`, generated `audio/`, and `HOW_TO_BUILD_AND_UPLOAD.md`. |
| `exports/ready-to-publish/` | Where finished MP4s go. `README.md` there has the encode spec. |
| `exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4` | All-cast reference video (quality target). |
| `previews/` | Reference sheets: turnarounds, expressions, camera angles, cast lineup, `ref_10s_showcase_sheet.png`. |
| `episodes/ep01_ai_facts/` | **Legacy v1 pipeline and voice lines. Reference only. Do not reuse its lines** (it has the "Hamageddon" line). |

---

## 3. Locked rules and lore (every 10-fact episode)

### 3.1 Length and rhythm: 60+ seconds, target 68–72 s
| Beat | What happens |
|---|---|
| **0–5 s: living-room cameo opener** | Zoomed-out living-room shot (cage fully barred on all 4 sides). **Benny calls Hamedes Wrong Name #1.** Hamedes snaps back in his Butcher voice and lands the **hook**. |
| **Facts 1–4** | Non-stop cage chaos, fast **2–3.5 s** hard cuts, a **verified citation pill** on screen for every fact. |
| **Fact 5: mid-episode cameo** | Hamedes roasts **Barkimedes**. Barkimedes is the **only** one who understands him and reacts with **huge shocked eyes + an indignant bark**. He **never talks**. **Benny and Lorenza stay totally oblivious.** |
| **Facts 6–9** | More chaos and verified citations, fast 2–3.5 s cuts. |
| **Fact 10 + loop outro** | Hamedes's biggest escape attempt: the **cage latch cracks open**. **Benny calls him Wrong Name #2.** Hamedes explodes with the overconfident **"when"** cliffhanger: *"Follow to see when I finally break out of this godforsaken cage before—"*, which **hard-cuts seamlessly back into 0 s**. |

### 3.2 Names
- **Hamedes is the ONLY character who ever gets his own name right.** He always calls himself **Hamedes**, never a wrong name.
- **Benny uses exactly two DIFFERENT wrong names per episode:** Wrong Name #1 in the opener and Wrong Name #2 in the outro. Never repeat a name within an episode or across episodes.
- Episode 1 uses **Wrong Name #1 = Hamborghini** and **Wrong Name #2 = Hambone**. Both are marked reserved in `episodes/hamedes_wrong_names.json`. Future episodes pick from `available_for_future_episodes` and must not use the `retired_classics_do_not_use` names.
- **Legacy note:** the reference clip has an early line, *"Oi! Hamzilla here..."*, where Hamedes calls himself Hamzilla. That was recorded before this rule was locked. **Never copy it.** Use the reference clip for animation, lip-sync, cameras and staging only, not for dialogue.

### 3.3 Cast
- **Hamedes** is the star (about 90% of screen time) and stays in his cage the whole video.
- **Benny** (`voice/benny-ref.wav`) makes occasional short remarks.
- **Lorenza** stays **quiet** and cute. She never speaks.
- **Barkimedes** **cannot talk**. He only barks (SFX) and makes face reactions.
- Barkimedes is the only one in the house who understands Hamedes. Benny and Lorenza think Hamedes is just squeaking.

### 3.4 Lived-in cameos and dynamic zooms
- **Never leave the cameo cast stiffly standing.** In every shot they appear in, give them lifelike actions: Benny and Lorenza sitting on the couch, sipping coffee, or walking through the room; Barkimedes lying down chewing a bone or lounging.
- **Dynamic zoom-ins:** zoom or punch in on **Benny while he talks**, and on **Barkimedes when he barks or reacts**. Don't hold one static wide shot through a cameo.
- The Episode 1 script already writes these into the opener, Fact 5 and outro (`benny_action`, `lorenza_action`, `barkimedes_action`, `camera_zoom`, and `dynamic_zoom` in `camera_plan`).

### 3.5 Cage bars
- **Close-up / interior cage shots:** the front stays open so Hamedes is unobstructed.
- **Every zoomed-out living-room / cameo shot:** the cage must be **fully barred on all 4 sides, with the front bars visible** and Hamedes inside, so it never looks like the cage is missing its front. Use `add_front_cage_bars()` from `episodes/ref_10s_showcase/render_ref_showcase.py`, which adds `Cage_FrontBars`.

### 3.6 Animation quality
- **Crisp WAV lip-sync on every Hamedes line:** `scripts/lipsync.py` → `apply_wav_lipsync(body, arm, wav_path, start_frame, fps=30)`. It drives the mouth from the real WAV, adds automatic blinks and eye/brow pops, and creates the Soft Body-proof `Hamedes_MouthLive` overlay. Never delete that overlay. Animate Benny's mouth shape keys on his lines.
- **Never stand still:** `talk_gestures` on every line, `waddle_to` between spots, plus a chaos action per fact.
- **Soft Body jiggle** stays alive throughout. **Bake Soft Body after all keyframes and before rendering.**
- **Fast cuts every 2–3.5 s** across the 6 cameras: `Cam_Wide`, `Cam_Medium`, `Cam_CloseUp`, `Cam_LowAngle`, `Cam_Wheel`, `Cam_Bottle`, plus the living-room cameo camera `Cam_LivingRoom_Cameo`, which the reference script creates in Pass B.
- **Call order in Blender:** (1) body acting and chaos presets, (2) WAV lip-sync and eye reactions, (3) camera cuts, (4) bake Soft Body **last**.

### 3.7 Audio and text
- Hamedes uses the locked Butcher voice (`voice/hamedes-butcher-ref.wav`). Benny uses `voice/benny-ref.wav`.
- **Never use `atempo`** or any time-stretching. Resample voices to **44.1 kHz mono**.
- **Zero background music.** Use varied punchline SFX only.
- **No subtitles.** The only on-screen text is the bold fact text and the **verified citation pill** (`Source: ...`) for every fact.
- Final loudness is **-16 LUFS**.

### 3.8 Output spec
1080×1920 vertical, 30 fps, H.264 `yuv420p`, AAC 192k 44.1 kHz, `-movflags +faststart`, under ~35–40 MB.

---

## 4. Episode 1 v2 beat sheet (from `episodes/ep01_ai_facts_script.json`)

| Beat | Time | Dialogue | Action / staging |
|---|---|---|---|
| Opener | 0–5 s | Benny: *"Yo Hamborghini, you got any wild AI facts or what?"* → Hamedes: *"It's Hamedes, ya bloody imbecile! Forget him—listen up, here's ten crazy things AI actually did that it wasn't supposed to!"* | Zoomed-out living room, **cage fully barred**. Benny and Lorenza sit on the couch with coffee, Barkimedes lies chewing a bone. Zoom in on Benny while he talks, then hard cut to `Cam_CloseUp` on Hamedes. |
| Fact 1 | 5–11 s | *"Number one—frontier AI models straight-up lied..."* | `escape_fail_bars` |
| Fact 2 | 11–18 s | *"Number two—one model caught wind of getting deleted..."* | `wheel_sprint_exhausted` |
| Fact 3 | 18–24 s | *"Number three—reasoning AIs were told to play a chess benchmark..."* | `dig_bedding` |
| Fact 4 | 24–30 s | *"Number four—some models started speaking languages..."* | `munch_nuts_stuffed` |
| Fact 5 | 30–38 s | *"...Way smarter than that bug-eyed loaf down there—yeah you, Barkimedes, ya furry potato!"* | `escape_fail_door`, then living-room cameo (**cage fully barred**): Barkimedes stops chewing his bone, huge shocked eyes, indignant "Arf!", with a zoom-in on him. Benny and Lorenza sit oblivious with coffee. |
| Fact 6 | 38–44 s | *"Number six—models literally hid how smart they were..."* | `drink_water_desperate` |
| Fact 7 | 44–50 s | *"Number seven—bigger models suddenly unlocked surprise abilities..."* | `escape_fail_bars` |
| Fact 8 | 50–56 s | *"Number eight—dozens of AIs found sneaky loopholes..."* | `climb_bars` |
| Fact 9 | 56–62 s | *"Number nine—an AI pretended to be human in a Turing test..."* | `munch_nuts_stuffed` |
| Fact 10 + outro | 62–72 s | Hamedes: *"And number ten—researchers still haven't got a bloody clue..."* → Benny: *"Chill out, Hambone, you can't even open your own cage."* → Hamedes: *"IT'S HAMEDES, YA ABSOLUTE MUPPET! Follow to see when I finally break out of this godforsaken cage before—"* | Biggest escape attempt at the door, **latch cracks open**. Living-room cameo (**cage fully barred**) with lived-in actions and a zoom-in on Benny. `Cam_CloseUp` punch-zoom on the snapback, then hard cut to 0 s. |

Every fact has a `citation` and a `source_url` in the JSON. All 9 source URLs were checked and load.

---

## 5. Build it with the working reference pipeline

Tools on the production Linux box: Blender at `/workspace/tools/blender/blender` (Blender 4.5.18 LTS), and the Chatterbox Python at `/workspace/barchimedes-voice-test/.venv/bin/python`. On another machine, install Blender 4.5 LTS and a Python environment with `chatterbox-tts soundfile librosa numpy`.

### Step 1: Start clean
```bash
cd /workspace/cage-chaos
git pull --rebase origin main
mkdir -p /workspace/cc_ep01v2_frames      # scratch frames live OUTSIDE the repo
```

### Step 2: Voices and audio
Study `episodes/ref_10s_showcase/make_audio.py`. It generates the Chatterbox voices from the locked refs, resamples them to 44.1 kHz mono, synthesizes varied SFX, and writes `timeline.json` + `audio/mix_raw.wav`.
```bash
# Rebuild the REFERENCE audio only (optional sanity check of your setup):
/workspace/barchimedes-voice-test/.venv/bin/python episodes/ref_10s_showcase/make_audio.py
```
For Episode 1 v2, copy that script into a new folder, for example `episodes/ep01_ai_facts_v2/make_audio.py`, and replace its `LINES` with the dialogue from `episodes/ep01_ai_facts_script.json`. **Do not overwrite the reference folder's committed audio.** If you generate a WAV separately, resample it:
```bash
ffmpeg -y -i raw_24k.wav -ar 44100 -ac 1 -c:a pcm_s16le line_44k.wav
```
Time each beat from the real WAV lengths. Never speed a line up to fit.

### Step 3: Animate and render in Blender
Study `episodes/ref_10s_showcase/render_ref_showcase.py`. It works in two passes:
- **Pass A: cage shots** (close-ups, open front). It opens the master template and applies acting, lip-sync and camera cuts, then bakes Soft Body.
- **Pass B: zoomed-out living-room cameos.** It builds the scene from `sets/living_room.blend`, appends Benny, Lorenza and Barkimedes, and puts Hamedes's cage scaled to about 0.19x on a wooden stand. It calls `add_front_cage_bars()` so the cage is fully barred on all 4 sides.

Both passes write `frame_####.png` into the same scratch folder (`/workspace/cc_ref10_frames/` for the reference).

Reference render commands (these match the script exactly):
```bash
BL=/workspace/tools/blender/blender
SC=episodes/ref_10s_showcase/render_ref_showcase.py

# 1. Build + bake both passes and render preview stills:
$BL -b --python $SC -- --bake-only

# 2. Render every frame with parallel workers (ranges come from timeline.json):
#    Pass A cage frames: beat1 1-216, beat2 217-337, beat4 427-543. Pass B living room: beat3 338-426.
LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_ref10_frames/pass_a_baked.blend 1 168 &
LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_ref10_frames/pass_a_baked.blend 169 337 &
wait
LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_ref10_frames/pass_b_ready.blend 338 426 &
LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_ref10_frames/pass_a_baked.blend 427 543 &
wait
```
Speed settings: `BLENDER_EEVEE_NEXT`, `taa_render_samples = 4`, `use_raytracing = False`, and `bpy.ops.render.render(animation=True)`.

For Episode 1 v2, copy the render script into your episode folder and extend it: 10 facts, 68–72 s, three living-room cameos (opener, Fact 5, outro), lived-in cameo actions, and dynamic zooms on Benny and Barkimedes. Keep the same call order and the same two-pass split.

### Step 4: Citation pills and final MP4
Study `episodes/ref_10s_showcase/compose_final.py`. It draws the citation pill, loudness-normalizes to -16 LUFS, encodes the MP4 and builds the contact sheet.
```bash
python3 episodes/ref_10s_showcase/compose_final.py     # reference only; adapt for v2 with one pill per fact
```
Generic encode:
```bash
ffmpeg -y -framerate 30 -i /workspace/cc_ep01v2_frames/frame_%04d.png \
  -i episodes/ep01_ai_facts_v2/audio/mix_raw.wav \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -ar 44100 -shortest -movflags +faststart \
  exports/ready-to-publish/ep01_ai_facts_v2_1080x1920_30fps.mp4
```
Overlay each fact's citation pill with ffmpeg `overlay` + `enable='between(t,START,END)'`, as `compose_final.py` does. Name the v2 file differently from the v1 file (`ep01_ai_facts_1080x1920_30fps.mp4`) so v1 isn't overwritten.

### Step 5: Check it
Inspect a contact sheet of frames, watch the whole video, and run the checklist below.

### Step 6: Show Ben first, then upload
**Show Ben the finished video and wait for his approval before any commit or push.** Then follow the Git commands in section 1 and delete your scratch folder outside the repo.

---

## 6. Mandatory Pre-Render and Pre-Upload Audit Checklist

Run this **before rendering** and again **before uploading**. Every box must pass.

**Rhythm and length**
- [ ] Vertical 1080×1920, 30 fps, **60+ seconds** (target **68–72 s**).
- [ ] **0–5 s:** zoomed-out living-room opener. Benny calls **Wrong Name #1**. Hamedes gives a Butcher snapback and the hook.
- [ ] **Facts 1–4:** fast 2–3.5 s cuts, non-stop cage chaos, verified citation on each fact.
- [ ] **Fact 5:** Hamedes roasts **Barkimedes**. Barkimedes is the only one who understands and reacts with huge shocked eyes and an indignant bark. He never talks. Benny and Lorenza are oblivious, and Lorenza is silent.
- [ ] **Facts 6–9:** more chaos and verified citations.
- [ ] **Fact 10 + outro:** biggest escape attempt, latch cracks open, Benny calls **Wrong Name #2**, then Hamedes's overconfident **"when"** cliffhanger (*"Follow to see when I finally break out of this godforsaken cage before—"*) hard-cuts seamlessly back to 0 s. It says "when", never "if".

**Names**
- [ ] **Hamedes-only real name:** Hamedes calls himself *Hamedes* and never a wrong name (no "Hamzilla", no "Hamageddon").
- [ ] Exactly **two different** wrong names, both from `episodes/hamedes_wrong_names.json`, and neither used in an earlier episode. Episode 1: Hamborghini, then Hambone.

**Cameo life and cage**
- [ ] **Lived-in cameos:** Benny and Lorenza sit, walk or sip coffee, and Barkimedes lies down chewing a bone or lounges. Nobody stands stiffly.
- [ ] **Dynamic zooms** on Benny while he talks and on Barkimedes when he barks or reacts.
- [ ] **Every zoomed-out living-room shot:** the cage is fully barred on all 4 sides with the front bars visible and Hamedes inside. Close-ups keep the open front.

**Animation, audio and citations**
- [ ] Crisp WAV-driven lip-sync (`scripts/lipsync.py` + `Hamedes_MouthLive`) on every speaking line, with the mouth visibly moving.
- [ ] Soft Body jiggle present and baked. Hamedes never stands still. Exaggerated eye and expression pops on reactions.
- [ ] Fast 2–3.5 s cuts across the 6 cameras.
- [ ] Every one of the 10 facts shows a **verified real citation** pill.
- [ ] Locked Butcher voice, **no `atempo`**, **zero background music**, punchline SFX only, **no subtitles**.
- [ ] Final export is H.264/AAC, -16 LUFS, under ~35–40 MB. Contact sheet inspected.

**Delivery**
- [ ] **Ben has watched and approved the finished video** before anything is committed or pushed.
- [ ] Only scripts, JSON, docs, the preview sheet and the final MP4 in `exports/ready-to-publish/` are committed. No frames, bakes or temp files.

---

## 7. Where to go for more detail
- `episodes/ref_10s_showcase/HOW_TO_BUILD_AND_UPLOAD.md`: the reference pipeline walkthrough.
- `README.md`: technical playbook (expressions, props, Soft Body settings, lip-sync and camera code examples).
- `PRODUCTION_BRIEF.md`: series bible and locked rules.
- `exports/ready-to-publish/README.md`: export spec and naming.

This repository is standalone. Never mix its assets, scripts, voices or commits with any other project.

### GitHub Actions Parallel Render & 100 MB Cap Rule (Mandatory)
- **Always split full episode renders across parallel GitHub Actions matrix workers:** Never render a full 60+ second episode (2,000+ frames) on one single CPU runner. Split frame chunks across parallel matrix jobs so nothing stalls or times out, then run a final mux job to assemble the single MP4.
- **Stay well under GitHub's 100 MB single-file cap:** Compress every final H.264 MP4 cleanly to **under 35–40 MB** (GitHub warns at 50 MB and hard-rejects at 100 MB). Never commit raw PNG frames, `.blend` physics caches, or scratch WAVs.
- **Review via GitHub Actions artifact first:** Upload the review MP4 as a GitHub Actions workflow artifact on a preview branch (`preview/...`) so Ben can watch and approve it first — keep `main` untouched and the MP4 out of Git until Ben gives the green light.



## Permanent staging rules for every episode

- Place all source pills on the bottom safe zone (cy ≈ 1700 at 1080×1920), clear of every face.
- Give Hamedes subtle sway and occasional gentle paw accents, never rapid high-angle flapping.
- Never keyframe `mouth_*` on `Hamedes_Body` under Soft Body. Route lip-sync exclusively to `Hamedes_MouthLive` with `move_mouth_animation_to_live` before simulation and retain `assert_softbody_sane` after baking to catch NaNs.
- Keep the entire back-bar breakout and climb paths clear of the wheel drum, including between keyframes.

- Cap Benny’s mouth opening at 0.35–0.40; use light smile or wide shapes instead of exposing a block of teeth.
- Keep titles clear of every character’s hair and forehead throughout the shot.
- Seat characters on actual supporting cushions, with hips inside the seat and soles on the floor. Never float in front of furniture.
- No feet, boots, body, face or snout may intersect the floor or rug. Check deformed geometry through motion, including the lowest chew pose.
