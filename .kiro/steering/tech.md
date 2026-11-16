---
inclusion: always
---

# Tech Stack

## Simulation & verification
- Python 3 (exact version: TBD by owner).
- numpy and scipy for the numerics. Choose the integrator explicitly and name it in the
  model header.
- Outputs are CSV files: one row per output time step, with a header block for metadata.

## Vision (ground truth extraction)
- Python with opencv-python.
- Input: 4K at 120 fps smartphone footage, fixed overhead camera.
- Output: ball trajectory as CSV, in the same coordinate frame and time base as the
  simulation output.

## Web (overlay viewer)
- Framework: TBD.
- Hosting: Cloudflare is under consideration, not decided.
- Must work fully from recorded data (playback mode). No live hardware required.
- No login required for viewers.

## Constraints
- No paid external APIs at runtime.
- Large binaries do not go in git: raw video and high-rate dumps. Keep them in releases
  or external storage, and commit only a manifest with checksums.
- Hardware parts must be quickly obtainable in Thailand.
- Do not include proprietary knowledge from other projects. This repository is public.
