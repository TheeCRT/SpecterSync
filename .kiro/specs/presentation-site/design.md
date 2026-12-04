# Design Document: Presentation Page

## Overview
One static page, `web/present.html`, with `web/present.css` and `web/src/present.js`. No
framework, no build step, no fonts or scripts from another domain. Seven `<section>`
elements hold the content. A small script adds present mode. Without the script the page is
a normal scrolling document, so it still reads correctly if the script fails.

## Architecture
```
present.html ── present.css   (own styles; colour tokens copied from styles.css)
             └─ src/present.js (present mode only: keys, hash, step counter)
index.html  ── one header link "The story (2 min)" → present.html
```
All text is written into the HTML at build time from the source files. The page fetches
nothing at run time.

## Components

### present.html
- Header: project name, link "Open the viewer" (`index.html`).
- Notice bar (Requirement 4.3), present while no track file is bundled.
- Sections in order, each `<section id="…" class="slide">` with an `<h2>`, a main text of at
  most 60 words, optional supporting list or cards, and `<p class="src">` naming the source
  paths:
  1. `problem` — source: `.kiro/steering/product.md` (Purpose, Core claim, Audience).
  2. `stitch` — three cards Body / Spirit / Spark, each with a status label; inline SVG
     seams between them. Source: `product.md`, folder listing.
  3. `evidence` — counts of failure types across the five BOT-01 runs, the "small sample,
     not a failure rate" line, and the concept-check line. Source: `BOT-01_blind_results.md`,
     `BOT-01_methodology.md`.
  4. `kiro` — four cards Spec, Steering, Hook, MCP with GitHub links on `main`, the
     inclusion mode of each steering file, the hook trigger and command with a note that
     `verify/run_checks.py` does not exist yet, and the quoted rule from
     `physics-verification.md` section 11.
  5. `status` — six parts with labels from the folder check below.
  6. `try` — three steps for the viewer and the "Open the viewer" button.
  7. `credits` — team names (from `LICENSE`), MIT licence link, repository link, disclosure
     list (Requirement 6.4).
- Step counter `<div class="counter" aria-live="polite">` shown only in present mode.

### Status labels (decided at build time)
`Built` = folder holds working code or data beyond `.gitkeep`; `In progress` = code exists
but its spec has open MUST tasks; `Not started` = only `.gitkeep`. Re-checked in the commit
that bundles the track file.

### present.js
- `enter()` adds `body.present`, shows the section from the hash or the first one.
- Keys: `P` enter; Right, Page Down, Space next; Left, Page Up back; `H` toggle counter;
  `Escape` leave and scroll the current section into view.
- `#present` in the URL enters present mode on load; the hash stores the current section
  as `#present/<id>`, so a reload returns to it.
- No timers, no sound.

### present.css
- Colour tokens copied from `web/styles.css` (`--bg`, `--card`, `--text`, `--muted`,
  `--accent`, `--teal`, `--orange`). Teal is used only for the real ball, orange only for
  drift, never for decoration.
- System font stack only.
- Normal mode: sections stack, max width 960 px. Present mode: one section at a time,
  `min-height: 100vh`, content centred and sized to fit 1920×1080 without scrollbars.
- `prefers-reduced-motion: reduce` turns off every transition and animation.
- Layout works from 360 px wide.

## Data Models
None. The page holds static text only.

## Correctness Properties
Property-based testing does not apply: the page has no computed output. Correctness is
checked by the manual checklist below, against the source files.

### Property 1: Every number has a source
Every number on the page appears in the source file named under its section.

### Property 2: No forbidden claims
The page contains none of the words "validated", "accurate", "proven" or "matches reality".

## Error Handling
If `present.js` fails to load, the page stays a readable scrolling document.

## Testing Strategy
- `web/tests/present_check.md` (SHOULD): one line per [MUST] criterion with a pass/fail box.
- Headless browser load of `present.html` and `present.html#present` with no failed
  requests.
- `grep` for the forbidden words and for any `http` URL that is not a GitHub link.
