# Implementation Plan: Web Viewer

## Overview
Extend the existing viewer in `web/` step by step. Pure modules and their tests come first,
so every later UI task builds on checked arithmetic. Deployment comes before the real data,
because the track file and the ghost files arrive around 18:00–19:00 on 4 Dec 2026. Each
top-level task is one commit. Tasks marked `*` are [SHOULD] work or property tests, done
only after every [MUST] task works.

## Tasks

- [x] 1. Groundwork
  - [x] 1.1 Add `.gitattributes` marking `web/data/*.csv`, `data/ground_truth/**/*.csv` and
    `runs/ghost/*.csv` as `-text`
    - _Requirements: 13.4_
  - [x] 1.2 Remove the bundled BOT-01 copies from `web/data/` and the BOT-01 claim check
    from `analysis.js` and `main.js`; add an empty `web/data/manifest.json`
    (`{ "files": [] }`)
    - _Requirements: 3.2, 13.3_
  - [x] 1.3 Add `web/package.json` (`private`, `type: module`, nothing else) and
    `web/src/config.js` with rig values, physics constants, time base, viewer thresholds,
    limits, colours and `BUNDLED_GHOST_ORDER`
    - _Requirements: 6.1, 13.5_

- [x] 2. CSV parser for the two layouts
  - [x] 2.1 Rewrite `csv.js` per the design: column row after `#` lines, exact names,
    required columns, track/ghost detection, read by column index, empty `z_mm` as `NaN`,
    mm → m only, skipped-row count, `dtNote`, label from tag
    - _Requirements: 3.2–3.9, 4.1_
  - [x] 2.2 Example tests in `web/tests/csv.test.js`: a ghost file, an E1-style track file
    with empty `z_mm`, the same file with columns reordered, a missing column, a file with
    non-increasing `t_s`, a file at 100 Hz
    - _Requirements: 3.2–3.8_
  - [ ]* 2.3 Property tests for properties 1–5 with a seeded generator in
    `web/tests/rng.js`
    - _Requirements: 3.2–3.7_

- [x] 3. Analysis and estimates
  - [x] 3.1 Extend `analysis.js`: `sampleAt` with before/after flags, `inRange`,
    `velocityAt`, `polar`, `drift` (null outside range), `acceptableError`, `syncScore`,
    `tRange`
    - _Requirements: 1.2, 1.5, 5.1, 5.2, 5.4, 6.1, 8.1_
  - [x] 3.2 Create `estimate.js`: central-difference velocities, Lz about the origin,
    energy only when `hasZ`, no pass/fail field
    - _Requirements: 7.1, 7.2, 7.4_
  - [x] 3.3 Example tests for `analysis.js` and `estimate.js`, including drift `null`
    outside range and an energy result of `null` for a track file
    - _Requirements: 5.4, 7.4, 8.1_
  - [ ]* 3.4 Property tests for properties 6–10
    - _Requirements: 5.2, 6.1, 7.1, 8.1_
  - [x] 3.5 Flags: flag table in `config.js`; per-flag row counts and longest free-roll
    span in `csv.js`; `isShown`, `freeAt` and `freeSpan` in `analysis.js`; `syncScore` and
    real-ball ΔLz on free-roll times only; tests with an E1-style file (flag 3 → 1 → 2 → 1
    → 6) showing that flag 6 rows do not change the score
    - _Requirements: 7.4, 8.1, 14.1, 14.5–14.7_

- [x] 4. Checkpoint: `node --test "web/tests/*.test.js"` passes; ask the owner if anything is unclear

- [x] 5. Plan view and effects
  - [x] 5.1 Extend `plot.js`: to-scale well, rim and dashed zoomed edge, angle ticks, mm
    rings, centre ball at the origin, solid real path, dashed ghost paths, wake, drift line,
    real-ball glow at the acceptable error, half opacity outside a trajectory's range,
    canvas footnotes
    - _Requirements: 1.5, 2.1–2.6, 5.3, 6.2_
  - [x] 5.2 Create `effects.js`: ghost figure drawn with canvas paths, seeded spark
    - _Requirements: 2.7, 6.3, 1.6_

- [x] 6. Charts
  - [x] 6.1 Extend `charts.js`: time axis from `tMin` to `tMax` in `t_s`, reference lines
    with labels, clipping, cursor
    - _Requirements: 9.4_
  - [x] 6.2 Radius chart with the contact line; drift chart with acceptable-error
    curve; legends
    - _Requirements: 9.1, 9.2, 9.4_

- [x] 7. Page and wiring
  - [x] 7.1 Rebuild `index.html` layout: header with data badge and link to `present.html`,
    hero, plan view with controls, legend, telemetry, physics estimates and validation,
    ghosts and data, charts, footer
    - _Requirements: 1.4, 4.3, 5.1, 7.3, 7.5, 8.2, 11.1, 11.2_
  - [x] 7.2 Rewrite `main.js` on the new modules: boot from `manifest.json`, ghost order,
    one picker and drag and drop routed by `kind`, size limit, load messages, focus and
    visibility, telemetry, physics panel, sync score, keyboard, render loop, reduced motion
    - _Requirements: 1.1–1.6, 3.1, 3.6–3.10, 4.1–4.3, 5.1–5.4, 7.1–7.5, 8.1, 8.2_
  - [x] 7.3 Restyle `styles.css`: dark Halloween theme, cobweb decoration, moon, system
    font fallback, one column below 980 px, labels and focus styles for every control
    - _Requirements: 12.1–12.4_

- [ ] 8. Checkpoint: check in a browser with test files in both layouts (made in the test
  folder, never bundled) at desktop and phone width; ask the owner to look

- [x] 9. Deployment (Cloudflare Pages)
  - [x] 9.1 (direct upload with wrangler, project `spectersync`) Owner: choose direct upload or Git integration and the project name; log in to
    Cloudflare (`npx wrangler login`) or connect the repository
    - _Requirements: 13.2_
  - [x] 9.2 (live at the `feat-web-viewer` alias; production URL pending the owner) Publish `web/` with no build command; confirm the public HTTPS URL opens the
    viewer and loads `data/manifest.json`; add the deploy command to `web/README.md`
    - _Requirements: 13.1, 13.2_

- [ ] 10. Bundle the real files (after they arrive, about 18:00–19:00)
  - [ ] 10.1 (E1, ghost_v0, ghost_L1 and ghost_L2 done; ghost_v0 SHA-256 8b6f011b, 628 rows, frames 605-1232; ghost_L1 SHA-256 ea74e063, 1210 rows, frames 605-1814; ghost_L2 SHA-256 ab5781ae (re-run, replaced 94227aff), 1209 rows, frames 605-1813; E1: SHA-256 f82513e4…f4ecd8, data pack K11_041226; L3 pending) Byte-copy `E1_track.csv` and `ghost_v0`, `ghost_L1`, `ghost_L2`, `ghost_L3`
    into `web/data/`; write `manifest.json` with source path, SHA-256 and size; never
    edit the copies or the sources
    - _Requirements: 13.3, 13.6_
  - [x] 10.2 Create `web/tests/data.test.js` checking every manifest entry against the copy
    and, when present, the source
    - _Requirements: 13.3_
  - [ ] 10.3 (E1: 2112 rows, 0 skipped, flags 1: 927, 3: 562, 4: 455, 5: 43, 6: 125; ghost_v0: 628 rows, 0 skipped, 120 Hz; v0 ends at frame 1232, before E1 free roll ends at 1531, reported to the owner; ghost_L1: 1210 rows, 0 skipped, 120 Hz; ghost_L2: 1209 rows, 0 skipped, 120 Hz; L3 pending) Load the page and record each file's load message (rows kept, skipped, row
    spacing); report anything unexpected to the owner instead of changing the data
    - _Requirements: 3.7, 3.8_

- [x] 11. Docs
  - [x] 11.1 Update `web/README.md`: the two layouts, run locally, test command, deploy,
    what the estimates and the score do and do not prove, and the disclosure that an earlier
    prototype was built on kiro.dev during the submission period
    - _Requirements: 7.3, 7.5, 13.1_

- [ ] 12. SHOULD features
  - [ ]* 12.1 Ghost offset ×5 / ×20 around the real ball, stated on the canvas
    - _Requirements: 5.5_
  - [ ]* 12.2 Screen flash on the first crossing and synthesised sound, off by default
    - _Requirements: 6.4, 1.6_
  - [ ]* 12.3 Estimated energy chart (ΔE % of K0) for ghosts with z
    - _Requirements: 9.3_
  - [ ]* 12.4 Create `footage.js` and its controls: load, sync at `t_s` + offset, draw with
    width, shift, rotation and opacity, clear and revoke
    - _Requirements: 10.1–10.4_

- [ ] 13. Final checkpoint
  - Run all tests; open the deployed URL at desktop and phone width; confirm no request
    leaves the page except fonts; confirm no file in `data/ground_truth/` or `runs/`
    changed (`git status`)
