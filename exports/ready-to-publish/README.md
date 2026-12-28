# Ready-to-Publish Exports (TikTok & YouTube Shorts)

Drop every finished, verified vertical MP4 here so Ben (and either bot) can grab and publish immediately.

> **Show Ben the finished video first.** Never commit or push a video until Ben has watched and approved it. Freemilk: see [`START_HERE_FREEMILK.md`](../../START_HERE_FREEMILK.md).

## Files here
| File | What it is |
|---|---|
| `ref_10s_all_cast_showcase_1080x1920_30fps.mp4` | All-cast reference video (18.1 s, 30.9 MB): quality target for lip-sync, Soft Body, camera cuts, citation pill and the fully barred living-room cage. It contains a legacy "Hamzilla" line from before the name rule was locked; never copy that line. |
| `ep01_ai_facts_1080x1920_30fps.mp4` | **Legacy v1** Episode 1 (62 s). This is the version Ben reviewed and asked to remake. Do not reuse its voice lines (Hamedes says "they call me Hamageddon"). |

## Naming Convention
`<episode_id>_1080x1920_30fps.mp4`
Episode 1 v2 should use a new name, for example `ep01_ai_facts_v2_1080x1920_30fps.mp4`, so the legacy v1 file is not overwritten.

## Exact Platform-Ready FFmpeg Spec
Every exported video MUST match:
- **Resolution:** `1080x1920` (9:16 vertical)
- **Frame rate:** `30 fps` (constant frame rate, `-r 30`)
- **Length:** 60+ seconds for full 10-fact episodes (target 68–72 s)
- **Video codec:** H.264 (`libx264`), pixel format `yuv420p`, `-crf 20`
- **File size:** keep each MP4 **under ~35–40 MB**. GitHub warns above 50 MB and hard-rejects above 100 MB. If a file is too big, raise `-crf` slightly; never speed up the audio.
- **Audio:** AAC (`aac`), `192k`, `44100 Hz`, loudness normalized to `-16 LUFS` (`loudnorm=I=-16:TP=-1.5:LRA=11`). No background music, no `atempo`.
- **Streaming flag:** `-movflags +faststart`

### One-Liner Final Encode Command
```bash
ffmpeg -y -framerate 30 -i frames/frame_%04d.png -i audio/final_mix.wav \
  -c:v libx264 -pix_fmt yuv420p -crf 20 -r 30 -movflags +faststart \
  -c:a aac -b:a 192k -ar 44100 \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -shortest exports/ready-to-publish/ep01_ai_facts_v2_1080x1920_30fps.mp4
```

## Publishing Handoff
1. Verify the MP4 plays cleanly and check its file size (`ls -lh`) is under ~35–40 MB.
2. Run the Mandatory Pre-Render & Pre-Upload Audit Checklist in `START_HERE_FREEMILK.md`.
3. **Show Ben the finished video and wait for his approval.**
4. `git pull --rebase origin main`
5. `git add exports/ready-to-publish/<episode_id>_1080x1920_30fps.mp4`
6. `git commit -m "Add ready-to-publish <episode_id>" && git push origin main`
7. If the push is rejected, run `git pull --rebase origin main` and then `git push origin main`.
