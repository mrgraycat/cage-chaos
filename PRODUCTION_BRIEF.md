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
