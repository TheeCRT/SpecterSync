# SpecterSync web viewer

Static pages that play back recorded data: the real ball tracked from footage and the
AI-written simulations of it ("ghosts"), drawn top-down on the well. No build step, no
backend, no login, no runtime API. Files you load are read in the browser and never
uploaded.

- `index.html` is the viewer.
- `present.html` is the presentation page for judges (press `P` for present mode, arrows
  to move, `H` to hide the slide counter, `Esc` to leave; `#present/<id>` opens a slide).
  The viewer links
  to it as "The story (2 min)".

## Input layouts

The viewer reads exactly two layouts. Both are one row per 1/120 s, millimetres, ring frame
(origin = ring centre). Columns are read by name, so their order does not matter. The only
conversion is mm to m; positions and times are never transformed.

| Kind | Columns |
|---|---|
| Track (real ball) | `frame,t_s,x_mm,y_mm,z_mm,flag,u_D_mm` |
| Ghost (simulation) | `frame,t_s,x_mm,y_mm,z_mm` |

A file with missing columns is rejected, naming the file and the missing columns. The load
message reports rows kept, rows skipped and the row spacing, and warns when the median
spacing is more than 1% away from 1/120 s.

Track flags:

| Flag | Meaning | Drawn | Compared with ghosts |
|---|---|---|---|
| 1 | free roll | yes | yes |
| 4 | stopped | yes | no |
| 5 | on the rail | yes | no |
| 6 | touched the central mass ("hit central mass") | yes | no |
| 0 | not found | no | no |
| 2 | jump | no | no |
| 3 | held | no | no |

Unknown or empty flags are treated like 0. In E1, `z_mm` is empty for flags 3 and 5.

The central mass is drawn at (23.4, 13.1) mm in the ring frame. Radius, angle, Lz and the
contact circle are taken about that point. Contact (flag 6) means a horizontal distance to
the central mass of at most (18.256 + 3.175) x 1.1 = 23.574 mm.

All rig values and thresholds live in `src/config.js`.

## Run locally

ES modules and `fetch` need HTTP, so do not open `index.html` from disk.

```sh
cd web
python -m http.server 8000 --bind 127.0.0.1
# open http://127.0.0.1:8000
```

## Test

Tested with Node 24, no dependencies. Run from the repository root:

```sh
node --test "web/tests/*.test.js"
```

Pass the glob, not the folder: Node 24 does not accept a directory argument here.
`data.test.js` checks every file listed in `data/manifest.json` against its SHA-256 and
size, and against its source when the source is present.

## Deploy

The `web/` folder is the whole site. It is hosted on Cloudflare Pages by direct upload
with wrangler, run from the repository root:

```sh
npx wrangler pages deploy web --project-name spectersync --branch <label>
```

`--branch` is a Cloudflare label for the deployment, not a git branch. Cloudflare serves
`present.html` at `/present`.

## Version

The site version is `VERSION` in `src/config.js`, shown at the foot of both pages. Raise
the patch number (1.0.x) for fixes, wording, layout or bundled data, and the minor number
(1.x.0) for a new feature. Change it in `src/config.js`, `index.html` and `present.html`
together; `tests/version.test.js` fails if they disagree.

## Data

| File | Source | SHA-256 |
|---|---|---|
| `data/E1_track.csv` | `data/ground_truth/take1/E1_track.csv` | `f82513e4…f4ecd8` |

Bundled files are byte-identical copies of their sources and are listed in
`data/manifest.json` (`file`, `kind`, `label`, `source`, `sha256`, `bytes`, `updated`).
`updated` is when the bundled copy was last added or replaced, ISO 8601 with its offset; the viewer
shows it next to each file in that offset, and hovering a file shows its name, source and
update time. `.gitattributes` stores these CSVs without line-ending conversion, so
the bytes served by the host equal the bytes in the manifest. Never edit the copies or the
sources, and never open them in a spreadsheet and save.

In E1, free roll (flag 1) is frames 605-1531 (927 rows) and contact (flag 6) starts at
frame 1532.

## What the numbers do and do not show

**Drift** is the horizontal (x, y) distance between two trajectories at the same `t_s`,
interpolated linearly between rows.

**Acceptable error** is 2 x `u_D_mm` of the real ball at that time: twice the tracking
uncertainty of its position. It applies to free-roll rows only. A ghost ring is green when
its drift from the real ball is within that, red when beyond. Between two ghosts only the
drift number is shown, with no colour.

**Sync score** is the share of the focused ghost's free-roll rows that are green. It says
how closely the ghost follows the real ball while the ball rolls freely. It does not cover
the release, the rail or the collision, which the simulation does not model. A low score
for an early ghost is expected; that is the point of the demo.

**Physics panel** shows estimates from positions, with central differences:

- Ghosts: ΔE as a share of the starting kinetic energy, with
  E/m = 0.7·(vx² + vy² + vz²) + g·z, and ΔLz as a share of |Lz0|, with Lz taken about the
  central mass. Without `z_mm` values only ΔLz is shown.
- Real ball: ΔLz over the longest free-roll span only. No energy, because its `z_mm` is
  computed from the fabric profile, not measured.

These values have no pass or fail. A small ΔE or ΔLz does not prove a model correct, and
the sync score is not a steering tolerance. The tolerance checks in
`.kiro/steering/physics-verification.md` run in `verify/` on the full simulation output.

## Files

```
web/
├── index.html        # viewer
├── present.html      # presentation page
├── styles.css, present.css
├── package.json      # marks src/ as ES modules for Node tests
├── data/             # bundled CSVs + manifest.json
├── src/
│   ├── config.js     # rig values, central mass, thresholds, flags, colours
│   ├── csv.js        # parser for the two layouts, load messages
│   ├── analysis.js   # sampling, free-roll span, drift, acceptable error, sync score
│   ├── estimate.js   # ΔE and ΔLz estimates
│   ├── plot.js       # top-down plan view
│   ├── effects.js    # code-drawn ghost, spark
│   ├── charts.js     # time-series charts in t_s
│   ├── main.js       # state, file loading, playback, telemetry
│   └── present.js    # present mode
└── tests/            # node --test
```

## Disclosure

An earlier prototype of the viewer was built on kiro.dev during the submission period,
outside this repository; the web-viewer spec re-implements its layout and behaviour.
