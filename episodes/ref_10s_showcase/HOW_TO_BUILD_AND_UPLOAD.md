# Cage Chaos — Clean Step-by-Step Build & GitHub Upload Guide (for Freemilk)

This is the exact, clean, repeatable workflow used to build the **All-Cast Reference Showcase** (`exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4`). Follow these 6 steps for every episode so renders run fast, audio stays crisp, and GitHub uploads stay spotless with zero merge conflicts.

---

## Step 1 — Start Clean & Keep Scratch Frames OUTSIDE the Repo

Never render raw PNG frame sequences or baked `.blend` caches inside `/workspace/cage-chaos/` — they bloat Git and cause push rejections. Always put scratch files in a temp folder outside the repo:

```bash
cd /workspace/cage-chaos
git status                  # confirm clean working tree
git pull --rebase origin main
mkdir -p /workspace/cc_frames
```

---

## Step 2 — Generate Voices (Chatterbox TTS) & Resample to 44.1 kHz Mono

**Hard rules:**
- **Never** speed up Chatterbox WAVs with `atempo`.
- **Always** resample Chatterbox's 24 kHz output to **44.1 kHz mono PCM** before mixing.
- **Zero background music** — dry deadpan/cheeky voiceover + varied punchline SFX only.
- **Locked Hamedes voice**: `voice/hamedes-butcher-ref.wav` (`cfg_weight=0.72`, `exaggeration=0.62`, `temperature=0.65`).
- **Benny cameo voice**: `voice/benny-ref.wav` (Ben's real voice, occasional short remarks only).
- **Lorenza**: silent. **Barkimedes**: bark SFX only (cannot talk).

```bash
# Run the episode audio script (generates voices, resamples to 44.1 kHz mono,
# synthesizes varied SFX, writes timeline.json and audio/mix_raw.wav):
/workspace/barchimedes-voice-test/.venv/bin/python \
  episodes/ref_10s_showcase/make_audio.py
```

If you generate a standalone WAV from Chatterbox, always resample it with:
```bash
ffmpeg -y -i raw_24k.wav -ar 44100 -ac 1 -c:a pcm_s16le line_44k.wav
```

---

## Step 3 — Animate & Render in Blender (Exact Call Order + EEVEE Speedup)

### Critical Call Order (NEVER change this order!)
Inside your Blender Python script on `templates/cage_chaos_master.blend`:
1. **Body acting & chaos presets first**: call `softbody_reactions.py` (`escape_fail_bars`, `wheel_sprint_exhausted`, `munch_nuts_stuffed`, `talk_gestures`, etc.).
2. **WAV lip-sync + eye reactions second**: call `lipsync.apply_wav_lipsync(body, arm, wav_path, start_frame=...)` on **every** Hamedes line. This automatically creates `Hamedes_MouthLive` (head-tracked, Soft Body-proof) plus automatic blinks and eye/brow pops.
3. **Fast camera cuts third**: call `camera_cuts.py` (`ensure_cameras`, `cut_to_camera` every **2–3.5s**, `punch_zoom`, `camera_shake`).
4. **Bake Soft Body LAST**: call `sb.configure_softbody(...)` and `sb.bake_softbody(...)` **after** all body, lip-sync, and camera keyframes are set.

### Separate Pass for Far-Out Living Room Cameos
Keep macro cage shots (Pass A — close-ups, open front so Hamedes is unobstructed) and human-scale living-room cameo shots (Pass B — Benny, Lorenza, Barkimedes, and Hamedes's cage scaled to `~0.19x` on a wooden stand, **with front cage bars added via `add_front_cage_bars()` so the zoomed-out cage is fully barred on all 4 sides**) in separate Blender passes writing into the same `/workspace/cc_frames/frame_####.png` sequence. This keeps Soft Body physics and lighting 100% consistent.

### EEVEE Next Speedup (Saves Hours on CPU!)
- Always render with `bpy.ops.render.render(animation=True)` instead of `write_still=True` in a Python loop.
- Turn off unnecessary CPU raytracing for flat-shaded matte low-poly:
  ```python
  scene.render.engine = "BLENDER_EEVEE_NEXT"
  scene.eevee.taa_render_samples = 4
  scene.eevee.use_raytracing = False
  scene.eevee.shadow_resolution_scale = 0.5
  ```
- Save the baked `.blend` once (`--bake-only`), then render in 2 balanced parallel workers with `LP_NUM_THREADS=4`:
  ```bash
  BL=/workspace/tools/blender-4.5.18-linux-x64/blender
  SC=episodes/ref_10s_showcase/render_ref_showcase.py

  # 1. Bake once + render 6-frame visual preflight check:
  $BL -b --python $SC -- --bake-only

  # 2. Render all frames in 2 balanced parallel workers:
  LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_frames/pass_a_baked.blend 1 270 &
  LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_frames/pass_b_ready.blend 338 426 &
  wait
  ```

---

## Step 4 — Composite Verified Citation Pill & Export Publish-Ready MP4

**Hard rules:**
- **No subtitles** — only the clean verified on-screen citation pill (e.g. `Source: Apollo Research (2024)`) inside the vertical 9:16 safe zone.
- Specs: **1080×1920, 30 fps, H.264 `yuv420p`, AAC 192k 44.1 kHz, `-16 LUFS`, `+faststart`, under 15 MB**.

```bash
python3 episodes/ref_10s_showcase/compose_final.py
```

Or directly with `ffmpeg` (replacing `citation_pill.png` and time range `between(t,0.15,11.23)` per fact):
```bash
ffmpeg -y -framerate 30 -i /workspace/cc_frames/frame_%04d.png \
  -i episodes/ref_10s_showcase/audio/mix_raw.wav \
  -loop 1 -i /workspace/cc_frames/citation_pill.png \
  -filter_complex "[0:v][2:v]overlay=0:0:enable='between(t,0.15,11.23)':shortest=1[v]" \
  -map "[v]" -map 1:a \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -ar 44100 -shortest -movflags +faststart \
  exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4
```

Verify loudness (`-16 LUFS`) and stream specs:
```bash
ffmpeg -i exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4 \
  -af "loudnorm=I=-16:TP=-1.5:print_format=summary" -f null -
```

---

## Step 5 — Mandatory 6-Frame Visual Verification

Before pushing, always inspect your 6-frame contact sheet (`previews/ref_10s_showcase_sheet.png`) to verify:
1. Hamedes's mouth is visibly moving/open on dialogue (not frozen or clipped).
2. Fast camera cuts show distinct angles with Hamedes cleanly framed.
3. On-screen citation pill is crisp, readable, and inside the 9:16 safe zone.
4. Any living-room cameo cleanly frames Benny, Lorenza, Barkimedes, and Hamedes's cage on its stand.
5. Every zoomed-out living-room / cameo shot shows the cage **fully barred on all 4 sides with the front bars visible** and Hamedes inside (close-ups keep the open front).

---

## Step 6 — Clean Up Scratch Files & Push to GitHub

> **Ben's instruction: show Ben the finished video FIRST.** Do not `git commit` or `git push` until Ben has watched and approved the video.


1. Delete your temporary frame folder outside the repo:
   ```bash
   rm -rf /workspace/cc_frames
   ```
2. Check `git status` — **only** commit your clean scripts, small preview PNG sheet, guide/docs, and the final MP4 in `exports/ready-to-publish/` (never raw PNG sequences or huge baked `.blend` files):
   ```bash
   cd /workspace/cage-chaos
   git status
   git add episodes/ref_10s_showcase/ previews/ref_10s_showcase_sheet.png exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4 README.md
   git commit -m "Add finished episode render and preview sheet"
   git pull --rebase origin main
   git push origin main
   ```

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
