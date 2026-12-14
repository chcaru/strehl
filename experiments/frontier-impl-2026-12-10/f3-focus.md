# Lane f3-focus: red and blue at their own focus (plan rank 7, F3)

Brief: [briefs/f3-focus.md](briefs/f3-focus.md). Specification:
[fold.md, F3](../../docs/proposals/2026-12-image-quality-frontier/fold.md#f3-red-and-blue-at-their-own-focus).
Base: main `be54380fd` (worktree commit `e460c0ab6`), branch `impl/f3-focus`.

## Closed on 2026-12-13: parked

**State.** Built, off (`STREHL_COLOUR_FOCUS` unset), unmerged and unreviewed: branch `impl/f3-focus`,
pushed by the root. The root parked it on 2026-12-13.

**What it gives** (MEASURED, sections 4.2 to 4.5):

- On M1 at closest focus: red detail +15 % in B1 and +22 % in B2 at the fold. After the colour finish
  it is +11 % and +8 %. Every one of 770 tiles gains, and speck cores are less cyan (R/G 0.62 to 0.66).
- On the scarab at 56,500: +4.5 % in red B1 after the finish, nothing in B2.
- At far focus (the butterfly and the ladder scarab) it switches itself off, with the bytes unchanged.
- Off, the bytes equal the base build's on both folds. On, the CPU fold equals the GPU fold.

**The lines that fail:**

- False colour on M1 falls 15 %; the line asks 20 %.
- The weevil's refinement residual rises 0.06 px; the line allows 0.03.
- "No tile below 2 %" fails. On the scarab, 8 tiles in B1 and 14 in B2 lose more than 2 %, the worst
  22 % of B1 power, on the head's rim and setae. On the dense stack, 12 tiles lose up to 8 %.

**Why it is parked.** The root looked at `m1-a-ab.png` and `we-pale-ab.png` at native scale: the change
is at the edge of what can be seen. Three acceptance lines fail, one with a loss of up to 22 %. The
offset pass costs 4 to 19 s of extra RAW reads. None of this is worth a review and rule 51 timings
today, when the owner has asked for changes they can see.

**What a later lane would need:**

1. The cause of the loss on the rim and setae: misplacement between frames at a silhouette, a second
   depth in front, or the stack's last planes.
2. The offset measured during the fold (part 2, step 4), not by a separate decode pass.
3. The lines not run: glints (8), rule 51 timings (9), the bounded ring (10), the capture extension
   (11), a second neutral stack (1), and red against green per tile in the master (4).
4. Part 3: the restoration's references and the glint layer's weights at the colour's own focus.
5. An independent review.

**Renders deleted.** On the root's word, the measured renders were deleted, not kept for a review
(this departs from rule 55). They are deterministic renders of kept captures, and no review is
scheduled. Each can be rebuilt: [f3-focus/results/renders.md](f3-focus/results/renders.md) gives every
render's capture, build, arm, command and SHA-256. Scratch `C:\strehl-scratch\impl\f3-focus\` was
removed.

## 1. How F3 works under today's election (written before coding)

### What stays

The election does not change. Evidence from green luma, the injected noise model, the gate, pooled
evidence, the ensemble gate, the exponent ladder, the mean fallback and the hull stay as they are. One
weight map per level and frame is computed exactly as today. Green's planes and every colour not shifted
are folded with that weight and the shared `den`, byte for byte as today.

### What changes

A colour that passes the threshold (in practice red) is folded with green's weights moved along the
stack by that colour's focus offset `D`, in planes of this stack. Its planes keep their own numerator and
`usum`; they get a denominator of their own (`den_R`, `den_B`), so `fused_c = num_c / den_c`. The
ensemble blend (a judgement on green's statistics) and the unweighted fallback are applied to the
colour's planes as today. The site lift acts inside one colour, so a colour's four site planes, lifted
or not, take the same moved weight: nothing in the lift changes.

### The form: green's weight pushed by D, with both end rules

Write `x` for a folded frame's distance from the first folded frame, in frames of the stack, counted in
fold order, and `C = ceil(D)`. Green's weight at a frame at `x` is moved to the position

    p(x) = x + D min(x / C, 1)        (the specification's end rule at the first frames)

then clamped to the last folded frame's position (its end rule at the last frames), and split linearly
between the two folded frames on either side of `p`. A colour plane of frame `j` is folded with

    w_c(j) = sum over folded frames i of a(j, i) w_G(i)

where `a(j, i)` is the share of frame `i`'s green weight that landed on frame `j`. On a complete stack
the shares of every green weight add to one, so the colour's weights add to green's (the
specification's step 8 says this of the form to build).

This is the "push" reading of part 1, step 3 ("the weight of green plane `i` moves by
`D min(i / ceil(D), 1)`"). The same step also gives a "pull" formula (colour plane `j` reads green at
`j / (1 + D / ceil(D))`). The two differ inside the ramp: pulled, the first `C` green weights are read
about `1 + D / C` times each, so the frames before the ramp ends count about twice. Only the push
reading keeps "the sum of a colour's weights equals green's", so it is the one built (the conservative
reading). The clamp at the last frame is the specification's rule for that end: the green weights no
colour plane has read are added to the last frame's colour planes.

`STREHL_COLOUR_FOCUS=noend` drops the ramp (`p(x) = x + D` from the first frame), the lane's rule that
the review showed losing 11 to 38 % where the subject lies before the first plane. It is the control
that must lose there.

### Frames that are not folded

The set of frames a pass folds is known before the pass: the fold plan (`STREHL_FRAME_PARITY`, the
lateral-colour preview's stride) less the frames the alignment refused. `x` is measured in frames of the
stack, so a refused frame leaves a gap that the split spans, and the lateral-colour preview (every
`s`-th frame) pushes the same `D` between its own frames. A frame that is planned and then not folded
for another reason leaves its ring slot unwritten; the ring records which frame each slot holds and a
stale slot reads as zero.

### How D is measured, per stack, at run time

`D` is a property of the lens state and is measured from the stack before the fold (AGENTS: fit
geometry at runtime). The measurement is the one `STREHL_AXIAL_CA` already uses
(`merge_cmd/axial-colour.rs`, `measure`): every plane's first RAW is decoded once, each CFA channel is
band-passed (difference of Gaussians, sigma 1 and sqrt 3 plane px), its energy taken per 64 px tile, a
through-focus peak fitted per tile and channel, and the colour's offset from green read per tile. Green
site 1 against green site 2 is measured the same way and printed as the null.

- `D` is the median over the tiles of the colour's peak less green's, in planes. Positive means the
  colour focuses later in the stack.
- Self-disabling rule: a colour is moved only when its band amplitude at its own focus is at least 1.03
  times that at green's focus (median over tiles). Under the specification's Gaussian through-focus
  model this is the same rule as part 2's "on when the colour keeps under 0.94 of its band power at
  green's focus" (0.94 in power is 1.031 in amplitude). The constant is `axial-colour.rs`'s `MIN_GAIN`.
- A colour needs at least 24 tiles with a peak, as `axial-colour.rs` requires.
- `STREHL_COLOUR_FOCUS_D=r,b` replaces the measurement (planes; `0` or empty leaves that colour off).
- `STREHL_COLOUR_FOCUS_PLANT=n` re-indexes red's energy series by `n` planes before the fit, so the
  measured red offset must move by `-n` (acceptance 1's plant).

Where the specification cannot be met as written, and the conservative reading taken:

1. *A record per lens and a measurement during the fold* (part 2). The brief asks for the offset
   measured from the stack at run time; the fold needs it before its first frame. So it is measured by
   one decode pass before the fold, every render, cached for the process (the lateral-colour preview
   and the main pass share it). No store, no seeded lens table. Cost: one decode of every plane's first
   RAW (the specification's 19.3 s on 107 frames is the figure to expect).
2. *The offset as a field over the frame* (`a + b u + c v + e r^2`). Built constant over the frame (the
   median). On M1 red's offset is uniform with field radius (50.0 to 51.6 units from centre to corner,
   MEASURED by the colour-focus lane); blue's rises with radius but blue stays under the threshold. The
   fitted field's centre and its value 0.8 of the way to a corner are printed; a difference over half a
   plane is printed as a warning.
3. *Negative D* (a capture run from large lens units to small). The specification says to fold such a
   stack in reverse order. Built: with `D < 0` the pass folds its frames in reverse index order, where
   `D` is positive. The placebo uses the same path: offsets reversed, then folded in the order that
   makes the reversed offset causal.
4. *Four planes* (no colour carry). Refused as the specification says: the switch prints why and the
   render is today's.
5. *Chunks.* The CPU fold may cut a long stack into canonical chunks. The ring would then have to carry
   across chunks; instead, with the switch on, the pass folds in one chunk (the switch already changes
   bytes, and a single chunk holds less memory, not more). With halves (`STREHL_OPTICAL_RESTORE`) the
   fold is one chunk already.
6. *Parts 3 and 4.* The lateral refinement's preview takes the colour where the render will, by the
   same push between its stride frames (not the specification's partner-frame decode). The optical
   restoration's references (part 3, step 2), the glint layer's per-colour weights (step 3) and the
   capture extension (part 4) are not built; see "Not done".
7. *Arms not built:* `blend` (the fallback arm, kept for the case `on` fails acceptance 7),
   `component` (waits on the share, part 5) and `own` (exists to reproduce a noise finding).

### Order and the ring

The ring needs frames in fold order inside an accumulator. VERIFIED by reading `merge_cmd.rs`: the
serial loop, the prepared batches ("Fold strictly in index order") and the GPU pipeline (`gpu_finish`
in start order) all fold in index order. The ring holds `K` weight pyramids, `K` one more than the
largest distance in folded frames between a colour plane and a green weight it reads (`ceil(D) + 2` on
a complete stack). On the CPU it is host memory; on the GPU its own storage binding (the work arena is
near the binding limit with twelve planes). Each colour weight is formed as a sum of ring slots times
fixed coefficients, added left to right from zero in f32 on both folds, so the two folds can stay
bit-identical. Coefficients under 0.001 are dropped (their weight would fall below the normal f32
range on the device).

## 2. What was built

Switch: **`STREHL_COLOUR_FOCUS`**, default `off` (nothing is measured or planned; the fold is today's).

| Value | What it does |
| --- | --- |
| `off`, unset, empty, `0` | Today's fold. |
| `on`, `1` | Each colour over the threshold folded with green's weights pushed by its offset, end rule at both ends. |
| `noend` | The same without the ramp at the first frames (the control that must lose there). |
| `placebo` | The measured offsets reversed (must lose). |
| `blend`, `component`, `own` | Refused with "not built". |

Companions: `STREHL_COLOUR_FOCUS_D=r,b` (offsets in planes of this stack, replacing the measurement;
`0` or empty leaves a colour unmoved) and `STREHL_COLOUR_FOCUS_PLANT=n` (red's energy series re-indexed
by `n` planes before the measurement's fit). The desktop strips `STREHL_*` from its renders, so none of
these reaches a desktop render.

Files:

- `crates/strehl-core/src/pyramid-colour-focus.rs` (new): `ColourMix` (a frame's ring slot and, per
  moved colour, the green positions it reads and their shares), `ColourMix::resolve` (drops a term whose
  slot holds another frame), `WeightRing` (the CPU fold's ring), `ResolvedMix`, `mix_level` (the sum,
  left to right from zero in `f32`).
- `crates/strehl-core/src/pyramid.rs`: `BandMerge::with_colour_planes`, `colour_planes`,
  `set_colour_ring`, `set_colour_mix`; a denominator per moved colour, absorbed, reset and released as
  `den`; `FoldTotalsMut` gains the field `cden` (`[colour * levels + k]`, empty for today's fold); the
  finish resolves a moved colour's planes with its own denominator. Without moved colours no code path
  changes.
- `crates/strehl-core/src/pyramid-colour-focus-tests.rs` (new): five tests (below).
- `crates/strehl-gpu`: binding 12 (`ring`, a 16-byte stand-in until `GpuFold::enable_colour(slots)`),
  kernels `ring_put` and `ring_mix`, `GpuFold::set_colour_mix`, `GpuFold::ring_bytes`; the layout
  gains the colours' denominators after `den` (today's layout when there are none); the device finish,
  the second accumulator's absorb and the read-back carry them. `tests/colour-focus.rs` (new).
- `crates/strehl-cli/src/merge_cmd/colour-focus.rs` (new): the switch, the measurement (cached per
  process), the push plan (`shares`), the pass (`prepare`, `equip`, `attach_ring`, `mix_for`,
  `reversed`, `slots`).
- `crates/strehl-cli/src/merge_cmd/axial-colour.rs`: `measure_planted`; `Measurement` gains
  `red_stats` and `blue_stats` (`ChannelStats`: median offset, gain, tiles, field centre and corner);
  `MIN_GAIN` visible to the module's siblings. `STREHL_AXIAL_CA` itself is unchanged.
- `crates/strehl-cli/src/merge_cmd.rs`: every merge of a pass equipped; the CPU workers given the ring;
  each folded frame's mix handed to the device or to its half-stack's merge; one canonical chunk under
  the switch; a reversed pass decodes and folds in reverse index order.

## 3. Builds, tests and checks

Build identities (release, `cargo build --locked --release -p strehl-cli --bin strehl`, `CARGO_BUILD_JOBS=8`,
`CARGO_INCREMENTAL=0`, NASM from `%LOCALAPPDATA%\bin\NASM`, exit 0, "Compiling strehl-cli" seen):

- base, the worktree at `e460c0ab6` before any edit: `strehl 0.1.0-alpha.6 (e460c0ab6cb7)`, SHA-256
  `62fa39b31abb2eeb...`.
- F3, the code of commit `e3d01df8e` (before its `rustfmt`-only changes): SHA-256 `15432446a812ac17...`
  (the version string reads `e460c0ab6cb7`: the build script did not refresh it). Every measurement
  below used this build.
- F3 at `4a7114c0a` (formatting, module order and the new test since): SHA-256 `6cb88734ac7a72ba...`.
  It gives the same bytes, GPU fold (VERIFIED): B7 off `65991461...`, B7 red forced +3.4 planes
  `34c7b14d...`, M1 even half `on` (camera RGB) `daf2277c...`, each equal to the first build's.

Tests, each command run in the worktree, exit code captured before any filter:

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-core --lib colour_focus -- --nocapture` | 6 passed, exit 0 |
| `cargo test --locked -p strehl-cli --lib -- colour_focus axial_colour` | 15 passed, exit 0 |
| `cargo test --locked -p strehl-gpu --test colour-focus --test fold -- --ignored --test-threads=1` (GPU lock held) | 1 + 5 passed, exit 0 |
| `cargo clippy --locked -p strehl-gpu --all-targets --no-deps -- -D warnings` | clean |
| `cargo clippy` on `strehl-core` and `strehl-cli` | fails on findings in files this lane did not touch (`align.rs`, `edgeaware.rs`, `merge.rs`, `image_out.rs`, `gatefloor.rs`, experiment sources and others); none in a line this lane wrote after its two fixes (VERIFIED by location) |
| `cargo test --locked -p strehl-core --lib` (whole library) | 905 passed, 13 ignored, exit 0 |
| `cargo test --locked -p strehl-cli --lib` (whole library) | 653 passed, 13 failed, exit 101. The 13 are research controls outside this lane's code that need inputs this run did not give (`native-green-probe/independent-tests.rs`: "root provides a fresh output directory" from `STREHL_GREEN_PROBE_OUTPUT`; the m194f and m194g bridge controls: "complete-genuine-load" failed on their private inputs). That they fail the same way on the base was NOT checked |
| `rustfmt --edition 2024 --check` | the new files clean; `pyramid.rs` and `merge_cmd.rs` keep exactly the base's 10 and 9 findings, none in this lane's lines; `strehl-gpu/src/lib.rs` clean |

What the tests establish (VERIFIED):

- *Moving a colour by nothing is today's fold*, bit for bit, twelve planes with the site lift: the
  plumbing (own denominator, mix, ring) adds no rounding.
- *A colour moved by its offset reads green where green was:* red planes built as green's series
  displaced by two frames, moved by two frames, have totals bit-equal to green's totals over the
  frames red reads (numerator, `usum`, denominator, every level). The same colour not moved differs.
- *A frame never written reads as zero* (a stale ring slot is dropped), and the colour denominators
  absorb as `den` does.
- *A planted depth edge* (left half in focus at frame 3, right half at frame 9, red two frames late):
  `|R - G|` at the edge and inside, today 94.2 / 99.3, moved 3e-5 / 1.5e-5, moved by twice the offset
  (a wrong plane) 90.7 / 95.9. By construction the premise holds here, so this checks the mechanism at
  a depth discontinuity, not the lens.
- *The device fold of moved colours is the CPU fold, bit for bit:* totals, the device finish of each
  half-stack and of the absorbed whole, one and two moved colours, the site lift on and off, a last
  frame of ten terms (so `ring_mix` continues past eight). The existing fold tests still pass.
- The push: every green weight lands once in all, never on an earlier frame, the first frame stays,
  weight past the last frame lands on it, a stride or gap is spanned.

## 4. Renders

`render.py` (scratch, a copy of lane gate-windows' with this lane's paths): the desktop's environment for
a four-shot capture at its defaults, a fresh private `STREHL_CACHE_DIR` per render (deleted after), the
round's GPU lock with a queue ticket and a free-memory gate (35 GB, 45 GB for the CPU fold), waiting on
the quiet flag. Measurement renders: `--demosaic --out cam.tiff` (full resolution, linear camera RGB)
with `STREHL_OPTICAL_RESTORE=off STREHL_CARRY_RGB=raw` and `STREHL_FRAME_PARITY=even|odd` (two
independent half-stacks per arm). Owner-view renders: the default settings, `--srgb --linear-master`.
GPU fold (`STREHL_GPU_FOLD=auto`, ON on the RTX 5090) unless stated. Every render exit 0. Every master's
SHA-256: [f3-focus/results/masters-sha256.txt](f3-focus/results/masters-sha256.txt).

Scripts in [f3-focus/scripts/](f3-focus/scripts/): `render.py` and `gpulock.py` (the renders and the
lock), `halves.py` (per-channel detail and noise from the half-stacks), `edge.py` (false colour at a
drawn edge), `crops.py` (A/B crops).

Every render's command, build and SHA-256: [f3-focus/results/renders.md](f3-focus/results/renders.md).
The renders themselves were deleted when the lane closed (see "Closed on 2026-12-13").

### 4.1 Off is today (VERIFIED, GPU fold)

| Stack | Base build | F3 build, switch unset | F3 build, `on`, self-disabled |
| --- | --- | --- | --- |
| B7 (`impl\rig\caps\stack-1796952883206-8919`, 15 groups) | `65991461e374a277...` | `65991461e374a277...` | `65991461e374a277...` (red: 15 usable tiles, under 24) |
| Butterfly (`stack-1796648455445-2293`, 99 planes, 22,572) | `128a52033a6c437b...` | | `128a52033a6c437b...` (red amplitude 1.008, under 1.03) |
| Ladder scarab (`stack-1796555766941-2293`) | `19c3ea3d9743d640...` | | `19c3ea3d9743d640...` (red 1.05 frames, under the threshold) |
| M1, even half, red planted 3 planes away | | `6442a2a64d58f303...` (`off`) | `6442a2a64d58f303...` (the plant leaves red under the threshold) |

CPU fold (`STREHL_GPU_FOLD=off`): see section 6.

### 4.2 The offsets (acceptance 1)

Measured by the engine before the fold (`colour focus` lines of each render's log). Frames of the stack;
units by the capture's step.

| Stack | Frames, step | Red | Blue | Green site against green site | Red's amplitude at its own focus | Moved |
| --- | --- | --- | --- | --- | --- | --- |
| M1 (closest focus, f/8) | 31, 13 | +3.87 (IQR 3.69..4.08; 50.3 units), 3110 tiles | +1.13 | -0.000, scatter 0.05 | 1.088 | red |
| Product scarab (56,500) | 52, 20 | +1.97 (39 units), 162 tiles | +0.27 | -0.087, scatter 0.08 | 1.046 | red |
| Close weevil (closest focus, f/5.6) | 153, 13 | -2.70 (35 units, the capture runs the other way), 854 tiles | -1.05 | +0.031 | 1.050 | red, folded in reverse |
| Butterfly (22,572) | 99, 8 | +0.87 (7 units) | +1.06 | -0.001 | 1.008 | none |
| Ladder scarab | | +1.05 | +1.18 | | under 1.03 | none |
| Dense f/8 chunk 1 (56,140-56,320) | 31, 6 | 8 usable tiles | 13 | | | none (see 4.5) |

- MEASURED agreement with the colour-focus lane's independent estimator: M1 red 50.3 units here
  against 51.1 / 52.0 (B1 / B2) there; butterfly 7 against 6.9 / 7.3; scarab 39 against 33 to 37.
- The plant (`STREHL_COLOUR_FOCUS_PLANT=3`, M1 even half): red read +0.92 frames, a move of -2.95
  against the planted -3 (1.7 % off; the specification asks within 10 %). PASS.
- Green against green: 0.000, 0.087, 0.031, 0.001 frames (the specification asks 0 +/- 0.1). PASS.
- Two neutral stacks at one focus position and aperture: NOT RUN (no second neutral stack at M1's
  position and aperture).
- The field: M1's red is uniform (centre +3.94, corner +4.33); the scarab's and the weevil's red
  centre and corner differ by 0.85 and 0.92 frames, over the half-plane warning. The fold uses the
  median; the field is not built (section 1, reading 2).

### 4.3 M1, closest focus, neutral (acceptances 2, 3, 5)

`halves.py`, every 256 px tile inside the outer ring (770, all of them subject tiles), red amplitude of
`on` against `off`, median (16-84 %); noise power from the half-stack difference, arm over off. The
estimator's own controls: green and blue read exactly 1.000 in every band (they are not moved: their
planes are the same), and the planted red shift of 0.5 px on `off` reads false colour +12.9 %.

| Reading | Red B1 | Red B2 | Red B3 | Red noise B1 / B2 / B3 | False colour (R/G, 0.05-0.25 cy/px) |
| --- | --- | --- | --- | --- | --- |
| `on`, fold (raw carry, no restoration) | 1.148 (1.126-1.166) | 1.218 (1.190-1.250) | 21 tiles with signal: not read | 0.93 / 1.14 / 1.07 | 0.853 |
| `on`, after the default colour finish | 1.114 (1.097-1.127) | 1.075 (1.062-1.091) | 0.997 | 0.83 / 0.86 / 1.00 | 0.857 |
| `placebo`, fold | 0.692 | 0.556 | | 0.92 / 0.89 / 0.95 | 1.663 |
| `placebo`, after the finish | 0.750 | 0.828 | 0.992 | 0.87 / 0.86 / 1.00 | 1.787 |
| Emulation, shifted (fold.md) | 1.14-1.17 | 1.19-1.27 | | | 0.69-0.94 by crop |
| Emulation, placebo | 0.67-0.70 | 0.54-0.56 | | | 1.30-1.84 |

- Every one of the 770 tiles gains in red B2 at the fold (lowest 1.07, highest 1.32; the blade's
  bevel gains most). MEASURED.
- Acceptance 2 asks red's transfer over green's (`master_rgb.py`) to rise from 0.75 / 0.68 to at least
  0.93 / 0.90. `master_rgb.py` was not run; DERIVED from this table's power gains (1.318 / 1.484) on the
  lane's 0.745 / 0.676: 0.98 / 1.00. After the finish the amplitude gain is 1.114 / 1.075 (asked: at
  least 1.05). PASS (the fold figure DERIVED with another estimator; the finish figure MEASURED).
- Acceptance 3 asks false colour to fall by at least 20 %: it falls 14.7 % at the fold and 14.3 % after
  the finish. FAIL by that threshold. Its controls behave: the plant rises 12.9 % (asked: at least 4 %),
  the placebo rises 66 % / 79 %.
- Acceptance 5 asks red noise power in 0.30-0.50 cy/px within 5 % of `off`: after the finish 0.998,
  PASS; at the fold 1.07 on 21 tiles, FAIL at the fold (red has almost no B3 signal at f/8 and closest
  focus, so this is noise only, from planes weighted further from green's evidence).
- At the blade's edge (`edge.py`, 58 tiles within 300 px of the bevel; after the finish): false colour
  median 1.068, 23 tiles up by more than 10 %, 17 down by more than 10 %; the placebo 1.202, 37 up. The
  bevel's grind marks are diffraction-coloured (fold.md says the same of the emulation's bevel crop,
  1.11), so this measure counts real colour there.

### 4.4 Product scarab, coloured, 56,500 (acceptance 7, first half)

78 subject tiles (green B1 signal over 20 times its noise; the head), red amplitude against `off`.

| Reading | Red B1 | Red B2 | Tiles whose red power fell by more than 2 % (B1 / B2) | Worst tile's power |
| --- | --- | --- | --- | --- |
| `on`, fold | 1.078 (1.012-1.115) | 1.037 (0.984-1.093) | 8 / 14 | 0.730 / 0.615 |
| `on`, after the finish | 1.045 (1.003-1.072) | 0.998 (0.989-1.015) | 8 / 14 | 0.779 / 0.858 |
| `placebo`, fold | 0.751 | 0.710 | | |
| `placebo`, after the finish | 0.845 | 0.969 | | |
| Emulation, after the finish (nine in-range crops) | 1.03-1.06 | 0.98-1.04 | | |

- In B1 the median gain after the finish is what the emulation predicted; the placebo falls. PASS on
  that part.
- Acceptance 7 asks that no tile lose more than 2 % of red power: FAIL. The tiles that lose lie along
  the head's outline against the black ground and the setae in front of it (x 5376-6144, y 256-1280;
  x 7424-8704, y 1536-5120); the worst, (8704, 4608), loses 22 % in B1. Not settled why: candidates are
  red taken from frames whose placement differs from green's frame at a silhouette (Risks 1), the
  foreground setae (a second depth at one place), and the subject's rim at the stack's last planes
  (the end rule there is ARGUED, and Part 4's extra planes do not exist).
- The ground: mean of the ground (x 7168-9216, y 256-768, linear master) red 1.188e-4 off, 1.182e-4 on;
  green and blue equal to four digits. Still black. MEASURED.
- The flat-ROI control on that ground reads red B1 signal / noise 0.24 (`off`) and 0.28 (`on`), not
  zero: the two half-stacks share what the sensor puts on the ground in every frame. Against subject
  tiles (signal over 20 times noise) that bias is under 1.5 %.

### 4.5 The stack's first planes (acceptance 7, second half)

Dense f/8 chunk 1 (`frontier\caps\stack-1796900092655-8919`, 31 planes from 56,140 at step 6): the
engine measured only 8 usable red tiles there (its subject lies mostly outside the chunk), so `on`
self-disabled (bytes equal to `off`, both halves). The arms were run with red's offset forced to 6.2
planes (`STREHL_COLOUR_FOCUS_D=6.2,0`: the colour-focus lane's 37.4 units on the whole dense stack at
step 6). After the finish, red power against `off`:

| Arm | All 52 subject tiles B1 / B2 | Under 0.98 (B1 / B2), worst | The region before the first plane (the review's crops at (2560, 7680) and (2560, 7936), read as (y, x): x 7680-8448, y 2560-3072; 3 subject tiles) |
| --- | --- | --- | --- |
| `on` | 1.017 / 1.000 | 12 / 3, worst 0.919 / 0.966 | 0.995 / 0.997, worst 0.951 / 0.984 |
| `noend` | 1.017 / 0.993 | 19 / 21, worst 0.348 / 0.692 | 0.883 / 0.976, worst 0.453 / 0.860 |
| `placebo` | 0.961 / 0.989 | 41 / 22 | 0.978 / 0.987 |

- The end rule does what the review said: without it red loses up to 65 % of B1 power on a tile where
  the subject lies before the first plane; with it the worst there is 5 %. `noend` fails as it must.
- `on` still has 12 tiles under 0.98 in B1 (worst 0.919): acceptance 7's "not below by more than 2 % on
  any tile" FAILS here too. Red noise power in B1 rose 10 % (half-stacks of 16 frames).

### 4.6 The lateral refinement (acceptance 4) and the restoration

From the default renders' logs (`CA refinement   : measured red ...`; the preview folds every 7th
plane, with the same push between its own frames):

| Stack | Red fit `off` | Red fit `on` | Red rms against green, off / on |
| --- | --- | --- | --- |
| M1 | t (+0.057, -0.537) px, -340.8 ppm | t (+0.129, -0.485) px, -443.3 ppm | 0.136 / 0.084 px |
| Product scarab | t (-0.011, -0.186) px, +36.1 ppm | t (-0.019, -0.163) px, +31.0 ppm | 1.108 / 1.108 px |
| Close weevil | t (-0.091, -0.040) px, +113.5 ppm | t (-0.101, -0.223) px, +79.0 ppm | 0.559 / 0.621 px |

Blue's fit is unchanged everywhere (blue is not moved). Every fit stays inside the refinement's bounds
(1000 ppm, 1.5 px). Acceptance 4 asks the residual no worse than `off` + 0.03 px: PASS on M1 and the
product stack, FAIL on the weevil (+0.062 px). The second half (red against green per tile in the final
master, 84th percentile) was NOT RUN.

The restoration (part 3, step 2, not built) reads red's blend transfer from frames at green's focus. With
red moved it reads M1 0.94 -> 0.99, product 1.15 -> 1.13, weevil 0.98 / 0.98 / 0.98 -> 1.00 / 1.00 /
0.71 (at 0.2 / 0.3 / 0.4 cy/px); red's cutoff is unchanged. So the restoration lifts a moved red a little
less than an unmoved one; the weevil's 0.71 at 0.4 cy/px is unexplained. MEASURED, one render each.

### 4.7 Glints and highlights (acceptance 8), bounded ring (10), capture extension (11)

NOT RUN. The glint layer still weighs every plane from green's energy (part 3, step 3, not built); the
highlight planning is untouched. The ring is not bounded or decimated (the largest ring here: 3 slots on
M1's half-stacks, 2 on the weevil); the capture extension is the capture side's.

## 5. Cost (not rule 51 timings)

M1, default settings, GPU fold, `STREHL_FOLD_TRACE=1`, one render each, the GPU lock held, host CPU load
read before and after each render (PowerShell `Win32_Processor.LoadPercentage`): off 8 % / 5 %, on 0 % /
19 %. Other lanes were building on the machine. Bytes: each equals the untraced render of its arm.

| | Off | On |
| --- | --- | --- |
| Offset measurement (before the fold; one decode of each plane's first RAW) | none | 4.0 s (31 planes); 7.1 s product (52), 12.9 s butterfly (99), 18.5 s weevil (153) |
| Preview fold (trace) | 3.77 s | 3.67 s |
| Main fold (trace) | 10.46 s | 10.01 s |
| Fold thread waiting for decodes | 6.75 s | 6.71 s |
| Upload (stage) | 2.23 s | 2.02 s |
| Whole render, wall | 35.6 s | 36.6 s |

The fold is bounded by decoding at these settings; the ring's dispatches (`ring_put`, `ring_mix`, two
more accumulations a level) did not show in the fold thread's steps. The measurement is a serial
decode pass before the fold: extra files read, which rule 51 says the owner must accept or the
measurement must move into the fold (part 2, step 4). Device memory: the ring is its own binding,
`slots x one weight pyramid` (80 MB a slot at 61 MP; 160 to 240 MB here). Host memory with the CPU
fold: the same ring on the host. Not measured: peak memory, the CPU fold's cost.

## 6. The CPU fold

B7 (`impl\rig\caps\stack-1796952883206-8919`, 15 groups, default settings with the restoration on,
`STREHL_GPU_FOLD=off`), one render at a time under the GPU lock, at least 30 GB available before each
(the root's rule for B7, 2026-12-13 14:2x), peak memory read every 0.5 s with `psutil`; a render would
have been stopped under 8 GB available. VERIFIED:

| Render | Build, arm | Master SHA-256 | Equals | Peak working set / private | Least available |
| --- | --- | --- | --- | --- | --- |
| `b7-base-cpu` | base, default | `65991461e374a277...` | the GPU fold's | 26.83 / 28.36 GB | 13.4 GB |
| `b7-off-cpu` | F3, switch unset | `65991461e374a277...` | the base build's, both folds | 25.61 / 26.92 GB | 11.8 GB |
| `b7-d3-cpu` | F3, red forced +3.4 planes | `34c7b14d99283ee7...` | `b7-d3-gpu` | 27.54 / 28.48 GB | 12.8 GB |
| `b7-dm3-cpu` | F3, red forced -3.4 planes (reverse fold) | `1d9f7d59ac44e0a8...` | `b7-dm3-gpu` | 26.39 / 27.79 GB | 11.3 GB |

Off is byte-identical to the base build on the CPU fold too, and with a colour moved (either direction)
the CPU fold gives the GPU fold's bytes on a real stack. Wall times 50 to 176 s (the first render read
the capture cold), other lanes at work: not timings.

## 7. Crops for the owner

Native crops, 400 px, from the default-setting masters (`--linear-master`, BT.709 linear), `off` left,
`on` right, a black rule between; one display transform per pair (scale = the `off` crop's 99.5th
percentile, the sRGB curve). Files in [f3-focus/crops/](f3-focus/crops/) (`-red` is the red channel alone
as grey, through the same curve with red's own scale).

| File | Stack, origin (x, y), size | What to look at |
| --- | --- | --- |
| `m1-a-ab.png`, `m1-a-red-ab.png` | M1, (6144, 512), 400 px | The bright specks: their cores are cyan (short of red) on the left and less so on the right; in red alone, the specks are finer. MEASURED on the crop's 239 brightest specks: core R/G 0.619 off, 0.659 on (the crop's mean R/G 0.824 / 0.839). |
| `m1-c-ab.png`, `m1-c-red-ab.png` | M1, (6500, 3800), 400 px | The blade's ground bevel (a depth edge against the print below): the red streaks of the grind marks are crisper on the right; look for any new coloured edge along the blade's border (none seen). |
| `we-pale-ab.png` | Close weevil, (6250, 1450), 400 px | The pale scales on the snout: their red-orange glints and edges are slightly tighter on the right. A small change. |
| `pr-a-ab.png`, `pr-a-red-ab.png` | Product scarab, (6320, 1450), 400 px | The head's cuticle where red gains most (1.11 in B1): little to see in colour. |
| `pr-edge-ab.png`, `pr-edge-red-ab.png` | Product scarab, (8600, 4500), 400 px | The head's rim against the black ground, setae in front: the place where `on` loses red detail (up to 22 % of B1 power on its tile). Look at the rim's sparkle and the setae. |

The differences are small at a glance; the red-only pairs show them best. The ground stays black.

## 8. Acceptance lines (fold.md, F3)

| # | Line | Result |
| --- | --- | --- |
| 1 | Offsets: green against green 0 +/- 0.1 plane; a planted 3-plane re-indexing of red read back within 10 % | PASS (0.000 to 0.087; -2.95 for -3). Two neutral stacks at one position and aperture: NOT RUN |
| 2 | Red detail at the fold: red's transfer over green's from 0.75 / 0.68 to at least 0.93 / 0.90 (M1); placebo below off; after the finish at least 1.05 in B1 and B2 | PASS on M1 (fold 0.98 / 1.00 DERIVED from MEASURED gains 1.148 / 1.218; finish 1.114 / 1.075 MEASURED; placebo 0.692 / 0.556). The dense f/8 stack: its own measurement self-disables; with the offset forced, 1.017 / 1.000 after the finish |
| 3 | False colour on the neutral target falls at least 20 %; planted control at least +4 %; placebo rises | FAIL on the threshold (-14.7 % fold, -14.3 % finish); control +12.9 % and placebo +66 % / +79 % PASS |
| 4 | Refinement residual no worse than off + 0.03 px; red against green per tile in the master | PASS M1 (0.136 -> 0.084) and product (equal); FAIL weevil (+0.062); per-tile master check NOT RUN |
| 5 | Red and blue noise power 0.30-0.50 cy/px within 5 % of off | PASS after the finish (M1 0.998, product 1.000, dense 1.0); FAIL at the fold on M1 (1.074, noise only) |
| 6 | Far focus: self-disables and the output is byte-identical | PASS (butterfly and ladder scarab, master equal to the base build's, GPU fold) |
| 7 | Coloured subject and the stack's ends: on not below off by over 2 % on any tile; above off in B1 in range; placebo below; noend loses where green sits on the first planes | B1 above off (product 1.045) and placebo below: PASS. noend loses (worst 0.35 of B1 power; the front region 0.883 against on's 0.995): PASS. "No tile below 2 %": FAIL (product 8 / 14 tiles, worst 0.78; dense 12 tiles, worst 0.92) |
| 8 | Glints and highlights | NOT RUN |
| 9 | Performance (rule 51) | NOT RUN (waits for the root's word); fold trace and rough wall times in section 5 |
| 10 | The bounded ring | NOT RUN (not built) |
| 11 | Capture extension | NOT RUN (capture side) |
| Contract | Off byte-identical, GPU fold and CPU fold | PASS: B7 on both folds (section 6); the butterfly and the ladder scarab on the GPU fold through the self-disabled switch |

## 9. Not done, and why

- The specification's `blend`, `component` and `own` arms (section 1, reading 7).
- The offset field (one median offset over the frame) and the per-lens record (section 1, readings 1
  and 2). The measurement is a separate decode pass, not taken during the fold.
- Part 3: the restoration's references at the colour's own focus, the glint layer's moved weights, the
  highlight plan's check (part 3, steps 2 to 4); the refinement preview moves red between its own stride
  frames instead of decoding partner frames.
- Part 4 (capture extension) and the bounded ring (step 10).
- `master_rgb.py` (acceptance 2 is read with `halves.py`); the per-tile red against green check of
  acceptance 4; glints (8); a second neutral stack (1); rule 51 timings (9); half-stack metrics on the
  close weevil (disk: its renders stop at the owner-view masters).

## 10. Would I make it a default?

No, not yet. What it gives: on a neutral subject at closest focus, red detail at the fold +15 % (B1)
and +22 % (B2) in amplitude, +11 % / +8 % after the colour finish, every tile of M1 gaining, specks'
cores less cyan; on the coloured scarab +4.5 % in B1 after the finish; it switches itself off at far
focus with the bytes unchanged. What stands in the way:

1. Acceptance 7's "no tile loses over 2 %" fails on the scarab's rim and setae (worst 22 % of B1
   power) and on 12 tiles of the dense stack. The cause is not settled (section 4.4).
2. False colour falls 15 %, not the 20 % asked.
3. The weevil's refinement residual rises 0.06 px; the restoration and the glint layer still take red
   at green's focus (part 3).
4. The offset measurement reads every plane's first RAW once more (4 to 19 s on these stacks), serial,
   before the fold: rule 51's "extra files read", for the owner to accept or to move into the fold.
5. Rule 51 timings, the CPU fold's cost and an independent review are owed. The specification pairs F3
   with F2 for acceptance (neither a default alone), and F2 is stopped.

## 11. Risks

- One offset for the whole frame: the scarab's and the weevil's red fields differ by about one plane
  from centre to corner.
- The measurement can be fooled by glints on a coloured body (red and green from different surfaces) and
  needs about 24 tiles whose peak lies inside the stack; a short or decentred stack self-disables
  (dense chunk 1, B7).
- A reversed pass (negative offset, and the placebo) folds the frames in the other order: bytes differ
  from a forward fold by rounding even where nothing moves.
- The flat-ROI control on black ground does not read zero (sensor pattern shared by both half-stacks);
  the bias is under 1.5 % of subject-tile signal.
