# Implementation Plan: Presentation Page

## Overview
Content first, then present mode, then checks. Target: every [MUST] done by 20:00 on
4 Dec 2026 (Asia/Bangkok). Tasks marked `*` are [SHOULD].

## Tasks

- [x] 1. Collect content from the source files
  - [x] 1.1 Rig values from `product.md`; BOT-01 failure counts from
    `BOT-01_blind_results.md`; steering inclusion modes from front matter; hook trigger and
    command; MCP server name and tool; folder status for the six parts; team names from
    `LICENSE`
    - _Requirements: 2.1, 2.4, 2.5, 3.1, 4.1, 4.2_

- [x] 2. Page
  - [x] 2.1 Write `web/present.html` with the seven sections, source lines, notice bar and
    disclosure list
    - _Requirements: 1.1, 1.3, 2.1–2.6, 3.1–3.4, 4.1–4.4, 6.1–6.4_
  - [x] 2.2 Write `web/present.css`: copied colour tokens, system fonts, normal and present
    layouts, reduced motion, 360 px to 1920 px
    - _Requirements: 6.5, 7.1–7.5_
  - [x] 2.3 Write `web/src/present.js`: keys, `#present` hash, step counter, Escape
    - _Requirements: 5.1–5.6_

- [x] 3. Links
  - [x] 3.1 Add "The story (2 min)" to the viewer header; add one line to `web/README.md`
    - _Requirements: 1.2, 1.5_

- [x] 4. Checks
  - [x] 4.1 Headless load of `present.html` and `present.html#present`; grep for forbidden
    words and for URLs outside GitHub
    - _Requirements: 4.4, 6.5, 8.2_
  - [ ]* 4.2 Write `web/tests/present_check.md`
    - _Requirements: 8.1_

- [ ] 5. As each data file is bundled
  - [x] 5.1 Track file E1 bundled: notice updated, ground-truth label set to Built
    - _Requirements: 4.2, 4.3_
  - [ ] 5.2 Ghost files bundled: remove the notice and re-check every status label
    - _Requirements: 4.2, 4.3_
