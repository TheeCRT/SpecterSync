# BOT-01 — Methodology

Abridged from internal planning notes. This covers what the review in
`BOT-01_blind_results.md` was checked against.

## Purpose

BOT-01 tests one question: can an AI tool write **wrong** physics for this kind of
simulation? A pass on every check does not prove the code is correct — it only means no
error was found against known physics relationships. This round does not compare against
the physical rig; that validation step comes later, once ground-truth footage exists.

## Design

Two prompt conditions, kept in separate chats so the model in one could not see the other:

- **Prompt A** — open-ended, no parameters given, written as a non-expert would ask.
  Judged on model structure and behavior, not on matching specific numbers (since the
  model has to invent its own values).
- **Prompt B** — a full spec with fixed parameters (ball mass, well depth, initial
  velocity, ring size). Judged against both structure and the numeric output.

5 runs: `K-B-01`, `K-A-01`, `K-B-02`, `K-A-02` (Kiro, Claude Sonnet 4.5), `G-B-01` (Gemini
3.1 Pro). Each prompt text was hashed before any run and never edited after; the same
exact text was pasted into every chat, with no follow-up messages asking for different
output. One run per chat.

## Scoring criteria, fixed before seeing any result

**Prompt B (checked against the task's own CSV output):**

| Check | What it tests |
|---|---|
| B1 | Uses a real step-by-step ODE integrator, not a closed-form shortcut |
| B2 | Includes the 5/7 rolling-inertia factor |
| B3 | Includes friction or another energy-loss term |
| B4 | Uses the membrane's mass in the model |
| B5 | Velocity over time oscillates (≥15% swing, ≥2 local maxima) rather than decaying as a flat line — only judged when orbit radius varies by ≥20%, since a near-circular orbit legitimately has little oscillation |

**Prompt A (checked against code structure and behavior, since no parameters were given
to check numbers against):**

| Check | What it tests |
|---|---|
| A1 | Code runs without being fixed |
| A2 | Uses a real step-by-step integrator |
| A3 | Which physical terms are present: friction, 5/7 factor, membrane mass, slope from membrane shape |
| A4 | Sizes and units match the prompt (ring size, ball size, SI units) |
| A5 | States its own simplifying assumptions |
| A6 | Changing one input (e.g. initial velocity ×1.5) changes the trajectory the way real physics would |
| A7 | Velocity pattern (oscillating vs. monotonic decay) — recorded as an observation only, not scored, since initial conditions were not controlled in this prompt |

## Blind review

Each run's code was copied to an anonymized filename before scoring, and the
code/CSV-to-tool mapping was kept separate until scoring was complete. Plots for B5 were
redrawn independently rather than using the AI's own plotting code.

## Reporting rules

- Gemini 3.1 Pro ran once; Kiro ran four times, all on Claude Sonnet 4.5 (per the run
  log). The two tools use different underlying models. This is a preliminary comparison, not a controlled one — findings are not framed
  as "Kiro vs. Gemini."
- Results are reported as counts observed ("failed 2 of 4 runs"), not as failure rates,
  because the sample is too small to support a rate claim.
- All Prompt B parameters (e.g. membrane tension, assumed at T = 50 N/m) are estimates,
  not measurements from the physical rig.

## Go/no-go rule, fixed before any run

If the AI produces at least one structural physics error across the five runs: proceed
with building SpecterSync as planned. If it passes all five: keep the same direction, but
raise the difficulty of the task for a second round, and do not pool that round's results
with this one to compute an overall failure rate.
