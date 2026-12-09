# Moon Life — GPT-6 Multi-Request Video Engineering Plan

## Project goal

Create a 5-second cinematic short showing humans living on the Moon. This project is built like software: GPT-6 plans the work, writes a small amount of source code per stage, commits each completed stage, and the renderer compiles the finished project to MP4.

This is a code-generation and rendering workflow. It does not train or require a custom video-generation neural network.

## Delivery contract

- Runtime: 5 seconds
- Resolution: 1280x720
- Frame rate: 24 FPS
- Frames: 120
- Aspect ratio: 16:9
- Video: H.264 / yuv420p / MP4
- Audio: original synthesized ambience
- Source of truth: this GitHub repository
- Every stage is committed separately; generated binaries are CI artifacts, not source commits.

## Multi-request execution rules

1. The first GPT request only creates/refines the creative brief, shot list, dependency graph, task estimates, and acceptance criteria.
2. The plan is committed before implementation begins.
3. Each subsequent GPT request implements exactly one small stage (or one explicitly bounded subtask), updates its source files, runs focused checks, and commits the result.
4. Each stage records: id, title, status, depends_on, files, acceptance, validation, commit_sha, and notes.
5. Completed stages are immutable unless a later repair task explicitly supersedes them.
6. Interrupted requests resume from the first incomplete stage. Already completed work is not regenerated or overwritten.
7. No single request should attempt the entire video or a large collection of unrelated files.
8. After all planned stages, a separate final request audits the whole project, repairs cross-stage defects, runs a clean render, inspects representative frames, validates the MP4, and publishes the artifact.
9. The final audit may append repair stages; it must not silently mark a failed acceptance criterion as passed.
10. A render is not complete until the MP4 is probed and the artifact is available.

## Planned stages

| ID | Stage | Scope | Acceptance |
|---|---|---|---|
| M00 | Project planning | Creative brief, shot list, constraints, dependency graph, stage plan | Plan is committed and machine-readable |
| M01 | Build contract | Pin runtime expectations, output paths, deterministic seeds, CI contract | Clean checkout has a reproducible build command |
| M02 | Lunar environment | Terrain, craters, rocks, horizon, Earth and star field | Establishing frame clearly reads as lunar environment |
| M03 | Habitat and infrastructure | Pressurized habitat, modules, solar arrays, antennas and lights | Habitat reads clearly in wide and medium shots |
| M04 | Astronaut asset | Suit, helmet, visor, backpack, limbs and proportions | Character is identifiable and visually coherent |
| M05 | Character animation | Walk cycle, foot contact, low-gravity timing and movement path | Motion is continuous and has no obvious sliding |
| M06 | Camera and shot choreography | Three shots, framing, camera paths, cuts and transitions | All 120 frames have intentional composition |
| M07 | Look development | Materials, lighting, shadows, exposure, color grade and atmosphere | Representative frames meet visual-quality checklist |
| M08 | Audio | Original ambience, fade-in/out, mix and exact duration | Audio is aligned to the five-second timeline |
| M09 | Render and encode | Render frames, encode H.264/AAC MP4, fast-start metadata | MP4 has expected streams, dimensions, FPS, frame count and duration |
| M10 | Final audit and repair | Review plan/code/diffs, render sample frames, fix defects, full render | All acceptance checks pass; no unfinished stage remains |
| M11 | Publish | Upload MP4 artifact and record artifact/run metadata | Playable MP4 artifact is accessible |

## Per-request output format

Each implementation request must return a concise engineering report:

- Stage ID and objective
- Files created or modified
- Code changes
- Focused test/render command
- Actual validation result
- Commit SHA
- Next stage ID

Do not claim a render, visual inspection, test, or commit succeeded unless its actual result is available.

## Final visual review checklist

- Earth is visible and correctly composed in the establishing and final shots.
- Habitat geometry and solar infrastructure are recognizable.
- Astronaut is visible at the intended scale and remains consistent.
- Character motion is continuous and grounded in the scene.
- Camera cuts do not reveal empty or unfinished areas.
- Lighting, shadows and materials remain coherent between shots.
- No missing frames, corrupted images, audio clipping or encoding errors.
- MP4 passes ffprobe checks and is playable.
