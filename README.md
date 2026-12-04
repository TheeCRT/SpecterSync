# SpecterSync

An AI-written physics "ghost" laid over a real steel ball rolling on a fabric gravity well. Built with Kiro for Kiroween 2026 (Frankenstein).

- Live viewer: https://spectersync.pages.dev
- Demo video: https://youtu.be/O_KWnLpLseo

## What's here
- `.kiro/` - specs, steering, hooks and MCP settings used to build the project with Kiro
- `sim/` - the ghost simulation written by Kiro
- `verify/` - the physics checker (`CHECKS.md` defines the checks, `run_checks.py` runs them)
- `web/` - the static web viewer (open `web/index.html` or use the live link)

## Run the checker
python -X utf8 verify/run_checks.py --level 2

## License
MIT
