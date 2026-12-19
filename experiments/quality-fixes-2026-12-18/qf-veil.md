# Lane qf-veil: the veil at a depth step (quality hunt Q15)

> **Note added with the round's records (lane `qf-records`, 2026-12-19).** This prototype's code is
> **not in the product**: the root did not merge branch `impl/qf-veil`; only this record, its folder
> and the review were taken. The code is kept as a patch,
> [qf-veil/prototype.patch](qf-veil/prototype.patch), made with
> `git diff f145d884d..088f3cf10 -- crates`. It applies to `f145d884d`, the lane's base, and gives the
> code of `088f3cf10`, the lane's head (VERIFIED: applied to a scratch index of `f145d884d`, the tree
> under `crates` equals `088f3cf10`'s). The independent review [reviews/qf-veil.md](reviews/qf-veil.md)
> **corrected the cause** given below: about two thirds of the light enters through the base level,
> the rest through levels 4 and 5, not mainly levels 3 to 6; and the veil is wider and, next to the
> edge, smaller than this record's profile says. Read the review's section 1 before using the cause.

Branch `impl/qf-veil`, worktree `C:\strehl-scratch\impl\wt\qf-veil`, base main `f145d884d`. Scripts, small tables and
crops under [qf-veil/](qf-veil/) (`scripts/`, `results/`, `owner-pairs/` with `captions.txt`). Labels: MEASURED,
VERIFIED, DERIVED, ARGUED, UNVERIFIED. No timings were taken.

## In short

- **A reasoned negative.** No arm removes the eye's veil without harming other pictures. Four arms were built in
  the engine behind `STREHL_DEPTH_STEP` (default off). Two reached real data and both failed there; about a dozen
  settings were tried on two planted scenes. The switch stays off, and the record says what would be needed.
- **The cause, tested, holds but is refined (MEASURED, member-1 fold; see below).** In the band, the fold takes the
  **coarse** levels (3 to 6) mostly from the **farthest** frames (0 to 20, the top weights frames 0 to 3), and those
  frames carry the light: +1.09 to +1.32 of the eye's level 16 px from the edge. The frames between (30 to 41), which
  the depth map named, carry little (+0.18 to +0.29). The fine levels follow frames 32 to 47. Limiting the coarse
  levels to the eye's frames (44 to 63) halves the band; limiting the fine levels does nothing.
- **Off is byte-identical** to the base (VERIFIED: a single-shot stack on the GPU fold and the CPU fold, and the
  close-up on the GPU fold; master SHA-256 below).
- **The close-up's four-shot CPU fold does not fit this PC under the round's rules.** It holds 25.6 to 27.4 GB, and
  all six attempts were stopped by the 10 GB watchdog. The prototype needs the CPU fold, so on the close-up it was
  judged on the member-1 fold (one shot of each group, `STREHL_PIXEL_SHIFT=member1`, restoration off), which carries
  the same veil (+0.41 / +0.47 / +0.79 / +1.18 against the four-shot's +0.41 / +0.47 / +0.79 / +1.14 unrestored).

## What was built

Everything is in `crates/strehl-core/src/pyramid-depth-step.rs` (new), with hooks in
`crates/strehl-core/src/pyramid.rs`. Nothing is in the CLI, the desktop or the GPU fold.

| Switch | Default | What it does |
| --- | --- | --- |
| `STREHL_DEPTH_STEP` | off | `front`: the last arm (below). `on`: the first arm, refuted. Either one makes the GPU fold refuse (`external_fold_refusal`, `new_released_refusal`), so `auto` falls back to the CPU fold and the log says so |
| `STREHL_DEPTH_STEP_LEVEL` | 2 | First pyramid level composed again (the base is included) |
| `STREHL_DEPTH_STEP_BIN` | 4 | Frames to a bin, by stack index |
| `STREHL_DEPTH_STEP_FINE` | 0 | The fine level whose evidence decides; every `front` run used 1 |
| `STREHL_DEPTH_STEP_ZMIN` | 4 | `front`: least fine-level evidence of a candidate bin, in multiples of the pooled noise expectation |
| `STREHL_DEPTH_STEP_GAP` | 3 | `front`: the fold's own selection (its weighted mean bin) must lie at least this many bins behind the candidate |
| `STREHL_DEPTH_STEP_SUPPORT`, `_RADIUS` | 0.3, 16 | `front`: least share of fine coefficients within the radius that the fold elected from the candidate bin or the bins beside it |
| `STREHL_DEPTH_STEP_COVER` | 0.5 | `on` only: least share of a footprint that the ensemble gate judged signal |
| `STREHL_DEPTH_STEP_DUMP`, `_DUMP_RECT` | unset | Diagnostic. Per folded frame, level and rectangle, it writes the luma coefficients, band energy, noise variance, pooled evidence and final weight as raw `f32`. It forces the CPU fold. Read by `scripts/dumplib.py` |

**Arm `front` (the one kept).** During the fold, every frame's weighted coefficients at the levels from `LEVEL` down
are also summed into its bin: `num` per plane and `den`, the same as the merge's own sums. Per bin, the largest pooled
evidence of its frames at level `FINE` is kept too. After the fold, each coefficient of those levels gets a candidate:
the nearest bin whose evidence, averaged over the footprint, is at least `ZMIN` times the noise and an interior local
maximum through focus. The coefficient is taken from that bin alone if two things hold: the fold's own selection lies
`GAP` bins behind the candidate, and the fold elected the candidate's bins over `SUPPORT` of the neighbourhood.
Composed coefficients are not drawn back toward the mean of every frame by the ensemble blend. Every other coefficient
is today's.

**Arm `on` (refuted).** It composes the same levels from the bins, each bin weighted by the share of the footprint
whose fine level elected it.

**What it adds (ARGUED from the code; not timed).** Per frame, at the composed levels (level 2 and coarser, about a
twelfth of the level-0 coefficients), it adds one weighted sum per plane and one weight sum. That is the fold's own
accumulation at those levels, done a second time into the frame's bin. At the fine level it adds one max per
coefficient. All of this runs in `add_frame`, on the folding thread, so it is on the fold's critical path. The big
cost is that it runs only on the CPU: the GPU fold refuses. Once, after the fold, it computes a footprint mean per bin
and coefficient, and (with support) one integral image per bin of the fine level. Memory: about 1.25 M coefficients ×
(planes + 1) × 4 bytes per bin, plus one fine-level plane per bin and the integral images. On the close-up that is
16 bins.

## Step 1: the profile reproduced, and the measure made to fail

Script `scripts/veil_profile.py` (the review's method, unchanged). It reads rows 4100 to 4250, with the edge found
per row in columns 700 to 760 and the baseline 100 to 150 px into the eye. Excess over the eye's level at 48 / 32 / 24
/ 16 px from the edge (MEASURED):

| Master | 48 | 32 | 24 | 16 |
| --- | --- | --- | --- | --- |
| today, four-shot, restored (base build c19, GPU) | +0.394 | +0.385 | +0.790 | +1.075 |
| the review's today | +0.37 | +0.41 | +0.79 | +1.08 |
| today, four-shot, unrestored | +0.408 | +0.469 | +0.793 | +1.135 |
| today, member-1, unrestored | +0.408 | +0.474 | +0.791 | +1.180 |

The control: single frames from the engine's dump, in the master's own gauge, each on its **own** edges, at plane
scale with distances given in master px (`results/measure-control-single-frames-m1.txt`). Frame 47 (the eye sharp)
reads +0.21 / -0.08 / +0.27 / +0.25, which is low. Frame 12 (the pronotum sharp) reads +0.23 / +0.30 / +0.59 / +1.18,
and frame 6 reads +0.14 / +0.39 / +0.75 / +1.32, which is high. **PASS**: the measure separates the two.

The measure can be fooled by where it puts the edge. With an edge window of 680 to 800 instead of 700 to 760, today
reads +0.725 / +0.953 / +1.20 / +1.97 (edge median 760.5 against 751). With fixed edges taken from the fold, frame 47
reads +0.36 / +0.28 / +0.30 / +0.81, because its own edge lies about 5 plane px (10 master px) to the right of the
fold's. Arms are therefore also read on today's edges (`compare.py`, "today edges").

## Step 2: the cause, tested

The question was which planes the fold takes in the band, with what weights, and whether the light is what those
planes carry. The data come from the engine's region dump of the member-1 fold (render `m1-front4`, CPU fold). The
dump holds every frame's coefficients and final weights at every level around the eye's edge (plane rectangle 200,
1900, 400 x 560). `scripts/cause.py` rebuilds the fold from it (luma only, without the ensemble blend and the hull)
and checks the rebuild against the master. The rebuild reads +0.40 / +0.43 / +0.71 / +0.98 against the master's
+0.41 / +0.47 / +0.79 / +1.18, so it is 0.04 to 0.2 low. Results: `results/cause-m1.json`, `band-evidence-m1.txt`.

What could have refuted the argued cause, and what was found (MEASURED):

1. *The band's weights could have sat on the eye's own frames.* They do not. Mean shares over the band 8 to 24 master
   px from the edge:

   | Level | Mean frame | Eye 44-63 | Between 23-41 | Far 0-20 | Top frames |
   | --- | --- | --- | --- | --- | --- |
   | 0 | 32.2 | 0.24 | 0.45 | 0.24 | 39, 45, 40 |
   | 1 | 31.5 | 0.27 | 0.39 | 0.26 | 0, 45, 46 |
   | 2 | 29.8 | 0.26 | 0.34 | 0.31 | 0, 45, 46 |
   | 3 | 25.6 | 0.20 | 0.23 | 0.47 | 0, 21, 20 |
   | 4 | 22.5 | 0.17 | 0.19 | 0.57 | 0, 1, 2 |
   | 5 | 24.5 | 0.28 | 0.11 | 0.55 | 0, 1, 2 |
   | 6 | 22.5 | 0.16 | 0.21 | 0.57 | 2, 7, 3 |
   | base | 42.7 | 0.55 | 0.30 | 0.07 | 47, 48, 46 |

   At 32 to 48 px the fine levels draw from frames about 43 (eye 0.5), and levels 5 and 6 still draw half their
   weight from frames 0 to 20.
2. *The light could have been absent from the frames that are taken.* It is present. Single frames on their own edges
   at 16 / 24 px: frames 0 to 12 read +1.09 to +1.32 and +0.59 to +0.75. Frames 30 to 55 read only +0.18 to +0.29 and
   +0.06 to +0.30. The frames between, which the depth map named, carry little of it.
3. *Taking the eye's frames could have left the band.* It does not. Rebuilds on the same fixed edges, 48 / 32 / 24 / 16:
   today +0.40 / +0.43 / +0.71 / +0.98. With levels 2 and coarser limited to frames 44 to 63: +0.23 / +0.10 / +0.25 /
   +0.50, which is about frame 47's own reading there (+0.36 / +0.28 / +0.30 / +0.81). With every level limited to
   those frames: +0.36 / +0.23 / +0.27 / +0.80. With only levels 0 and 1 limited: +0.48 / +0.49 / +0.70 / +1.41,
   which is no better.

Verdict: the argued cause is **supported, and refined**. The band is light from planes where the eye is out of focus.
It enters through the coarse levels (3 to 6), and from the farthest planes, behind the pronotum's own focus, not
from the mid planes. The fine evidence through focus in the band has one broad peak at frames 32 to 47 (largest at
frames 36 to 39); the eye's interior peaks at frames 48 to 51 (`band-evidence-m1.txt`). The eye's rim is a little
deeper than its centre, as a convex eye's should be (ARGUED). Caveats: this is the member-1 fold, not the four-shot
one (the four-shot dump was stopped by the watchdog four times). The rebuild leaves out the ensemble blend. The cell
is one edge on one picture.

## Steps 3 and 4: the arms, and why each failed

Two planted scenes come first, then real data. The plants are in the module's tests (`scripts` has no copy). Plant 1
(`the_fine_depth_composition_worsens_a_planted_veil`) has Gaussian blur and runs in every test pass. Plant 2
(`plant_at_the_close_ups_proportions`, ignored, run by hand) has disc blur 0.35 px per frame, a dark near surface at
frame 47 over a bright glinting one at frame 12, a bright near hair, and a dark stripe among glints. Results are in
`results/plant2-close-up-proportions.txt` and `plant-tests-gap-rule.txt`. Margin excess is 4 to 12 / 12 to 24 px
inside the near edge, in units of the near level:

| Arm (count) | Plant 1 veil (today 0.288) | Plant 2 margin (today +1.864 / +0.147), hair (today 167, truth 238) | Real data | Verdict |
| --- | --- | --- | --- | --- |
| 1 `on`, fine depth | 2.896 | +0.934 / +0.024, 184 | not run | **fails**: ten times worse on plant 1. The fine level elects the deeper surface seen through the margin |
| 2 `front`, no gap or support (7 settings on the plants) | 0.158 to 0.352 | best +0.070 / -0.062, 202 | 119MSDCF: composed 66 to 94 % of coarse coefficients | **not a depth-step treatment**: it changes the whole fold |
| 3 `front` + gap 3 | 0.294 | +0.065 / -0.103, 202 | glittering weevil 107MSDCF: dark elytron bands x0.55 band-pass contrast, teal haze; setae band-pass 0.90 to 0.95, ridge 0.87 to 0.90; 20.7 % of pixels moved | **fails**: hairs and dark bands harmed, visible (owner pairs `gw-*-unsupported-*`) |
| 4 `front` + gap 3 + support 0.3 / 16 (kept) | 0.293 | +0.234 / -0.097 (plant with the stripe; today +2.361 / +0.112) | weevil: hairs 0.97 to 1.01, ground unchanged, 2.3 % moved, **new visible blotches** on the elytra. Close-up member-1: eye +0.33 / +0.41 / +0.71 / +1.12 against +0.41 / +0.47 / +0.79 / +1.18; hairs 0.95 to 1.04; ground unchanged | **fails**: a tenth off the veil, not visible, and new blotches elsewhere |

Why the family fails (ARGUED from the measurements above):

- "The nearest surface in focus" cannot be read from band energy. In front of a glittering surface, a glint's
  defocused bokeh disc has a sharp rim, and that rim is a significant local peak of fine evidence in the nearer
  frames. Arm 3 took those rims for a near surface and composed the dark bands from them. The support test (arm 4)
  removes most of those places but not all.
- At the eye, the support test also removes the treatment. The fine levels in the band do not elect the eye's frames
  consistently (level 1 weight is spread over frames 32 to 51), so the eye's bin is rarely supported, and the arm
  acts on 0.4 to 1.8 % of coefficients.
- The cause test shows what would work: coarse levels that do not come from frames far behind the surface the
  fine levels see. But no rule built from the fold's own per-coefficient energy and depth told the eye's margin
  from a glittering surface's dark gaps on these two subjects.

Not tuned further. The brief asked for no tuning until the control passes by accident. Four arms and about a dozen
plant settings were tried, and each new arm answered a failure shown on real data.

## Step 5: rule-57 pairs

All are in `qf-veil/owner-pairs/`, described in `captions.txt`. They use one display transform, the review's for
this picture: (v - 0.00025) / (1.1539 - 0.00025), then the sRGB curve. Crops are 360 px or smaller at native scale.

- The eye's edge at (640, 4040), 224 px: today's picture | member-1 today | member-1 with the prototype. The band is
  in all three, and I could not tell the last two apart.
- The eye's edge at the Web size, (560, 3960), 448 master px: member-1 today | prototype. No difference to see.
- Hair controls on the close-up: club setae (1080, 2120), club rim bristles (760, 1760), fringe setae (800, 4300).
  All are unchanged.
- The other subject (the owner's single-shot glittering weevil): the elytron with arm 3 (teal haze) and with arm 4
  (blotches), and tibia setae under both.
- The moth from the owner's library was rendered today (`moth-today`, `moth-today-nr`), and its hair windows are in
  `scripts/controls-moth.json`, with the measure's failure control in `results/hair-control-moth.txt`. **NOT RUN with
  the prototype**: its four-shot CPU fold is the close-up's size and would not fit. The weevil took its place.

## Controls

| Control | Result |
| --- | --- |
| The veil measure reads low on the eye's sharp plane and high on the pronotum's | **PASS** (single frames, own edges) |
| The hair measure (band-pass contrast and ridge) fails when a hair loses contrast | **PASS**: blur sigma 1 gives 0.81 to 0.90, blur 2 gives 0.53 to 0.70, fine band halved gives 0.74 to 0.84, placebo gives 1.000, on 10 windows (`results/hair-control-*.txt`). It is weak on the defocused hair over the eye (band-pass 0.96 and 0.86 under blur 1 and 2) |
| The plants make the defect when the prototype is off | **PASS** (0.288, +1.864) |
| The dump's rebuild reproduces the master's profile | **PASS within 0.04 to 0.2** (no ensemble blend in the rebuild) |
| Off byte-identical, GPU fold and CPU fold | **PASS**, below |
| The switch is live (the image changes when on) | **PASS**: 119MSDCF on gives `d90f4836…` / `fdbb7594…` against `97bbc042…` |
| Profile at the eye falls toward plane 47's | **FAIL** (a tenth) |
| Hairs keep their contrast | close-up PASS; weevil arm 3 FAIL, arm 4 PASS; moth NOT RUN |
| The ground stays black | **PASS** (the three close-up and two weevil ground windows are unchanged to 1e-5) |
| No new edge along other depth steps | **FAIL** for arm 4 on the weevil (blotches on the elytra) |
| Four-shot close-up with the prototype (owner's settings) | **NOT RUN**: six CPU-fold attempts were stopped by the watchdog |

## Commands and exit codes

Renders were made with `scripts/render.py` (the review's driver, adapted). It takes a ticket and the lock, requires
33 GB (some runs asked for more) and the owner away, and runs a watchdog at 10 GB. Every render's input listing was
unchanged. The full list with SHA-256 is in `results/renders.txt`. Beside the round's switches, the CPU-fold runs set
`STREHL_DECODE_THREADS=2`, `STREHL_PYRAMID_LOOKAHEAD=1`, `STREHL_PYRAMID_WORKERS=1` and `STREHL_HIGHLIGHT_LOADERS=1`.
These are scheduling switches; the logs say "never arithmetic". They were set to lower memory, which is a departure
from the README's 4 decoder threads, and all of them run below the README's values.

| Render | Build | Fold | Exit | Master SHA-256 (first 8) |
| --- | --- | --- | --- | --- |
| close-up today, restored | base (c19, same source as f145d884d) | GPU | 0 | 9c4616c7 |
| close-up off, restored | proto3 | GPU | 0 | 9c4616c7 |
| close-up off, restored | final (this branch's head code) | GPU | 0 | 9c4616c7 |
| 119MSDCF | base | GPU / CPU | 0 / 0 | 97bbc042 / 97bbc042 |
| 119MSDCF off | proto2, proto3 | GPU / CPU | 0 / 0 | 97bbc042 / 97bbc042 |
| 119MSDCF off | final | GPU / CPU | 0 / 0 | 97bbc042 / 97bbc042 |
| close-up four-shot CPU (dump / prototype), 6 attempts | proto1 to 3 | CPU | 1 | stopped at 8.2 to 10.0 GB available |
| close-up member-1 today / prototype | base / proto4 | GPU / CPU | 0 / 0 | 090726b8 / dc4d99b7 |
| weevil off / arm 3 / arm 4 | proto3, proto4 | CPU | 0 | 20e5e81d / 88bbef9b / ff832c32 |

Builds: `cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui` (the package's
feature set), exit 0 each time, with "Compiling strehl-core" and "Compiling strehl-cli" in the logs. Tests:
`cargo test --locked -p strehl-core` exit 0 (lib 905 passed, 14 ignored, the integration tests all ok).
`cargo test --locked -p strehl-core --lib depth_step` exit 0 (7 passed, 1 ignored).
`cargo clippy --locked -p strehl-core --all-targets --no-deps -- -D warnings` exit 101 with 47 findings. None is in
the new module or in a hunk this lane added (checked by location; the base was not linted separately).
`cargo fmt -p strehl-core -- --check` exit 1 with 81 diffs, none in the new module. The ones in `pyramid.rs` and
`session-fusion.rs` are in the base's own lines: I separated them by hand and did not reformat the base.

## What is not done, and risks

- The four-shot close-up with the prototype, and so the owner's-settings pair, were not run (memory). The moth was
  not run with the prototype either.
- The Python design arms (`scripts/arms.py`) were not run on the dump. The engine arms were judged directly.
- The record covers one edge on one picture and one other subject. The plants are a weak proxy: plant 2 did not
  reproduce the weevil's failure.
- If the switch were turned on: the GPU fold refuses it (the CPU fold is many times slower and needs about 26 GB on
  four-shot stacks), and arm 4 adds visible blotches on glittering surfaces. **Do not turn it on.**

## What a reviewer should attack

1. **The cause test's rebuild.** It is luma only, without the ensemble blend or the hull, and the fold is member-1.
   Do the coarse levels of the **four-shot** fold also draw from frames 0 to 3? Rerun the dump with more memory.
2. **The edge placement.** Today's per-row edge sits about 10 master px left of plane 47's own edge. Is the "band"
   partly the eye's rim, deeper than 47 (the fine evidence in the band peaks at frames 36 to 39)? Then "plane 47
   alone" is the wrong target near the edge, and the true excess is smaller than the profile says.
3. **The far frames' weight.** Frames 0 to 3 lie behind the pronotum's own focus and lead the coarse weights in the
   band. Is that the pooled evidence of defocused glints, and does it also lift light elsewhere (the review's "bright
   haze" cases)? A fix in the coarse levels' evidence, rather than a composition after the fold, may be the place.
4. **The verdict on arm 4.** The blotches on the weevil are my eye's call at native scale on two crops
   (`gw-elytron-today-vs-front-supported-*`). Check them, and check whether those places were already wrong today.
5. **The support test's failure at the eye.** Is it the radius (16 fine px), the 0.3 share, or the eye's rim depth?
   I did not tune it. Doing so would be tuning against one edge.

## What would be needed

A treatment that does not rest on per-coefficient energy. Candidates:

- A coarse-level evidence that discounts defocused bright light: for example, energy normalised by the local mean,
  or the pooled evidence capped as the surface depth map's capped contrast energy is. It would be judged everywhere,
  not only at depth steps.
- Or F4's front layer with a matte, so the near surface's footprint is known, and then F5's correction of the frames
  behind it. Those are the specified routes, and F4's mattes are their weak part.
- Either one needs the GPU fold to be runnable here. A four-shot CPU fold does not fit this PC with the round's 10 GB
  stop.

## Kept on disk

- In git: the module and hooks, scripts, small tables (`results/`), and owner pairs (about 2 MB).
- Scratch `C:\strehl-scratch\impl\qf-veil\`: deleted at the end (renders, the 1.2 GB dump, builds, logs). Full
  SHA-256 of every master is in `results/renders.txt`. The worktree's `target` folder is left for the root.
