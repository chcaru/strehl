# Lane f3-focus: red and blue at their own focus (plan rank 7, F3)

Brief: [briefs/f3-focus.md](briefs/f3-focus.md). Specification:
[fold.md, F3](../../docs/proposals/2026-12-image-quality-frontier/fold.md#f3-red-and-blue-at-their-own-focus).
Base: main `be54380fd` (worktree commit `e460c0ab6`), branch `impl/f3-focus`.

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
