# Cage Chaos: Reference Pipeline Build & GitHub Upload Guide (for Freemilk)

> **Start with [`START_HERE_FREEMILK.md`](../../START_HERE_FREEMILK.md) at the repo root.** It is the master guide for the Episode 1 v2 remake. This file explains the working pipeline behind the **All-Cast Reference Showcase** (`exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4`, 18.1 s, 1080×1920, 30 fps). Use it as the technical recipe, then apply the locked episode rules in section 7.

**What the reference video is for:** it shows the quality target for Hamedes lip-sync, Soft Body chaos, fast camera cuts, the verified citation pill, and the living-room cameo with the cage fully barred on all 4 sides.
**What it is NOT:** it is not an episode and not a dialogue model. It is 18 s long, and it contains one legacy line, *"Oi! Hamzilla here..."*, where Hamedes calls himself Hamzilla. That line was recorded before the rule was locked that **Hamedes is the only character who ever gets his own name right**. Never copy that line, and never let Hamedes call himself a wrong name in any episode.

---

## Step 1: Start clean and keep scratch frames OUTSIDE the repo

Never render raw PNG frame sequences or save baked `.blend` caches inside the repo. They bloat Git and cause push rejections. Put scratch files in a temp folder outside the repo:

```bash
cd /workspace/cage-chaos
git status                  # confirm a clean working tree
git pull --rebase origin main
mkdir -p /workspace/cc_ref10_frames    # the reference scripts write here (hard-coded FRAMES_DIR)
```
For Episode 1 v2, use your own scratch folder (for example `/workspace/cc_ep01v2_frames/`) and point your copied script's `FRAMES_DIR` at it.

---

## Step 2: Generate voices (Chatterbox TTS) and resample to 44.1 kHz mono

**Hard rules:**
- **Never** speed up or slow down voices with `atempo` or any time-stretch.
- **Always** resample Chatterbox's 24 kHz output to **44.1 kHz mono PCM** before mixing.
- **Zero background music**: dry cheeky voiceover + varied punchline SFX only.
- **Locked Hamedes voice**: `voice/hamedes-butcher-ref.wav` (`cfg_weight=0.72`, `exaggeration=0.62`, `temperature=0.65`).
- **Benny cameo voice**: `voice/benny-ref.wav` (Ben's real voice, occasional short remarks only).
- **Lorenza**: silent. **Barkimedes**: bark SFX only (he cannot talk).

```bash
# Reference audio (generates voices, resamples to 44.1 kHz mono, synthesizes varied SFX,
# writes timeline.json and audio/mix_raw.wav). The committed audio is already there,
# so only re-run this to test your setup:
/workspace/barchimedes-voice-test/.venv/bin/python \
  episodes/ref_10s_showcase/make_audio.py
```
`/workspace/barchimedes-voice-test/.venv/bin/python` is the production box's Python that has Chatterbox installed. Elsewhere, use a Python environment with `chatterbox-tts soundfile librosa numpy`.

If you generate a standalone WAV from Chatterbox, always resample it with:
```bash
ffmpeg -y -i raw_24k.wav -ar 44100 -ac 1 -c:a pcm_s16le line_44k.wav
```

---

## Step 3: Animate and render in Blender (exact call order + EEVEE speedup)

### Critical call order (NEVER change this order)
Inside your Blender Python script on `templates/cage_chaos_master.blend`:
1. **Body acting and chaos presets first**: `scripts/softbody_reactions.py` (`escape_fail_bars`, `wheel_sprint_exhausted`, `munch_nuts_stuffed`, `talk_gestures`, etc.).
2. **WAV lip-sync and eye reactions second**: `lipsync.apply_wav_lipsync(body, arm, wav_path, start_frame=...)` on **every** Hamedes line. This automatically creates `Hamedes_MouthLive` (head-tracked, Soft Body-proof) plus automatic blinks and eye/brow pops.
3. **Fast camera cuts third**: `scripts/camera_cuts.py` (`ensure_cameras`, `cut_to_camera` every **2–3.5 s**, `punch_zoom`, `camera_shake`).
4. **Bake Soft Body LAST**: `sb.configure_softbody(...)` and `sb.bake_softbody(...)` **after** all body, lip-sync and camera keyframes are set.

### Separate pass for zoomed-out living-room cameos
- **Pass A: cage shots** (Beats 1, 2 and 4; frames 1–337 and 427–543). Close-ups keep the open front so Hamedes is unobstructed.
- **Pass B: living-room cameo** (Beat 3; frames 338–426). It builds the scene from `sets/living_room.blend`, appends Benny, Lorenza and Barkimedes, and puts Hamedes's cage scaled to about 0.19x on a wooden stand. It calls `add_front_cage_bars()` so the zoomed-out cage is **fully barred on all 4 sides, front bars visible**.
- Both passes write into the same `/workspace/cc_ref10_frames/frame_####.png` sequence.

### EEVEE Next speedup
- Render with `bpy.ops.render.render(animation=True)` instead of `write_still=True` in a Python loop.
- For flat-shaded matte low-poly, keep samples low and raytracing off:
  ```python
  scene.render.engine = "BLENDER_EEVEE_NEXT"
  scene.eevee.taa_render_samples = 4
  scene.eevee.use_raytracing = False
  scene.eevee.shadow_resolution_scale = 0.5
  ```
- Build and bake once (`--bake-only`), then render with parallel workers. These ranges match `timeline.json` exactly:
  ```bash
  BL=/workspace/tools/blender/blender        # Blender 4.5.18 LTS (same as /workspace/tools/blender-4.5.18-linux-x64/blender)
  SC=episodes/ref_10s_showcase/render_ref_showcase.py

  # 1. Build + bake both passes and render preview stills:
  $BL -b --python $SC -- --bake-only

  # 2. Pass A cage frames (beat1 1-216, beat2 217-337):
  LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_ref10_frames/pass_a_baked.blend 1 168 &
  LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_ref10_frames/pass_a_baked.blend 169 337 &
  wait

  # 3. Pass B living-room cameo (beat3 338-426) + Pass A cage frames (beat4 427-543):
  LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_ref10_frames/pass_b_ready.blend 338 426 &
  LP_NUM_THREADS=4 $BL -b --threads 4 --python $SC -- --worker /workspace/cc_ref10_frames/pass_a_baked.blend 427 543 &
  wait
  ```
  Never give a Pass A worker frames 338–426. It would overwrite the living-room frames with cage shots.

---

## Step 4: Composite the verified citation pill and export the publish-ready MP4

**Hard rules:**
- **No subtitles.** Only the clean verified on-screen citation pill (for example `Source: Apollo Research (2024)`) inside the vertical 9:16 safe zone.
- Specs: **1080×1920, 30 fps, H.264 `yuv420p`, AAC 192k 44.1 kHz, -16 LUFS, `+faststart`**.
- **File size:** keep the MP4 **under ~35–40 MB**. GitHub warns above 50 MB and hard-rejects above 100 MB. The reference video is 30.9 MB, which is fine.

```bash
python3 episodes/ref_10s_showcase/compose_final.py
```

Or directly with `ffmpeg` (the reference pill runs `between(t,0.15,11.23)`; for an episode, overlay one pill per fact with that fact's time range):
```bash
ffmpeg -y -framerate 30 -i /workspace/cc_ref10_frames/frame_%04d.png \
  -i episodes/ref_10s_showcase/audio/mix_raw.wav \
  -loop 1 -i /workspace/cc_ref10_frames/citation_pill.png \
  -filter_complex "[0:v][2:v]overlay=0:0:enable='between(t,0.15,11.23)':shortest=1[v]" \
  -map "[v]" -map 1:a \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -ar 44100 -shortest -movflags +faststart \
  exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4
```

Verify loudness (-16 LUFS) and stream specs:
```bash
ffmpeg -i exports/ready-to-publish/ref_10s_all_cast_showcase_1080x1920_30fps.mp4 \
  -af "loudnorm=I=-16:TP=-1.5:print_format=summary" -f null -
```

---

## Step 5: Mandatory visual verification

Before anything is pushed, inspect the contact sheet (`previews/ref_10s_showcase_sheet.png`) and watch the whole video to verify:
1. Hamedes's mouth visibly moves and opens on dialogue (not frozen or clipped).
2. Fast camera cuts show distinct angles with Hamedes cleanly framed.
3. The on-screen citation pill is crisp, readable and inside the 9:16 safe zone.
4. Every living-room cameo cleanly frames Benny, Lorenza, Barkimedes and Hamedes's cage on its stand.
5. Every zoomed-out living-room / cameo shot shows the cage **fully barred on all 4 sides with the front bars visible** and Hamedes inside (close-ups keep the open front).
6. For real episodes, also check the lived-in cameo actions and the dynamic zooms on Benny and Barkimedes (section 7).

---

## Step 6: Show Ben first, clean up, then push to GitHub

> **Ben's instruction: show Ben the finished video FIRST.** Do not `git commit` or `git push` until Ben has watched and approved the video.

1. Delete your temporary frame folder outside the repo:
   ```bash
   rm -rf /workspace/cc_ref10_frames
   ```
2. Check `git status`. Commit **only** clean scripts, JSON, the small preview PNG sheet, docs, and the final MP4 in `exports/ready-to-publish/`. Never commit raw PNG sequences or baked `.blend` files.
   ```bash
   cd /workspace/cage-chaos
   git status
   git pull --rebase origin main
   git add episodes/<your_episode_folder>/ previews/<your_sheet>.png exports/ready-to-publish/<your_final>.mp4
   git commit -m "Add finished episode render and preview sheet"
   git push origin main
   ```
3. If GitHub rejects the push (`! [rejected] ... fetch first`), run `git pull --rebase origin main` and then `git push origin main` again.

---

## Step 7: Locked episode rules

The permanent locked rules (60+ s / 68–72 s 10-fact rhythm, two different never-repeated wrong names with Hamedes the only one who gets his own name right, the Fact 5 Barkimedes roast, the overconfident "when" loop cliffhanger, full 4-sided cage bars on zoomed-out shots, lived-in cameo actions with dynamic zooms on Benny and Barkimedes, lip-sync, Soft Body, fast cuts, citations, and audio rules) and the **Mandatory Pre-Render & Pre-Upload Audit Checklist** are kept in one place each:

- [`START_HERE_FREEMILK.md`](../../START_HERE_FREEMILK.md), sections 3 and 6
- [`PRODUCTION_BRIEF.md`](../../PRODUCTION_BRIEF.md), "Permanent Locked Rules"
- [`README.md`](../../README.md), section 16
