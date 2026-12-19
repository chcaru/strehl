# qf-fusion: two picture faults of the highlight fusion (quality fixes of 2026-12-18)

> Code `8fb72c695` not on main (review: wrong repair); kept as [fold-knee.patch](qf-fusion/fold-knee.patch).

Lane `qf-fusion`, dispatched by the root on 2026-12-19. Branch `impl/qf-fusion`, worktree
`C:\strehl-scratch\impl\wt\qf-fusion`, base main `1a700862e` (candidate 20's code). Work ran from 03:09 to about
06:05 on 2026-12-19 (local time), the owner away at every render start (`idle.ps1`: `idle_s` over 63 000,
`wow=0`). Scripts and small tables in [qf-fusion/](qf-fusion/), crops with captions in
[qf-fusion/owner-pairs/](qf-fusion/owner-pairs/). Evidence labels as in `AGENTS.md`.

## In short

- **The ladder's speckle (fault 1).** MECHANISM MEASURED. Beside the stripe the band's light is the small
  remainder of large, cancelling coarse-band coefficients (levels 4 to 7 carry -0.20 to +0.21 of white where
  the band is 0.03). The band-wise selections do not cancel them exactly, and the reconstruction lands under
  every frame's value; the input-range clamp then holds the pixel at its own minimum over the frames. Without
  fusion 95 % of the band edge is held at that floor, a smooth picture. Fusion at full height (40 x white)
  lifts the reconstruction to just under the floor: 70 % held, the rest kept by the finest bands' texture
  above it. Those kept pixels are the bright points. Not ringing of one band, not the short exposure's
  noise (no site there is fused), not a clamp at the frames' maximum (no speckle pixel is at it).
- **The fix: `STREHL_HIGHLIGHT_FOLD_KNEE=4`** (off by default). The fused samples enter the fold through a
  knee at 4 x full scale, `K (1 + ln(y / K))`, and every finished plane is expanded back. Speckle
  171 -> 62 per 10 000 px (fusion off 66); the ladder's white stripe, the pink patch's fix, the dragonfly's
  cyan, the glint cores and the ground stay (MEASURED, crops seen). Dose and response: knee 16 -> 173, 8 ->
  151, 4 -> 62, 2 -> 58, 1 -> 74. Knees 1 and 2 add a violet fringe to the stripe: 4 is the one to try.
- **The dragonfly's cluster (fault 2).** MECHANISM MEASURED, NO SAFE FIX BUILT. The cluster lies inside the
  frames' range (the clamp is not involved). Its colour is made at the finest two bands (selected minus the
  frames' mean: +-0.63 white in red, 0.45 green, 0.21 blue at level 0), by the band-wise selection between
  fused frames at different focus whose glint differs in colour; no single frame holds those colours
  (each frame's hue spread 0.41 at most against the cluster's 1.53). It needs fusion both in focus and
  10 to 20 planes away (either alone: 0.19 to 0.27; both: 1.12). Soft selection (exponent 1 at every band) takes it to 0.50,
  knee 1 to 0.43; each changes far more of the picture than it fixes. The knee at 4 does not touch it.
- **Off is the base, bit for bit** on the GPU fold for the ladder and the dragonfly; a stack without highlight
  frames is bit-identical with the knee on; the CPU's knee code (the CPU preparation) and the device's give the
  same master where the knee is reached; the device finish equals the CPU finish with it on (MEASURED,
  section 5). The four-shot CPU fold, run under the root's flag with a 5 GB stop, gives the device's masters
  bit for bit with the knee off (equal to candidate 20's CPU fold) and on.
- **Cost.** The knee changes pixels within the coarse bands' reach of a fused highlight (a few hundred px):
  that is the effect. Elsewhere the change is under 3e-7 at the median. The restoration's measured system
  response moves by 0.01 at one frequency (0.67 -> 0.66 at 0.2 cycles/px in green on the ladder), because the
  fold's luma near the stripe changes. Extra work: one comparison per fused site per frame, a `ln` for each
  fused site above the knee (CPU and device, in the blend already running), one pass over the finished planes
  (stack, two half-stacks, the glint layer) on the host. Off: one integer test per fused site, nothing else.

## Build, inputs and how the renders ran

- Base: candidate 20's package `C:\strehl-scratch\impl\integration\c20\package\strehl-cli.exe` (SHA-256
  `5083d503142c08eb...`). Lane builds: `cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui
  --bin strehl-ui` (the package's feature set), exit 0, "Compiling strehl-core / strehl-gpu / strehl-cli" seen
  in each log, frozen under `C:\strehl-scratch\impl\qf-fusion\builds\`: `fix1` (`30915bd4...`, the log knee and
  the finish dump), `fix2` (`a26fc185...`, plus the per-frame dump), `fix3` (`7c434983...`, plus the linear
  knee): **the committed code** (`8fb72c695`), apart from the place of one `mod` line in `pyramid.rs` moved
  after the build for `cargo fmt` (section 7). All print `strehl 0.1.0-alpha.6 (1a700862e94f)`.
- Captures (read only; every render's listing equal before and after, `tables/ledger.txt`): the green-gold
  scarab's ladder `D:\StrehlCaptures\stack-1796555766941-2293`, its 12-05 capture `stack-1796516720085-650`,
  the dragonfly `stack-1795713444768-14989`, the glitter weevil `stack-1795460665629-8651` (no highlight
  frames), night 11's product `C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392`.
- Runner `qf-fusion/scripts/arms.py` (the review of qf-restack's, with this lane's paths): the desktop's
  four-shot defaults, a private `STREHL_CACHE_DIR`, a scratch `LOCALAPPDATA`, `STREHL_DECODE_THREADS=4`,
  `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`; alignment pinned with `STREHL_WARPMAP` to each
  capture's in-focus (S4) map that qf-restack's own-solve renders wrote (copied to scratch). Identity: the
  ladder on that map gave `6816d8d2...` and the dragonfly `754588422a1482eb...`, the lane's masters, so every
  arm differs from today's picture by its switch alone. A ticket and `gpu.lock` for each render, 27 GB to start,
  a watchdog at 10 GB and on the owner's return (it stopped six renders: three beside a cargo build or test,
  each rerun alone afterwards; the three CPU folds of section 5). Batches in `qf-fusion/scripts/`.
- Measures read the linear masters (float TIFF, BT.709), opened read only. Crops: `mcrop.py`, the review's
  transforms (T1 the master's unit as white, T2 x16, T3 x1/4).

## 1. The two measures, and the inputs that make them read low

**Speckle** (the review's `speckle.py`, unchanged): a green point over 1.5 times its 7 x 7 median, over 0.02
of white and over 1.3 times the larger of red and blue, per 10 000 px, in the band's right edge (5500..5580,
4760..4990) and in a box inside the band (5440..5490, 4760..4990). MEASURED (`tables/speckle.txt`):

| Ladder render (restoration on unless said) | Edge | Inside |
| --- | --- | --- |
| Candidate 20 | 171.2 | 1.7 |
| Fusion off (the base exposure alone) | 66.3 | 1.7 |
| The 12-05 capture (companion ceiling 6.7), candidate 20 | 13.6 | 0.0 |
| Restoration off: fusion on / off | 104.3 / 48.4 | 0.9 / 0.0 |

It reads low on the single-exposure arm, inside the band and on the 12-05 capture. Fooled by: real glitter at
the band's edge counts; a colour shift alone moves the green test.

**Cluster** (`scatter.py`, new): for each 16 x 16 block with at least 48 pixels whose largest channel is over
white, the hue of each such pixel as (log2 R/G, log2 B/G), and the square root of the smaller eigenvalue of
their covariance, in stops: the spread of hue across the block's main hue axis. A glint whose hue runs along
one line (cyan to white, white to yellow) reads low however strong; red, magenta, blue and yellow together read
high. MEASURED (`tables/scatter.txt`): over the whole dragonfly master (903 blocks) median 0.19, p99 0.89,
p99.9 1.26; the cluster's block (5776, 2752) reads **1.53, the highest in the frame**; the brightest cyan glint's
box (6400..6560, 1570..1730) reads at most 0.67; fusion off 0.08 at the cluster. Control: 2 px blocks of red,
magenta, blue and yellow planted in 40 % of a cyan glint block raise it from 0.00 to 1.05. Fooled by: a glint
truly made of several hues in one block (real iridescence) reads high; a cluster of two hues on one line reads
low.

## 2. The ladder's speckle: mechanism

**A finish dump, not a weight dump.** The review's per-frame weight dump did not fit the memory rule. A new
diagnostic (`STREHL_QF_FINISH_DUMP` with `STREHL_QF_FINISH_ROI`, in `pyramid-qf-dump.rs`, host finish only, so
the GPU fold runs with `STREHL_DEVICE_FINISH=off`) writes, over a region of the finished merge: the twelve site
planes before and after the hull clamp, the hull's bounds, and per level the planes a collapse of that level
alone gives (the lift undone), for the selected merge and for the plain mean of the frames' coefficients. The
levels sum to the pre-clamp planes to 1.4e-7 of white (checked in every dump). With it set the masters equal the
plain restoration-off renders (`5035f906...` fusion on, as the review's; MEASURED), so it does not perturb.
Restoration off in these arms (it sharpens the speckle, 171 -> 104, and does not make it).

**What the dump shows** (MEASURED, `tables/ladder-finish-dumps.txt`; band edge box, camera green / white):

| Arm (restoration off) | Pre-clamp median | Floor (lo) median | Pixels held at the floor | Speckle (dump / master) |
| --- | --- | --- | --- | --- |
| Fusion on | +0.021 | 0.030 | 70 % (74 % after the clamp) | 139 / 104 |
| Fusion off | -0.009 | 0.030 | 95 % | 55 / 48 |
| Fusion on, knee 4 | -0.003 | 0.030 | 95 % | 82 / 48 |

- **Which levels**: levels 4 to 7 carry the band edge's light, in large cancelling terms: fusion on, level 5
  -0.200, level 7 (the base) +0.210, level 6 +0.063, level 4 -0.049 (fusion off -0.080, +0.099, +0.019, -0.039).
  Levels 0 to 3 add under 0.004 on average and +-0.004 to 0.009 of texture.
- **Which frames**: the plain mean of the frames' coefficients carries almost the same coarse terms (fusion on:
  -0.188, +0.210, +0.057, -0.045), so the stripe's light reaches the band from every frame that holds the
  stripe fused, not from a few. The selections differ from that mean by -0.004 to -0.012 per level, and their
  sum does not telescope: the selected coarse sum is 0.010 (fusion on) to 0.035 (off) under the mean's. The
  mean of the frames would sit inside the hull (0.034 against a floor of 0.030 and a ceiling of 0.052).
- **Why the clamp turns it into speckle**: 0 % of the speckle pixels are at the floor or the ceiling, and none
  had a reconstruction outside the hull; 74 % of the other pixels are held at the floor. So the picture at the
  band edge is the per-pixel minimum over the frames (a floor image) wherever the reconstruction fell under it,
  and the reconstruction itself where the finest bands' texture lifted it above. Fusion off: 95 % held, a
  smooth floor with few points. Fusion at 40 x white: the coarse remainder rises to just under the floor, about
  a third of the pixels escape it, and they read as bright points against a floor median. Colour: three
  quarters of the speckle pixels are free in all three colours (`dumps` read per colour), so the green is the
  band's own, not a clamp of one colour against another.
- **Not the hypotheses it could have been**: not ringing of a single band (the excess is a sum of small
  mismatches over four levels); not the short exposure's noise (no site at the band edge is fused, the review's
  RAW read, and its texture sits in levels 0 to 3 equally in both arms: +-0.0065 at level 0 on and off); not a
  clamp at the frames' maximum (no pixel there is at the ceiling).

**The test that could have refuted it, and ran.** If the speckle came from the stripe's height in the coarse
bands, compressing only the fused samples above a knee would remove it and nothing else would need to change;
if it came from anything else (noise, a frame's own texture, the clamp's ceiling), the knee would leave it.
Knee 4 on the same alignment, restoration off: 95 % held at the floor again and the master's count 104 -> 47.8,
the fusion-off value (48.4). At the owner's settings, the dose and response (MEASURED, `tables/speckle.txt`):

| Log knee (x full scale) | off | 16 | 8 | 4 | 2 | 1 | fusion off |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Speckle at the band edge | 171.2 | 173.4 | 151.1 | 62.0 | 58.2 | 73.9 | 66.3 |
| Magenta px at the pink patch (box r 20) | 9 | 9 | 13 | 15 | 107 | 151 | 67 (plateau 1069 px) |

The stripe reaches 40 x white; at knee 8 it folds at 20.9, at knee 4 at 13.2. The speckle switches between them.
A linear knee (`1/8`, slope 1/8 above full scale) also removes the speckle (71.2) but adds the violet fringe
(176 magenta px). What remains under both arms and before any fusion, and is not this lane's to fix: the band
edge is drawn as its floor over the frames, because the coarse selections under-shoot it (section 8).

## 3. The dragonfly's cluster: mechanism

**Inside the hull.** The finish dump at the cluster (restoration off, `tables/dfly-dumps.txt`): 40 to 50 % of a
70 px box is held at the floor in each colour, but the cluster's own pixels are inside the hull in all three
(a state map in scratch, not kept). So the clamp is not what makes the colour (it is what makes the speckle).

**The frames do not hold it.** A per-frame dump (`STREHL_QF_FRAME_DUMP`, the CPU preparation with
`STREHL_GPU_PREP=off`, the GPU fold; its master equals the plain render's, `0b3a7160...`) gives every frame's
planes after fusion at the cluster: the 18 brightest there are all fused, frames 72 to 91 (files 449 to 577),
green up to 5.5 x white, with an orange core, white and a green-cyan lower lobe (`look/dfly-frames-sheet.png` in
scratch, seen); their own hue spread (the same statistic over pixels above half of white) is at most 0.41.
Frames come in identical pairs over the glint core (`tables/dfly-frame-detail.txt`: frames 505 and 513, 517 and
525, 497 and 501 have the same level and fine detail to three decimals): a borrowed companion holds the same
replaced samples for two planes at different focus.

**Where it is made** (MEASURED, `tables/dfly-cluster-levels.txt`): at the cluster's block, selected minus the
frames' mean is +-0.63 (red), 0.45 (green), 0.21 (blue) of white at level 0, 0.23 / 0.16 / 0.08 at level 1,
under 0.03 from level 2 down. The selected reconstruction there has a hue spread of 1.84 and 1.12 stops; the
frames' mean 0.12 and 0.08. The ensemble gate selects everywhere there (blend 1.00 at every level).

**Which frames** (MEASURED, `tables/scatter.txt`, the cluster's block; `STREHL_QF_FUSE_FRAMES`, a diagnostic
that fuses only base frames whose file number is in a range):

| Fused frames | All | 449-577 (in focus) | 497-505 | 497 | 0-448 | 578 up | 300-700 | none |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cluster score | 1.53 | 0.19 | 0.29 | 0.25 | 0.27 | 0.24 | 1.12 | 0.08 |

It needs fused frames in focus and fused frames 10 to 20 planes away together. **Mechanism**: at the finest
bands the selection takes, coefficient by coefficient, frames in focus and frames a little out of focus; the
glint is unclipped there at 3 to 5 x white and its colour changes with focus (orange core in focus, green-cyan
away), so the selected fine coefficients disagree by up to the glint's own level, differently in each colour,
and neighbouring 2 px blocks swing between hues. In the base exposure the same frames hold a clipped, flat
plateau, with nothing in the fine bands to disagree.

**The tests that could have refuted it, and ran.** (a) If a frame's own colours made it, fusing only the frames
in focus would keep it: it falls to 0.19. (b) If the selection between frames made it, softer selection would
lower it: exponent 1 at every band (`--pyramid-exponent 1 --pyramid-sharpen 1.0`) takes it to 0.50. (c) If it
were the hull clamp, the cluster's pixels would be at a bound: none is. (d) If it were the stripe-like coarse
mechanism of fault 1, the knee at 4 would act: 1.58, unchanged (the glint is under 4 x white). (e) Not tested
here: whether the focus-dependent colour is the lens's longitudinal colour or the four-shot assembly of the
fused frames; the review's arms (gated assembly, witness offsets) left the cluster, which favours the lens.

**No fix built.** The two levers that work act on the whole picture: knee 1 (0.43) puts a violet patch into the
dragonfly's cyan glint, widens its glow (pixels over white 4007 -> 5834) and dims glint cores (p5 0.73 of
today); a softer selection softens everything. A fix would have to soften the finest bands' selection only
where frames at different focus are fused (a fused-site mask carried to levels 0 and 1, CPU and device): a fold
change, not a prototype for this round. The owner-pair `dfly-cluster-c20-vs-knee4-vs-knee1-*` shows today,
knee 4 (unchanged) and knee 1.

## 4. The fix: `STREHL_HIGHLIGHT_FOLD_KNEE`

- **Switch** (`crates/strehl-cli/src/highlight-fusion.rs`, `FOLD_KNEE_ENV`): unset, empty, `off` or `0` is off;
  `<m>` (1 to 64) is the log knee at `K = m x full` (full = the container's maximum minus black, the base
  exposure's whole range); `<m>/<d>` (d from 2 to 255) the linear knee of slope `1 / d`. Anything else panics
  with the accepted forms. Proposed value: `4`. Not offered in the desktop; the default is the root's.
- **Where**: the blend of a fused sample, `plane = plane (1 - w) + f(k v) w`, on the CPU (`apply_planes`) and on
  the device (`hl_blend` in `fold.wgsl`, the knee in the flags word's bits 8 to 23), so the fold, its luma, the
  hull, the glint layer's accumulation and the depth energies all see the compressed samples. The fused pixels'
  variance is the model at the expanded luma times the curve's slope squared (`fused_variance_knee`,
  `hl_variance`). After the fold, `expand_planes` takes every finished plane back (the stack's, each
  half-stack's before the restoration measures them, the glint layer's mean in `glint_layer::prepare`). The
  hull is monotone under the curve, so the clamp means the same in either range. A region repair with the knee
  is refused (it folds its own merges). Base samples never reach the knee (they are at most full scale).
- **Operand for operand**: each division through f64 rounded once, the portable `ln` and `exp` on both sides, the
  knee level `m as f32 x full` on both. Off: the device's expression is `kv * wt` with `kv = p.f.z * v` as before;
  the CPU's `knee_compress` returns its input.
- **Unit tests** (`highlight_fusion::tests`): `fold_knee_parses_strictly`;
  `knee_curve_is_identity_below_and_inverts_above` (identity bit for bit below the knee, continuous, monotone,
  inverted to 4e-6, for log and linear); `fused_variance_knee_scales_by_the_slope` (bit for bit off and below
  the knee; the slope squared above).
- **Diagnostics in the same commit** (all unset by default, nothing read or kept when unset):
  `STREHL_QF_FINISH_DUMP` / `STREHL_QF_FINISH_ROI` (`pyramid-qf-dump.rs` and three hooks in `finish_with_report`),
  `STREHL_QF_FRAME_DUMP` (one hook in the CPU frame loader), `STREHL_QF_FUSE_FRAMES` (one test in the fusion's
  planning). They can be dropped before a merge; the knee does not use them.

## 5. Proofs: off is the base, and the folds agree

MEASURED (`tables/ledger.txt`; masters' SHA-256, first 16 hex digits; every capture's listing equal before and
after). `fix3` is the committed code (section 7 for the one `mod` line).

| Render | Build, switch | Master | Against |
| --- | --- | --- | --- |
| Ladder, GPU fold, owner's settings | fix3, unset | `6816d8d2b1a51015` | candidate 20 (`L0`, and the lane's): **equal** |
| Dragonfly, the same | fix3, unset | `754588422a1482eb` | candidate 20: **equal** |
| Weevil (no highlight frames), the same | fix3, **knee 4** | `20206763fa66fb21` | candidate 20 (`W0`): **equal** (the knee is never reached) |
| Ladder, knee 4, restoration off, `STREHL_FINISH_CHECK=1` | fix3 | `8a2f5e57b756271a` | "the device's finish is bit-identical to the CPU's" (both finishes); equal to the same arm with the host finish and the dump (`Lk4dump`) |
| Night 11 product, lean limits, restoration off, GPU | fix3, knee 1, own solve / map pinned | `4bf247f63a27fa6a` / `4bf247f63a27fa6a` | pinning reproduces the solve |
| The same, GPU | fix3, unset | `2aaf8af6cb702d6e` | differs from knee 1: the knee is reached on this capture |
| The same, knee 1, **CPU preparation** (`STREHL_GPU_PREP=off`: the CPU's blend and variance) | fix3 | `4bf247f63a27fa6a` | the device's preparation: **equal** |
| Ladder, knee 4, restoration off, CPU preparation | fix3 | `8a2f5e57b756271a` | the device's preparation (the row above): **equal** |
| Night 11, the linear knee `1/8`: device / CPU preparation | fix3 | `d72b481ff5a91fee` / `d72b481ff5a91fee` | **equal**, and unlike knee 1 and off |
| The same, knee 1, **CPU fold** (`N-k1-cpu`) | fix3 | `4bf247f63a27fa6a` | the device fold, knee 1: **equal** |
| The same, unset, **CPU fold** (`N-off-cpu`) | fix3 | `2aaf8af6cb702d6e` | the device fold, unset: **equal** |
| The same, **CPU fold** (`N-c20-cpu`) | candidate 20 | `2aaf8af6cb702d6e` | fix3 off on the CPU fold: **equal** |

**The CPU fold rows** (`scripts/b15.txt`, run 05:58 to 06:23 on 12-19 under the root's quiet flag, the only
lane rendering, with the root's 5 GB stop for these runs only; runner `scripts/arms-quiet5.py`, the lane's
runner with that stop): lean limits (read-ahead 512 MiB, 2 decoders, 1 pyramid worker), restoration off,
`STREHL_GPU_FOLD=off`, the map pinned. MEASURED, exit 0 each, the capture's listing unchanged:

| Arm | Wall (s) | Fold (s) | Lowest available (GB) | Host at start (`idle.ps1`) |
| --- | --- | --- | --- | --- |
| `N-k1-cpu` | 479 | 415.8 | 9.0 | idle_s 73 711, wow 0, cpu_load 1 |
| `N-off-cpu` | 475 | 413.4 | 9.3 | idle_s 74 195, wow 0, cpu_load 4 |
| `N-c20-cpu` | 479 | 418.3 | 9.7 | idle_s 74 675, wow 0, cpu_load 2 |

So off is candidate 20 bit for bit on the CPU fold too, and with the knee reached the CPU fold, the device fold
and the CPU preparation give one master. The knee's code on the CPU side (`apply_planes`, `apply_variance`) and
on the device (`hl_blend`, `hl_variance`) is mirrored operand for operand; the device's finish equals the CPU's
finish of the device's totals with it on (the finish check row). The two earlier tries of these arms under the
10 GB stop were stopped at 10.0 and 9.9 GB (no master).

The lean limits are the integration's (read-ahead 512 MiB, 3 decoders, 1 pyramid worker), with restoration off
so that one merge is held. Even so the four-shot CPU fold does not stay above the 10 GB stop on this PC
(stopped at 10.0 GB with 3 decoders and 9.9 GB with 2, both alone; a first try of candidate 20's at 8.8 GB
beside a test build). No
single-shot stack with highlight frames exists: night 11's product with every RAW an ordinary frame takes its
highlight frames as planes and the in-focus solve fails ("singular", exit 1, candidate 20).

Earlier builds gave the same identities: `fix1` off on the ladder `6816d8d2...`. The diagnostics do not perturb:
the ladder with the finish dump gives the review's restoration-off master (`5035f906...`), and the dragonfly
with the finish dump (GPU preparation) and with the frame dump (CPU preparation) give the same master
(`0b3a7160...`).

## 6. Controls and costs at the owner's settings (knee 4)

MEASURED (`tables/controls.txt`, `tables/patch.txt`, `controls.py`, `farchange.py`), each crop seen; crops in
`owner-pairs/` with `captions.txt`.

| Control | Candidate 20 | Knee 4 | Crop |
| --- | --- | --- | --- |
| Ladder, the pink patch fixed by the ladder (box r 20 at (4849, 4809)): max; magenta px | 39.8; 9 | 43.2; 15 | `control-ladder-patch-*` |
| Ladder, the stripe's detail beside the band | | the same by eye | `control-ladder-stripe-*` |
| Ladder, 400 brightest glint cores over 2 x white: luma knee / today | | median 1.000, p5 0.930, 10 under 0.9 (lowest 0.76, beside the stripe), 47 over 1.1 | `control-ladder-worst-core-*` |
| Ladder, ground: the four 256 px corners' mean luma | 4.0e-5 .. 5.2e-5 | equal to 6 decimals | `control-ladder-ground-*` (T2) |
| Dragonfly, the cyan glint (6400..6560, 1570..1730), px over white: median R/G, B/G | -0.251, 1.376 | -0.244, 1.372 | `control-dfly-cyan-*` |
| Dragonfly, glint cores | | median 1.007, p5 0.908, 18 under 0.9 (lowest 0.71 at (6213, 2754), base 20 x white) | |
| Dragonfly, ground corners | 7.3e-4 .. 3.1e-3 | equal to 6 decimals | |
| 12-05 capture: speckle edge; patch plateau px (value 6.725) | 13.6; 635 | 19.6; 710 | `control-1205-patch-*` |
| 12-05 capture, glint cores | | median 0.997, p5 0.951, 2 under 0.9 | |
| A stack without highlight frames (the weevil) | | bit-identical (section 5) | |

**What it costs.** The knee changes the picture within the coarse bands' reach of a highlight fused over
4 x white, and that is where it acts: 3.7 % of the ladder's pixels move by over 1 % of their level, most of
them within 256 px of the stripe (the tiles (5632, 4608), (5120, 4096)). More than 256 px from any pixel over
white the median change is 3e-7 of white and the 99th percentile 2.2e-4 (ladder), 5.7e-4 (dragonfly),
2.7e-4 (12-05). Some glint cores near the stripe and on the dragonfly come out up to a quarter darker or a tenth
brighter (the table): those are the cores whose fold changed, seen in `control-ladder-worst-core-*` as a few
sparkles slightly dimmer. The dragonfly's px over white in the cyan box rise from 4007 to 4261 and their mean
luma from 4.12 to 4.79 (a slightly brighter glow), with the same hue. The restoration measures its system
response on the picture: on the ladder green's MTF at 0.2 cycles/px reads 0.66 instead of 0.67, so every pixel
of the restored picture moves by a tiny amount. Restoration off, the far changes are the same size (the fold
itself, not the restoration, MEASURED with the dumps' renders).

## 7. Checks

`checks.sh` (lean cargo environment, every `STREHL_*` unset), on the committed code; base figures from the
integration's `c20\checks-3` logs (candidate 20, the same code as main `1a700862e`). MEASURED:

| Check | This branch | Base | New failures |
| --- | --- | --- | --- |
| `cargo test --locked -p strehl-core` | 0 (lib 902 passed, 13 ignored; all binaries ok) | 0 | none |
| `cargo test --locked -p strehl-gpu` | 0 (7 passed; device tests ignored) | 0 | none |
| `cargo test --locked --no-fail-fast -p strehl-cli --lib --bins --tests` | 101: lib 701 passed, 13 failed, 37 ignored; other binaries 7 passed | 101: lib 698 passed, the same 13 names | none (the three new tests pass) |
| `cargo clippy --locked -p <crate> --all-targets --no-deps -- -D warnings` | core 101 (48 errors), gpu 0, cli 101 (37 errors) | 48, 0, 37 in the same files and counts | none |
| `cargo fmt -p <crate> -- --check` | core 1 (the base's 11 files, `pyramid.rs` 10 hunks), gpu 0, cli 1 (the base's 9 files) | the same | none |

"Compiling strehl-core / strehl-gpu / strehl-cli" and "Checking" seen in the logs. The 13 failing tests are the
base's private controls (`m194f`, `m194g`, `native-green-probe`, `native-parallel-writeback`). The first fmt run
found two hunks of this lane in `pyramid.rs` (the new `mod` line's place); the line was moved, which is the only
change to the tree after the `fix3` build, and fmt was run again (core: the base's 10 hunks).

## 8. Not done, and why

- **The cluster's fix** (section 3): a fold change; mechanism and levers only.
- **The floor at the band edge**: with or without fusion the band beside the stripe is drawn as its per-pixel
  minimum over the frames, because the coarse selections under-shoot it by 0.01 to 0.035 of white. The 12-05
  capture shows the same state with little speckle. A fix belongs to the fold's per-band consistency (the
  per-level hull, `STREHL_HULL=per-level`, is CPU only and refused by the device fold).
- **The knee in the desktop**: not wired; no timings (the root's).
- **Other captures**: the knee was tried on the ladder, its 12-05 capture, the dragonfly and the weevil only.
  Any capture whose fused highlights stay under 4 x white is unchanged by it except for those values.

## 9. What a reviewer should attack

- The speckle count's agreement with fusion off is the main claim: it rests on one counter and one box. Count
  other band edges of the ladder (the review named three, and one beside the leg at (5120..5376, 4608)).
- The knee choice came from five values on one capture. Knees 1 and 2 add violet at the stripe; 4 does not.
  Show where 4 is wrong: a capture with fused glints between 4 and 13 x white beside dim structure.
- The CPU fold proofs ran on one capture (night 11's product) at the knee of 1 only, restoration off.
- The cluster's mechanism leans on the frame subsets and one soft-selection arm. Test (e) above: is the colour
  with focus the lens's or the fused groups' assembly?
- The restoration's measurement moves slightly with the knee (section 6): check that its plan (tiles near
  clipping) is the same, and that no reference tile holds a compressed sample.
