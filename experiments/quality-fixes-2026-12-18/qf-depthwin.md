# Lane qf-depthwin: a per-place depth window on the fold (prototype)

> Code (`ce0f24d1e` to `f6bc9aa75`) not on main; kept as [a patch](qf-depthwin/depth-window-code.patch).

Branch `impl/qf-depthwin`, worktree `C:\strehl-scratch\impl\wt\qf-depthwin`, base main `173ea485b`. Ledger row
`quality-fixes-qf-depthwin-2026-12-19`. Scratch `C:\strehl-scratch\impl\qf-depthwin\`. Scripts, tables and crops
under [qf-depthwin/](qf-depthwin/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. No timings (rule
51 is the root's); the one wall-time remark is an observation.

## 1. Design (written before any code ran on a capture)

### What the review measured and what this lane adds

The fusion review's global plane windows (`reviews/qf-fusion.md`, "A depth window") removed the ladder's band
edge speckle (edge over flat control 1.33 with all 135 planes, 1.02 at +-10, 1.00 at +-5) and the dragonfly's
cluster (1.53 to 0.28 at +-5), and returned the pink patch where the window missed the patch's own focus. A
global window is only a diagnostic: the rest of the picture is out of focus. The idea here: admit to the fold,
at each place, only the frames near that place's own focus.

### Where the depth surface comes from

- **The render's own depth map, from an earlier render of the same capture.** Every restored four-shot render
  measures it during the fold for the restoration's tiles (`merge_cmd/depth-guide.rs`, member 1 of every group,
  8 plane px cells, the through-focus peak of the middle band, its contrast as confidence, holes filled from
  neighbours with contrast 0). `STREHL_DEPTH_MAP=on` writes it beside the output (`<stem>.depth.tif` and
  `.json`, frame names included). It is ready only at the end of the fold, so it cannot steer the render that
  measures it.
- **Cost.** In this prototype: one ordinary render first (the plain picture), then the windowed render; the
  window is made from the first render's map by a script (`qf-depthwin/scripts/window.py`, seconds). In a
  product: the capture's cache already keeps the member-1 plan "from an earlier render of this capture"
  (`finish_stored`), which carries the map; a later render (a re-stack, an export from Develop) would read it
  and pay nothing extra. Only a capture's first render would need either the plain render first or a pre-pass
  (the review of `qf-veil-surface` sized a pre-pass at about the fold's own decode cost). DERIVED from the
  code; not built.
- **Why not the veil lane's surface.** `qf-veil-surface`'s level-1 evidence surface passed its points, but its
  review found it equal to the fold's own weight-mean depth within 1 to 3 frames everywhere it was read, and it
  exists only as a dump analysis (no engine path). The render's depth map exists on the default path today.

### How the map is cleaned (`window.py`, every constant fixed before the first windowed render)

- **Known or not.** A cell is known when its peak contrast is at least 5 (the restoration planner's own
  threshold). Contrast is capped at 50; ground and featureless cells read 1 to 2 (noise peaks). Every other
  cell is **unknown and stays open**: it admits every frame, as today. On the ladder 23 % of cells are known,
  on the dragonfly 44 %.
- **Noise and isolated peaks.** A known cell needs at least 4 known cells in its 3 x 3; a lone peak (a speck,
  a glint's bokeh disc on the ground) is unknown.
- **The interval at fine levels (0 and 1).** The minimum and maximum of the known depths in the cell's 3 x 3,
  widened by `w0` = 4 frames each way, and by up to 4 more where the contrast is low (linear from contrast 5
  to 20). So a cell on a slope or beside a step admits both neighbours' focus. An interval wider than 40
  frames is opened.
- **Glints.** Clipped stripes and glints often read low contrast (unknown, open at fine levels). A glint whose
  map depth is coherent (the dragonfly's cluster at 78.4) gets a window like any surface.
- **The admission** of a frame is 1 inside the interval and falls to 0 over a taper of 4 frames outside it
  (smoothstep). Hard zero beyond: a Gaussian factor without a floor, as GS2 used, can be outweighed by the
  election's own weight ratios (the fine bands' exponent is 8, so an energy ratio of 10 is a weight ratio of
  1e8).

### Where depth is unknown the window opens

An unknown cell admits all frames at every level where no known cell reaches its footprint (below). The ground,
featureless shine and holes are therefore today's fold at their own fine levels.

### Each pyramid level

A coefficient of level `k` reads the admission bilinearly between cell centres at its level-0 position (the
factor is interpolated, not the interval, so the border between two windows is a ramp, not a seam). Its own
footprint is about `2^k` level-0 px, far wider than a cell at coarse levels:

- **Levels 2 and coarser take the footprint's depth distribution.** Over a Gaussian of sigma `1.2 * 2^k / 8`
  cells (the band's reach: 0.6 cells at level 2, 9.6 at level 6), the known cells' centres are counted per
  frame; the interval is the 10th to 90th weighted percentile, widened by `w0`. Unknown cells do not vote;
  where they hold more than three quarters of the footprint the coefficient stays open.
- **At a depth step** a coarse coefficient whose footprint holds both surfaces (each over a tenth of it)
  admits both and every frame between. That is deliberate: a coarse coefficient taken from one side's frames
  only while its footprint covers the other side is what made the veil lanes' voids and dark smudges
  (`reviews/qf-veil-surface.md`, section 2: "a pyramid whose coarse levels come from other frames than its fine
  levels does not collapse to a valid image at strong contrast"). The cost is stated plainly: **at a depth step
  the coarse levels stay close to today's**, so the veil (two thirds of it through the base level) is not
  expected to go. A smaller island (a bokeh disc under a tenth of the footprint) does not widen the window.
- **The base** takes the coarsest band's weight reduced onto its grid, as today, so it inherits level 6's
  window.

### What the window touches and what it leaves

- **Touched:** each level's selection weight (`fold.wgsl` `level`'s output, before `accum`), so the soft-power
  selection and through it the base; and, as an option on by default, the glint layer's per-cell weights at
  level 0 (a second, per-cell selection over every frame; leaving it would keep a path for far frames' glints).
- **Left as today, deliberately for a first prototype:** the ensemble gate's sums and its blend toward the
  plain mean of all frames; the mean fallback where no frame passes the gate; the input-range hull (over all
  frames: the clamp only acts where the reconstruction leaves the range of every frame). The fusion review
  found the ensemble gate leaves the speckle bit for bit, and with a global window the clamped and unclamped
  band edge read the same (the reconstruction no longer under-shoots). If the per-place window fails where the
  global one worked, these are the first suspects, in that order.
- **Highlight fusion:** the short-exposure companions are blended into their own plane's frame before the fold,
  so they carry that plane's index and take its admission. No change.

### Noise

Fewer frames take part where the window is narrow. Where the gate passes no frame (flat, noise-limited
coefficients) the fold already averages every frame through the mean fallback, and that is unchanged. Where the
election averages softly (the coarse bands, exponent 2 to 3.9), it now averages fewer frames, so coarse noise
can rise a little; the fine bands are near winner-take-all already. Measured below in smooth areas.

### Existing approaches it resembles

- **GS2, the surface prior** (`STREHL_FUSION=prior`, specular plan, refused): multiplied every level's election
  weights by `exp(-j^2 / 2 a^2)` about the depth map, with no floor and the averaged levels left a plain mean;
  CPU only. It failed: elytra glint peaks not raised (its gain target), a soft veil under a leg (+16 % haze),
  and on a transparent two-layer wing it rendered the other layer. **Differences here:** a hard window, not a
  Gaussian without a floor; unknown cells open instead of a filled depth (GS1's uncertainty was built to relax
  the prior; here the map's own contrast decides); a coarse coefficient admits every surface in its footprint,
  so a leg's coarse bands are not pulled to the leg's focus over the background beside it; the target is a
  defect (speckle, cluster), not a gain in glint peaks. The two-layer wing remains a risk (one depth per cell);
  where its layers are within the coarse footprint the coarse bands admit both, the fine bands do not.
- **`STREHL_FUSION=depth`** (the depth guide): replaces the election by the transfer about the map. Refused for
  now (`SYNTHESIS.md`, matched fusion: an energy-free weight cannot beat the election where the gate lets it
  act). Here the election is kept; only frames are removed from it.
- **The veil arms** (`qf-veil`: coarse levels composed from bins nearer than the fold's selection; refuted, new
  blotches on glitter) and **the depth-surface composite** (`qf-veil-surface`: coarse levels from the near
  surface's frames inside a matte; refuted, voids at glints and dark smudges in defocused foreground). Both
  took coarse levels from other frames than the fine levels at the same place. Here every level at a place uses
  the same window at fine levels and a wider one at coarse levels, never a different one, and unknown places
  are untouched.
- **Region repair** (`region-repair.rs`): a hard frame range for a painted region, every quantity rebuilt from
  it. That is the global window applied to a region; this is the per-place form with the selection only.

## 2. Pass lines (written before the first render)

The renders are at the owner's settings (the desktop's four-shot defaults, `scripts/arms.py`), GPU fold,
pinned to the review's warp maps so every arm of a capture has the same framing. The window is made from the
same capture's plain render's depth map. "Today" is the plain render of the same build with the switch unset
(which must equal candidate 20's master, line 6).

1. **Ladder band edge** (capture `stack-1796555766941-2293`; the review's box (5500, 4760, 80 x 230) and its
   any-colour rule, `window-measure.py` unchanged): with the hull clamp off in both arms (the review's row),
   band edge over flat control 1 (4080, 5320) **at most 1.10**; reported clamped too. Failing input: today
   unclamped (the review read 1.33; re-measured here on my own render).
2. **The stripe's level** within 5 % of today: median and 99th percentile of luma in the stripe body (5340,
   4770, 128 x 128) and beside the band (5380, 4740, 60 x 250). Failing input: today's stripe scaled by 0.9 in
   memory (must fail).
3. **The pink patch not returned:** magenta pixels (the review's rule, radius 20 about (4849, 4809)) at most 20
   (today 9; the review's windows that missed the patch's focus read 109 to 115). Failing input: the review's
   `Lw5` master, read only (must read over 20).
4. **Dragonfly cluster** (capture `stack-1795713444768-14989`; `scatter.py box`): block (5776, 2752, 16 x 16) at
   most 0.5 (today 1.53) and the next block (5840, 2784) at most 0.79 (today 0.75 plus 5 %). Failing inputs:
   today's master; `scatter.py control` (a planted cluster must read high).
5. **Whole-frame audit** on the ladder, the dragonfly and the glittering weevil (`stack-1795460665629-8651`, 199
   planes, no highlight frames, never looked at by this lane before its one run), windowed against today, on
   the linear masters (`qf-depthwin/scripts/audit.py`), each measure made to fail first:
   - **Detail:** per 64 px tile with texture (today's fine-band rms over 4 times the frame's smooth-tile
     median), the rms of two band-passes of luma (difference of Gaussians, sigma 0.7 to 1.4 and 1.4 to 2.8
     master px) as a ratio to today's. **No tile under 0.85 in either band**, the 1st percentile reported.
     Control: today blurred by sigma 0.7 px must fail.
   - **Voids:** pixels under half of today's where today is over the frame's 20th percentile of luma, in
     connected components; **no component of 4 px or more**. Control: a planted 3 x 3 hole must be found.
   - **Seams and rings at window borders and depth steps:** the 20 tiles that change most, looked at as native
     crop pairs in one display transform; none may show an edge, ring or blotch that today lacks. ARGUED (eye).
   - **Ground:** the keyed recipes' HDR exports (dragonfly, weevil) keep code 0 in all four 256 px corners; in
     the masters the ground tiles' (today under 1e-3 of white) mean changes by under 1e-4.
   - **Noise in smooth areas:** in the smoothest tenth of the lit tiles, the finest band's rms windowed over
     today, median **at most 1.10**, and no visible grain in the crops. Control: today plus planted noise of
     the same size must fail.
   - **Export pixels moving by 4 PQ codes or more** in the HDR export: reported with where and why (no line).
6. **Off byte-identical** on the GPU fold: the build with the switch unset gives candidate 20's master on the
   ladder (`6816d8d2...`, pinned map), the dragonfly (`75458842...`, pinned map) and the weevil (`20206763...`,
   own solve, as qf-restack rendered it).
7. **The 17 % brighter dim regions** (not a line, a question): compare the dim flat boxes in today, the windowed
   render and single-plane renders at the box's own focus (a plane's own picture is the reference a dim place
   should keep), so as to say whether today is too dark there or the window adds light.
8. **The veil's eye on the close-up** (not a line): reported only if the render queue allows.

If line 1 or 4 fails where the global window passed, the cause is found (which level, which step of the design)
before the design changes, and said.

## 3. What was built (code `ce0f24d1e`, `8c0201141`, `f6bc9aa75`)

| Part | File | What |
| --- | --- | --- |
| Switch | `STREHL_QF_DEPTH_WINDOW=<window.json>` | Default unset: nothing changes. Names a window file; prototype only, not declared in `check-defaults.py` |
| Reader | `crates/strehl-cli/src/merge_cmd/qf-depth-window.rs` | Reads `qf-depthwin-window-v1` (JSON and a file of f32); applies it only to a fold of exactly its frames on exactly its domain; a fold of other frames folds as today and says so; the same frames on another domain is an error. Two tests |
| Hook | `crates/strehl-cli/src/merge_cmd.rs` | After the fold route is chosen: no GPU fold, the render is refused ("the depth window has no CPU fold"); the lateral-colour preview pass is left unwindowed (`8c0201141`, after the first windowed render showed the preview's lateral-colour fit moving by about 0.005 px) |
| Device | `crates/strehl-gpu/src/lib.rs`, `fold.wgsl`, `strict.rs` | `DepthWindow`, `GpuFold::enable_depth_window` (appends the intervals to `consts`, rebinds; the constants' construction moves into `base_consts()` unchanged); kernel `qf_window`, one dispatch per level after `level` and before `accum`, multiplying the shared weight by the admission read bilinearly between cell centres; `gl_cells` multiplies the glint layer's cell weight by level 0's admission when the file asks; the frame index comes from `tag_support` |
| Window maker | `qf-depthwin/scripts/window.py` (not in the engine) | Section 1's cleaning, intervals per level |

Off: no kernel is dispatched, `consts` is built as before, the uniforms are as before (the glint layer's new
parameters are the defaults' zeros). Nothing is listed, sorted or uploaded per frame: the intervals go up once,
the frame index is a uniform. The four-shot CPU fold has no counterpart: owed if the idea goes further.

## 4. Method and machine

- Builds: `scripts/build.sh` (`cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin
  strehl-ui`, lean environment, NASM on `PATH`), exit 0 each, "Compiling strehl-gpu" and "Compiling strehl-cli"
  in each log, no warning. `w1` = `ce0f24d1e` (VERIFIED: the build's tracked diff equals the commit's, the new
  file older than the build), `w2` = `8c0201141`, `w3` = `f6bc9aa75` (VERIFIED the same way).
- Checks (lean environment, `--locked`, never `-q`; MEASURED): `cargo test -p strehl-cli --lib qf_depth_window`
  exit 0, 2 passed; `cargo test -p strehl-gpu` exit 0, 7 passed, device tests ignored as on main; `cargo clippy
  -p strehl-gpu --all-targets --no-deps -D warnings` exit 0; the same on `strehl-cli` exit 101 with main's own
  findings only (8 in the library, 33 in its tests; none in `qf-depth-window.rs` or the hook's lines after
  `f6bc9aa75` fixed the one that was mine); `cargo fmt -p strehl-gpu --check` exit 0; `rustfmt --check` on the
  new module exit 0; `cargo fmt -p strehl-cli --check` lists only main's hunks (none in the hook's lines). The
  CLI's full test suite was not run (only the new module's tests).
- Renders: `scripts/arms.py` (the fusion review's driver with this lane's paths): queue ticket and `gpu.lock`, 27
  GB available and the owner away (`idle.ps1`) at every start, watchdog at 10 GB and on the owner's return, the
  capture's listing compared before and after (equal in every render), a private cache and `LOCALAPPDATA` per
  render, the round's `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`,
  `STREHL_DEPTH_MAP=on`, the desktop's four-shot defaults. Every arm of a capture pinned to one warp map: the
  review's `ladder-s4` and `dfly-s4`, and the weevil's own in-focus map from candidate 20's render here. GPU fold
  in every render. Ledger: [qf-depthwin/tables/ledger.txt](qf-depthwin/tables/ledger.txt).
- Two renders (`Dglob`, twice) were stopped by the watchdog under 10 GB: the first time my own `cargo test` was
  compiling beside it (my mistake), the second time another lane's tests were running their own renders. One
  (`Dwin3`) was stopped when the owner came back and was rendered again later. No output of a stopped render is
  used. A second copy of my batch driver ran batch 6 for a few minutes (`Lwin2` rendered twice, the same
  master); I stopped the copy, which I had started, by its process id and removed its ticket.
- The queue was held from 11:31 to about 11:43 by the root's quiet flag and from 11:43 to 12:02 by the owner at
  the machine; no render of this lane ran then.
- Windows: made by `window.py` from candidate 20's depth maps of the same captures (the review's `L0s`, `D0s`, and
  `Wc20` here), every constant at its section 1 value unless an arm says otherwise.

## 5. Results

The arm judged on every line is **the design as committed** (section 1, `window.py` defaults). Two variants were
tried after the first windowed renders, to find causes, and neither was adopted: `own` (coarse levels windowed
only where the place's own cell is, after the first audit showed coarse bands from other frames than the fine
bands at open places) and `narrow` (w0 2, taper 2, with `own`, after the cluster stayed). Every render is in the
ledger.

### Off is byte-identical (line 6)

MEASURED, master SHA-256 against candidate 20's:

| Capture | `w1` | `w3` | Candidate 20 |
| --- | --- | --- | --- |
| Ladder (pinned) | `6816d8d2b1a51015` | `6816d8d2b1a51015` | `6816d8d2b1a51015` |
| Dragonfly (pinned) | `754588422a1482eb` | `754588422a1482eb` | `754588422a1482eb` |
| Weevil (pinned to its own in-focus map) | `20206763fa66fb21` | `20206763fa66fb21` | `20206763fa66fb21` (own solve) |

Also the ladder unclamped, `w1` with `STREHL_HULL=unclamped`: `faf19c51...`, equal to the review's `Lunc`.
**Line 6: PASS.**

### The ladder (lines 1 to 3), MEASURED

`scripts/lines.py` on masters of one framing (`Loff` today, `Lwin2` the window as designed, `w2`; `Lwin3` with
`w3` gave the same master, `01ef5325...`). Controls first (`lines.py control`): the review's `Lunc` reads edge over flat 1.326
(line 1 must and does fail on today unclamped); today's stripe boxes scaled by 0.9 read 0.900 (line 2 fails as
it must); the review's `Lw5` reads 110 magenta px through `window-measure.py` (line 3 fails as it must).

| Arm | Edge / flat 1, unclamped (line 1, at most 1.10) | Clamped | Edge green per 10 000 px | Stripe p99 / median, body and beside, over today | Magenta px (line 3, at most 20) |
| --- | --- | --- | --- | --- | --- |
| today (`Loff`, `Loffu`) | 1.326 | 0.803 | 171 | 1 | 9 |
| window (`Lwin2`, `Lwinu`) | **0.910** | 0.907 | 134 | 1.020 / 1.100 body; 1.020 / 0.939 beside | **53** |
| `own` variant (`Lown`) | | 0.961 | 149 | 1.007 / 1.048; 1.015 / 0.947 | 53 |
| narrow (`Ln`: w0 2, taper 2, `own`) | | 0.971 | 152 | 0.996 / 1.104; 1.012 / 0.932 | 102 |

- **Line 1: PASS** (0.910). As with the review's global windows, clamped and unclamped read the same (639 and
  640 any-colour points): the reconstruction no longer falls under the frames' floor, so the clamp no longer
  acts. In the crop the speckle band along the stripe is gone and the band shows the elytron's even texture to
  its edge, as the global +-5 window does (owner pairs 01 and 02).
- **Line 2: FAIL as written.** The stripe itself holds: p99 +2 %, p90 +5.0 % (body) and +3.2 % (beside), the share
  over 4 x white +4 % and +2 %. The medians move by +10 % and -6 %, but the medians of these boxes are the dim
  surround (0.12 to 0.31 of white against the stripe's 6 to 24): they move because the band beside the stripe
  is no longer held at the frames' floor. The line's statistic was mis-chosen; by its letter it fails.
- **Line 3: FAIL** (53 against at most 20; today 9). Not a fault of the per-place form: the review's global
  window about the patch's own focus (90..110, `Lp10`) reads 39. Diagnosis below.

### Why the pink patch returns (MEASURED, `w2`, windows edited with `winedit.py`)

The patch's cells are known and windowed at 91..109 at fine levels (its own depth map reads 86.5 to 104.7 over
its 41 px). Opening a 300 px square about it:

| Opened at the patch | Magenta px |
| --- | --- |
| nothing (`Lwin2`) | 53 |
| levels 0 and 1 (`Lpf`) | 21 |
| levels 2 to 6 (`Lpc`) | 22 |
| every level (`Lpo`) | 9 (today's) |

So the window at the patch, at fine and coarse levels alike, is what brings the magenta rims back; opening it
restores today exactly there and leaves line 1 unchanged (0.903). The patch is a fused, clipped plateau: what
suppresses its false colour today is the average over frames far from its focus. ARGUED: at fused highlights,
fewer frames in the fold let each frame's colour error through. The same class shows on the dragonfly below.

### The dragonfly (line 4), MEASURED

`scatter.py box` (control: `scatter.py control` on today's block plants a cluster and reads high, as recorded by
qf-fusion; today's block itself reads 1.529).

| Arm | Cluster block (5776, 2752), at most 0.5 | Next block (5840, 2784), at most 0.79 |
| --- | --- | --- |
| today (`Doff`) | 1.529 | 0.751 |
| window (`Dwin`, `w1`) | **0.631** | 0.735 |
| window (`Dwin3`, `w3`, final) | **0.629** | 0.740 |
| window, hull clamp off (`Dwin3u`) | 0.633 | 0.776 |
| the global 73..83 through this lane's mechanism (`Dglob3`: every cell, every level, taper 0.5) | 0.864 | 1.298 |
| `own` variant (`Down`) | 0.631 | 0.749 |
| narrow (`Dn`) | 0.641 | 0.718 |
| the review's global 73..83 (`Dw5`, own solve, registered) | 0.28 | 0.68 |

**Line 4: FAIL** (0.63 against 0.5; the next block passes). The cluster is reduced, not removed: the crop shows the
red, magenta and blue blocks smaller and fewer, a pink-white glint left. Narrowing the window (w0 2, taper 2)
changes nothing (0.641), so it is not the window's width at fine levels. The hull clamp is not it either (0.633
unclamped). The decisive arm: the review's global window 73..83 made through this lane's mechanism, which
windows the selection only, reads **0.864** (the next block 1.298), against the review's own global window
(only planes 73..83 decoded, so the ensemble's sums, its blend toward the plain mean, the mean fallback and the
hull all see 11 planes) at 0.28. So the step of the design that keeps the cluster is the one stated in section 1
as "left as today": **the ensemble's blend toward the plain mean of every frame, and the mean fallback**, which
still carry the far frames' fine coefficients at the glint (ARGUED from these arms; the two were not separated,
and the global arm also solved its own alignment). The per-place window does better than a global window made
the same way (0.63 against 0.86) because it admits the place's own neighbours' focus.

### Whole-frame audit (line 5), MEASURED

`scripts/audit.py`, controls first (`audit.py control` on today's ladder, `audit/L2-ctl-*`): today against itself
reads 1.000 everywhere, 0 voids; today blurred by sigma 0.7 px puts 452 of 454 textured tiles under 0.85 (detail
fails as it must); 20 planted 3 x 3 holes are found (18 voids, 17 holes of 4 px or more; two fell on unlit
pixels); planted white noise of sigma 0.008 where lit reads a smooth-tile noise ratio of 1.325 (the 1.10 line
fails as it must). How the measures are fooled: the void count cannot tell a hole from the removal of a haze,
so a second count, **holes** (a void that is also under half of the arm's own 9 x 9 median, where today is not
itself a hole), was added after the first audit and made to fail the same way (planted holes 17 of 18 found,
blur 0, noise 13 550); the noise measure reads a tile that today held flat at the frames' floor as "noise up".

| Measure | Ladder (`Lwin2`) | Dragonfly (`Dwin3`; `Dwin`, `w1`, the same within 4 components) | Weevil (`Wwin3`, held out) |
| --- | --- | --- | --- |
| Textured tiles under 0.85 (line: none) | **9** of 454 (band 1 p1 0.626) | **15** of 911 (p1 0.857) | 0 of 51 (p1 0.995) |
| Smooth lit tenth, noise ratio median (line 1.10) | 0.999 | 1.013 | 0.996 |
| Voids, components of 4 px or more (line: none) | **104** (largest 181) | **1 405** (largest 10 221) | **75** (largest 422) |
| Holes, components of 4 px or more | 3 (largest 8) | 101 (largest 46) | 2 (largest 15) |
| Dim tiles (today under 1e-3), largest change of the mean (line 1e-4) | **3.8e-4** (10 tiles over; under 2e-4: 4.9e-5) | 1.0e-4 | **3.8e-4** (20 tiles over; under 2e-4: 4.8e-5) |
| Share of the frame changed (over 3 % and 0.002) | 1.8 % | 3.5 % | 0.33 % |

What the eye finds at the listed places (native crops, one transform, `pair.py`):

- **Voids are mostly a gain: glare removed.** The dragonfly's largest components (10 218 px at (5311, 1564), 3 233
  px at (2588, 2856)) are grey-green haze from a defocused glint lying over the wing cells and a vein today; the
  window removes it and the cells and vein show through (owner pair 2). The ladder's (5519, 1291) is a pale blur
  blob on the elytron's rim today, gone with the window. By the line's letter: FAIL.
- **Holes are a real harm, small: deep-blue rims on saturated cyan glints** on the dragonfly ((6750, 1632),
  (9066, 1632): a dark blue band along the lower edge of a cyan glint, darker than today's fringe) and a darker
  core in a blue glint streak on the ladder ((4574, 2141), 8 px). The same class as the pink patch: fused,
  saturated glints with fewer frames.
- **Detail lost at thin structures over another depth.** The dragonfly's worst tiles ((7872, 1152), (6784,
  1664)) are a vein crossing the wing membrane and a fine yellow-green filament beside a glint: the window
  follows one surface's depth and the vein or filament, in focus some planes away, comes out softer or fainter.
  The ladder's worst tiles ((2112, 5056), (7104, 5184)) are defocused, messy regions (legs and glints, the map's
  depth 56 to 124 within 150 px, scattered known cells among unknown ones): sharp green specks there are
  replaced by a smoother rendering; which is truer is not known.
- **The held-out weevil** (no highlight frames, run once): almost nothing moves (0.33 % of the frame), no
  textured tile loses detail (worst 0.995), noise unchanged; its largest void (422 px at (4726, 4890)) is a green
  defocused glow at the body's edge removed, its largest hole (15 px at (2594, 3202)) a faint defocused streak
  beside the dark edge of a blue scale field turned darker. Seen at native scale, crops in `look` not kept.
- **Dim tiles:** the ladder's 10 tiles over 1e-4 are dark subject at 0.6 to 0.9e-3 of white (the defocused leg
  region above), not the ground; tiles under 2e-4 move by at most 4.9e-5. By the letter: FAIL on the ladder.

**Line 5: FAIL** (detail at thin structures across a depth step, holes at saturated glints, and the void count
by its letter); the ground and the noise hold.

### The 17 % brighter dim regions (question 7), MEASURED

`level17.py`: each box registered to today **per box** (phase correlation over 512 px about it), because renders
that solve their own alignment differ in scale as well as position, and the review's single global shift was
measured 500 to 1 500 px away from the flat boxes.

| Master | Band edge G | Flat 1 (focus 92.4) | Flat 3 (93.7) | Flat 4 (85.3) |
| --- | --- | --- | --- | --- |
| today (`L0s` = `Loff`) | 0.0445 | 0.0406 | 0.0414 | 0.0356 |
| today unclamped (`Lunc`) | 0.0285 | 0.0406 | 0.0414 | 0.0356 |
| global +-5 (`Lw5`, the review's) | 0.0520 | 0.0408 | 0.0419 | 0.0395 |
| plane 93 alone (`P93`, `rv2`) | 0.0529 | 0.0393 | 0.0395 | |
| plane 85 alone (`P85`) | | | | 0.0298 |
| per-place window (`Lwin2`, same framing as today) | **0.0535** | 0.0405 | 0.0413 | 0.0358 |

- **At the band edge today is too dark**, held at the frames' floor: the reconstruction under-shoots (0.0285
  unclamped) and the clamp sets it to the lowest of 135 frames. The window gives the in-focus plane's own level
  (0.0535 against plane 93's 0.0529).
- **On the flat dim boxes nothing moves** (-0.2 % to +0.6 % with the window). The review's +17 % there was the
  registration: its single shift misplaced boxes far from where it was measured (flat 1 read 0.006 in `Lw5`, a
  box on the ground). Registered per box, the global +-5 window moves flat 1 and 3 by +0.5 % and +1.2 %, and
  flat 4, 8 planes off its focus, by +11 %.
- Single planes read 3 to 16 % under today at the flat boxes; a single plane is unrestored and its median over a
  textured box is not the stack's, so they bound, not set, the reference there. UNVERIFIED which is truer.

So the window adds no light on smooth dim surfaces, and the one place it brightens is the place today darkens.

### The veil on the close-up (question 8)

Not run: the queue was taken by the root's quiet flag from 11:31 (only lane qf-pinned rendering). ARGUED from the
design: at the eye's edge the coarse levels admit both surfaces (the footprint holds both), so the base and coarse
bands, which carry the veil, stay close to today's; no change at the eye is expected beyond its fine levels.

### Finished pictures (rule 57), MEASURED and seen

HDR exports with each published recipe and speed (`strehl-cli develop <master> --recipe <recipe> --hdr
--color-space rec2020 --quality 100 --speed <s>`, candidate 20's package, scratch `LOCALAPPDATA`); today's are
qf-restack's files of the same masters. Control: my export of today's ladder master equals qf-restack's file in
every pixel (0 px moved). Web: the quality hunt's `web.py` emulation (Mitchell to 2546 px and the preset's
sharpening, no AV1 step; DERIVED). Pairs in [qf-depthwin/owner-pairs/](qf-depthwin/owner-pairs/), one mapping for
every panel (PQ code / 769, 8 bit), origins in each file's own pixels, captions in `captions.txt`.

Ground: the keyed recipes' exports (dragonfly, weevil) keep code 0 in all four 256 px corners with the window, as
today (MEASURED). **The ground line holds.**

| Picture | HDR px moving by 4 codes or more | Web px | Where, and why |
| --- | --- | --- | --- |
| Ladder (`Lwin2`) | 8.4 % | 6.9 % | Lit elytra beside the speculars: the band no longer held at the floor, and today's whitish glow round speculars weaker (tiles brighter by +10 to +16 codes on average, sd 14 to 31); 2.9 % of the dark ground and shadow (today under code 64) |
| Dragonfly (`Dwin3`) | 25.1 % | 25.9 % | The wing: 87 to 90 % of its mid-tone pixels (today codes 64 to 400) move, lighter by +6 to +8 codes on average (+21 in the most changed tiles, sd 29 to 34); the glare round glints removed (pair 08), the cluster partly mended (06), blue rims at saturated glints (10). Why the membrane lightens is not isolated; whether it is truer is UNVERIFIED (no single-plane reference read there). Ground under code 64: 10 % move, +1 code |
| Weevil (`Wwin3`, held out) | 5.1 % | 3.7 % | Dim tones (today codes 64 to 200): 31 % move, +1.1 codes on average (+7 to +9 in the most changed tiles, a dark area a little lighter, pair 13); lit scales 5 to 9 % (pair 14 unchanged to the eye); ground 0.8 % |

## 6. Cost (an observation, not a rule 51 timing)

One render each, `total` from the engine's log, the GPU fold, other lanes' tests sometimes running beside them
(host load not controlled): ladder plain 53.1 s, windowed 53.0 s; dragonfly 54.3 s and 54.6 s. The window's own
work, one small kernel per level per frame, does not show at this resolution. The extra pass is the plain render
that measures the depth map (about the same wall time again, 53 s here) plus `window.py` (3.6 s). In a product the
plain render is the capture's first render anyway; a later render could read the stored map and pay only the
window's making.

## 7. Verdict

**The idea is sound for smooth surfaces and fails at fused highlights and at thin structures across depth.**

- **Where it works** (MEASURED, seen): the ladder's speckle band is gone (line 1, 0.910 unclamped, the clamp no
  longer acting) and the band takes its in-focus plane's level; on the dragonfly the grey glare of defocused
  glints over wing cells and veins is removed over large areas; the cluster shrinks (1.53 to 0.63); plain
  textured surfaces are unchanged; the ground holds.
- **Where it fails** (MEASURED, seen):
  1. **Fused, saturated highlights.** The pink patch returns (53 px), saturated cyan glints get deep-blue rims,
     and the cluster keeps part of its colour. Opening the window at the patch restores today exactly. Fewer
     frames let each frame's colour error at fused, clipped sites through. The global window shows the same at
     the patch (39), so it is not the per-place form's fault. The cluster's remainder sits in what the window
     leaves as today (the ensemble's blend toward the plain mean of every frame, the mean fallback; `Dglob3`).
  2. **Thin structures across a depth step** (a vein over the wing membrane, a filament beside a glint, hairs in
     a defocused tangle): one depth per 8 px cell follows the larger surface and the thin structure, in focus
     elsewhere, comes out softer. The design opens the coarse levels at steps but not the fine ones.
- **Not explained:** on the dragonfly a quarter of the HDR export moves by 4 codes or more, the wing's mid tones
  lighter by +6 to +8 codes on average. Part is glare removed and texture reshuffled; whether the lift is truer
  is UNVERIFIED.
- **The line between them:** places whose map is one confident surface and that hold no fused, saturated glint.
  What each side needs: smooth surfaces need nothing more; fused highlights need the window opened (or a fused
  site excluded from it) at fine levels, which conflicts with the cluster, itself a fused glint; thin
  structures need two candidate depths per cell (the depth guide's surface map already keeps two) and a window
  that is the union of both intervals.

## 8. What a product version would still need, and its size

- The window made in the engine from the stored member-1 plan's map (no script), cached with the capture, and a
  first-render route (the plain fold first, or a pre-pass): 2 days.
- The two fixes above, each proven on a whole-frame audit first: a two-interval window where a cell has two
  peaks (kernel and maker), and a fused-highlight rule: 3 to 5 days, with no guarantee the cluster and the patch
  can both be met.
- The four-shot CPU fold's mirror and a parity test against the GPU fold: 2 days.
- The ensemble's blend toward the plain mean and the mean fallback windowed too (the cluster's remainder points
  there; the hull does not matter, `Dwin3u`): a per-coefficient admitted-frame count beside the mean's sum,
  on the device and the host: 2 days with its arms.
- A rule 51 timing, a review: 1 to 2 days.

About **10 to 13 days** after a step 0 that passes the two fixes. ARGUED.

## 9. The three weakest points (for the reviewer)

1. **The void and hole classification is my eye on about ten places, and the dragonfly's wide lift is not
   explained.** I call the dragonfly's large void
   components glare removed and the blue rims harm; 1 407 components were not each looked at. A reviewer should
   sample components at random and also test whether the removed glare was glare (against single in-focus
   planes) and not the wing's own sheen, and read single planes where the wing's mid tones lift (+6 to +8
   codes over a quarter of the export).
2. **The depth map is used as it stands**: member 1, one peak per 8 px cell from two Gaussian bands, contrast
   capped at 50. Its accuracy was not checked at points; where the window harms, a wrong single depth is the
   argued cause, not a measured one.
3. **The cluster's remaining 0.63 is not explained.** Narrowing the window does not move it; the diagnostic that
   that ran (`Dglob3`) points at the ensemble's blend toward the plain mean and the mean fallback, but those two
   were not windowed in any arm here, so the cure is argued, not shown.

## 10. Not done or not checked

- The four-shot CPU fold (no counterpart; refused); any rule 51 timing.
- The veil on the close-up (queue time).
- Only three captures; the held-out weevil was run once.
- Line 2's statistic was mis-chosen (box medians of the dim surround); line 5's void count cannot separate a hole
  from glare removed (the hole count was added after the first audit, and is reported beside it, not instead).
- Highlight fusion's companions and the glint layer were windowed together; their separate effects were not
  isolated (`glint` in the window file can turn the glint layer's part off).

## 11. Kept and deleted

In git: this record, `qf-depthwin/` (scripts, tables, window maps, crops and owner pairs with captions). Scratch
`C:\strehl-scratch\impl\qf-depthwin\`: the masters the crops come from and the exports are kept for the review
(`work/Loff`, `Lwin2`, `Lwinu`, `Lpo`, `Lpf`, `Lpc`, `Doff`, `Dwin`, `Dwin3`, `Dwin3u`, `Dglob3`, `Woff`,
`Wwin3`, `P93`, `P85`; `exports/`; `win/`), about 13 GB; other masters deleted after their numbers were recorded. The worktree's `target` is left. No
key-holding file was opened; the three recipes are qf-restack's scratch copies.
