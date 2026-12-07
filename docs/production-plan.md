# Moon Life — Production Plan

## Creative brief

Create a five-second, cinematic, photorealistic science-fiction short showing a plausible human settlement on the Moon. The sequence should feel like one coherent film trailer rather than a slideshow.

### Visual sequence

| Time | Shot | Story beat |
|---|---|---|
| 0.0–1.5 s | Wide establishing shot | Lunar terrain, Earth in the black sky and the illuminated settlement establish the location. |
| 1.5–3.0 s | Habitat approach | The camera moves closer to the pressurized habitat, solar arrays and supporting infrastructure. |
| 3.0–5.0 s | Human scale / hero shot | An astronaut walks outside the settlement while Earth remains visible in the distance. |

### Delivery specification

- Runtime: 5.0 seconds
- Frame rate: 24 FPS (120 frames)
- Resolution: 1920 × 1080
- Aspect ratio: 16:9
- Video codec: H.264, yuv420p, MP4 container
- Audio: original, synthesized low-key lunar ambience; no third-party music or samples

## Development stages

### P1 — Repository and build foundation
- Establish a documented project layout.
- Add a repeatable GitHub Actions workflow.
- Keep generated frames and MP4 output out of Git history.

**Acceptance:** a clean checkout can run the documented build steps.

### P2 — Lunar world and environment
- Create the lunar ground, crater forms, rocks and distant horizon.
- Create a dark space environment and a visible Earth.
- Add procedural surface materials and cinematic lighting.

**Acceptance:** the wide shot reads clearly as the Moon, with Earth visible in the sky.

### P3 — Human settlement
- Build a pressurized habitat, connecting modules, solar arrays and communications equipment from procedural geometry.
- Use a restrained white/metallic/blue material palette.

**Acceptance:** the settlement is recognizable at wide and medium camera distances.

### P4 — Astronaut
- Build a stylized but dimensional EVA astronaut with helmet, gold visor, suit, backpack, arms and legs.
- Add subtle movement to avoid a static mannequin appearance.

**Acceptance:** the astronaut is clearly visible in the final shot and belongs to the same lighting environment.

### P5 — Camera choreography
- Compose three deliberate shots with camera markers.
- Animate gentle camera motion within each shot.
- Ensure cuts do not expose empty or unfinished areas.

**Acceptance:** all 120 frames render without missing cameras or objects.

### P6 — Look development
- Tune lighting, shadows, surface roughness, contrast and subtle glow.
- Keep details readable at 1080p without excessive noise or visual clutter.

**Acceptance:** final frames are visually coherent and suitable for a short-form video.

### P7 — Audio
- Generate an original ambient sound bed using code.
- Apply fades and conservative loudness to avoid clicks or clipping.

**Acceptance:** audio is exactly aligned to the five-second video.

### P8 — MP4 encoding
- Render numbered PNG frames.
- Encode H.264 video and AAC audio using FFmpeg.
- Enable fast-start metadata for web playback.

**Acceptance:** MP4 exists, has video and audio streams, is 1920×1080 at 24 FPS and is approximately five seconds long.

### P9 — Automated delivery
- Run the build on GitHub Actions for pushes to main and manual dispatch.
- Validate the output with ffprobe.
- Upload the MP4 as a downloadable Actions artifact.

**Acceptance:** a successful Actions run exposes the playable MP4 artifact.

## Engineering notes

- The scene is generated procedurally; no external image or model downloads are required.
- The render script uses Blender's Eevee engine where available.
- Render output is an Actions artifact, not a binary committed to the source repository.
- The first version prioritizes a complete, reproducible end-to-end render. Further iterations can improve anatomy, habitat detail, camera motion and material quality without changing the delivery pipeline.
