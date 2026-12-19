# Review of qf-fusion (quality fixes of 2026-12-18)

Independent review of the lane's record `qf-fusion.md` at its head `3120d68b4` (code `8fb72c695`), with the
lane's later CPU-fold proof (`e17bfe7b1`, record only) read from its worktree. Reviewer's branch
`impl/qf-review-fusion`. Work ran from 05:58 to about 08:00 on 2026-12-19; no build, test or render while the
root's quiet flag stood (until 06:23). Every render under a queue ticket and `gpu.lock`, 27 GB available to
start, the owner away at every start (`idle.ps1`: `idle_s` over 75 000, `wow=0`), a watchdog at 10 GB (never
fired; lowest available 14.2 GB). Every capture's listing was equal before and after each render. Scripts and
tables in [qf-fusion/](qf-fusion/), crops with captions in the same folder. Evidence labels as in `AGENTS.md`.

## Verdict (G)

**(3) Wrong repair.** The knee is a mask over the band edge, not a repair of its cause, and it costs the picture
in places the lane did not look: it draws violet into the ladder's fused stripe and into a dark reflection
beside it, changes 3.6 % of the ladder's and 8.1 % of the dragonfly's HDR export by 4 PQ codes or more (darker
glow over hundreds of pixels beside fused highlights), and on a held-out capture with no speckle (the green
scarab) it removes nothing and dims glint peaks over 16 x white by 6 % at the median. It should not be timed,
not go into a candidate, and not be turned on. Kept off it is harmless (off is byte-identical, three captures).

- **The ladder version of the green-gold scarab: not fit to replace the published file** with or without the
  knee. Candidate 20 has the speckle; knee 4 trades it for violet; fusion off brings back the pink patch.
- **The dragonfly: no change from qf-restack's verdict.** The knee leaves the cluster as it is (1.53 -> 1.58);
  publishing with the cluster or waiting stays the owner's call.

The worst thing found first: `qf-fusion/01-cost-ladder-hdr-violet-*` (the knee's violet streak in the finished
HDR file), then `04-cost-*` (lilac in the stripe's gaps). The clearest gain: `02-gain-*`.

## A. The speckle's mechanism

**What the lane's numbers already say (DERIVED from its own table).** Selected minus mean, summed over levels 4
to 7 at the band edge: fusion on -0.0107 of white, fusion off -0.0344, knee 4 -0.0309. The coarse selections
under-shoot least **with** fusion. The record's sentence "large terms that should cancel and the band-wise
selections do not cancel them" is true in every arm and worst without fusion, so it cannot be what fusion adds.

**The test that refutes the lane's cause, and ran** (MEASURED, `tables/dump-whatif.txt`). Three finish dumps
of the ladder from my own build `rv1` (the lane's head, below), restoration off, host finish, a wider region
than the lane's (master 5000..5800 x 4500..5100): fusion on, fusion off, knee 4; masters `5035f906...`,
`7bb679a8...`, `8a2f5e57...` (the first and third equal the lane's). `dumpwhatif.py` re-clamps each dump's own
pre-clamp planes to its own hull after a constant shift, and counts with the lane's rule. Control first: the
dump's post equals clamp(pre) to 0.0 in all three. If the stripe's fused height made the speckle, moving the
fusion-off reconstruction up would not make it; if a partly engaged clamp makes it, it would:

| Edge box (5500, 4760, 80 x 230), green speckle per 10 000 px | shift -0.02 | 0 | +0.005 | +0.015 | +0.03 |
| --- | --- | --- | --- | --- | --- |
| Fusion on (held at the floor 0.71 unshifted) | 69.6 | 138.6 | 130.4 | 70.1 | 39.1 |
| Fusion off (held 0.95) | 13.6 | 55.4 | 70.7 | 104.3 | 110.9 |
| Knee 4 (held 0.94) | 13.0 | 81.5 | 111.4 | 129.3 | 81.0 |

The beside-the-leg box (5130, 4610, 200 x 60) behaves the same (fusion off +0.03: 47.5 -> 134.2). Every arm
gives the speckle when its reconstruction sits just under the per-pixel floor, and none gives it when the
reconstruction is far under it. **The speckle is the clamp half engaged: the fine bands' selected texture shows
through wherever the reconstruction rises past the floor.** Fusion only changes where the reconstruction sits.

**Repair or mask: a mask** (MEASURED). The knee moves the coarse bias at the band edge from -0.0107 to -0.0309
(mostly the base level, -0.0003 -> -0.0133) and the held share from 0.71 back to 0.94: the clamp then draws the
band as the minimum over 135 frames, smooth and about 12 % under the frames' mean (floor 0.030 against mean
0.034). The cause, the selection's negative bias beside a bright edge, is made larger, not smaller.

**Inside the stripe the same mechanism runs the other way** (MEASURED, the dumps' box (5376, 4800, 60 x 60)):
with fusion on, 46 % of the fused stripe's pixels are held at their floor (the reconstruction under every
frame), and the box counts 636 speckle per 10 000 px; the knee holds 25 % and counts 117; fusion off 1 % and 11.
So the knee also lifts the stripe's body (median luma of tile (5376, 4800) 4.17 -> 7.82 x white): a change of
the fused highlight itself, not only of the band beside it. The lane's controls did not cover the stripe body.

**A smaller or more principled repair?** None found; two candidates tested and refuted:

- Averaging the coarse bands (the existing switch `STREHL_PYRAMID_MEAN_COARSE`). What-if on the dumps (levels
  4 and coarser from the frames' plain mean): all three arms land inside the hull (held 0.19) and still count
  107 (green). Real render `Lmc3` (candidate 20, `MEAN_COARSE=3`, owner's settings, `d6911953...`): band edge
  148.4, the whole frame +4.8 % green speckle, 41 tiles up by 40 px or more. Not a repair (MEASURED).
- Unclamped, the band counts 316 to 524 in the three dumps (and qf-restack's arms 371 / 542 on the masters).

What this says (ARGUED): the band's "true" rendering is not available from this fold. Free of the clamp, its
fine bands carry per-coefficient selection texture in a dim, featureless band (the `AGENTS.md` invariant: a
regularized selector is still a selector); clamped, it is the frames' minimum. A repair belongs to the fold's
per-band consistency beside large edges (the lane's own section 8), not to the fused values.

## B. Whole-frame audit of knee 4 against candidate 20

**Instruments and their controls.** `wfspeckle.py`: per 64 px tile, a pixel over 1.5 x its 7 x 7 median in any
of R, G, B, over 0.02, luma under 2 (plus the lane's green rule). Controls (MEASURED): the known-bad band edge
reads 566.8 (any) / 171.2 (green, the lane's number); the known-clean box inside the band 4.3 / 1.7; a ground
box 0 / 0; 40 planted green points at 2 x their median found 40 of 40, in the band and on the ground. It is
fooled by real glitter (the whole ladder holds 772 572 such pixels), so only differences between arms are read.
`audit.py` (change, glint peaks, hue of bright colours, rims around Y > 4, ground): on a 2048 px crop of the
ladder against itself every measure reads exactly no change; against a copy with planted faults (glints x 0.8,
red x 1.25 in bright pixels, the 1-4 px ring x 0.85, +0.001 on a ground tile) each measure moved as planted
(peak p50 0.835, hue 0.32 stops, ring 0.766, ground 1.4e-4). `violet.py` reads 0 on a master against itself.

Ladder, knee 4 (`e9a74924...`, equal to the lane's) against candidate 20 (`6816d8d2...`), masters (MEASURED,
`tables/audit-ladder-k4.txt`, `speckle-maps.txt`, `violet.txt`, `exports-diff.txt`):

| Measure, whole frame | Result |
| --- | --- |
| Speckle | any 772 572 -> 761 082 (-1.5 %); 78 tiles down by 40 px or more, none up; green up in 3 tiles on the stripe (x 4864) |
| Tiles changed over 5 % / 20 % | 255 / 33, the top ones the stripe itself (5312..5376, 4736..4864) |
| Glint peaks (355 over 2 x white) | median 1.000, p1 0.867; over 16 x white median 0.962, p5 0.838 |
| Glint texture (79 of 50 px or more) | sd of log2 Y ratio p5 0.941, median 0.994 |
| Hue of bright colours (125 212 px) | 28 693 moved over 0.25 stops, 8 293 over 0.5; top tiles all on the stripe |
| Violet (both R/G and B/G up by 0.15 stops) | 59 121 px (4 897 over 0.5 of white); fusion off 167 905 |
| Rims, ring 1-4 px of Y > 4 | x 1.25 (51 % of it brighter by over 5 %): a wider glow |
| Ring 64-256 px | x 0.985 (7.8 % darker by over 5 %): the band held at its floor again |
| Ground (10 586 dark tiles) | mean 6.10e-5 -> 6.06e-5, largest change 7.0e-4 |
| HDR export | 3.63 % of px moved by 4 codes or more; tile (5632, 5120) -19 codes on average, 98 % of it moved |

Dragonfly, knee 4 (`1ec3a6ab...`) against candidate 20 (`75458842...`), not the capture the knee was chosen on
for the speckle: speckle -0.6 %; 496 tiles over 5 %; glint peaks p1 0.84, the lowest 0.64 at (6546, 1433),
over 16 x white median 1.05 (p5 0.87, p95 1.18); 21 119 bright px moved over 0.25 stops; violet 60 253 px; ring
1-4 px x 1.28, 4-16 px x 1.18; ground unchanged (largest 8e-5; both HDR files' corners 0); the HDR export moves
8.06 % of px by 4 codes or more, 30 % of the dim picture (codes 64..400), the glow beside the cyan bands darker
by over 10 codes across several hundred pixels (`diffview.py`, seen). The lane's "elsewhere under 3e-7" holds only
more than 256 px from anything over white, which on this wing is little of the picture.

The held-out capture: **the green scarab** (`stack-1796268703331-23913`, fused at ratio 79 to 82, glints to 28
x white, 35 000 px over 4 x white beside the pitted elytra), chosen because the lane did not use it and because
it is the case the lane asked to be attacked: fused glints between 4 and 13 x white beside dim structure. Knee 4
(`ba5de707...`) against candidate 20 (`af2f8af5...`): speckle -0.3 % (none of the fault to remove); 247 tiles
over 5 %; peaks over 16 x white median 0.936 (p5 0.867), 8..16 x median 0.965; 30 274 bright px moved over
0.25 stops; violet 5 264 px; its HDR export (speed 0, the published recipe) moves 1.97 % of px by 4 codes or
more with no 256 px tile shifted by over 2 codes on average. At its two worst hue tiles the crops at T3 show no
difference I could see (seen, `look`, not kept). Banding: no stripes in any difference map seen (ARGUED by eye; no measure built).

## C. The knee value, swept on the green scarab

MEASURED (`tables/gs-sweep.txt`), all on the same pinned in-focus map; candidate 20 is the reference.

| Knee | 16 | 8 | 4 | 2 | 1 | fusion off |
| --- | --- | --- | --- | --- | --- | --- |
| Speckle (any), change | 0.0 % | 0.0 % | -0.3 % | -1.2 % | -3.1 % | -1.9 % |
| Tiles changed over 5 % | 0 | 17 | 247 | 917 | 1 802 | 3 003 |
| Peaks over 16 x white, median | 1.000 | 0.971 | 0.936 | 0.906 | 0.879 | 0.071 |
| Bright px moved over 0.5 stops | 235 | 4 143 | 17 053 | 35 773 | 49 012 | 91 600 |
| Violet px | 1 | 471 | 5 264 | 23 384 | 52 711 | 290 943 |

Cost rises steadily with the knee and there is no gain to set against it on this capture. On the ladder the
speckle switched between 8 and 4 because that is where the band-edge reconstruction crosses its floor (section
A): 4 is the dose that pushes one box under the clamp, not a property of fusion. It is tuned to that box.
Against fusion off (66.3) and the published look: knee 4's 62.0 equals fusion off in that box only; in the
finished file it leaves a sparser blue-grey speckle (`02-gain-*`) and adds violet (`01-`, `04-`).

## D. The dragonfly's cluster

**In the lens and scene, not the assembly** (MEASURED, `tables/raw-dfly-cluster-colour.txt`). The RAWs read
directly (`qfr-rawdump`, qf-review-restack's diagnostic binary, SHA-256 `3ecab880...`; 632 frames, the
highlight groups of every plane and the base groups of planes 50 to 120; `rawclr.py`): within 10 photosites of
(5768, 2752), the glint's white-balanced colour in the unclipped highlight frames runs with focus. Glint peak
at plane 83 (G 1075 DN); log2 R/G +0.10..+0.27 at planes 51..76, +0.28..+0.48 at 78..83, +0.71..+0.86 at
85..92, +0.6 at 101. The four members of each group agree within 0.05 stops except at planes 78 to 83, where the
glint is smallest and one shot's Bayer sampling differs (up to 0.26). A single shot has no assembly, so the
colour change with focus is optical (axial colour or the specular angle), and no member holds red, magenta,
blue and yellow side by side.

**Made by the fold**: the cluster's pixels swing between about 0 and 5 x white in green within 1 to 2 px (seen
in the master's values), with red-blue-yellow blocks; none of the frames has that, so it is made where fine
coefficients from frames at different focus are summed. "Made at levels 0 and 1" is right but says little: a
2 px pattern can only live there. The lane's "knee 1 to 0.43" is block-local: the same render reads 1.05 one
block over, at (5840, 2784) (MEASURED, `scatter.py box` over 128 px), and the crop still shows the cluster.

**A narrow repair: none found.** An offline prototype widened the colour-carry's chroma smoothing to 2 px inside
the fused glints only (`chromawhatif.py`). In the engine's form (smoothing R - G and B - G) the cluster box
rose 1.53 -> 1.67 and the cyan glint 0.67 -> 1.07 (differences overshoot beside glints many times brighter than
their surround). In ratio form the cluster fell to 0.50 but black cores and red fringes appeared at other glint
edges ((7090, 1150), seen). Neither is safe (MEASURED, crops seen, not kept). "No safe fix" stands.

What each option costs (MEASURED, `03-left-*`): leave it (one 10 x 12 px cluster, plain at native scale);
knee 1 (cluster moved, not removed; violet 60 607 px of which 19 517 lit; the lane's glow and core costs);
fusion off (cluster gone, the glint a large white plateau and the cyan lost, as the published file).

## E. Code and off identity

**Off identity** (MEASURED, my build `rv1` = the lane's head `3120d68b4`, `cargo build --locked --release -p
strehl-cli --bin strehl -p strehl-ui --bin strehl-ui`, exit 0, "Compiling strehl-core / strehl-gpu /
strehl-cli" in the log, `strehl.exe` SHA-256 `0732b90f...`; GPU fold, owner's settings):

| Render | Master | Against |
| --- | --- | --- |
| Ladder, unset, pinned map | `6816d8d2b1a51015` | candidate 20: equal |
| Dragonfly, unset, pinned map | `754588422a1482eb` | candidate 20: equal |
| Green scarab, unset, own solve / its pinned map | `af2f8af5f5405132` both | candidate 20 (qf-restack): equal |
| Ladder, knee 4 | `e9a74924b79938ab` | the lane's `fix1` render: equal |
| Dragonfly, knee 4, CPU preparation (`STREHL_GPU_PREP=off`) | `1ec3a6ab18103370` | the device preparation, knee 4: equal |

**By construction** (VERIFIED by reading `8fb72c695`): unset, `knee_compress` returns its input, so the CPU
blend is `x * keep + (k * v) * w` as before; `fused_variance_knee(.., Knee::OFF)` calls `fused_variance` with the
same arguments; `expand_planes` returns at once when no frame noted a knee; on the device the flags' knee bits
are 0, so `kv = p.f.z * v` and `work = work * keep + kv * wt` (the old expression), and `hl_variance` has
`p.g.z = 0`, so `kneed` is false. Mirror: the knee level is `m as f32 * full` on both sides (`p.f.w` is
`f.full`); log via the portable `ln` / `exp` and one f64-rounded division on each; the linear inverse and slope
match.

**The root's question: is knee 1 on night 11 enough for CPU and GPU agreement at knee 4?** Yes, with my
cheaper arm (DERIVED). The knee lives only in the preparation (blend and variance) and the host's expansion;
the fold's accumulation never sees the knee value. `m` enters only as `kk = m * full`, and knees 1 and 4 run the
same branch (`kv > kk`, the log curve). So the lane's knee-1 CPU-fold = GPU-fold row proves the fold folds
compressed values alike, and the remaining knee-4 risk is the preparation's arithmetic, which my dragonfly arm
(CPU preparation = device preparation at knee 4, owner's settings, restoration on) and the lane's ladder arm
(restoration off) both show bit for bit.

**Defects and risks** (VERIFIED by reading unless said):

1. A region repair with the knee on fails the render **after** the whole fold (the `ensure!` sits after the
   merge, `merge_cmd.rs` line 12097), and `note_knee` runs for every frame with a fusion plan,
   reached or not. Default on, every re-stack of a fused capture whose recipe holds a region with a source
   range would end in an error. A blocker for "on"; the check belongs before the fold.
2. The restoration's reference tiles are gathered through `apply_planes` (the columns consumer returns after
   it), so their fused samples are compressed and never expanded. The member-1 plan refuses tiles over 0.8 of
   the base's range, so no reference tile holds a sample over the knee on the default path (ARGUED; both
   ladder logs show the same plan, 84 of 200 refused); the merged-planes fallback (fewer than the minimum cool
   tiles) judges at the fused ceiling and could admit one (UNVERIFIED).
3. The fold averages compressed values and the expansion is convex: expand(mean f(x)) is under mean(x) wherever
   frames disagree. Each channel is compressed by its own level, so green (the largest) loses most: the
   violet. ARGUED as the mechanism of the violet; MEASURED that the violet is there (section B).
4. `KNEE_USED` is process-global, reset only in `report_use`; an early error return (item 1) leaves it set.
   Harmless while each render is its own process; a risk for any in-process re-render.
5. Diagnostics: `pyramid-qf-dump.rs` is inert when unset (one `std::env::var` per finish call, `None`), but it
   panics on a malformed ROI, writes anywhere it is pointed, and is not in `check_environment`;
   `STREHL_QF_FUSE_FRAMES` silently changes which frames fuse; `STREHL_QF_FRAME_DUMP` adds a hook to every
   frame load. They do not belong in a shipped build as they stand: drop the frame dump and the frame filter,
   and keep the finish dump only behind a cargo feature (as `native-*` diagnostics are) or drop it.

**Checks** (`checks.sh`, lean environment, every `STREHL_*` unset): see section H.

## F. Rule 57: the finished pictures

HDR exports with each published recipe and preset (`develop --hdr --color-space rec2020 --quality 100`, speed
2 ladder, 0 dragonfly and green scarab, exit 0 each; the off arms are qf-restack's files of the same masters).
Web size: the quality hunt's `web.py` emulation (Mitchell to 2546 px and the preset's output sharpening; no AV1 step;
DERIVED, its control against an owner's Web file reads rms 12.5 codes).

- **The speckle at full size** (`02-gain-*`): plain at native scale in candidate 20; knee 4 removes most of it,
  leaving sparser blue-grey points; band-edge points (G over its 5 x 5 median + 12 codes) 1347 -> 360 per 10 000
  px in the HDR file (MEASURED).
- **At the Web size**: the same count 1744 -> 436 per 10 000 px (MEASURED); seen at 4 x zoom it is a faint
  light-green grain along the edge, and at 1:1 it is hard to see (ARGUED, my eye on the emulation). The Web
  file differs in 2.5 % of its pixels by 4 codes or more (107 104 px), up to 130 codes on the stripe.
- **What the owner would notice with knee 4** (ARGUED, crops seen): the violet streak in the dark stripe
  (`01-`), lilac in the white stripe's gaps (`04-`), and on the dragonfly a darker glow beside the cyan bands
  over several hundred pixels in an A/B overview. The ground stays black where the recipe keys it (dragonfly
  corners 0 codes in both files); the ladder's recipe has no key (qf-restack's finding, unchanged).

## H. Checks of the touched crates

`scripts/checks.sh` on the lane's head (my worktree adds no code), lean environment, `--locked`, never `-q`;
"Compiling strehl-core / strehl-gpu / strehl-cli" and "Checking" seen in the logs (MEASURED):

| Check | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-core` | 0 | lib 902 passed, 13 ignored; every binary ok |
| `cargo test --locked -p strehl-gpu` | 0 | 7 passed; device tests ignored |
| `cargo test --locked --no-fail-fast -p strehl-cli --lib --bins --tests` | 101 | lib 701 passed, 13 failed, 37 ignored: the 13 private controls the lane lists for the base (`m194f`, `m194g`, `native-green-probe`, `native-parallel-writeback`); the knee's three tests pass |
| `cargo clippy ... -D warnings`, core / gpu / cli | 101 / 0 / 101 | 48 / 0 / 37 errors, the lane's base counts; none on a line the lane added (the nearest, `pyramid.rs` 4836, is the existing loop under the new hook) |
| `cargo fmt -- --check`, core / gpu / cli | 1 / 0 / 1 | `pyramid.rs` 10 hunks (the base's); none in `highlight-fusion.rs`, `glint-layer.rs` or `pyramid-qf-dump.rs`; no `merge_cmd.rs` hunk in the lane's ranges |

No new failure, warning or format hunk from the lane's code (VERIFIED by location against `git diff
1a700862e 8fb72c695 --unified=0`).

## What was not done

- No timing of any kind. No four-shot CPU fold (the root's rule); its knee-4 agreement is argued above.
- No other capture with highlight fusion than the ladder, its 12-05 sibling (not re-measured), the dragonfly
  and the green scarab; the butterfly's re-stack was not checked for fused frames.
- The violet's mechanism (item 3 of E) is argued, not isolated by an arm.
- No banding measure; difference maps seen by eye only.

## Kept and deleted

Kept in git: this record, `qf-fusion/` (four crops, `captions.txt`, `tables/`, `scripts/`). No product code was
changed, so there is no patch. Kept in scratch until the root says otherwise: the masters the crops come from
(`work/Lk4`, `Lfusoff`, `Dk4`, `Dk1`, `Dfusoff`, `Sk4`, `Sfusoff`) and the three knee exports; the rest deleted
once their numbers were recorded (the sweep's other masters, `Lmc3`, the identity re-renders, the dumps, the
what-if masters, the RAW regions); scratch now about 5 GB. The worktree's `target` folder is left. The RAW
dump binary was qf-review-restack's, copied, not rebuilt. No key-holding file was opened; only the three
recipes were copied from the owner's library, read only.
