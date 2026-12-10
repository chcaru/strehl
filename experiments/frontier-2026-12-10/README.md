# Frontier research of 2026-12-10: the next level of image quality

Owner, 2026-12-10 01:20: "look for more image quality improvements ... dig really deep ... analyze
the theory of strehl ... empirically with the captures ... live experiments ... you shouldn't
implement them. you should produce a detailed plan and spec enumerating the improvements in detail
with their detailed solution specifications." A new green scarab (head and neck, close focus) is on
the rig; rig, camera, light, Pi and heater are the root's to drive after 02:30 with the heater off.

**Deliverable:** `docs/proposals/2026-12-image-quality-frontier.md` (plan and spec; nothing ships
from this round). This directory holds the evidence: one record per lane, scripts beside it.

The two surveys (about 490 items) and the audit's loss budget are the prior art; this round is
different in kind: for each candidate a physical or statistical argument for why the present
pipeline loses, a measurement on real captures (a prototype where one can be built in Python on
crops), and a specification detailed enough to build from.

## Lanes

| Lane | Question | Record |
| --- | --- | --- |
| rig | The night's captures on the new scarab: stillness and noise by exposure time, a dense through-focus stack at f/8 and f/5.6, a product stack, a body-first stack, darks. | [rig.md](rig.md) |
| fusion | What the optimal estimator of the in-focus picture from a focal stack is (per frequency, with each plane's defocus transfer and the noise model), how far the pyramid fold is from it on real stacks, and what a denser stack buys. | [fusion.md](fusion.md) |
| colour-focus | Axial colour on four-shot stacks: where red and blue focus against green per tile, what detail the green election costs them, and what a per-channel election returns. | [colour-focus.md](colour-focus.md) |
| veil | Light that is not the in-focus subject: lens veiling glare and defocus haze, measured against the black ground; a forward model and a correction. Also structured sensor noise (rows, columns, halves, hot sites) the ground can calibrate. | [veil.md](veil.md) |
| resample | The gather: what any 4-tap cubic costs and why the two earlier kernel rounds stopped; prefiltered splines, phase-aware compensation, a finer working lattice, accumulation without interpolation. | [resample.md](resample.md) |
| optics | The measured system transfer against the restoration's model; the restoration target and its noise; apertures compared at equal capture time; restoration at depth edges. | [optics.md](optics.md) |
| census | Defect census of the current build's output at native crops on every recent stack; depth edges, bristles and occlusion in particular, with a model for what the frames can and cannot give there. | [census.md](census.md) |
| photometric | The lamp's output wanders by percent between planes and the merge applies no per-frame gain: the footprint in masters and the correction. | [photometric.md](photometric.md) |
| rendering | From the linear master to the developed picture: tone reproduction that keeps fine detail, colour through the curve, camera colour, output sharpening by size, HDR output, dither, noise in the darks. | [rendering.md](rendering.md) |
| learned | A restoration trained on the stack's own half-stacks (odd planes against even planes): gain over the linear restoration at matched detail, hallucination controls, cost. | [learned.md](learned.md) |
| exposure | Photon budget and capture plan: sensor model, ISO and conversion gain, shutter against stillness, planes and step, ladder rungs; the plan that maximises detail per capture minute. | [exposure.md](exposure.md) |
| review | An independent challenge of the eleven headline claims: estimator, reference, arm, null and defaults, with re-runs where the data was still on disk. | [review.md](review.md) |
| engine pair | The equal-time pair (1 s against 3.2 s) rendered by the engine in four arms, and what the pixel-shift gate did to each. | [engine-pair.md](engine-pair.md) |
| exact assembly | Where the four shots of a group land (exposure.md section 5), the bound for an exact assembly, a Python prototype of it, and what the gather's phase costs. | [exact-assembly.md](exact-assembly.md) |

## Protocol (every lane)

- Read `AGENTS.md`, the audit ([README](../audit-2026-12-08/README.md), capture.md, merge.md) and the
  fix rounds' records for your topic before proposing anything; do not re-propose a stopped arm
  without a reason it would end differently.
- Lanes never touch the rig, the Pi, the camera, the thermostat or the owner's install. Rig
  captures are requested from the root in your record's "Rig requests" and by a line in
  `experiments/frontier-2026-12-10/pictures/requests.txt`. Tonight's captures are listed in
  `C:\strehl-scratch\frontier\rig\captures.json` as they finish (folder, what, settings).
- Capture corpora are read only. Restore RAWs with
  `%LOCALAPPDATA%\StrehlCaptureReceiver\strehl-raw-archive.exe restore <folder|file> --output-dir <scratch>`
  into `C:\strehl-scratch\frontier\<lane>\`; keep at most about 60 GB there and delete restored RAWs
  and renders when the numbers are written. Never delete with a path at the scratch root.
- Engine: `C:\strehl-scratch\frontier\bin\strehl.exe` (3fa3a84c3, release). Take
  `C:\strehl-scratch\sw\locks\render.lock` (create exclusively, delete after) around every engine
  render; private `STREHL_CACHE_DIR` and `STREHL_WARPMAP` under your scratch;
  `STREHL_HIGHLIGHT_PLAN_JOURNAL=off` for arms. Render driver to copy:
  `experiments/fixes2-2026-12-09/handover/render.py` (desktop settings, `--master`).
- No source changes on main. A prototype lives in Python under your lane directory; if an engine
  diagnostic is unavoidable, use a branch and a worktree outside the checkout and say so.
- Evidence labels MEASURED / VERIFIED / DERIVED / ARGUED / UNVERIFIED; a plant or placebo before
  any metric is trusted; flat controls first for sharpness; state how the metric can be fooled.
  Native crops of 400 px or less with one display transform, in
  `experiments/frontier-2026-12-10/pictures/<lane>/`.
- Never open GPL/LGPL/AGPL sources (list in AGENTS.md). Literature is fine: cite it.
- Do not commit; the root commits. Write the record as you go (a killed lane must leave its
  numbers on disk). End the record with "Specification" sections the root can lift into the plan:
  mechanism, data flow, where in the engine, switches, controls and acceptance measurements,
  cost, risks, what would falsify it.
- At most 8 worker threads and about 8 GB of memory per lane; other lanes are running.

## After the round

The plan is `docs/proposals/2026-12-image-quality-frontier.md` with one specification file per stage in
`docs/proposals/2026-12-image-quality-frontier/`. `plan-brief.md` here is the superseded mid-round brief.
`pictures/<lane>/` holds the pictures a record cites by name and all of the census's crops (PNG crops;
pictures over 1 MB stored as JPEG, listed in `pictures/converted.txt`). The rest of each lane's scratch
pictures were not kept; where a record points at a lane's picture folder as a whole, only those are there. 52 GB of the night's captures are kept outside the repository; rig.md says which
and why.
