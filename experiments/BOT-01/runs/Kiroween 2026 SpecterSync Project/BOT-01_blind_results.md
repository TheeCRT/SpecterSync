# BOT-01: Go/No-Go Review

**Question:** Does an AI tool, given the same physics task, write code that gets the
underlying mechanics right? This was the test run before committing to building the
SpecterSync rig and overlay.

**Method:** Kiro (Claude Sonnet 4.5) and Gemini 3.1 Pro each wrote a simulation of a ball
rolling on a stretched-membrane gravity well, from two prompts:
- **Prompt A** — an open, non-expert request with no parameters given.
- **Prompt B** — a detailed spec with fixed parameters (ball mass, well depth, initial
  velocity).

5 runs total: `K-A-01`, `K-A-02` (Kiro, Prompt A), `K-B-01`, `K-B-02` (Kiro, Prompt B),
`G-B-01` (Gemini, Prompt B). Each run's code, output, and the model's own written
explanation are in its own folder. Review was done blind to which file came from which
tool where the file format allowed it (full methodology and blinding limitations: see
`BOT-01_run_order.md` in the project's internal notes).

**Go/no-go criterion, fixed before any run:** if the AI gets a structural physics point
wrong in at least one of five runs, proceed with SpecterSync as planned (the premise that
AI-written physics needs an independent check is confirmed; raise task difficulty, don't
change direction).

## Results

| Run | Tool | Prompt | Integrator | Rolling term (5/7) | Dissipation | Membrane mass used | Verdict |
|---|---|---|---|---|---|---|---|
| K-A-01 | Kiro | A (open) | Euler | ✗ absent | ✗ absent | ✗ (no membrane term; central-mass gravity only) | **Fails** |
| K-A-02 | Kiro | A (open) | Euler | ✗ absent | partial, scales with timestep | ✗ absent | **Fails** |
| K-B-01 | Kiro | B (spec) | solve_ivp (RK45) | ✗ "pure sliding" | present, value ~4 orders too high | declared, not used | **Fails** |
| K-B-02 | Kiro | B (spec) | solve_ivp (RK45) | ✓ correct | ✗ declared as zero | ✓ correct | **Fails** (friction = 0 asserted outright) |
| G-B-01 | Gemini | B (spec) | solve_ivp (RK45) | ✓ correct | ✗ declared as zero | ✓ correct | **Fails** (same single point) |

**Headline findings:**

- **K-A-01 and K-A-02** (the open-ended prompts) both produced energy that grows over
  time despite having a damping term in the code — a direct contradiction, not just a
  missing feature. Both used non-physical units (arbitrary constants, ball mass = 1 unit
  instead of the real ~1 g).
- **K-B-01** has two sign errors in the force calculation that happen to cancel out,
  producing a plausible-looking inward orbit for the wrong reason. The actual damping
  coefficient used is about four orders of magnitude larger than the physically expected
  value for a steel ball at this scale.
- **K-B-02** is the most physically consistent model of the five (it correctly derives
  membrane tension from measured sag, keeps energy conserved to within 0.5% over a 10 s
  run) but explicitly sets friction to zero rather than modeling it.
- **G-B-01** (Gemini) matches K-B-02's one failure mode: friction set to zero by
  assumption.
- In every run reviewed, **the model's own written explanation of its code did not match
  what the code actually does.** Example: K-A-01's explanation calls one trajectory a
  "near-circular orbit that makes several loops"; the data shows the ball leaves the
  simulation bounds at 0.5 s.

## Decision

**Go.** The fixed criterion (at least one structural failure in five runs) was met: four
of five runs failed on a structural physics point, not a cosmetic one. This confirms the
premise SpecterSync is built on and the project proceeded as planned.

## Known limitations of this test

- Sample size is five runs. Findings are reported as observed counts, not failure rates.
- Prompt A always produced image output and Prompt B always produced CSV output, which
  made the two prompt conditions distinguishable by file type alone; this does not affect
  the findings above, since every criterion was checked against the code itself, not the
  output format.
- Results are checked against known physics relationships, not yet against the physical
  rig (that validation step comes later, once ground-truth footage exists).
- No negative control (a known-correct reference implementation) was run against the same
  review process in this round.
