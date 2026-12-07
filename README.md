# Moon Life — Code-generated cinematic short

A reproducible, code-first 5-second cinematic short about humans living on the Moon.

## Production stack

- **Blender + Python** — procedural 3D scene, lunar terrain, habitat, astronaut, lighting, camera cuts and animation.
- **Python standard library** — generates an original ambient audio bed.
- **FFmpeg** — encodes H.264 video and AAC audio into an MP4 file.
- **GitHub Actions** — renders and validates the video on every relevant push and on manual dispatch.

## First video

- Duration: 5 seconds
- Frame rate: 24 FPS
- Resolution: 1920 × 1080
- Video: H.264, yuv420p
- Audio: original synthesized ambient sound, AAC
- Output: \`output/moon_life_5s.mp4\`

## Build locally

Install Blender, FFmpeg and Python 3, then run:

~~~bash
mkdir -p output/frames
blender --background --factory-startup --python scripts/render_moon_life.py
python3 scripts/generate_audio.py --output output/moon_ambience.wav
ffmpeg -y -framerate 24 -start_number 1 -i output/frames/frame_%04d.png \
  -i output/moon_ambience.wav -frames:v 120 -c:v libx264 -preset medium \
  -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest \
  -movflags +faststart output/moon_life_5s.mp4
~~~

## Download the rendered video

Open the repository's **Actions** tab, select the latest **Render Moon Life Video** run, and download the \`moon-life-mp4\` artifact.

The MP4 is published as a build artifact rather than committed to Git, keeping the source repository lightweight and reproducible.

## Project structure

- \`scripts/render_moon_life.py\` — complete procedural 3D scene and animation.
- \`scripts/generate_audio.py\` — original ambient audio generator.
- \`.github/workflows/render-video.yml\` — automated render, encode and validation.
- \`docs/production-plan.md\` — phased production plan and acceptance criteria.

See the production plan for the implementation stages.
