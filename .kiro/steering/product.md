---
inclusion: always
---

# SpecterSync — Product

## Purpose
SpecterSync puts a real physical experiment next to an AI-written physics simulation of it.
A small steel ball rolls on a stretched spandex "gravity well". We film it from above and
overlay the simulated ball (the "ghost") on the real footage. When the AI got the physics
wrong, the ghost drifts away from the real ball, and a viewer sees it straight away. Nobody
has to read a number to notice.

The project shows how a Spec → Steering → Hook loop catches and fixes physics errors in
AI-written code *before* the result is validated against reality.

## Core claim (what the demo must prove)
AI-written physics code tends to:
1. Drop terms whose variables are near-constant or "obviously small".
2. Contradict its own description as the model grows more complex.
3. Produce numbers that look plausible while the motion is visibly wrong to a human.

Evidence so far: experiment BOT-01 (`experiments/BOT-01`). Five runs from two AI tools on the
same task. Failures seen: energy rising despite damping, an inverted force sign, a declared
parameter never used, implausible damping values, and narration that did not match the
code's behaviour.

## Audience
- Developers who use AI to write simulation, physics or engineering code.
- Hackathon judges. They review remotely (video ≤ 3 min, this repo, a write-up) and never
  touch the rig.

## Scenarios
- v1: **Infalling Spiral Orbit**. The ball is released near the rim and spirals in toward
  the central mass.
- Additional scenarios may be added later.
- Out of scope: spaghettification (ball chain), binary well (two central masses).

## Physical rig (as built — source of truth for parameters)
- Ring: rubberwood plywood, grade B, 10 mm thick, outer Ø 1,080 mm (inner Ø 1,000 mm), mounted inside a 1.2 × 1.2 m aluminium-profile frame.
- Membrane: black spandex, stretched over the ring.
- Central mass: steel ball bearing, D = 36.512 mm.
- Orbiting ball: steel ball bearing, D = 6.350 mm, bare finish.
- Lighting: diffuse overhead white light.
- Camera: smartphone, Pro mode, 4K at 120 fps, fixed overhead.
- Membrane profile z(r): measured with a cross-line laser plus vision.
- Initial velocity: measured by vision from fixed-distance marks.

Masses are **measured by weighing**. Never derive them from an assumed density.
All measured values live in `data/rig/rig_params.yaml`.

## Non-negotiable rules
- Real footage and the trajectory extracted from it are ground truth. Never alter
  ground-truth data to match a simulation.
- The project must run in **playback mode** from recorded data, so the demo still works
  if the hardware fails.
