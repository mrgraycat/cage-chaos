# Ready-to-Publish Exports (TikTok & YouTube Shorts)

Drop every finished, verified vertical MP4 here so Ben (and either bot) can grab and publish immediately.

## Naming Convention
`<episode_id>_1080x1920_30fps.mp4`
Example: `ep01_ai_facts_1080x1920_30fps.mp4`

## Exact Platform-Ready FFmpeg Spec
Every exported video MUST match:
- **Resolution:** `1080x1920` (9:16 vertical)
- **Frame rate:** `30 fps` (constant frame rate, `-r 30`)
- **Video codec:** H.264 (`libx264`), pixel format `yuv420p`, `-crf 20` (keeps 60s clips crisp and ~12–25 MB so direct `git push` works cleanly under GitHub's 50 MB warning / 100 MB hard limit)
- **Audio:** AAC (`aac`), `192k`, `44100 Hz`, loudness normalized to `-16 LUFS` (`loudnorm=I=-16:TP=-1.5:LRA=11`)
- **Streaming flag:** `-movflags +faststart`

### One-Liner Final Encode Command
```bash
ffmpeg -y -framerate 30 -i frames/frame_%04d.png -i audio/final_mix.wav \
  -c:v libx264 -pix_fmt yuv420p -crf 20 -r 30 -movflags +faststart \
  -c:a aac -b:a 192k -ar 44100 \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -shortest exports/ready-to-publish/ep01_ai_facts_1080x1920_30fps.mp4
```

## Publishing Handoff
1. Verify the MP4 plays cleanly and check file size (`ls -lh`) is under 50 MB.
2. `git add exports/ready-to-publish/<episode_id>_1080x1920_30fps.mp4`
3. `git commit -m "Add ready-to-publish <episode_id>" && git push`
4. Share the direct GitHub raw/download link with Ben.
