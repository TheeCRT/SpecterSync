# Requirements Document

## Introduction
This spec covers a presentation page for SpecterSync: one static page that tells judges, in
under three minutes of reading or one screen recording, what problem the project addresses,
what was built, how Kiro was used, and what is still not done. It sits next to the existing
overlay viewer in `web/` and sends people to it. It doesn't replace the viewer.

The page is also the backdrop for the demo video: it has a step-through mode for recording.

Everything the page says comes from files in this repository. The page must never claim more
than the repository shows. `.kiro/steering/product.md` and `.kiro/steering/tech.md` apply.

Hard deadline: Kiroween 2026 submissions close 4 Dec 2026, 2:00 pm PT (5 Dec 2026, 05:00
Asia/Bangkok). Requirements marked **[MUST]** ship first. **[SHOULD]** items are done only
after every [MUST] works.

## Glossary
- **Viewer**: the existing overlay viewer, `web/index.html` and `web/src/`.
- **Presentation page**: the new page this spec adds, `web/present.html`.
- **Section**: one full-height block of the presentation page (a "slide").
- **Present mode**: a way of showing one section at a time, moved with the keyboard.
- **Source file**: the repository file a statement on the page is taken from.
- **Status label**: one of `Built`, `In progress`, `Not started`, shown next to a project part.

## Requirements

### Requirement 1: Location and coexistence with the viewer [MUST]
**User Story:** As a judge, I want the link in the submission to open the working app, and I
want to reach the story from there in one click.

#### Acceptance Criteria
1. THE SYSTEM SHALL add the presentation page as `web/present.html`, with its own styles in
   `web/present.css` and its script, if any, in `web/src/present.js`.
2. THIS spec SHALL NOT change the viewer beyond one link to `present.html` in the viewer
   header, labelled "The story (2 min)". All other viewer changes belong to the `web-viewer`
   spec.
3. THE presentation page SHALL link back to the viewer from its header and from its last
   section, labelled "Open the viewer".
4. THE SYSTEM SHALL work as static files served from `web/` with no build step, matching
   `web/README.md` (Cloudflare Pages or GitHub Pages, output directory `web`).
5. THE SYSTEM SHALL update `web/README.md` with one line naming `present.html`.

### Requirement 2: Section content [MUST]
**User Story:** As a judge, I want to understand the problem, the build and the evidence in
order, without reading the repository first.

#### Acceptance Criteria
1. THE presentation page SHALL contain these sections, in this order, each with an `id`:
   1. `problem`: the problem in one sentence, and who has it. Source: the Purpose, Core
      claim and Audience parts of `.kiro/steering/product.md`.
   2. `stitch`: the Frankenstein category fit, as three parts joined into one instrument:
      **Body** (the physical rig), **Spirit** (AI-written physics code), **Spark** (computer
      vision that puts both in one frame and time base). Each part SHALL show a status label
      (see Requirement 4).
   3. `evidence`: what experiment BOT-01 found. Source:
      `experiments/BOT-01/runs/Kiroween 2026 SpecterSync Project/BOT-01_blind_results.md`
      (the corrected version from commit `da699ed`) and `BOT-01_methodology.md` in the same
      folder.
   4. `kiro`: how Kiro was used (see Requirement 3).
   5. `status`: what is built and what is not (see Requirement 4).
   6. `try`: a short "try it in 30 seconds" list for the viewer, and the "Open the viewer"
      button.
   7. `credits`: team names, licence (MIT, link to `LICENSE`), the repository link, and the
      disclosure list from Requirement 6.
2. THE `evidence` section SHALL report counts of observed failure types across the five
   runs. It SHALL NOT present a per-run ranking of AI tools, and SHALL state that five runs
   is a small sample and is not a failure rate.
3. THE `evidence` section SHALL say that BOT-01 was a concept check run before the rig, and
   that it compares code with known physics relationships, not with the real ball.
4. THE rig description SHALL use only the values in the "Physical rig (as built)" list in
   `.kiro/steering/product.md`. It SHALL NOT use values from any other document.
5. EVERY number on the page (dimensions, counts, tolerances, frame rates) SHALL come from a
   source file. The page SHALL show the source path in small text under the section that
   uses it.
6. THE page SHALL be written in plain English. Each section's main text SHALL be at most 60
   words, so a section can be read aloud in about 20 seconds.

### Requirement 3: How Kiro was used [MUST]
**User Story:** As a judge scoring Technological Implementation, I want to see which Kiro
features were used and open the actual files.

#### Acceptance Criteria
1. THE `kiro` section SHALL show the loop Spec → Steering → Hook → MCP as four cards. Each
   card SHALL say in one sentence what that piece does in this project, and link to the
   real file on GitHub (`https://github.com/TheeCRT/SpecterSync/blob/main/<path>`). These
   links resolve only after the work branch is merged into `main`, which SHALL happen before
   submission, because judges read the default branch:
   - Spec: `.kiro/specs/ghost-sim-infalling-spiral/requirements.md`,
     `.kiro/specs/mcp-measured-inputs/` and this spec, `.kiro/specs/presentation-site/`.
   - Steering: `.kiro/steering/` with the inclusion mode of each file as written in its
     front matter (`always`, `fileMatch`, `manual`).
   - Hook: `.kiro/hooks/physics-verification.json`. State what it runs and when, from that
     file.
   - MCP: `mcp_server/` (the `specter_rig` server that gives Kiro measured inputs and no
     trajectories).
2. THE `kiro` section SHALL list only Kiro features that have a file or commit in this
   repository. It SHALL NOT mention property-based testing, Kiro powers, custom agents or
   Kiro Crew unless such a file exists when the page is built.
3. WHERE a hook's command points to a script that does not exist yet (for example
   `verify/run_checks.py`), THE card SHALL say so.
4. THE section SHALL state one concrete thing the steering rules prevent, quoted from
   `.kiro/steering/physics-verification.md` section 11 (no editing recorded output to make a
   check pass).

### Requirement 4: Honest status [MUST]
**User Story:** As the project owner, I want the page to show what is done and what is not,
so no judge is misled.

#### Acceptance Criteria
1. THE `status` section SHALL list these parts, each with a status label decided from the
   repository at build time:
   - Viewer (`web/`)
   - Ghost simulation (`sim/`)
   - Verification checks (`verify/`)
   - Vision tracking (`vision/`)
   - Ground-truth trajectories (`data/ground_truth/`)
   - MCP server (`mcp_server/`)
2. A part SHALL be labelled `Built` only if its folder holds working code or data beyond a
   `.gitkeep` file. A folder that holds only `.gitkeep` SHALL be labelled `Not started`.
3. WHILE the track file or the ghost files are not bundled in `web/data/manifest.json` THE
   page SHALL show, near the top, a notice that says which is missing and that no ghost has
   been compared with the real ball yet. The notice SHALL be updated in the same commit that
   bundles each file, and removed when both are bundled; the status labels are re-checked
   each time.
4. THE page SHALL NOT use the words "validated", "accurate", "proven" or "matches reality"
   about any simulation.

### Requirement 5: Present mode for recording [MUST]
**User Story:** As the presenter recording the demo video, I want to step through the
sections cleanly.

#### Acceptance Criteria
1. WHEN the page is opened normally THE SYSTEM SHALL show all sections as one scrolling page.
2. WHEN the user presses `P`, or opens the page with `#present` THE SYSTEM SHALL enter present
   mode: one section fills the viewport, and the right arrow, Page Down or Space key goes to
   the next section, and the left arrow or Page Up goes back.
3. WHILE in present mode THE SYSTEM SHALL show a small step counter (for example `3 / 7`) and
   SHALL hide it when the user presses `H`.
4. WHEN the user presses `Escape` THE SYSTEM SHALL leave present mode and keep the current
   section in view.
5. THE section shown SHALL be reflected in the URL hash, so a reload returns to it.
6. THE SYSTEM SHALL NOT play any sound and SHALL NOT advance sections on a timer.

### Requirement 6: Competition rules on content [MUST]
**User Story:** As the team, we must not break the Kiroween 2026 Official Rules with the page
or the video recorded from it.

#### Acceptance Criteria
1. ALL page text, labels and alt text SHALL be in English.
2. THE page SHALL NOT include third-party logos or trademark images, including Kiro, AWS,
   Devpost, GitHub, Gemini or YouTube logos. Product names may appear as plain text.
3. THE page SHALL NOT include music, audio, or images that the team did not make or does not
   hold a licence for. Existing repository assets may be reused only if their origin is
   recorded in the `credits` section.
4. THE `credits` section SHALL disclose pre-existing or third-party material used in the
   project:
   - the BOT-01 simulation scripts, written by two AI tools (named as plain text, from
     `BOT-01_methodology.md`) and kept frozen in `experiments/BOT-01`;
   - open-source libraries named in `mcp_server/requirements.txt`;
   - any font or image that the team did not create, with its licence;
   - an earlier prototype of the viewer, built on kiro.dev during the submission period
     outside this repository, whose layout and behaviour the `web-viewer` spec re-implements.
5. THE page SHALL load no script, font, tracker or analytics from another domain. It SHALL use
   system fonts or a font file committed in `web/` with its licence file next to it.
6. THE page SHALL need no login and no paid API, and SHALL work with the network cut once
   loaded.

### Requirement 7: Look, accessibility and motion [SHOULD]
**User Story:** As a judge, I want a polished, spooky but readable page that looks like part
of the same product as the viewer.

#### Acceptance Criteria
1. THE page SHALL reuse the viewer's colour tokens from `web/styles.css`: the truth colour
   is used only for the real ball, the drift colour only for drift, and ghosts never use
   either.
2. THE page SHALL meet WCAG 2.1 AA colour contrast for all text.
3. ALL interactive elements SHALL be reachable and usable with the keyboard, with a visible
   focus outline.
4. WHEN the user's system asks for reduced motion THE SYSTEM SHALL turn off all animation,
   including flicker and glow pulses.
5. THE page SHALL lay out without horizontal scrolling from 360 px wide to 1920 px wide, and
   present mode SHALL fit a 1920×1080 recording without scrollbars.
6. THE `stitch` section MAY show a small animated diagram of the three parts (CSS or inline
   SVG, made for this page). It SHALL NOT use a canvas animation that needs data.

### Requirement 8: Verification of the page [SHOULD]
**User Story:** As the project owner, I want a quick way to check the page before submitting.

#### Acceptance Criteria
1. THE SYSTEM SHALL include `web/tests/present_check.md`, a manual checklist that covers every
   [MUST] criterion of this spec, one line each, with a pass or fail box.
2. WHEN served with `python -m http.server` from `web/` THE presentation page and the viewer
   SHALL load with no console errors and no failed network requests.

## Out of scope
- Changes to how the viewer works, its data, or its checks.
- Editing anything in `experiments/BOT-01`, `data/ground_truth/`, `verify/`, `.kiro/hooks/`
  or `.kiro/steering/`.
- Writing the Devpost text, the "how Kiro was used" write-up, the blog post or the social
  post. The page may be quoted in them, but they are written by the team.
- Recording or editing the video.
- Hosting and deployment settings beyond what `web/README.md` already says.
- Footage overlay and real-ball comparison.
