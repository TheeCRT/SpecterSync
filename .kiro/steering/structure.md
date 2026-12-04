---
inclusion: always
---

# Project Structure

```
SpecterSync/
├── .kiro/
│   ├── steering/        # product, tech, structure, physics-verification, claim-audit
│   ├── specs/           # one folder per feature spec
│   └── hooks/           # hook JSON files
├── sim/                 # simulation models (one module per scenario)
├── verify/              # verification checks run by hooks
├── mcp_server/          # MCP server that gives Kiro the measured rig inputs (no trajectories)
├── vision/              # footage → trajectory extraction
├── web/                 # overlay viewer
├── data/
│   ├── rig/             # rig_params.yaml (measured values, with date and method)
│   ├── profile/         # measured membrane profile z(r)
│   └── ground_truth/    # trajectories extracted from footage — READ ONLY
│       └── take1/       # Take 1 runs E1-E10 (added after the recorded Kiro runs)
├── experiments/
│   └── BOT-01/          # go/no-go experiment (completed, frozen)
└── docs/                # public documentation for judges
```

## Conventions
- Run IDs: `<tool>-<prompt>-<nn>`, e.g. `K-B-01`. This is the BOT-01 convention; keep it
  for new experiments.
- Each simulation run writes to `runs/<run_id>/`. The run folder holds:
  - outputs
  - the exact parameter file used
  - the git commit hash
  - the verification report
- File names: lowercase with underscores. Units go in the name when not SI, e.g. `profile_mm.csv`.
- `experiments/BOT-01` is frozen. Do not modify it.
