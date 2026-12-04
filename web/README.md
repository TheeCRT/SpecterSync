# SpecterSync web viewer

Static, responsive page that plays back recorded trajectories: the AI-written simulations
("ghosts") and, once it exists, the real ball tracked from footage. No build step, no
backend, no login, no runtime API.

`present.html` is the presentation page for judges (press `P` for present mode); it links
back to the viewer.

## Run locally

ES modules and `fetch` need HTTP, so do not open `index.html` from disk.

```sh
cd web
python3 -m http.server 8000
# open http://localhost:8000
```

## Deploy

The `web/` folder is the whole site.

- **Cloudflare Pages:** framework preset "None", build command empty, output directory `web`.
- **GitHub Pages:** publish `web/` with a Pages workflow (`actions/upload-pages-artifact`
  with `path: web`). The "Deploy from a branch" option only serves `/` or `/docs`.

## Data

| File | Source | Notes |
|---|---|---|
| `data/specimen_a_K-B-02.csv` | `experiments/BOT-01/.../K-B-02/K-B-02_output.csv` | Byte-identical copy (SHA-256 `477e16ed…34ab`) |
| `data/specimen_b_G-B-01.csv` | `experiments/BOT-01/.../G-B-01/G-B-01_output.csv` | Byte-identical copy (SHA-256 `225c3726…8b7096`) |

Copies exist because the source folder name has spaces and sits outside the deployed folder.
`experiments/BOT-01` stays frozen; never edit these copies either.

Both runs used Prompt B (same initial conditions: x = 0.2 m, y = 0, 10 s), so the drift
between them compares two models of the same start state. K-B-01 also has a CSV and can be
added with **Add another ghost CSV**.

Users can load their own CSVs (`t,x,y`, seconds and metres, origin at the well centre,
optional `#` header lines). Files are read in the browser and never uploaded.

## What the verification panel does and does not check

- Computes Lz per unit mass (`x·vy − y·vx`, central differences) from `t,x,y`.
- Compares it with one claim per preloaded run, quoted with its source:
  - K-B-02: rolling resistance on, so |Lz| must not increase.
  - G-B-01: friction declared zero, so Lz must stay constant.
- Threshold 1% of |Lz₀|. This is a viewer threshold, looser than `TOL_L` (1e-5), because
  the BOT-01 CSVs are rounded to 6 decimals.
- Energy is **not** computed: these CSVs have no z, mass or energy columns. If a CSV has
  `KE_trans`, `KE_rot` and `PE` columns (spec Requirement 4), the page shows the largest
  single-step energy rise.
- A passing Lz check does not mean the run is correct. BOT-01 found K-B-02 fails on other
  points (membrane mass unused, two sign errors that cancel). The full checks belong in
  `verify/`.

## Files

```
web/
├── index.html
├── styles.css        # mobile first; 2 columns from 980 px
├── data/             # bundled BOT-01 CSVs
└── src/
    ├── main.js       # state, UI, playback, file loading
    ├── csv.js        # CSV parsing and validation
    ├── analysis.js   # radius, Lz, claim checks, interpolation
    ├── plot.js       # top-down polar canvas
    └── charts.js     # time-series charts
```
