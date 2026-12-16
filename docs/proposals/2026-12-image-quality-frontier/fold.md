# Strehl image-quality frontier: the fold

Part of [the image-quality frontier plan](../2026-12-image-quality-frontier.md) (2026-12-10). Nothing
here is implemented. Evidence labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

**Status on 2026-12-13** (the plan's section 14.5): F1 and F2 stopped, "not now"
([matched-fusion.md](../../../experiments/frontier-impl-2026-12-10/matched-fusion.md); plan 14.3, rows 26
and 27). F3 to F5 not started; F3 has an open point from the lateral-colour refinement (plan 14.4, row
35).

## 4. The fold

On a four-shot stack the shipping fold holds twelve planes per frame on the half-resolution grid (each
colour at each of the four sites, kept as `LL, LH, HL, HH` per colour) and computes **one weight map per
pyramid level for all twelve**, on the green luma at the quad centre (read from `pyramid.rs` and
`fold.wgsl` by the fusion lane, fusion.md 2.1). The weight is a power of a smoothed, pooled band energy
above a floor of twice the model's noise, with exponent 8 on the four finest levels, so everything finer
than 0.25 cycles/px is fused with weights read from luma detail coarser than 0.25 cycles/px at the power
8: an election among about two planes at today's step (about five at a step four times finer).
The bound is the matched filter over the through-focus curve,
`sum h y / sum h^2`, under which a stack is worth `EW = 1.064 x` the power FWHM in planes (DERIVED): 8.6 /
5.1 / 4.1 planes in B1 / B2 / B3 on the butterfly at f/8 and 7.5 / 4.5 / 3.0 on the green scarab wide open
(MEASURED coherent widths).

What stands of the fusion lane's headline after the independent review
([review.md](../../../experiments/frontier-2026-12-10/review.md), claim 1) is narrower than the lane
wrote it.

- **The finest band, on bright single-surface texture.** On sensor noise in 0.30 to 0.50 cycles/px a
  matched estimate over the planes carries about half the noise power of the fold's election: 2.13
  DERIVED for exponent 8; 0.43 to 0.73 MEASURED at fixed weights on chosen tiles of three subjects,
  prototype against prototype; 0.50 MEASURED on the butterfly's engine half-stacks; 0.52 on a planted
  stack with independent noise and independent weights (MEASURED by the reviewer, not independently
  checked). The factor is a property of the scene (0.9 on a planted dense texture). It is not measured
  in the engine's geometry, on weak texture, or on two layers.
- **Below 0.30 cycles/px the half-stack figures are not noise.** Against the engine's own fold on the
  engine's own plane renders the one-pass matched estimate reads 0.35 / 0.43 / 0.50 (half-stacks of
  the even and the odd planes). The lane read that as 2.9 and 2.3 times the noise power in B1 and B2.
  It is how much an even-plane fold and an odd-plane fold differ: sensor noise is 3.5 % (B1) and 9 %
  (B2) of that difference, a planted stack returns the same ratios with the noise removed, and the
  lane's own choices of window give 1.4 to 2.9 (B1) and 1.7 to 2.3 (B2). The fold's signal there is
  already hundreds to thousands of times its noise.
- **The lane's score cannot see bias.** Signal in every table is what two estimates of one estimator
  share, so a repeatable error counts as signal; by that score the plain mean of the planes beats the
  fold in every band. Scored against a planted scene, noise and bias together, the one-pass matched
  form's error at the same delivered spectrum is 2 to 6 times the election's below 0.30 cycles/px and
  0.6 to 0.9 times above; on a noise-limited plant (a dark subject) it is 0.3 to 0.4 times in every
  band (MEASURED by the reviewer on a plant, not independently checked).

So F2 is specified for the finest band and for noise-limited detail first, and it is accepted on error
against a reference, not on noise between two estimates alone. "The same picture at half the noise" is
not claimed. The engine's own fold with its exponent lowered to 1 on every level reads 0.27 / 0.40 /
0.59 by the half-stack score and pays with haze: dark pixels up 9 % of the tile median (17 % in the
worst tile) and fine detail at a third of its power (MEASURED). F1 serves the estimator; F3 to F5 are
what has to change with the fold.

Plane density, in the lane's raw route. On the butterfly decimated in software and on tonight's dense
stack of the scarab head (step 6 units, three to four times denser than a product stack) each halving
of the step buys the election 1.5 to 1.85 times in signal-to-noise power and a matched estimate 1.5 to
1.95 times (MEASURED, fusion.md 3.7; the `sites` split on 14 chosen bright tiles, prototype against
prototype). The best matched form carries about half the election's noise from 6 units to 48 (0.51 /
0.45 / 0.43 to 0.59 / 0.61 / 0.57); the one-pass form, which is the one specified, half to seven tenths
(0.52 / 0.54 / 0.59 at 6 units, 0.57 / 0.69 / 0.72 at 48). Above 0.15 cycles/px 38 to 78 % of what that
split calls noise is the mismatch of a group's four unregistered shots, not sensor noise (the
reviewer's reading of the lane's own table). So "planes are photons" is a statement about that route
below 0.2 cycles/px.

In the engine it does not hold as written (MEASURED,
[engine-pair.md](../../../experiments/frontier-2026-12-10/engine-pair.md) and fusion.md 3.9; author-run,
not independently reviewed). On tonight's 1 s dense stack the pixel-shift gate refused 107 of 121
groups and folded 56 of them as one demosaiced shot, so most of those planes' light was lost before
the fold saw it. And two gate-assembled 3.2 s planes of a still, lit, textured scene differ by 1.7 to
2.3 times the pipeline's noise power from 0.20 to 0.35 cycles/px: an error that is a fixed share of
the signal, independent from group to group, and not tied to where the four shots landed (cause
UNVERIFIED). Planes average that error like noise; more light per plane does not lower it. Both are
item [P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly).

**Order of work for this section.** F1 is built first; it changes no pixel. F2 is prototyped and
measured on green in the engine (its first stage needs neither F1 nor F3), against a planted truth
before any half-stack score is read. **F2 and F3 are then accepted together, and neither becomes a
default alone**: a matched window centred on green's depth is 33 to 52 lens units off red's focus at
close focus, most of a coherent width of the fine bands there, and every figure of F3 was measured
against the election. F3 under today's election is still a meaningful arm on its own, as the
colour-focus lane measured it. F4 is specified under the election, which is what can be
built today, and is accepted again with F2, whose two-layer solve then supplies its layers on the fine
levels. F5 comes last, and only if F4 leaves a veil that can be seen.

### F1. The depth product

Evidence and the full derivations: [fusion.md](../../../experiments/frontier-2026-12-10/fusion.md),
scripts in `experiments/frontier-2026-12-10/fusion/`.

**What the owner will see.** Nothing on its own. The depth file written beside a photograph gains pages.
It is the measurement F2, F3, F4 and F5 all read, built once.

**Mechanism.** A matched window has to know where each coefficient's focus lies along the stack, how sure
that is, and whether a second layer is there. Today's depth map holds one peak per 8 px cell and no
uncertainty. The earlier depth-held fusion (`STREHL_FUSION=depth`, off) failed exactly where one depth
per cell was false: on the mirror-like scarab the sharpest plane lies more than 7 planes from a smooth
surface at 21 % of pixels (glints focus away from the surface), and hair stands 15 to 19 planes off the
wing behind it. A depth that is wrong by a known amount costs little: 0.5 / 1 / 2 planes of error cost
1.2 / 4.6 / 17 % of B3 amplitude at an amplitude width `s` of 2.3 planes (DERIVED, `exp(-d^2 / 4 s^2)`),
and a window widened by the depth's stated uncertainty stays unbiased. A depth that is wrong with no
warning makes beads and veils.

**Evidence.**

- MEASURED (fusion.md 3.3, raw route, planes registered inside each crop, widths from the lag between
  planes, two-fold cross-fitted): amplitude width `s` in planes, B1 / B2 / B3: butterfly f/8, step 8
  units, 48 tiles, 4.83 / 2.85 / 2.31; green scarab f/5.6, step 7 units, 18 tiles, 4.24 / 2.56 / 1.68.
  The butterfly follows the diffraction defocus law to 1.4 % rms over 22 rings (`EW(f) = 1.003 / (nu (1 -
  nu))` planes, `f_c` = 0.670 cycles/px); the scarab wide open does not (7.7 % rms; the width keeps
  falling to 2.2 planes at 0.49 cycles/px). So widths are measured per stack and the law is a prior.
- MEASURED at tile scale (fusion.md 5.2, from the lane's run logs): the depth read from every second
  plane differs from the full stack's by 0.10 planes rms on the butterfly and by 0.35 planes on
  tonight's dense stack of the scarab head, whose energy curves are three times wider in planes.
- MEASURED (fusion.md 3.7; the dense stack, 14 tiles of weakly textured cuticle, step 6 units; noise at
  the election's delivered spectrum over the election's noise, in that section's three bands): a
  window held at the raw per-pixel maximum of the energy curve reads 0.64 / 0.76 / 0.90, the same
  window held at each tile's depth 0.51 / 0.45 / 0.43, the energy-read weights 0.52 / 0.54 / 0.59. On
  the butterfly's scales the three agree. A per-pixel maximum of a noisy energy curve puts the window
  on the wrong planes, so the product has to be a regularised surface with a stated uncertainty.
  These three are noise at fixed weights (the `sites` split); they do not see an estimator's bias.
- MEASURED by the reviewer on a planted stack, not independently checked
  ([review.md](../../../experiments/frontier-2026-12-10/review.md), claim 1d; error against the planted
  scene, noise and bias together, over the election's, B1 / B2 / B3): a depth-window estimate keeps
  its gain on a gentle surface (0.41 / 0.39 / 0.48 on a 2-plane tilt) and loses it on a rough one with
  a raw per-pixel depth (0.98 / 1.26 / 1.29 at 2.5 planes rms of relief, 1.6 to 1.8 at 5 planes rms).
  The same conclusion as the lane's, scored against a truth: the depth must be a regularised surface.
  No regularised surface was scored on the rough plant.
- MEASURED (3.7): on that stack the coherent widths are 11.1 planes at 0.09 cycles/px and 7.1 to 7.5
  planes at 0.19 to 0.25 cycles/px, 43 to 67 lens units in all near focus 56,500, against 18 units for
  the butterfly's finest band near 22,600. In lens units the widths change with the focus distance as
  well as with the aperture: one more reason they are measured per stack.
- MEASURED (3.6, 5.4): the width statistic (pooled through-focus energy at least 1.3 times as wide as
  the median) marks 26-29 % of the two butterfly tiles where hair stands off the surface; the two-peak
  rule marks 4-8 % of them (8-14 % with its margin). A width statistic does not separate glints from
  body (3.5 % of glint pixels and 4.8 % of body pixels lie above 1.5 times the median width): a glint is
  as narrow through focus as texture, at a different depth, and needs the glint layer's own mask.
- MEASURED by the census lane, cited by this one: 11-24 % of lit pixels in hairy regions hold two sharp
  layers (no validated one-layer control; glints inflate the count).
- Stated by the lane from the decision record and the source (fusion.md 2, no label): the fold already
  records per-cell band energies of every frame in its one pass (for the glint layer, the depth map and
  the restoration's reference frames).
- Not measured: the product on 8 px cells against a full stack's (only tile scale); whether `u1` as
  specified covers the error; the second-layer rule as specified (the prototype used another); layers
  closer than 4-8 planes; anything in the engine. Nothing was built.

**Specification.** Not implemented. The lane's 5.2, with 5.3 and 5.4 where they bear on it.

1. *Grid and fields.* Per 8 px cell of the plane grid (the grid `STREHL_DEPTH_MAP` already uses), four
   small planes plus two flags:

   | Field | Meaning | How | Accuracy needed |
   | --- | --- | --- | --- |
   | `z1` | focus plane of the strongest layer, fractional plane index | log-parabola through the pooled luma energy (levels 1 + 2) at its maximum and the two samples beside it | 1 plane rms (0.5 / 1 / 2 planes cost 1.2 / 4.6 / 17 % of B3 amplitude at `s` 2.3) |
   | `u1` | its uncertainty, planes | from the fit: `s_E / sqrt(2 x peak energy over noise x samples)`, floored by the scatter of `z1` against the 3 x 3 cells' median | to a factor 1.5 |
   | `z2`, `u2` | a second layer | the one definition below the table | as `z1` |
   | `conf` | which rule of F2 applies | `u1 <= 1` and peak energy above 16 times the floor | |
   | glint | the layer is a glint | the glint layer's mask and its measured focus, written as `z2` | |

   `s_E` and "samples" are not defined in the lane's table; read here as the energy curve's own width
   through focus (2.0-3.4 planes, the amplitude width of the weight bands) and the number of samples
   pooled in the cell. To be fixed when built.

   *The second layer, one definition (used by F2, F4 and F5).* A cell has a second layer when its
   through-focus curve of pooled luma energy (levels 1 + 2) has a local maximum at least `sep` planes
   from `z1`, with a valley between the two, whose energy is at least a quarter of the first's and
   above the noise gate's floor. `z2` is the largest such maximum, fitted like `z1`; the set of
   two-layer cells is opened by one cell and dilated by two. `sep` is the plane distance at which the
   stack's calibrated blur radius reaches 3 px (F4, step 2: by this document's arithmetic 4.0 planes at
   0.742 px a plane, 2.9 at 1.017). A cell inside the glint layer's mask carries the glint's measured
   focus as `z2` and the glint flag: a second depth, not a second surface, and F4 and F5 leave it
   alone. This is the fusion lane's final rule (fusion.md 5.2, 5.4). The census lane's rule for its D1
   (F4) has the same threshold and the same `sep`, without the valley and without the opening, and a
   second way to qualify: a cell whose depth differs from a neighbour two cells away by `sep` or more
   with both measured. The fusion lane's form is kept for `z2`, because a second maximum with no
   valley is one broad layer (a hair sloping through depth) and a lone cell is noise. The census
   lane's neighbour test is kept for what it finds, a depth step with one layer on each side: it
   nominates a tile for F4 and writes no `z2`. Neither lane's numbers were taken with this rule. The
   census count (11-24 % of lit pixels) used six planes, a quarter and six times the floor, per pixel;
   the fusion prototype used six planes, 0.15 and a valley under 0.6. Both counts are repeated with
   the one rule before anything reads the product (acceptance). Still open: on 51 to 81 % of the
   census lane's two-layered pixels the master follows neither layer by that lane's margin, and what
   the master shows there is not known; no one-layer control validated the count; glints inflate it;
   layers closer than 4 to 8 planes are not resolved by either rule.

   *A regularised surface, not a per-pixel maximum* (fusion.md 5.2). `z1` is fitted per cell with its
   `u1`, then smoothed over neighbours in proportion to `u1`: a weighted plane fit over 5 x 5 cells,
   with edges kept where two confident neighbours disagree by more than their uncertainties. F2's
   rule 3 takes over wherever `u1` stays above a plane.
2. *Cells with no confident peak* take the weighted median of their neighbours with `u` grown by the
   distance (the depth guide's fill). They are then F2 rule 3 or 4 material unless the grown `u` is still
   under a plane.
3. *Sloped structure.* Where a hair runs through depth inside a cell, `u1` must grow (the scatter of
   `z1` against its neighbours is what makes it), which sends the cell to F2's rule 3 or 4.
4. *Where it comes from, in order of preference.*
   1. **A depth preview pass before the fold**: every second plane, member 1 only, the green luma at half
      resolution through the stack's map, energies of levels 0 to 2 per cell. Every second plane, not
      every eighth as the lateral-CA preview: the energy curve is 2.0-3.4 planes wide, so two-plane
      sampling keeps three samples inside it and the parabola holds. It can share its decodes with the
      CA preview. Cached with the stack's other measurements.
   2. **During capture** (the desktop folds as frames arrive): the product of a cell is final 3 `s`
      after its peak has passed; F2's energy-read source serves until then and nothing is re-folded.
      Not a first step.
5. *Coherent widths, in the same pass.* `s` per level and plane group from the lag products of preview
   frames 2, 4 and 6 planes apart on a few hundred 64 px tiles (the depth guide's measurement), fitted
   to `EW(f) = C / (nu (1 - nu))` where the fit holds to 5 % (f/8: 1.4 % MEASURED) and taken per level
   where it does not (wide open: 7.7 %). The exponents of F2's energy-read source on the lifted planes
   follow from `f_c` alone: `q = (1/2) (nu_s (1 - nu_s) / (nu_w (1 - nu_w)))^2`, `f_s = 0.5 - f_w`,
   `f_w = 0.19 x 2^-l` cycles/px: about 0.8 and 2 at levels 0 and 1 for `f_c` 0.67 (DERIVED). They are
   forgiving: a factor 2 costs 6 % in noise and 18 % in amplitude, which the level gain removes.
6. *Colour offsets (for F3).* With `D_c(x)` from F3's offset record (the lane's CF2: four coefficients
   per colour), the window of colour `c` is centred on `z_j + D_c(x)` with that colour's own width `s_c`
   (10-20 % from green's, the colour-focus lane). See F2, "Colour".
7. *Order along the camera axis (for F4).* The capture's manifest lists every plane's lens focus
   position (`focus_positions`). On this lens larger units focus closer (63487 is the closest-focus
   end of the travel), so of two layers the one whose plane has the larger lens position is the
   nearer. The direction is a property of the lens and belongs in the lens profile, as one sign; the
   product stores depths as plane indices and the render report states which way they run. Checked
   on the census lane's exhibit (VERIFIED by reading the butterfly stack's manifest: 22265 to 23045 in
   steps of 8, so the plane index rises with the lens position): the hairs are sharp at planes 84 and
   87 and the tuft behind them at plane 72.
8. *Output.* Written beside the output: the `.depth.tif` gains pages. The two lanes name different
   pages for the same file (census: page 2 the second maximum, page 3 its contrast; fusion: `u1`, `z2`,
   `u2`, `conf`). One layout, this document's arrangement: 0 `z1`, 1 its contrast (both as today), 2
   `z2`, 3 its contrast, 4 `u1`, 5 `u2`, 6 flags (`conf`, glint, filled), with the widths `s` per level
   and plane group, the fit's residual and F4's blur law `c` in the render report.
9. *Switch.* `STREHL_DEPTH_PREVIEW = off | 2` (no preview, or every second plane). Default `off` until
   the acceptance passes. Off reads no extra file, changes no byte of the picture or of today's depth
   map, and leaves F2 on its energy-read source.

*Consumers.*

- **F2**: windows from `z`, `u`, `s`; F2's rule 2 reads `conf` and the presence of `z2`.
- **F3**: the centre of each colour's window is `z_j + D_c(x)`, F3's offset field applied to this
  product's depth (item 6). The fusion lane's final text (fusion.md 5.2; stated, not measured in any
  prototype): under the depth-read source **no ring of weight maps is needed**, because the weights
  are functions of `k - z - D_c`, evaluated per element as F3 evaluates `D_c`. F3's end rule becomes a
  rule on the window's centre (no offset for a layer whose `z` lies on the stack's first plane, rising
  to the full offset over `ceil(D)` planes). The two candidates of F3's fallback arm (red at `D = 0`
  and at `D_R`, with a pooled choice per 16 px cell) would be two accumulations for red with their own
  normaliser sums, 4 more units. Under the energy-read source the weights are
  data and F3's ring of K weight maps is used unchanged: colour `c` reads the energy weight of slot
  `k - D_c`. At the stack's ends a window that runs off the stack has a small normaliser: cap its
  gain at 2 (deliver the colour attenuated rather than amplify noise) and ask the capture for the
  missing planes. No red or blue matched estimate was measured; the lane's whole evidence is green.
  The order of work is the section's rule: F2 is measured on green without F3, and the two are
  accepted together.
- **F4 and F5**:
  - *The second layer and its contrast per cell*: pages 2 and 3, on the one definition of item 1.
  - *Which layer is nearer the lens*: item 7.
  - *The glint flag*: the glint layer's mask, with the glint's measured focus written as `z2`. F4's
    occlusion test refuses flagged cells.
  - *The blur law's `c`*: not part of this product. It carries the coherent widths `s` (planes, per
    level); F4's `c` (px of radius per plane) stays F4's own fit, and both go in the render report.
    Open: neither lane relates `s` to `c`, and one stack measurement could give both.
  - *The composite*: under F2 the matched filter supplies the two per-layer estimates on the
    coefficients it covers (in its first stage the lifted planes, above 0.25 cycles/px), each at its
    own focus and with a known variance, and F4's matte composes them, `S_near + (1 - M) S_far`; where
    F4 is off or has no matte the fold delivers `S1 + S2`. Everything F2 leaves to the election (the
    coarse levels, the base, and `LL` wherever F2's gate keeps the election) still comes from F4's
    second fold of the tile with a plane mask (F4, steps 5 and 9).
  - *Resolution*: the product is per 8 px cell and F2 reads it bilinearly from cell textures; F4's
    labels and matte are per pixel and come from its own tile pass, with the product nominating the
    tiles. Open: whether a two-layer solve at cell resolution is good enough within a few pixels of a
    hair's edge.
- **The restoration's in-focus tiles** and the **existing depth map output**: the same grid and the same
  first two pages, so both keep working; with the preview the depth is known before the fold instead of
  during it.

**Acceptance.** The lane's criterion 8, then this document's additions (marked).

- Controls first. *Must fail:* the product read from every 8th plane (the CA preview's density) must
  miss the 1 plane threshold below. *Planted* (this document's): the lane's planted stack (12 real
  butterfly crops, a planted non-integer depth and a tilt of 2 planes across half the tiles) must read
  `z1` back within its stated `u1`.
- `z1` within 1 plane rms on confident cells against the full stack's, at tile scale and on 8 px cells;
  `u1` covers the error at 2 sigma on 95 % of cells. Prototype: 0.10 planes at tile scale from every
  second plane.
- (From the review.) On the planted stack of F2's criterion 0 with a rough surface (2.5 and 5 planes
  rms of relief), a window centred on the product's `z1` and widened by `u1` leaves an error against
  the planted scene no larger than the election's in any band where F2 would use it. Must fail: the
  raw per-pixel maximum of the energy curve (the reviewer's prototype read 0.98 / 1.26 / 1.29 and 1.6
  to 1.8). This is the test of the regularisation; the 1 plane threshold alone does not see it.
- Before F2's depth-read stage is built: count the two-layer and wide-width zones on the four standing
  stacks (the lane's falsifier 3) with the one definition of item 1, and repeat the census lane's
  count on its three butterfly crops with the same rule and with glint cells excluded.
- (This document's) Glint cells of the green scarab carry the glint flag and a `z2` equal to the glint
  layer's measured focus; with the preview off, today's depth map bytes are unchanged.
- GPU fold and CPU fold produce the same product. Rule 51 timings before any default.

**Cost.** ARGUED, not measured: 50 of 396 decodes on a 99-plane stack and one plane instead of twelve
through the gather, about a tenth of the fold. One more pass over every second plane (one member, luma).

**Risks.** A hair sloping through depth widens the energy curve and the cell reads one broad layer (the
guard is item 3). Layers 2 to 6 planes apart cannot be told from one. The preview reads member 1
only; the lane does not say what it reads on a plane whose group was refused or rebuilt, or on a
highlight group. The fill hands a neighbour's depth to a cell that may be at another depth; its grown
`u` is what keeps that honest.

**Falsified by.** Criterion 8 failing on 8 px cells although it holds at tile scale. The planted
rough surface: a window on the regularised `z1` leaving a larger error against the planted scene than
the election, as the raw per-pixel depth does. Two-layer and wide-width zones covering more than about
a fifth of typical subjects with layers too close for the product to resolve: the depth-read stage's
gain is then confined to plain surfaces.

**Depends on / interacts with.** F2 (reads it; serves without it in its first stage). F3 (window centres
per colour; no ring needed under the depth-read source). F4 and F5 (one product with their two-peak
pages; the list above). The glint layer (its mask and measured focus become the glint flag and `z2`). R1
to R3 ([restoration.md](restoration.md): the in-focus tiles). The lens profile (the direction of lens
units; [capture.md](capture.md)). P1 ([before-the-fold.md](before-the-fold.md): the preview's energies
are read on planes whose levels differ; the fit uses ratios of neighbouring planes' energies, so a level
step of a few per cent should move `z1` little: ARGUED by this document, not measured).
[P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)
(the preview reads member 1 only, so the placement of a group's four shots does not enter the product:
ARGUED from the specification).

### F2. Matched-filter fusion of the finest band and of noise-limited detail

Evidence and the full derivations: [fusion.md](../../../experiments/frontier-2026-12-10/fusion.md). The
independent review of its headline: [review.md](../../../experiments/frontier-2026-12-10/review.md),
claim 1. The lane's two stages (F-A, F-B) and its arms (A0 to A8) are named once below; the scope, the
noise-limit gate, arm A9 and criteria 0 and 0b are this document's, written from the review.

**What the owner will see.** If the prototypes hold in the engine: less grain in the finest detail
(above 0.30 cycles/px) of bright, single-surface texture, up to half the noise power there, and less
grain in the fine detail of dark, noise-limited parts of a subject. The finest band is the one the
restoration lifts most, so the gain should show as a cleaner restored picture or a sharper target at
the same grain (criterion 10; ARGUED, not measured). On dense, busy texture the gain is small (about a
tenth on a planted one). Mid and coarse detail of a well-lit subject does not change: it is not limited
by noise today, and averaging planes there would trade noise that is not seen for a small repeatable
error. This is not "the same picture at half the noise". Glints, the black ground and the coarse
levels as today.

**Correction (2026-12-11, lane `matched-fusion`,
[matched-fusion.md](../../../experiments/frontier-impl-2026-12-10/matched-fusion.md), "Conclusion",
correction 1;
[reviews/matched-fusion.md](../../../experiments/frontier-impl-2026-12-10/reviews/matched-fusion.md),
second pass).** On the repaired planted-truth harness the ideal estimator takes about a third of the
election's B3 noise power at matched transfer (0.64) and about 30 % of its B3 error against the scene
(0.70), not half. The Python's half came from best-case tiles and split scores that favour averaging.
MEASURED on a plant. The lane closed with the verdict "not now" (the plan's section 14.3).

**Mechanism.** One opaque surface at depth `D(x)` (in planes); plane `k` at spatial frequency `f` is
`Y_k = H(f, k - D) S + N_k`, with independent noise of variance `sigma^2`. The best linear unbiased
estimate and its variance are

```text
S^ = sum_k H_k Y_k / sum_k H_k^2,        var = sigma^2 / sum_k H_k^2
```

so the stack is worth `EW = sum_k H_k^2` in-focus planes. For a Gaussian through-focus amplitude
`H = exp(-j^2 / 2 s^2)` (power FWHM `W = 1.665 s`), `EW = s sqrt(pi) = 1.064 W`; a perfect lens's curve
gives 1.050 W. Any "weights times frames" estimator has, at matched amplitude, an excess noise
`R = (n / g^2) sum H_k^2 / sigma^2 >= 1`, equal to 1 only for weights proportional to `H_k`. A soft-power
selector with exponent `p` on band energy has weights `H^(2p)`; with noise-free weights (DERIVED):

| exponent p | 0.5 | 1 | 2 | 4 | 8 | hard max |
| --- | --- | --- | --- | --- | --- | --- |
| gain `sqrt(2p / (2p + 1))` | 0.707 | 0.816 | 0.894 | 0.943 | 0.970 | 1 |
| excess noise `R = (2p + 1) / (2 sqrt(2p))` | 1.00 | 1.06 | 1.25 | 1.59 | 2.13 | `EW` |

The matched filter is exponent 0.5 with the right normaliser. The shipping fold is exponent 8, and on a
four-shot stack its fine-band weights are read from a coarser band, which makes them narrower still: an
amplitude width of about 0.7 planes on the butterfly against the 2.3 to 2.9 planes the signal is coherent
over (DERIVED from the source and the measured widths, fusion.md 2.1). The exponent is the loss. The
weights can be read from the energies the fold already measures, with no depth map (fusion.md 1.4):
plane `k`'s signal energy is `e_k = P h_w,k^2`, so `w_k = e_k^q` with `q = (s_w / s)^2 / 2` is the matched
weight, and every sum is a running sum over frames in arrival order.

Three limits of that algebra. The first two were found by the review; the third by the engine
measurements made after the lane's prototypes.

- *The model has no bias term.* An estimate whose normaliser and gate are read from the data has a
  local gain that follows local texture energy. That is a repeatable error, and no comparison of two
  estimates of the same kind can see it. Where the fold's signal is hundreds of times its noise, the
  error is the larger quantity.
- *The factor 2.13 is not a constant.* It assumes the election's weights are as narrow as the exponent
  makes them. On dense texture the weight band has its energy at the low end of its octave, where
  focus is held over more planes, and the election already holds most of what the band has: a true
  noise ratio of 0.50 / 0.85 / 0.92 on a planted dense texture (MEASURED by the reviewer, not
  independently checked).
- *The planes of an engine stack do not share one `sigma`.* A stack mixes gate-assembled planes,
  planes rebuilt from measured positions (1.04 to 2.4 times the noise at equal sharpness) and planes
  folded from one shot (2.3 to 3.3 times; MEASURED, fusion.md 3.9). With unequal noise the estimate is
  `sum_k H_k Y_k / v_k` over `sum_k H_k^2 / v_k`, with `v_k` the plane's variance scale (DERIVED; the
  same estimate; not measured). The engine's log already states a rebuilt plane's variance against an
  assembled one, and `STREHL_DEMOTED_NOISE=model` (default off) is the existing switch for single-shot
  planes; how far the fold uses either today is UNVERIFIED by this document.

Why this is not the earlier attempt. `STREHL_FUSION=depth` and `calibrated` hold one surface per 8 px
cell with no uncertainty and no second layer, on every level of the pyramid, in a second fold or after a
pre-pass on the CPU. They were switched off for glints drawn as chains of beads, haze on dark legs, a
dark lift and their cost (270 s against 34 s; 847 s against 341 s). The lane REPRODUCED the first rule in
prototype: amplitude 0.81 / 0.78 / 0.77 for its normalised form, glint peaks up 14-17 %, two-layer detail
down to 0.82; by the half-stack score it reads 0.39-0.55 of the fold. What differs here: only the fine
levels (a defocused neighbour has no content there, so no defocused light is averaged in and no dark is
lifted), and of those only the finest band and noise-limited detail (the review);
the matched normaliser; windows widened by the depth's stated uncertainty; a second layer where the stack
holds one; glints left to the glint layer; the election wherever the model's width check fails; one pass
on the device, or one pass plus a cheap depth preview. What makes a new attempt possible: the glint
layer, the per-cell band energies the fold now records in its one pass, and the restoration's
measurement of the stack's own transfer from its half-stacks.

**Evidence.**

*What the independent review found (read first).* From
[review.md](../../../experiments/frontier-2026-12-10/review.md), claim 1. The lane's plane crops were
deleted before the review, so its tables were re-derived from the result files (they reproduce: 0.352 /
0.433 / 0.501 for the engine route, `python fusion/decim.py fusion/results/bfly-eng-asplaced-lag8.json`)
and the scoring was tested on a planted stack built with the lane's own estimator code. Everything in
this block that is not a re-derivation is MEASURED by the reviewer, not independently checked.

- *What the half-stack score measures.* "Noise" in the engine-route tables below is what an even-plane
  fold and an odd-plane fold do not share. On the raw route of the same stack the two splits can be
  set side by side. The election's noise-to-signal by the `sites` split at the half-stack density
  predicts 2.0e-4 / 25.5e-4 / 0.092 (B1 / B2 / B3) for a two-green half-stack fold if sensor noise were
  all; the plane split reads 57e-4 / 278e-4 / 0.131. Sensor noise at fixed weights is 3.5 % / 9 % / 70 %
  of what the plane split calls the election's noise (7 % / 14 % / 88 % for the energy-matched
  estimate). In B1 and B2 the split measures how much pictures made from disjoint plane sets differ:
  relief inside the tile, placement, defocus by one plane, lamp level.
- *The placebo the lane did not run.* On the planted stack with the noise cut a hundredfold the plane
  split still returns "energy-matched 0.25 / 0.27 / 0.40 of the election". The headline's ratio appears
  with the effect removed. A fold that selects must disagree between even and odd planes, because the
  planes it can select are different ones; a full stack has no such term.
- *Windows.* The B1 figure quoted is the most favourable of the lane's three runs: 0.35 as placed with
  a window of 8 planes, 0.43 after local registration, 0.70 with planes 24..44 and a window of 6 (0.70 /
  0.60 / 0.52). B1 runs from 1.4 to 2.9 times and B2 from 1.7 to 2.3 with the choice of window; B3
  stays at 1.9 to 2.0.
- *What stands.* In B3 the plane split is mostly sensor noise, and two times agrees with the derived
  2.13, with the `sites` split (0.48 on the butterfly) and with the planted stack scored the honest way
  (two complete stacks, independent noise, independent weights: 0.28 / 0.45 / 0.52; the `sites` split
  on the same plant 0.36 / 0.50 / 0.53, the plane split 0.33 / 0.46 / 0.67). The `sites` split is a
  fair, slightly conservative stand-in for true noise where the lane's model holds.
- *Bias, which no table of the lane can see.* Error against the planted in-focus scene after the best
  gain per tile and ring, noise and bias together, relative to the election's, B1 / B2 / B3:

  | Plant | election, error over signal | energy-matched (one pass) | depth-window matched | election law, exponent 1 | true noise ratio, energy-matched |
  | --- | --- | --- | --- | --- | --- |
  | butterfly-like noise, random surface 2.5 planes rms | 5.2e-4 / 28e-4 / 0.075 | 4.05 / 2.02 / 0.59 | 0.98 / 1.26 / 1.29 | 3.00 / 2.36 / 0.68 | 0.28 / 0.45 / 0.52 |
  | the lane's control conditions (2-plane tilt, no jitter, no wander) | 3.5e-4 / 22e-4 / 0.068 | 6.29 / 2.57 / 0.62 | 0.41 / 0.39 / 0.48 | 4.38 / 2.96 / 0.71 | 0.28 / 0.45 / 0.52 |
  | the random surface, noise a hundredth (bias alone) | 3.2e-4 / 11e-4 / 0.006 | 6.37 / 4.29 / 1.59 | 1.31 / 2.20 / 8.09 | 4.59 / 5.03 / 2.40 | (0.42 / 0.64 / 0.76) |
  | the random surface, noise twenty times (a dark subject), one gain for all tiles | 138e-4 / 628e-4 / 2.8 | 0.30 / 0.42 / 0.30 | 0.15 / 0.28 / 0.29 | 1.18 / 1.29 / 0.90 | 0.19 / 0.36 / 0.33 |

  The one-pass form has a bias floor of about 21e-4 / 49e-4 / 114e-4 of the signal power (4.6 % / 7 % /
  11 % of the band's amplitude), 6 / 4 / 1.6 times the election's own, with or without relief. In B3 the
  noise is far larger and the form wins (0.59 to 0.62). In B1 and B2 of a bright subject the signal is
  hundreds to thousands of times the noise and the form loses by a factor of 2 to 6. Confining it to
  the two finest levels, as the lane specified, does not change this (3.41 / 2.02 / 0.63 with one gain
  for all tiles): level 1 reaches into B1. The depth-window form keeps its gain on a gentle surface and
  loses it on a rough one with the lane's raw per-pixel depth (1.6 to 1.8 at 5 planes rms). A softened
  election (exponent 1) behaves like the one-pass form: worse below 0.30 cycles/px, better above.
- *A dense random texture* (amplitude `f^-1.5` with a lens-like roll-off, band noise-to-signal close to
  the butterfly's): true noise ratio 0.50 / 0.85 / 0.92, and an error against the scene of 4.5 / 1.6 /
  0.94 times the election's. The real tiles measured (48 + 18 + 14, chosen as the best case for
  energy-read weights: unclipped, one narrow through-focus peak, strong B2 signal) gave 0.43 to 0.73.
  How much of a whole subject behaves like them is not known.
- *Limits of the plant.* One scene source, a Gaussian through-focus law, one opaque surface, white
  noise. It is kind to averaging (no haze from far planes, no occlusion) and says nothing about the
  engine. It shows that the lane's score reads "half the noise" for an estimator whose total error is
  larger, so the score alone cannot be an acceptance measure.
- *A consistency check by this document* (DERIVED from the reviewer's rows, not a measurement). Take
  the election's own floor from the bias-alone row (3.2e-4 / 11e-4 / 60e-4), its noise as the rest of
  the first row, and the one-pass form as its floor plus the true noise ratio times that noise: 4.2 /
  2.0 / 0.63 times the election's error, against the 4.05 / 2.02 / 0.59 the reviewer measured. On that
  arithmetic the one-pass form wins where the election's noise is more than about 0.25 % / 0.7 % /
  1 % of the signal power in B1 / B2 / B3 and loses below. The noise-limit gate of the specification
  is built on it.

Method of the lane's tables (fusion.md 3.1). Two routes to the planes of one four-shot stack, scored on
256 px tiles in the audit's unit. *Raw route*: the stack's RAWs, the audit's decode and assembly, per
plane two greens with independent sensor noise, planes registered inside each 384 px crop; nothing of
the engine. *Engine route*: the engine at `3fa3a84c3` renders each plane through the whole stack's own
geometry (`STREHL_FRAME_PARITY=k-k`, restoration off), so the prototypes get exactly the pixels the fold
folds. Every estimator is built twice from data with independent noise; signal is the real cross
spectrum, noise the mean auto spectrum minus it. The figure is **noise at matched MTF**: per ring, the
estimator's noise scaled to the reference's signal in that ring, summed over the band, over the
reference's noise. On the `sites` split that is noise at fixed, shared weights. On the `planes` split
and on the engine's half-stacks it is the disagreement of two half-stack estimates, which is sensor
noise in the finest band only (the review, above). Every table below is to be read that way.

Controls on a planted stack, run before any headline (3.2, MEASURED on the plant): placement error 0.011
px rms within 5 planes of focus; coherent width per ring measured over planted, median 1.002, worst
1.012; one plane's noise 1.000 / 1.003 / 0.997 of the model; the matched filter reads the bound (0.105 /
0.133 / 0.157 against a planted 0.106 / 0.135 / 0.161); planes shuffled in depth under the same weights
read 0.118 / 0.181 / 0.268, worse than the plain mean of the same planes.

Sensor noise alone (3.4, raw route, MEASURED; every row built from the same planes within 8 planes of
each tile's depth, plane flux normalised). Noise at matched MTF against the prototype election, B1 / B2 /
B3, lower is better:

| Estimator | butterfly f/8, `sites` split, 48 tiles | butterfly, `planes` split (halves at twice the step) | green scarab f/5.6, `sites`, 18 tiles |
| --- | --- | --- | --- |
| election (prototype) | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| plain mean of the 17 planes | 0.55 / 0.73 / 0.57 | 0.34 / 0.39 / 0.51 | 0.62 / 0.83 / 0.92 |
| election, exponent 2 on the fine levels | 0.82 / 0.83 / 0.71 | 0.48 / 0.59 / 0.64 | 0.92 / 1.03 / 1.13 |
| election, exponent 1 on the fine levels | 0.80 / 0.88 / 0.71 | 0.36 / 0.50 / 0.58 | 0.94 / 1.18 / 1.35 |
| **energy-matched (one pass)** | **0.52 / 0.58 / 0.48** | **0.29 / 0.43 / 0.48** | **0.57 / 0.64 / 0.73** |
| depth-window matched | 0.51 / 0.53 / 0.50 | 0.45 / 0.52 / 0.52 | 0.51 / 0.55 / 0.59 |
| matched, ring widths, tile depth | 0.49 / 0.55 / 0.46 | 0.26 / 0.41 / 0.47 | 0.51 / 0.55 / 0.60 |
| matched, band widths, tile depth | 0.49 / 0.54 / 0.47 | 0.24 / 0.39 / 0.47 | 0.52 / 0.55 / 0.58 |
| placebo: planes shuffled in depth | 0.62 / 1.14 / 0.99 | 1.98 / 4.63 / 2.87 | 0.71 / 1.34 / 2.22 |

Lowering the exponent alone does not do it on this split (0.71-0.88 on the butterfly, worse than the
election on the scarab): the pooled, noise-corrected energy, the matched exponent and the normaliser are
each needed. Per-ring weights buy nothing over per-band weights (0.49 / 0.55 / 0.46 against 0.49 / 0.54 /
0.47): there is no case for a frequency-domain fusion. Pooling matters: with a Gaussian of 1.5 level px
the energy-matched estimate reads 0.61 / 0.67 / 0.55, with 3 px 0.52 / 0.58 / 0.48.

The engine's own fold on identical inputs (3.5, engine route, butterfly f/8, GPU fold, 63 tiles; every
row a half-stack at twice the shipping step with independent weights in the two halves; MEASURED):

| Estimator | signal B1 / B2 / B3 against the engine fold | noise as delivered | **noise at matched MTF** |
| --- | --- | --- | --- |
| engine fold, half-stacks (reference) | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| engine as shipped (restoration on) | 1.26 / 1.35 / 1.36 | 1.27 / 1.40 / 1.42 | 1.00 / 1.03 / 1.05 |
| prototype election | 1.10 / 1.01 / 0.97 | 0.65 / 0.74 / 0.85 | 0.59 / 0.74 / 0.87 |
| plain mean of the planes within 8 | 0.53 / 0.23 / 0.16 | 0.40 / 0.12 / 0.12 | 0.79 / 0.58 / 0.68 |
| election law, exponent 2 on the fine levels | 0.94 / 0.73 / 0.64 | 0.34 / 0.33 / 0.35 | 0.37 / 0.47 / 0.54 |
| election law, exponent 1 on the fine levels | 0.80 / 0.54 / 0.44 | 0.27 / 0.22 / 0.23 | 0.35 / 0.44 / 0.50 |
| **energy-matched (one pass)** | 1.11 / 0.72 / 0.59 | 0.37 / 0.29 / 0.31 | **0.35 / 0.43 / 0.50** |
| depth-window matched | 1.49 / 1.30 / 1.20 | 0.58 / 0.59 / 0.66 | 0.39 / 0.46 / 0.55 |
| matched, ring widths, tile depth | 1.13 / 1.12 / 1.14 | 0.28 / 0.36 / 0.56 | 0.25 / 0.32 / 0.50 |
| placebo: planes shuffled in depth | 0.87 / 0.42 / 0.30 | 6.1 / 11.0 / 2.6 | 8.2 / 28.9 / 8.5 |

- By this score the one-pass matched estimate reads 0.35 / 0.43 / 0.50 of the engine's fold. Only the
  B3 figure is a statement about noise: about two times the noise power in 0.30 to 0.50 cycles/px on
  these 63 bright tiles. The B1 and B2 figures are ratios of half-stack disagreement (the review,
  above). The plain mean of 17 planes reads "quieter than the fold in every band" by the same score
  (0.79 / 0.58 / 0.68), which shows what the score rewards: averaging, whether or not it removes noise.
- The engine's fold reads noisier than the prototype election on this split (0.59 / 0.74 / 0.87). The
  lane called its `sites` tables conservative by that factor. The factor is largest where the split is
  not measuring noise, it is unexplained, and it cannot be carried over to the `sites` tables (the
  reviewer's reading).
- On this stack the restoration does not change the signal-to-noise ratio of a ring (1.00 / 1.03 /
  1.05), so here a loss in the fusion step can only be recovered there. It does not hold on every
  stack: on tonight's scarab pair the shipped render reads 0.79 / 0.93 / 0.98 of the fold-only render's
  half-stack signal-to-noise at 3.2 s, and 0.49 / 0.37 / 0.86 at 1 s, where nearly half the planes
  were single shots (MEASURED, engine-pair.md section 5; part of it ARGUED there to be the two halves
  being restored differently). Criterion 10 is read on both kinds of stack.
- Placement as fusion sees it: the engine's map leaves planes sliding by 0.01-0.04 px per plane inside a
  crop, and the coherent widths as placed are 3 to 5 % under their locally registered values in B2 and
  B3. Enough for a matched sum over 4 to 5 planes.

The exponent alone, in the engine itself (3.5; no prototype: the engine's fold of the even planes
against its fold of the odd planes, one exponent on every level, the same 63 tiles; MEASURED):

| Engine arm (half-stacks) | signal B1 / B2 / B3 | **noise at matched MTF** | dark pixels (the default's lowest tenth), shift over the tile median: median, worst tile |
| --- | --- | --- | --- |
| default fold (exponents 4 ... 8) | 1 / 1 / 1 | 1 / 1 / 1 | 0 |
| exponent 2 on every level | 0.80 / 0.71 / 0.60 | 0.38 / 0.46 / 0.61 | +3.6 %, +8.3 % |
| exponent 1 on every level | 0.59 / 0.46 / 0.34 | 0.27 / 0.40 / 0.59 | +9.0 %, +17 % |

The engine's own half-stacks read as the prototypes do when its weights are softened. After the review
that says the score follows averaging in the engine as in the emulation; it does not show a noise gain
below 0.30 cycles/px, and the B3 column (0.59 to 0.61) is the part that is mostly noise. The haze is
real either way, as the decision record describes, because the coarse levels average defocused planes
too.

Flat ground, glints, two layers (3.6, MEASURED):

- *Flat ground* (six ground tiles of the butterfly frame, 9.2 DN): the linear estimators read no signal
  in B2 and B3; a subject tile against another tile's estimate reads -0.010 / -0.014 / +0.002 of its
  own. Selecting estimators manufacture detail there (the prototype election 1.3 times its own noise in
  B1), which is why the ensemble gate exists; the matched form does it four times less. **The ground's
  noise does not average down as 1/N**: the mean of 16 planes keeps 2.6 / 2.0 / 1.2 times the white-noise
  prediction, a share common to every plane (about 10 % of one plane's noise power in B1, 7 % in B2, 2 %
  in B3 at this level): photosite fixed pattern and row structure. No fusion of planes removes it.
- *Glints* (16 tiles of the green scarab with 0.1-0.9 % of their area clipped near focus; medians
  against the prototype election): energy-matched 99th percentile 0.93, 99.9th 0.99, maximum 1.02,
  median level 1.00; depth-window matched 1.02 / 1.14 / 1.17 / 0.93 (the beads); election law at
  exponent 1 0.89 / 0.88 / 0.89 / 1.22 (haze: the body's median up 22 %). Depth-held weights
  concentrate glints; energy-read weights do not, because each coefficient follows its own focus.
- *Two layers* (two butterfly tiles where hair stands off the surface behind it): where the pooled
  through-focus energy is at least 1.3 times as wide as the tile's median (26-29 % of these tiles) the
  energy-matched estimate keeps 0.74-0.77 of the election's fine detail (levels 0 + 1, rms) and the
  depth-window form 0.82; outside those zones 0.985-0.99 both. By eye the hairs in the zone are veiled.
  The record's specification (5.1) gives a second set for the same tiles from `fusion/twolayer_ls.py`:
  0.80 for the energy-read one-layer estimate, 0.95-0.97 for a one-layer depth window and **1.04 for the
  two-layer solve**, 0.98-0.99 outside. The final record still carries both sets without reconciling
  them (the hair is 15-19 planes off the surface in one place and 15-16 in the other), and the
  two-layer solve's 1.04 has no table in the measurement section. Either way a one-layer matched
  estimate must hand two-layer neighbourhoods to a selector or to a two-layer solve, and the width
  statistic finds them, with the stack's median as the reference (a tile that is all hair hides
  itself). Not measured: the checked estimate on enough two-layer area to quote a number; layers
  closer than the width resolves (4-8 planes).

Density (3.7, MEASURED). `fusion/decim.py` puts every estimator of every run on one scale: its noise,
ring by ring, at the delivered spectrum of the election at the full density, over that election's noise.
It can be fooled: decimated runs pool their phases, so tiles count twice or more; the reference is the
prototype election (no ensemble gate, no hull); sums are in contrast units, so darker tiles weigh more.

The butterfly at f/8, decimated in software (step 8 units is 0.35-0.43 of the fine bands' coherent
width; 48 tiles, `sites` split), B1 / B2 / B3:

| Step | election | election law, exponent 1 | energy-matched | depth-window matched | matched, ring widths |
| --- | --- | --- | --- | --- | --- |
| 8 units (every plane) | 1 / 1 / 1 | 0.80 / 0.89 / 0.71 | 0.52 / 0.58 / 0.48 | 0.51 / 0.53 / 0.50 | 0.49 / 0.55 / 0.46 |
| 16 units | 1.36 / 1.53 / 1.78 | 0.98 / 1.24 / 1.22 | 0.81 / 1.06 / 1.04 | 0.87 / 1.02 / 1.13 | 0.79 / 1.05 / 1.00 |
| 32 units | 1.97 / 2.34 / 2.96 | 1.44 / 2.06 / 2.37 | 1.40 / 2.07 / 2.30 | 1.59 / 2.10 / 2.52 | 1.41 / 2.15 / 2.34 |

Tonight's dense stack of the scarab head at f/8 (121 planes, 56140..56860, step 6, 1 s, ISO 100, four
chunks; 14 tiles of the flatter cuticle, 259-620 DN; plane flux wander 1.6 % rms, 4.7 % at most,
normalised). At this magnification the optics pass nothing above 0.40 cycles/px (the election's signal
over noise falls from 4500 at 0.19 to 130 at 0.29 and 33 at 0.33 cycles/px), so the three bands here are
0.06-0.15 / 0.15-0.23 / 0.23-0.30 cycles/px. Coherent widths: 11.1 planes at 0.09 cycles/px, 7.1-7.5
planes at 0.19-0.25 (43-67 units): step 6 is 0.09-0.14 of the coherent width, three to four times denser
than a product stack, and every fourth plane (24 units) is about today's density.

| Step, `sites` split | election (prototype) | election law, exponent 1 on the fine levels | energy-matched | depth-window matched (raw per-pixel depth) | matched, ring widths, tile depth | one plane |
| --- | --- | --- | --- | --- | --- | --- |
| 6 units (every plane) | 1 / 1 / 1 | 0.49 / 0.45 / 0.46 | 0.52 / 0.54 / 0.59 | 0.64 / 0.76 / 0.90 | 0.51 / 0.45 / 0.43 | 5.5 / 5.1 / 4.9 |
| 12 units | 1.51 / 1.74 / 1.85 | 0.71 / 0.80 / 0.85 | 0.75 / 0.96 / 1.12 | 0.94 / 1.34 / 1.67 | 0.75 / 0.82 / 0.84 | 5.4 / 4.8 / 4.5 |
| 24 units | 2.39 / 2.91 / 3.23 | 1.14 / 1.43 / 1.58 | 1.21 / 1.68 / 2.02 | 1.52 / 2.37 / 3.05 | 1.22 / 1.49 / 1.57 | 5.5 / 5.4 / 5.8 |
| 48 units | 3.66 / 4.61 / 5.28 | 2.00 / 2.71 / 2.99 | 2.10 / 3.16 / 3.80 | 2.70 / 4.25 / 5.19 | 2.17 / 2.83 / 3.00 | 5.6 / 6.0 / 6.8 |

- **In this route planes are photons for both estimators.** Each halving of the step buys the election
  1.5-1.85 times in signal-to-noise power and the matched filter 1.5-1.95 times, from 48 units down to
  6, with no sign of saturating. At step 6 the election is worth 5 single planes and the matched filter
  11, against a bound of 13-20 (1.77 times the coherent widths). This is noise at fixed, shared
  weights, prototype against prototype, on 14 hand-listed bright tiles of one subject, pooled as sums.
  It is not what the engine does with planes today (the paragraphs on member mismatch below).
- **The best matched form carries about half the election's noise at every density**: 0.51 / 0.45 / 0.43
  at 6 units, 0.50 / 0.47 / 0.45 at 12, 0.51 / 0.51 / 0.49 at 24, 0.59 / 0.61 / 0.57 at 48 (the window
  at the tile's depth). The one-pass energy-read form, which is the one specified for the first stage,
  reads 0.52 / 0.54 / 0.59 at 6, 0.50 / 0.55 / 0.61 at 12, 0.51 / 0.58 / 0.63 at 24 and 0.57 / 0.69 /
  0.72 at 48: half to seven tenths. The election's loss in noise at fixed weights is a factor of about
  two (DERIVED 2.13 for exponent 8 with noise-free weights), on this subject as on the butterfly
  (0.46-0.55 at step 8). In the two upper bands 38 to 78 % of that "noise" is the mismatch of the
  group's unregistered shots (the table below), which the engine may already remove. The matched
  estimate from every second plane reads better than, or equal to, the election from every plane (0.75
  / 0.82 / 0.84 here, 0.81 / 1.06 / 1.04 on the butterfly); that too is a noise statement and says
  nothing of either estimate's error against the scene.
- **Which matched form wins depends on the texture.** On this weakly textured cuticle the window held
  at each tile's depth is best, the energy-read form 2-37 % behind it, and the window held at a raw
  per-pixel depth worst (0.64-0.90). On the butterfly's scales the three agree. Hence F1's regularised
  surface with a stated uncertainty.
- On this stack the election law at exponent 1 on the fine levels matches the matched filter (0.49 /
  0.45 / 0.46). It is the matched exponent here by coincidence of widths (the weight band is 1.47 times
  as wide through focus as the band it weighs, `q = 1.08`), and with dozens of planes inside the window
  the weights' noise averages out. At today's density it gains less (0.71-0.89 on the butterfly) or
  nothing (the green scarab).
- The plane split on this stack is not used for the density law. At 12 units the matched forms read
  0.30 / 0.46 / 0.34 (tile depth), 0.36 / 0.56 / 0.44 (energy-read, and the same for exponent 1) and
  0.39 / 0.71 / 0.62 (raw per-pixel depth) of the election. At 24 and 48 units every estimator's figure
  grows three- to fourfold per doubling: the halves are then compared across planes that the raw route
  places by a chain of registrations through 0.2-0.3 px of scale drift per plane, and that placement,
  not the fusion, is what the split measures there.
- Caught and redone: a first set of runs on this stack included a tile at ground level (5 DN) and was
  dominated by it, and the first decode of the quarter-shutter stack lost eleven planes when the
  machine ran out of memory. Those results were deleted.

What the `sites` split calls noise on a four-shot stack is not all sensor noise (3.7, MEASURED on single
planes of the 14 tiles). The two green samples of a pixel come from different shots of the group. Their
difference, over the sensor's shot and read noise:

| Stack | \|f\| 0.05-0.15 | 0.15-0.20 | 0.20-0.25 | 0.25-0.30 | 0.30-0.35 | at (0.5, 0) | at (0, 0.5) | at (0.5, 0.5) cycles/px |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 s (`dense-f8`, lamp wander 1.6 % rms) | 1.15-1.21 | 1.61 | 2.59 | 4.59 | 6.26 | 38 | 12 | 1.00 |
| 0.25 s (`dense-f8-quarter`, lamp wander 0.15 % rms) | 1.05 | 1.13 | 1.36 | 1.84 | 2.21 | 2.7 | 1.6 | 1.01 |

- The lane normalised by 0.41 DN per electron and a read noise of 2.6 e-. With the corrected read noise
  (3.3 e- rms at ISO 100, the bulk of sites 2.8) the sensor's variance at these levels rises by under
  1 % for the 1 s stack and under 3 % for the quarter-shutter stack, so the table stands (DERIVED by
  this document).
- A row- and column-alternating pattern (none on the diagonal) with skirts reaching down to 0.2
  cycles/px. Scaling each of the four pixel-parity classes of each green to the tile's mean
  (`fusion/mesh.py`) removes the spikes at the half-sampling points (38 to 11, 12 to 3.2: a flux
  difference of about 0.2 % between the shots of a group) and leaves the skirts as they were (4.59 to
  4.57 in 0.25-0.30 cycles/px). **In this route the part inside the bands is placement: the four shots
  of a group do not land a whole pixel apart** (0.16 to 0.33 photosite rms off the nominal sequence in y
  and 0.09 to 0.15 in x, MEASURED from the RAWs, fusion.md 3.9). Relative to the signal it is the same
  at both shutter times (3.6 and 5.3 units of the 1 s stack's sensor noise in 0.25-0.30 and 0.30-0.35
  cycles/px against 0.88 x 4.1 and 1.31 x 4.1 for the quarter-shutter stack), so it is geometry and does
  not grow with the exposure.
- The lane's raw route assembles the four shots on the nominal one-pixel grid and does not register
  them. The engine measures the members' offsets and compensates them to first order. What that leaves
  is now MEASURED in the engine (fusion.md 3.9: repeat groups of a still scene, each rendered as its own
  plane, placebos run; author-run, not independently reviewed). Gate-assembled pairs show no
  checkerboard signature (0.78 to 1.13 at the half-sampling points). Two gate-assembled 3.2 s planes
  still differ by 1.7 to 2.3 times the pipeline's noise power from 0.20 to 0.35 cycles/px after a
  per-tile registration, 1.3 to 1.4 from 0.15 to 0.20 and 1.2 to 1.4 below. That excess is a fixed share
  of the signal, the same in absolute terms at 1 s and 3.2 s, independent from group to group, and it
  does not follow how far the members sat from whole photosites (correlation 0.04 over 15 groups). Its
  cause is UNVERIFIED (item
  [P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)).
  Assembling every group from measured positions reads worse on the same groups (1.87 to 2.54 against
  1.38 to 1.93 from 0.15 to 0.30 cycles/px).
- What the gate does to a stack (the engine's logs). On tonight's product stack (f/8, 2 s) it refused
  22 of 52 groups, 15 of them because two shots landed on the same photosite parity, and rebuilt them
  from measured positions at a median of 1.07 times the variance of an assembled plane; at f/7.1 it
  refused 36 of 52. On the 1 s dense stack it refused 107 of 121 groups, 65 because the offsets could
  not be measured, and folded 56 as member 1 alone (engine-pair.md section 4). Per plane a refused
  group costs 1.04 to 1.75 times the noise at equal sharpness when rebuilt from four members, 1.5 to
  2.4 times from two or three, and 2.3 to 3.3 times as one shot (fusion.md 3.9).
- Three consequences for this item. (a) In the upper bands the `sites` split of the raw route measures
  member mismatch as well as photons, on every stack of the tables above. The mismatch is independent
  from group to group, so averaging planes reduces it like noise, and the comparisons between
  estimators stand as comparisons inside that route. (b) In the engine a 3.2 s plane of lit texture is
  not photon-limited above 0.2 cycles/px. A longer shutter does not improve it there; more planes do,
  because the error is independent from plane to plane. Better member registration is not shown to
  help: the arm that exists reads worse. (c) A stack mixes planes of unequal noise. The engine's own
  note (`demoted-noise.rs`, `STREHL_DEMOTED_NOISE`, default off) says single-shot planes among
  assembled ones win the election on plain ground; engine-pair.md argues that this is why the 1 s
  default render is noisier than the same stack folded from first shots alone (ARGUED there, not
  tested). A matched sum has to weight each plane by its variance (Mechanism), and its acceptance has
  to include a stack with refused groups.

The same positions at a quarter of the shutter (the lane's rig request F1: `dense-f8-quarter`, 0.25 s,
ISO 100, 121 planes, lamp wander 0.15 % rms; focus drifted 1.3-3.2 planes between the two stacks, depths
fitted per stack). On the scale of the dense table above (`sites` split):

| Stack | election | election law, exponent 1 | energy-matched | matched, tile depth | one plane | capture time (the host's journals) |
| --- | --- | --- | --- | --- | --- | --- |
| 0.25 s, every plane (6 units) | 3.14 / 2.15 / 1.38 | 1.37 / 1.00 / 0.66 | 1.35 / 1.06 / 0.72 | 1.38 / 1.05 / 0.67 | 20.0 / 12.9 / 8.4 | 569 s |
| 1 s, every fourth plane (24 units): the same light | 2.39 / 2.91 / 3.23 | 1.14 / 1.43 / 1.58 | 1.21 / 1.68 / 2.02 | 1.22 / 1.49 / 1.57 | 5.5 / 5.4 / 5.8 | 223 s |
| 1 s, every plane: four times the light | 1 / 1 / 1 | 0.49 / 0.45 / 0.46 | 0.52 / 0.54 / 0.59 | 0.51 / 0.45 / 0.43 | 5.5 / 5.1 / 4.9 | 872 s |

- The capture times are read from the host's journals
  ([exposure.md](../../../experiments/frontier-2026-12-10/exposure.md) section 4). The lane's own column
  was 581, 221 and 863 s, from 4.8 s and 7.13 s a group; a group is 4.64 s at 1/4 s and 7.15 s at 1 s.
- Where photons rule (0.06-0.15 cycles/px: one plane at a quarter of the shutter has 3.6 times the
  noise, 4.1 expected) **equal light gives the matched filter equal noise to within 13 %** (1.38
  against 1.22) and costs the election 31 % (3.14 against 2.39), whose weights are noisier on
  quarter-exposed planes.
- In the upper bands the quarter-shutter stack is better at equal light (matched 0.67 against 1.57,
  election 1.38 against 3.23): what limits a 1 s plane there, in this route, is the mismatch of the
  unregistered members, which four times the planes average down and four times the exposure does not
  touch.
- Against the 1 s stack with every plane (four times the light for 1.5 times the time) the
  quarter-shutter stack has 2.7 / 2.3 / 1.6 times the matched filter's noise.
- How it can be fooled: two stacks taken 50 minutes apart (the lamp ten times steadier in the second);
  the `sites` split; a raw route without member registration; 14 tiles of one subject.
- A check in a unit that is free of the fold and reads one member of each group (exposure.md
  section 4, `rig/planphotons.py`, MEASURED): the same light cut into four times the planes holds
  0.96 / 0.97 as much in B1 / B2 and takes 2.55 times the capture time; 3.2 s at step 13 against 1 s at
  step 6 at equal capture time holds 1.2 to 1.4 times as much (1.1 to 1.3 with measured noise), with 1
  to 2 % of the contrast per plane lost to blur inside the exposure. The review's limits on it
  (claim 2): the unit is summed contrast over a modelled noise term, so it is light per capture second
  through a matched-estimate ceiling and not a gain in a finished picture; its third figure is an
  alias band and is dropped here; and it is blind to member placement by construction.
- The same pair rendered by the engine (MEASURED, engine-pair.md; fold only, half-stacks; author-run,
  not reviewed): the 3.2 s stack reads 1.2 to 2.1 times the 1 s stack's signal-to-noise power in B1
  and B2 and 2.3 to 3.0 times in B3, more than the light gives. Most of the excess is the gate failing
  on the dim 1 s groups, not photons: with every group folded alike (first shots) the noise on blank
  lit tiles follows the light (0.75 / 0.72 / 0.74 against 0.68 DERIVED from the open shutter times).
  That score is the half-stack one, with the limits the review found for it.

Theory with noisy weights (1.3, 1.4, Monte Carlo of a scalar model): with the fold's own noisy weights
the election reaches 1.5-2.1 of the 4.2 planes' worth the finest band holds at its coherent width, about
half. (The lane's first run, "1.7-2.8 of 5.7", used the audit's wider through-focus width and is
superseded by its own re-run; nothing measured says "a third".) The one-pass matched form reaches 3.96
to 4.13 of a bound of 4.2 where its weight band is strong (one-plane SNR 10 or more), 2.60 of 4.18 at
weight SNR 3 and 0.76 of 4.22 at weight SNR 1, where a depth carried in from the window's energies does
better (3.71 and 2.11). Amplitude kept by the one-pass form: 0.99-1.01 (0.97 at weight SNR 3).

How the measurement can be fooled. The review's two points first. Below 0.30 cycles/px every figure
by the `planes` split or by the engine's half-stacks is disagreement between half-stacks, not noise,
and the score is fooled towards any estimator that averages planes. And no table scores an estimator
against a scene, so a repeatable error (a local gain that follows local texture strength, haze from
blended planes, a veiled second layer) counts as signal, and "matched MTF" then scales it up with the
rest. The lane's own list follows. Anything correlated between the two estimates
counts as signal: on the `sites` split that includes selection noise, so every headline is read on both
splits or on the engine's own half-stacks. Half-stacks have twice the shipping step, which hurts the
election more than the matched forms. The reference plane is the one nearest the tile's depth, so
per-pixel estimators gain signal over it by relief (ratios above 1 are relief, not sharpening). The
prototypes fuse the rendered full-resolution green; the engine fuses twelve site planes. Tiles are
textured, well exposed and unclipped. Every table is a ratio of sums over tiles in contrast units, so
the darkest tile holds 14 % of the butterfly's sum and 20 % of the scarab's; no per-tile ratios were
kept. And above 0.2 cycles/px the `sites` split is not sensor noise alone: it also holds the
misplacement of a group's four shots (the density paragraphs above).

Not settled (3.8, and the review): the estimator in the engine's own geometry (the lifted planes'
exponents and widths are DERIVED); the error of any estimator against a scene on real data (criterion
0b is the reviewer's cheapest experiment for it); the noise-limit gate (DERIVED from the plant, run in
no prototype); a regularised depth on a rough surface; why the engine's fold reads noisier than its
emulation on the half-stack split; red and blue (everything is green); two layers at scale (two tiles,
layers 15-19 planes apart; not measured: layers closer than about twice the coherent width, occluding
layers, and the share of a whole subject that the width check hands back to the election); how much of
a whole subject is bright single-surface texture of the kind the tiles were chosen for; the
restoration's response (whether the Detail budget then picks a sharper target); time and memory
(nothing was built); the scarab (18 tiles, the energy-read form weaker there); what the excess of a
gate-assembled engine plane above 0.2 cycles/px is made of (P4). The independent review covered 3.4,
3.5, 3.7 and the plan's wording; it did not cover 3.6 (glints, two layers), 3.9, 5.10 or the engine
exponent arms' dark lift.

**Specification.** Not implemented; no source changed. The lane's 5.1, 5.3, 5.4, 5.5, with the scope
(item 1), the noise-limit gate (item 5, rule 0), the plane variances (item 2) and arm A9 written by this
document from the review.

1. *Scope.* `--merge pyramid` on four-shot stacks with site lift (the shipping path). The estimate may
   act on the **fine levels** only: half-resolution pyramid levels 0 and 1 of every plane (`LL` and the
   lifted `LH, HL, HH`), which hold everything from 0.06 cycles/px of the full-resolution picture up.
   Inside them it acts only where the review supports it, in two stages.
   - *Stage 1, the finest band.* The lifted planes `LH, HL, HH` only, which hold what lies above 0.25
     cycles/px (their levels 0 and 1 sit near 0.31 and 0.41 cycles/px by F1 item 5's
     `f_s = 0.5 - f_w`; DERIVED by this document, to be confirmed against the site-lift layout when
     built). `LL` stays with the election on every level.
   - *Stage 2, noise-limited detail.* `LL` levels 0 and 1 (0.06 to 0.25 cycles/px) join, for the
     coefficients the noise-limit gate admits (item 5, rule 0), and only after stage 1 has passed
     criterion 0.
   - The lane's original scope, every coefficient of both fine levels with no gate, is kept as arm A9.
     It is expected to fail criterion 0 on bright texture, and it is the input that shows the
     acceptance can see bias.

   Coarser levels, the base, the ensemble gate, the hull clamp, highlight fusion and the glint layer
   stay as they are: averaging planes at coarse scales carries defocused light into dark areas, and a
   defocused neighbour has no content in the fine levels.
2. *Model.* On a fine level every plane is, per coefficient, one or two layers seen through the band's
   through-focus transfer:

   ```text
   L_k = t1_k S1 (+ t2_k S2) + noise,      t_j,k = transfer of plane k for a layer at depth z_j
   one layer :  S = sum_k t1_k L_k / sum_k t1_k^2                         variance sigma^2 / sum t1^2
   two layers:  [G11 G12; G12 G22] [S1; S2] = [A1; A2],  A_j = sum_k t_j,k L_k,  G_ij = sum_k t_i,k t_j,k
                delivered coefficient = S1 + S2
   ```

   The sum `S1 + S2` is right where the near layer is thinner than the band's kernel (a hair's edge over
   texture) and wrong where it covers. There F4's matte `M` composes the two estimates,
   `S_near + (1 - M) S_far` on the coefficients this item covers; where F4 is off or has no matte the
   fold delivers `S1 + S2`.

   *Planes of unequal noise.* Every sum over planes carries the plane's variance scale `v_k` against
   an assembled plane: `t_k L_k / v_k` in the numerators and `t_k^2 / v_k` in the normalisers, in both
   sources. `v_k` is 1 for a gate-assembled group, the logged variance ratio for a group rebuilt from
   measured positions, and the single-shot model's ratio for a group folded as member 1 alone
   (DERIVED: the best linear estimate with unequal noise; the ratios are the ones the engine logs or
   models today, and MEASURED per plane at 1.04 to 3.3 times in fusion.md 3.9). With every `v_k = 1`
   the sums are the lane's.
3. *Source A, energy-read (no depth needed).* `t_k = (s_k / P)^q`: the frame's own pooled,
   noise-corrected band energy over the coefficient's peak energy, `q = 1/2` when the band weighs itself
   (on the lifted planes, the exponents of F1 item 5). One layer only. In running sums:

   ```text
   e_k = pool(L_k^2) (reduce twice, expand twice: ~2.5 level px, ~100 samples);  u = beta var (the model)
   s_k = (e_k - u) / u where e_k > gate u, else 0;   w_k = s_k^q
   N_p += w_k L_k,p (12 planes);  S2 += w_k^2;  S4 += w_k^4
   P = sqrt(2) S4 / S2;   M_p = sqrt(P) N_p / S2;   n_eff = S2^2 / S4  (= sqrt(2) x the planes' worth)
   ```

   `P = sqrt(2) S4 / S2` is exact for a Gaussian profile. `n_eff` is the width check: it is `sqrt(2)`
   times the planes' worth when the through-focus energy has the width of one surface and rises where it
   is wider (two layers, a glint off the surface, leak of far planes). One pass, no depth map, no window
   of frames, no maximum, no dependence on the stack's length.

   **Correction (2026-12-11, `matched-fusion.md`, "Conclusion", correction 7).** `P = sqrt(2) S4 / S2`
   reads 1.41 times high where one plane holds the detail. The noise unit for lifted planes is not the
   luma's `beta`: on real stacks the typical lifted coefficient reads 0.43 to 0.61 of the injected unit,
   so the model reads their noise about twice too high (round 3, question 1; MEASURED by the lane, not
   reviewed). A source A blind to the planes' variances reads a noisier plane's extra noise as signal:
   item 2 is necessary, not sufficient.
4. *Source B, analytic from the depth product (F1).* `t_j,k = g exp(-(k - z_j)^2 / 2 (s^2 + u_j^2))`,
   `g = s / sqrt(s^2 + u_j^2)`, zero under 0.3: the band's coherent width `s` widened by the depth's own
   uncertainty `u_j` (the expected transfer under that uncertainty). One or two layers per coefficient.
   `A_j` are accumulated per plane; `G_ij` are sums of known numbers and are accumulated too, so that a
   refused or demoted frame is simply absent.
5. *Which source where* (per coefficient, `m` blending over smooth5):
   0. *The noise-limit gate (from the review; before every other rule).* The estimate replaces the
      election only where the election is limited by noise in that band. The measure is the
      coefficient's peak pooled signal energy over one plane's noise variance there, the `P` of source
      A (source B reads it from the same pooled energies at `z1`). Below `P = 30` the estimate, above
      `P = 120` the election, a smooth blend between; first values, one pair per level. DERIVED by
      this document from the reviewer's plant: the one-pass form wins where the election's noise is
      more than about 0.25 % / 0.7 % / 1 % of the signal power (Evidence, the consistency check), the
      election holds 1.5 to 2.1 planes' worth, so 1 % is a `P` of 50 to 65. On the bright plant one
      plane's `P` is about 770 / 100 / 2.3 in B1 / B2 / B3, so the gate admits B3 only; on the dark
      plant it admits every band. The numbers are set by criterion 0, not by this arithmetic, and no
      prototype has run with the gate. Source B gets its own pair: its floor with a regularised depth
      is not known.
   1. Glint mask set (the glint layer's own mask): the election and the glint layer, as today, until the
      depth product carries the glint's focus as its second layer and acceptance 4 passes.
   2. Depth product confident (`u_1 <= 1` plane): source B, two layers where `z_2` exists and
      `G11 G22 - G12^2 > 0.05 G11 G22`, else one layer.
   3. No confident depth but energy admitted and `n_eff` within 1.3 times the level's median: source A.
   4. Otherwise (wide `n_eff` without a second layer in the product, nothing admitted): the election,
      and through it the ensemble gate's plain mean on flat ground.
6. *Level gain.* One number `c` per level and plane group: the projection of the election's level on
   the estimate's over confident, high-energy coefficients, held to 0.7-1.5, as the calibrated arm does
   it. With the optical restoration on, its measured blend transfer sees what is left.
7. *Stages.* **F-A** is source A with rules 0, 1, 3, 4 (no depth product; one pass), first on the
   lifted planes alone (item 1, stage 1), then with `LL` under the gate (stage 2). **F-B** adds the
   depth product and rule 2, under the same scope and gate until criterion 0 passes for source B on
   the rough-surface plant with its gate widened. F-A is the cheap proof in the engine's geometry and
   the fallback inside F-B; F-B is the design.
8. *Colour, and the order with F3.* The rule, the same in both items: **F1 first; F2 is prototyped and
   measured on green; F2 and F3 are accepted together; neither becomes a default alone.** How the depth
   product serves F3 (fusion.md 5.2; stated, not measured: every prototype is green): under source B the
   window of colour `c` is `exp(-(k - z_j - D_c(x))^2 / 2 (s_c^2 + u_j^2))`, evaluated per element, with
   `D_c(x)` from F3's offset record (four coefficients per colour) and that colour's own width `s_c`
   (10-20 % from green's). **No ring of weight maps is needed.** F3's end rule becomes a rule on the
   centre. The two candidates of F3's fallback arm (red at `D = 0` and at `D_R`, with a pooled choice
   per 16 px cell) would be two `A1` sets for red with their own `G` sums, 4 more units. Under source A
   the weights are data and F3's ring is used unchanged: colour `c` reads the energy weight of slot
   `k - D_c`, and its `S2`, `S4` are green's except at the stack's ends. At the ends cap the
   normaliser's gain at 2.

   Why together. The fusion lane's reason: red focuses 33-37 lens units from green at 56,600 on this
   lens (colour-focus lane, MEASURED), "4 to 6 planes at today's steps, more than the coherent width
   of the fine bands", so a matched window centred on green's focus would miss red's sharp planes
   almost entirely where the election merely takes red a little soft, and "the matched fold cannot
   ship without the offset". That pairs a close-focus offset with the width and the step measured near
   22,600 (18 units, step 8), where red's offset is 7 units. Near 56,500 the same lane's dense stack
   gives a coherent width of 43-67 units (3.7), and the step there is about 20. On the lanes' own
   Gaussian model a window of width `s` centred `d` from a colour's focus keeps `exp(-d^2 / 4 s^2)` of
   its amplitude, where the election at green's plane keeps `exp(-d^2 / 2 s^2)`: in power, the square
   root of what the election keeps. With the colour-focus lane's measured figures for red at closest
   focus (0.61-0.65 of B2 power kept, 0.76-0.77 of B1) that is 0.78-0.81 and 0.87-0.88 (DERIVED by this
   document; not measured). So the stated premise is too strong: a matched fold on green's depth
   should leave red no worse than today. The rule stands on three other grounds. Every return figure
   of F3 is against the election and has to be measured again under F2 (by the same arithmetic the
   shift is then worth about 1.11-1.13 in red's B2 amplitude at closest focus). Green gets the matched
   fold's full sharpness while red stays short of its own focus, and the ratio of red's fine detail
   to green's is what shows as colour on neutral specks. And the restoration's references change with
   both (F3, part 3). Criterion 11 of the acceptance tests the premise directly. In stage 1 the
   question is small at f/8 and closest focus: the estimate acts above 0.25 cycles/px only, and red's
   diffraction cutoff there is near 0.33 cycles/px, so red has almost nothing in the band (ARGUED by
   this document from F3's evidence). It returns in full with stage 2 and at wider apertures.

   Meaningful alone: F3 under today's election (`STREHL_COLOUR_FOCUS=on` with `STREHL_FUSION` unset),
   which is what the colour-focus lane measured, and stage F-A read on green as a measurement.
9. *Depth edges, glints, model failure* (5.4).
   - Two layers: source B solves for both where the product has `z2` (F1's one definition); where it
     has not, a wide `n_eff` sends the coefficient to the election. Where F4 is on, its matte composes
     the two estimates on the fine levels, `S_near + (1 - M) S_far`, and replaces there the second
     election of the tile that F4 uses under today's fold; the coarse levels and the base stay as F4
     specifies them. F4's acceptance decides between the two (F4, step 9).
   - Sloped hair: pooling energy along a hair that runs through depth widens source A's weights (fatter
     tips, crop `bfly-eng-t58-strip.png`). The width check catches it only against the stack's median.
     Source B has the same failure at 8 px cells and needs `u1` to grow there.
   - Glints: rule 1. In F-B a glint is the second layer of its cell, once that is shown.
   - Weak evidence and flat ground: the election's sums and the ensemble gate, as today.
   - Hull: neither `M` nor `S1 + S2` is a convex combination; the hull clamp stays on.
   - Placement: enough as the engine places the butterfly (above). A map that left 0.15 px rms over five
     planes would cost 13 % of B3 power (DERIVED) and shows as a narrow measured width.
   - Plane flux: a coherent sum of five planes with 2 % amplitude errors leaves an error of about
     `4e-4 / EW` of the signal power: half of B1's own noise floor on the butterfly (SNR 1300 per plane),
     nothing in B2 and B3 (DERIVED). 2 % is the lamp when it is unsettled (1.7 to 1.9 % rms from frame
     to frame in two of tonight's series; 0.1 to 0.3 % otherwise, exposure.md section 1). Normalise
     each group's level before the fold (P1).
10. *Fit to the streaming device fold* (5.3; read against `crates/strehl-gpu/src/fold.wgsl`, `level` and
    `accum`, and `Layout` in `lib.rs`; all DERIVED from the layout, none measured):

    | | today | F-A | F-B |
    | --- | --- | --- | --- |
    | Passes over the frames | 1 (+ CA preview of every 8th) | 1 (+ the same) | 1 + the depth preview of every 2nd plane (one member, luma) |
    | From neighbouring frames | nothing | nothing | nothing (weights are functions of `k - z`) |
    | Per frame, extra | | pooled energy on 2 levels (luma), one weight and one multiply-add per plane, two moment sums | two exponentials per coefficient from the cell textures (bilinear), one or two multiply-adds per plane, three scalar sums |
    | State per coefficient, levels 0-1 | 12 `num`, 12 `usum`, `den`, 4 ensemble | + 12 `N`, `S2`, `S4` per group: 16 units (+ F3's ring of K weight maps) | + 12 `A1`, `G11`, `G22`, `G12` per colour: up to 21 units; + 4 for red's second candidate (F3's fallback arm only); + 12 `A2` only in tiles the product marks two-layer; F-A's 16 where rule 3 is kept |
    | Memory at 61 MP (one unit = 75 MB on levels 0-1) | | 1.2 GB per arena, 2.4 GB with the half-stack arena | 1.6-1.9 GB per arena + the two-layer tiles (under 0.3 GB) (+ 1.2 GB if rule 3 is kept) |
    | Collapse | | level gain (two reductions), `n_eff` histogram | 2 x 2 solve per coefficient, level gain |

    The arena already spans two bindings and refuses a third: the matched sums need their own arena. If
    the device cannot hold them, say so in the log and fold as today; never drop the election's sums.
    Frame order does not matter in either stage (running sums), so stacking during capture,
    `STREHL_FRAME_PARITY` and the restoration's two half-stack arenas work unchanged, each arena with
    its own sums.
11. *CPU fold.* The same sums in `fused_pooled_level` and `add_frame_with_gain_impl`, in one expression
    order with the device (the weight's `exp` through the portable math the fold already uses).
12. *Switches.* Default off until the acceptance passes; off costs nothing and changes no byte.

    | Switch | Values | Meaning |
    | --- | --- | --- |
    | `STREHL_FUSION` | adds `matched` | this item; refused on single-shot stacks (the weight band is the signal band there), with `--merge` other than `pyramid`, temporal energy, hard-max and the estimator backend, like the other fusion values |
    | `STREHL_FUSION_SOURCE` | `energy` (F-A), `depth` (F-B); default `energy` until F-B passes | where the weights come from |
    | `STREHL_FUSION_BANDS` | `fine` (default: the lifted planes, stage 1), `fine+dark` (adds `LL` levels 0 and 1 under the gate, stage 2), `all` (every coefficient of the fine levels: the lane's scope, arm A9) | where the estimate may act |
    | `STREHL_FUSION_GATE` | `on` (default), `off`; `STREHL_FUSION_GATE_P` = `30,120` | the noise-limit gate of rule 0 and its two thresholds |
    | `STREHL_FUSION_LEVELS` | `2` (default), `1`, `3` | fine levels given to the estimate |
    | `STREHL_FUSION_POOL` | `2` (default: two reduces), `1`, `0` | source A's energy pooling; `0` is smooth5, the control |
    | `STREHL_FUSION_LAYERS` | `2` (default), `1` | the two-layer solve |
    | `STREHL_FUSION_CHECK` | `on` (default), `off` | the width check and the fallback to the election |
    | `STREHL_FUSION_Q`, `STREHL_FUSION_GAIN` | `auto` / numbers; `level` / `off` | exponents and level gains; `8,8,8` with gain off must reproduce the election's bytes on the fine levels |
    | `STREHL_DEPTH_PREVIEW` | `2` (every 2nd plane), `off` | the depth preview pass (F1); `off` leaves F-A |

    Underspecified: source A's normaliser (`sqrt(P) N / S2`), floor and pooling differ from the
    election's (`sum w L / sum w`, smooth5, the pooled evidence), so `STREHL_FUSION_Q=8,8,8` alone cannot
    give the election's bytes. The wiring test needs a stated mode in which the fine levels run the
    election's own law through the new accumulators (pooling 0, the election's normaliser and floor).
13. *Arms.* A0 default. A1 F-A (stage 1; A1b with `STREHL_FUSION_BANDS=fine+dark`). A2 F-A, check
    off. A3 F-A, pooling off. A4 F-B. A5 F-B with one layer. A6 `STREHL_FUSION=calibrated` (the existing
    two-fold depth-window arm) as the yardstick. A7 the present law at `--pyramid-exponent 1
    --pyramid-sharpen 1.0` (no new code; MEASURED in the engine by the half-stack score: 0.27 / 0.40 /
    0.59 with the dark pixels up 9 %). **A8 the present law with a lower exponent on the lifted planes
    only** (1 on their levels 0 and 1, everything else as today, plus the level gain): it needs one
    table and the gain, the CLI refuses it today (`--pyramid-sharpen` must be at least 1), and it
    should be built first. On the reviewer's plant the election law at exponent 1 reads 0.68 to 0.71
    of the election's error against the scene in B3 and 2.4 to 4.4 times below 0.30 cycles/px, so the
    lane's A8 (the exponent falling on both fine levels of every plane) is not the form to build. If
    A8 passes, neither source is needed. On the lane's `sites` split the present law at exponent 1 on
    the fine levels equals the matched filter on a stack three to four times denser than today's (0.49
    / 0.45 / 0.46, 3.7) and reads 0.71-0.89 on the butterfly at today's density and nothing on the
    green scarab. A8 has to be judged at the shipping step. **A9, the must-fail arm:**
    `STREHL_FUSION_BANDS=all STREHL_FUSION_GATE=off`, the lane's F-A as first specified.

    **Correction (2026-12-11, `matched-fusion.md`, "Conclusion", correction 2;
    `reviews/matched-fusion.md`, section 7).** A8 does not "need one table and the gain": one weight per
    level serves all twelve slots, so an exponent on the lifted slots alone needs a second weight map
    and its own normaliser on the levels it covers. A8 is dropped: per ring it gains nothing in B3 and
    loses on bright texture (MEASURED on a plant).

**Acceptance.** The lane's 5.6, changed by the review. Two rules stand over the table: criterion 0
comes first, and **no criterion is met by the half-stack score alone**.

*Criterion 0: error against a planted truth* (from the review; the reviewer's plant, described so it
can be rebuilt; its scripts went with the review's scratch).

- *Scenes.* 8 green crops of 384 px with contrast 0.2 to 0.7, cut from an engine single-plane render
  of a real subject and scaled to 229 DN.
- *Stack.* 41 planes. A Gaussian through-focus transfer per ring with the butterfly's measured widths
  (`s_ring` of `fusion/results/bfly-raw-sites-step1.json`). Depth: a smooth random surface (a Gaussian
  field of 24 px, 2.5 planes rms; a second run at 5 planes rms) or the lane's 2-plane tilt. 0.03 px
  placement jitter and 0.4 % flux wander per plane. The lane's noise model times 0.05, which puts one
  plane's one-green noise-to-signal at 13e-4 / 101e-4 / 0.44 in B1 / B2 / B3 (the butterfly's is
  8.1e-4 / 100e-4 / 0.33).
- *Variants.* Noise a hundredth of that (bias alone). Noise twenty times (a dark subject). A dense
  random texture (amplitude `f^-1.5` with a lens-like roll-off). The plant's own control: it must
  reproduce the record's delivered power of the energy-matched estimate against the election (1.06 /
  0.76 / 0.65 against the record's 0.99 / 0.73 / 0.64).
- *Score.* Two complete stacks with independent noise, each folded with its own weights. Per band, the
  error of an estimate against the planted in-focus scene after the best gain per tile and ring, over
  the election's.
- *How it was run in Python.* The lane's `fusion/synth.py` and `core.spatial_estimates` (`em_smooth 3`,
  window 8 planes, no registration); the reviewer's command was
  `python claim-01-plant.py <noise> <jitter px> <flux wander> <tiles> <relief rms, 0 = tilt> <matched levels>`.
- *In the engine's geometry* (this document's arrangement; not built). The planted planes are cut into
  the twelve site planes and fed to the fold through its in-memory interface (`BandMerge::add_frame*`
  on the CPU fold, the frame upload on the device fold), with no decode and no alignment. One variant
  gives the planes unequal noise in the proportions the gate left on tonight's stacks: 22 of 52 planes
  at 1.07 times an assembled plane's variance (the product stack), and 51 of 121 at 1.5 times with 56
  of 121 at 4 times and softened fine detail (the 1 s dense stack, engine-pair.md section 5).

| Variant | Required of the arm: error over A0's, B1 / B2 / B3 | Reviewer's prototype, one-pass form on every fine coefficient | Must fail |
| --- | --- | --- | --- |
| butterfly-like noise, random surface 2.5 planes rms | at most 1.05 / 1.05 / 0.70 | 4.05 / 2.02 / 0.59 | A9: above 2 in B1 and B2 |
| the same, noise a hundredth (bias alone) | at most 1.05 in every band | 6.37 / 4.29 / 1.59 | A9: above 1.5 in every band |
| the same, noise twenty times (a dark subject) | stage 1: at most 1.05 / 1.05 / 0.50; stage 2: at most 0.50 in every band | 0.30 / 0.42 / 0.30 | planes shuffled in depth |
| dense random texture | at most 1.05 in every band | 4.5 / 1.6 / 0.94 | |
| F-B, rough surface at 2.5 and 5 planes rms | at most 1.05 in every band, with the regularised depth of F1 | 0.98 / 1.26 / 1.29, and 1.6 to 1.8, with a raw per-pixel depth | the raw per-pixel maximum |
| planes of unequal noise (this document's), both mixes | at most 1.05 of A0's in every band; in B3 below the same arm run with every `v_k` set to 1 | not run | the variance scales inverted (single shots given 0.25) must read above A0 |

**Correction to criterion 0 (2026-12-11, `matched-fusion.md`, "Conclusion", correction 3;
`reviews/matched-fusion.md`).** Score per tile and ring in crisp bands (0.06-0.15, 0.15-0.30, 0.30 to
the band top), not one gain per wide band: that score rewards a plain blur (the election blurred by 0.5
px read 0.48 in B3 on it). Calibrate the plant's noise over signal in those bands. Carry the oracle (the
matched filter with the true transfer) as a must-pass arm and a blur and the near-mean as must-fail
arms. The B3 bar is `1 - (1 - oracle) / 2` of the row (0.85 at the butterfly's noise, 0.83 dim): 0.70
sits on the oracle and no real estimator can meet it. Add member mismatch to the plant.

*Criterion 0b: fidelity on a real stack* (the review's cheapest experiment). On a dense stack (121
planes at 6 units: the round's `dense-f8`, kept under `C:\strehl-scratch\frontier\caps`; rig.md lists
the folders): two sub-stacks at today's density (every fourth plane) offset by one dense plane, each
folded with its own weights; the same at offsets 2 and 3, and the mismatch extrapolated to zero offset.
That is independent noise and independent weights at the shipping step with a quarter-step focus offset
instead of a whole one. Per ring, `1 - X(arm_A, A0_B)^2 / (X(A0_A, A0_B) X(arm_A, arm_B))`, with `X` the
real cross spectrum, is the part of the two estimators' difference that is not noise. Required (this
document's threshold; the reviewer names the statistic and no number): in every band where the arm acts,
that part, charged in full to the arm, is smaller than the noise power the arm removes. Must fail: A9 in
B1 and B2.

**Correction (2026-12-11, `matched-fusion.md`, "Conclusion", correction 4; `reviews/matched-fusion.md`,
section 3).** Drop criterion 0b as a gate. On the plant it fails the one arm the truth puts better
(0.93), passes arms the truth puts worse, and cannot tell a 4 % gain from a 4 % loss. Keep it at most as
a gross-error detector.

Instrument for the rest: `STREHL_FRAME_PARITY=even|odd` half-stacks of one build, fold only and with
the restoration (`fusion/enghalves.py` does it for any arm), and a `sites`-type split (the two green
site planes of the lifted set folded as separate masters: a debug output of the fold, not a new
estimator). Stacks: butterfly f/8 (`stack-1796648455445-2293`), green scarab f/5.6
(`stack-1796268703331-23913`), the close weevil, a dense stack of a scarab head near focus 56,500, and
one stack on which the gate refuses many groups. The round's 1 s dense stack is kept (`dense-f8`:
121 planes in steps of 6 units at f/8, 1 s, ISO 100, four-shot groups; rig.md lists the folders). Its
quarter-exposure partner is not, and is captured again with `rig/fr.py` for the equal-light pair
(`dense dense-f8-quarter 56140 56860 6 800 100 0.25`; the commands are in rig.md and `rig/seq3.sh`).
Flat-ground tiles first.

| # | Measure | Threshold | Prototype | Must fail on |
| --- | --- | --- | --- | --- |
| 1 | Noise at matched MTF, green, B3 (0.30-0.50 cycles/px), at least 40 bright single-surface tiles, against A0, on the `sites`-type split and on the half-stacks; stage 2 adds B1 and B2 on tiles the gate admits | at most 0.75 on every stack, stated per stack with the share of the subject's tiles that qualify; not above 1.00 on any class of tile | 0.50 (energy) and 0.55 (depth window) against the engine's fold on the butterfly's half-stacks; 0.48 to 0.73 on the `sites` split; 0.92 on a planted dense texture | A3 above 0.8 |
| 2 | Delivered signal per ring 0.06-0.40 cycles/px against A0 | within 3 % | not tested in the engine's geometry | gain off |
| 3 | Fine detail (levels 0 + 1, rms) inside the two-layer zones of the two butterfly tiles and of the census lane's hair tiles, against A0 | at least 0.97 (F-A); at least 1.0 (F-B) | 0.80 unchecked energy; 1.04 two-layer solve | A2; A5 |
| 4 | Glint tiles: 99.9th percentile and maximum against A0; elytra crops by eye | within 3 %; no beads | 0.99 / 1.02 (energy) | A5 without the glint mask reads 1.1 or more |
| 5 | Dark level: mean of the pixels A0 puts under its 10th percentile, textured tiles | within 1 % of the tile median | +1.6 % as delivered, -1.7 % at matched gains (two tiles) | A7 (+9 % MEASURED); `STREHL_FUSION_LEVELS=4` |
| 6 | Ground tiles: mean and 99th percentile | A0's to four decimals of full scale | by construction | ensemble gate off |
| 7 | Wiring: `STREHL_FUSION_Q=8,8,8`, gain off, layers 1, gate off, bands `all` | A0's bytes on the GPU and the CPU fold | | any other exponent |
| 8 | Depth product against the full stack's (F1) | `z1` within 1 plane rms on confident cells; `u1` covers the error at 2 sigma on 95 % | 0.10 planes at tile scale from every 2nd plane | every 8th plane |
| 9 | Time and memory (rule 51): both passes, GPU and CPU fold, a typical and an all-texture stack, same build switched off | off identical; on: stated, expected under 10 % (F-A) and under 25 % with the depth preview (F-B); VRAM peak stated | not measured | |
| 10 | With the restoration at the same Detail budget, on a stack of assembled planes and on one with many refused groups | a sharper chosen target, or B3 noise down at least 30 % at the same target | not measured | |
| 11 | (This document's.) Colour with F3 off: red's and blue's band power over green's in the master (`colour-focus/master_rgb.py`), closest-focus neutral target, B1 and B2 | not below A0's (0.745 / 0.676 for red on M1) | DERIVED 0.87-0.88 / 0.78-0.81 of red's own-focus power, against the election's 0.76-0.77 / 0.61-0.65 | F3's `placebo` offsets (reversed) must read below A0 |
| 12 | (From the review.) Native crops, A0 against the arm, one display transform, on bright texture, dense texture and a dark region, restoration on | no change of local contrast that follows texture strength; nothing the owner prefers in A0 | the lane viewed prototype crops of two-layer zones and hair tips only; no engine picture exists | A9 |

**Correction to criterion 10 (2026-12-11, `matched-fusion.md`, "Conclusion", correction 5;
`reviews/matched-fusion.md`, section 5).** Its first clause cannot be met by a fold that only lowers
noise: the Detail budget is a ratio to the unrestored noise. Restated: at one fixed target and one
restoration fit shared by both arms and both halves, B3 noise at matched transfer down at least 30 %,
delivered signal per ring up to 0.40 cycles/px within 3 %, and criterion 0 on the restored outputs.

Criterion 1 is the lane's, narrowed. It is read on a `sites`-type split because the half-stack
instrument cannot tell a softened election from a matched one, and it is never read alone: an arm that
passes 1 and fails 0 or 0b has traded noise for a repeatable error. The old threshold of 0.65 in B2 and
B3 on every stack is withdrawn: B2's figure was not noise, and the finest band's factor depends on the
scene. Criterion 3's threshold for F-A (0.97) rests on the width check; the unchecked energy-read
estimate measured 0.74-0.80. Criterion 11 is not the lane's: it tests the premise of item 8. If it
fails, red is worse under F2 than under the election and F3 is a hard precondition, as the lane wrote;
if it holds, F3 is still accepted with F2, for the return figures and the restoration's references.

**Cost.** Not measured; nothing was built. F-A: one pass, no extra file read; 16 accumulator units on two
levels (2.4 GB at 61 MP with the half-stack arena); per frame two luma-only pooled-energy passes and one
more multiply-add per plane on those levels. Stage 1 holds the plane sums of the lifted planes only,
nine of twelve, so somewhat less (DERIVED by this document, not counted against the layout). The gate
is one comparison and one blend per coefficient from numbers source A already has. F-B: the depth
preview (ARGUED a tenth of the fold) and 21 to 25 units plus the sparse second layer. The lane's
expectation, to be stated against "off" under rule 51: under 10 % for F-A, under 25 % with the preview
for F-B. Against the arms they replace: `calibrated` is two CPU folds (847 s against 341 s when
measured), `depth` a pre-pass and the CPU fold (270 s against 34 s). The arena already refuses a third
binding, so the VRAM peak decides whether the device fold can hold the sums at all (this document's
note). The planted-truth harness of criterion 0 is test code, not render cost.

**Risks.**

- A repeatable error traded for noise. The one-pass form's local gain follows local texture energy: a
  floor of 4.6 % / 7 % / 11 % of a band's amplitude on the reviewer's plant, 6 / 4 / 1.6 times the
  election's own. Guards: the band scope, the noise-limit gate, criteria 0, 0b and 12.
- The gate is itself read from the data, so it selects between two estimators coefficient by
  coefficient. Its noise moves the result only by the two candidates' difference, and the blend is
  smooth, but it was derived, not run. Criterion 0's bias-alone variant is its test.
- The gain may be small on a whole subject. The tiles behind every figure were chosen as the best case
  (bright, unclipped, one surface, strong weight band). A dense texture keeps about a tenth (0.92 on
  the reviewer's plant); a darker, glossier subject less than half (the scarab's energy-read B3 reads
  0.73). Criterion 1 states the share of tiles that qualify.
- The gain may not survive the engine's geometry: the prototypes fuse a full-resolution green on a plain
  pyramid; the engine fuses twelve site planes at half resolution with one luma weight map.
- Veiled hair where two layers are missed (0.74-0.82 of the election's detail inside such zones). Guards:
  the width check against the stack's median, the two-layer solve, F4's matte.
- A far layer drawn through a thick near one where `S1 + S2` is wrong. Guard: F4, or the election inside
  the near layer's footprint.
- Glints: beads if a one-layer depth window reaches them. Guard: rule 1.
- Red and blue fused at green's focus lose more than under the election. Guard: F3 is a precondition
  (small in stage 1 at f/8 and closest focus, item 8).
- The level gains may move with depth or field.
- In the deepest shadows the floor is fixed pattern, which no fusion removes.
- Planes of unequal noise. A stack with many refused groups mixes assembled, rebuilt and single-shot
  planes (107 of 121 refused on the 1 s dense stack), and single-shot planes are softer as well as
  noisier. A sum that treats them alike averages soft, noisy planes into the finest band. Guard: the
  variance scales of item 2; P4 for the refusals themselves.
- Above 0.2 cycles/px a gate-assembled plane of lit texture carries an error that is a fixed share of
  its signal and not sensor noise (1.7 to 2.3 times the pipeline's noise power at 3.2 s, fusion.md
  3.9). It is independent from group to group, so both estimators average it over planes and a
  matched sum over more planes averages more of it; whether that shows as a gain depends on its cause
  ([P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)).
  The half-stack instrument counts it as noise. Read F2's figures and P4's together.

**Falsified by.** The lane's 5.8, with the review's first.

0. Criterion 0 or 0b failing with the gate on: the estimate's error against the scene is above the
   election's in a band where it acts. Then the bias is not confined by the gate, and the item stops
   at A8 on the lifted planes or is dropped.
1. In the engine's own geometry A1 and A4 read above 0.8 of A0's noise at matched MTF in B3 on the
   `sites`-type split.
2. A8 (the lower exponent on the lifted planes only) passes criteria 0 to 6. Then the fix is a table of
   constants and neither source is needed. A7 already reads 0.59 in B3 by the half-stack score in the
   engine and fails 5 (dark pixels +9 %) and 2 (signal 0.34-0.59). Against A8 passing: on sensor noise
   alone a softened election reaches only 0.71-0.88 on the butterfly and nothing on the scarab, and it
   dims glints while lifting the body by 22 %. For A8 passing: on the reviewer's plant the election
   law at exponent 1 reads 0.68 to 0.71 against the scene in B3, close to the one-pass form's 0.59 to
   0.62.
3. Two-layer and wide-`n_eff` zones cover more than about a fifth of typical subjects and F-B's product
   cannot resolve them (layers 2-6 planes apart): the gain is confined to plain surfaces. Count the
   zones on the four stacks before building F-B.
4. `S1 + S2` draws the far layer through a near one that occludes (a thick leg). Test on the
   leg-over-body crops of the green scarab against the frame focused on the leg.
5. The level gains are not constants of a level (they move with depth or field by more than 3 %):
   criterion 2 fails.
6. The dark areas where noise shows have fixed pattern, not random noise, as their floor. The dark and
   flat calibration must come first there.
7. The share of a whole subject's tiles on which criterion 1 holds is small (bright single-surface
   texture is a minority of the frame, or its finest band behaves like the dense plant). Then the
   item is correct and not worth its memory.

**Depends on / interacts with.**

- **F1**: source B, rule 2 and the widths. F-A runs without it.
- **F3**: accepted together, neither a default alone (specification, item 8). No ring under source B,
  F3's ring unchanged under source A. F3's own acceptance is run again under F2, because every
  "returns" number of F3 is against the election.
- **F4, F5**: F2 supplies per-layer estimates with known variance on the coefficients it covers; F4
  supplies the matte and the order of the layers, and its second election of the tile keeps supplying
  everything F2 leaves to the election. The two are accepted together on the hair tiles (F4, step 9).
  Under F2 the back layer of F5 is a matched estimate, and de-veiling its frames before they enter
  the sums is not worked out by either lane (F5, step 5).
- **P1** ([before-the-fold.md](before-the-fold.md)): the lane asks for group levels to be normalised
  and says steps of 6 % between groups are visible in flat tone under the election. The photometric
  lane measured the opposite for today's fold (a plane's level reaches the master at a third of its
  size or less, never as a step). Both agree that a coherent sum needs it; P1 goes in first.
- **P3**: a matched sum adds four to five planes at unrelated sub-pixel phases, so it pays the gather's
  coherence loss in full. The 3 to 5 % of planes' worth the lane finds between as-placed and locally
  registered planes includes it. Measure P3 with F2.
- **P2**: the fixed-pattern floor on the ground (2.6 / 2.0 / 1.2 times the white-noise prediction after
  16 planes) is the noisy-site and row structure of P2 seen from the fold's side.
- **[P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)**:
  the gate's refusals decide how many planes of unequal noise a stack holds, and the unexplained excess
  of an assembled plane sits in the band this item works on. If P4 lowers either, the half-stack
  instrument has to be read again. Assembling every group from measured positions is not the fix (it
  reads worse, 3.9).
- **R1 to R3** ([restoration.md](restoration.md)): the fold's transfer changes (no blend shrink to
  undo, less noise to gate), the level gain and the restoration's measured blend transfer overlap, and
  criterion 10 asks whether the Detail budget then picks a sharper target. The restoration's items are
  accepted again after F2. The finest band is where the restoration's designed rise is largest, so it
  is where a noise gain at the fold is multiplied.
- **D7** ([finish.md](finish.md)): the one-layer variance `sigma^2 / sum t1^2` is known per
  coefficient, so a matched fold yields a noise map at no cost (ARGUED; the lane does not specify the
  output).
- **C1, C2** ([capture.md](capture.md)): the lane's rules for the capture are carried there: the step
  at or under 0.45 of the finest band's coherent width `s`, the span past the subject for red, ISO
  100, and the dark and flat calibration as the lever for the shadows. What a longer shutter buys in
  the engine is C1's and P4's question, not this item's: on lit texture above 0.2 cycles/px it buys
  nothing past about 1 s (DERIVED in fusion.md 5.10), and in the engine as it is a dim 1 s stack loses
  most of its groups at the gate (engine-pair.md).

### F3. Red and blue at their own focus

From the colour-focus lane (its labels CF1 to CF5):
[colour-focus.md](../../../experiments/frontier-2026-12-10/colour-focus.md), scripts in
`experiments/frontier-2026-12-10/colour-focus/`. The independent review of it:
[review.md](../../../experiments/frontier-2026-12-10/review.md), claim 7. Nothing was built in the
engine. Every "returns" number below is an emulated fold on 512 px crops, not the engine.

**What the owner will see.** On neutral subjects shot near the lens's closest focus (61,700 to
62,700): a sharper red channel (about 1.1 times in amplitude after the default colour finish), bright
specks that are neutral instead of cyan-cored with a red haze, and a smaller red fringe along bright
scratches. On the green scarab at 56,500: little, 3 to 6 % of red amplitude in B1 and nothing in B2
after the finish. On stacks shot at 20,000 to 23,000 lens units: nothing, and the feature switches
itself off there.

**Mechanism.** The fold elects on green luma and replays one weight map per band into all twelve
planes of a four-shot frame: red, green and blue at each of the four sites
([site-lift spec](../2026-12-site-lift-fold-spec.md) section 1.2; `fold.wgsl` `level` and `accum`, one
shared `den` per level; `pyramid.rs` "Elect on GREEN alone"). The lens has axial colour, so red and
blue are sharpest in other planes than green. A colour taken at green's plane, `d` lens units from its
own focus, keeps

    kept = exp(-4 ln2 d^2 / W_c^2)

of its band power, with `W_c` the full width at half maximum of that colour's through-focus power
curve. The offset is a property of the focus distance: about 0.8 units per 1,000 units of focus
position up to 56,500 and about 2.7 per 1,000 beyond. In units of the B2 band width the red offset is
0.39-0.48 at closest focus and 0.09-0.13 at 20,000-23,000. A colour's through-focus series is green's
series displaced along the plane axis (same scene, same occlusions, same order of blur), so the
remedy is to give a colour's coefficient green's weight from the plane where green stood at that
colour's focus. The election itself does not change.

**Evidence.**

*The estimator and its controls.* Per base group the four members are assembled into full-resolution
R, Ga, Gb and B. On the audit's 256 px tiles and bands, the signal of a channel is its pair power: the
real cross-power of the channel in plane k and plane k - 1 after the tile's translation between the
two planes is removed as a phase ramp. Two planes have independent noise, so this is signal only, and
it is the same estimator for red, green and blue. A fit `A exp(-4 ln2 (z - z0)^2 / W^2) + C` per tile,
band and channel gives the peak; `d_c = z0_c - z0_G`. Controls run before the numbers were read
(MEASURED):

| Control | Expect | Read |
| --- | --- | --- |
| Planted translation between two synthetic tile sets, (0.3, -0.2), (2.4, 1.1), (-3.7, 0.45) px | read back | (0.298, -0.198), (2.398, 1.098), (-3.699, 0.449) |
| Ga against Gb (same estimator, independent sites) | d = 0 | M1 B1 0.00 units (16-84 %: -0.11..+0.11), B2 +0.02, B3 -0.1; every other stack within 0.04 units in every band |
| Planted plane shift: red's series re-indexed by 3 planes (39 units; M1) | d moves by -39 | B1 51.0 to 9.8 (-41.2), B2 51.9 to 10.6 (-41.3): 6 % over, from the three pairs the plant removes at the end of the run where red peaks |
| Neutral tiles against coloured ones (butterfly f/8) | same offset if it is the lens | red +6.3 (neutral, 70 tiles) against +7.2 (red-rich, 117); blue +8.5 against +7.8 |

What fools it, by the lane's own list: a tile whose red comes from another kind of surface than its
green (glints on a coloured body); a run that ends near a colour's peak (the plant's 6 %); a channel
that is a mixture of light of several wavelengths (its offset is the mixture's).

The review re-ran the fits from the lane's result files (`cf_check.py`, CPU) and they reproduce: M1
red +51.1 / +52.0 units on 709 / 721 tiles, coin +46.9 / +46.6, dense scarab f/8 +37.4 / +32.6
(standard error 4.2 / 4.3, 38 / 37 tiles). Its reading of what they establish: on neutral targets the
offset is the lens's. Inside M1 it does not move with tile colour, red contrast share or brightness
(50.0 to 52.9 units over nine sub-groups of 236 tiles), no tile reads under 10 units, and red's peak
lies 1.7 to 2.2 half-widths inside the run. Two limits. It is the offset of the red channel, a mixture
of bands, under this lamp. And "closest focus" means 61,700 to 62,700: at 56,500 the offset is known
from one coloured subject alone (38 tiles, raw R/G 0.31, 16-84 % spread 22 to 54 units in B1).

*Offsets by focus position, and what the green election costs at the frames.* All MEASURED. Offsets in
lens units, medians over subject tiles. Positive: the colour is sharp at larger lens units, that is
with the lens set nearer its closest focus. `W_G` is green's power width. "Kept" is the share of the
colour's band power left at green's focus.

| Stack | f-number | Focus position | Step | Red d, B1 / B2 | Blue d, B1 / B2 | W_G B1 / B2 / B3 | Red kept B1 / B2 | Blue kept B1 / B2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M1, PLA print and razor (`stack-1796815577662-6379`) | 8 | 62,706 | 13 | +51.1 / +52.0 | +13.5 / +13.5 | 148 / 109 / 141 | 0.77 / 0.65 | 0.98 / 0.96 |
| coin cell, capture 3 (`stack-1794689780304-11226`, every second plane) | 5.6 | 61,742 | 8 | +46.9 / +46.6 | +14.7 / +12.4 | 144 / 107 / 83 | 0.76 / 0.61 | 0.97 / 0.96 |
| dense, green scarab head (tonight, every third plane) | 8 | 56,582 | 6 | +37.4 / +32.6 | +8.6 / +5.7 | 187 / 149 / 165 (slope-broadened) | 0.87 / 0.88 (overstated) | 1.00 / 0.99 |
| dense, green scarab head (tonight, every third plane) | 5.6 | 56,601 | 6 | +37.2 / +33.6 | +8.5 / +4.5 | 181 / 142 / 141 (slope-broadened) | 0.87 / 0.90 (overstated) | 0.99 / 0.99 |
| butterfly (`stack-1796648455445-2293`) | 8 | 22,572 | 8 | +6.9 / +7.3 | +8.1 / +7.2 | 82 / 52 / 45 | 0.98 / 0.95 | 0.97 / 0.95 |
| the same butterfly (`stack-1796590004308-2293`) | 5.6 | 22,580 | 8 | +6.3 / +7.4 | +9.8 / +8.2 | 79 / 61 / 50 | 0.98 / 0.96 | 0.95 / 0.95 |
| green scarab (`stack-1796268703331-23913`, every second plane) | 5.6 | 20,163 | 7 | +3.7 / +4.3 | +8.5 / +6.2 | 65 / 50 / 39 | 0.99 / 0.97 | 0.95 / 0.95 |

- The dense rows' widths and kept figures are not comparable with the others. The cuticle slopes about
  1.3 units per px, so a 256 px tile spans 330 units and its curve is that much wider. On 128 px blocks
  green's widths are 135-152 / 103-126 units, with which red keeps about 0.84 / 0.80 at f/8.
- B3: coin f/5.6 red +35.8 units (kept 0.69), blue +26.4 (0.82). M1 has no usable red B3: at f/8 and
  closest focus red's B3 pair power is 0.5 DN^2 against green's 40 (red's diffraction cutoff is near
  0.33 cy/px there).
- By aperture: the same butterfly at f/8 and f/5.6 differs by less than 2 units in either colour. At
  56,500 the dense stacks read red +37.4 / +32.6 at f/8 and +37.2 / +33.6 at f/5.6 (standard errors
  3.4 units in B1, 38 tiles each).
- By field position (M1): red is uniform (B1 by radius 50.6 / 50.0 / 51.4 / 51.3 / 51.6 / 50.5 from
  centre to corner). Blue rises from 10.5 at the centre to 16.2 at the edge.
- The root's hypothesis (red keeps about 8 % of its finest-band power) is refuted. It paired an offset
  measured at closest focus with band widths measured at 22,000. The worst red figure on today's
  stacks is 0.61 of B2 power at f/5.6 and closest focus, and where red has B3 signal at all it keeps
  0.69 of it.

*The same cost in the engine's master.* MEASURED on one master: M1, fold only
(`STREHL_OPTICAL_RESTORE=off STREHL_CARRY_RGB=raw`, `--demosaic`, engine 3fa3a84c3, device fold).
`master_rgb.py` takes the master's band power over the frames' pair power at the colour's own focus
(T2), and red's and blue's T2 over green's.

| Band | Tiles | T2 green | Red T2 / T2 green | Red kept (frames) | Blue T2 / T2 green | Blue kept (frames) |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | 645 | 0.995 | 0.745 (se 0.002, 510 tiles) | 0.765 | 0.961 (630 tiles) | 0.981 |
| B2 | 648 | 0.912 | 0.676 (se 0.002, 519 tiles) | 0.646 | 0.949 (636 tiles) | 0.961 |
| B3 | 641 | 0.786 | 0.54 (se 0.05, 139 tiles; noise, not read) | n/a | 0.782 (626 tiles) | 0.915 |

The engine's fold delivers red at 0.75 (B1) and 0.68 (B2) of what it delivers of green; the frames
predicted 0.77 and 0.65. The master with current defaults (restoration and the carried-colour
smoothing on) waited on the shared render lock and did not run. On a neutral subject its red deficit
above about 0.15 cy/px is expected to be covered by green's detail: UNVERIFIED on the engine.

*What a per-colour election returns.* MEASURED on the emulation: crops of every plane registered on
green, folded with an emulation of the pyramid fold (Laplacian pyramid, smoothed squared green
coefficient, floor 2 x modelled noise, soft-power exponents 8 / 5.6 / 4, mean fallback; no pooled
evidence, ensemble gate, hull clamp or site lift). Scores come from two independent folds of the even
and the odd planes with the offsets halved: signal is their cross-power. Arms: `shared` (today),
`shifted` (green's weights shifted by the offset), `placebo` (offsets reversed), `own` (each colour
elects on its own energy), `component0` and `component` (own band `c - s G` folded unshifted or
shifted, `s x` fused green added back), `adaptive` (a per-cell blend of shared and shifted on the
colour's own pooled evidence, p = 4 in this table). Red signal amplitude against shared, B1 / B2:

| Crop | shifted | placebo | own | component0 | component | adaptive (mean alpha) | Noise B3: shifted / own |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M1 PLA layers (neutral, matte) | 1.14 / 1.19 | 0.67 / 0.54 | 1.22 / 1.27 | 1.06 / 1.16 | 1.24 / 1.40 | 1.11 / 1.14 (0.74) | see note / 2.7 |
| M1 blade lettering | 1.15 / 1.23 | 0.70 / 0.56 | 1.24 / 1.37 | 1.12 / 1.18 | 1.30 / 1.42 | 1.11 / 1.17 (0.75) | 1.3 / 2.6 |
| M1 blade bevel (edge) | 1.17 / 1.27 | 0.68 / 0.55 | 1.25 / 1.36 | n/a | 1.22 / 1.36 | not given | 1.3 / 1.8 |
| coin dimples, f/5.6 | 1.14 / 1.25 | 0.70 / 0.52 | 1.30 / 1.41 | 1.00 / 1.01 | 1.19 / 1.35 | 1.10 / 1.18 (0.79) | 0.6 / 1.3 |
| coin rim, f/5.6 | 1.11 / 1.22 | 0.72 / 0.54 | 1.33 / 1.47 | 1.02 / 1.10 | 1.17 / 1.35 | not given | 0.75 / 1.8 |
| butterfly wing, f/8, 22,572 | 0.99 / 0.98 | 0.96 / 0.92 | 1.00 / 1.02 | n/a | n/a | not given | 0.8 / 1.1 |
| scarab head, y 2560 (dense f/8) | **0.88 / 0.84** | 0.95 / 0.91 | 1.06 / 1.08 | 1.03 / 1.12 | 0.92 / 1.00 | 1.00 / 0.99 (0.29) | not given |
| scarab head, y 3584 (dense f/8) | 1.09 / 1.10 | 0.76 / 0.66 | 1.16 / 1.20 | 1.06 / 1.21 | 1.17 / 1.31 | 1.06 / 1.06 (0.63) | not given |

How the lane reads it, with the review's corrections:

- `shifted` matches what the frames promised: kept 0.77 / 0.65 predicts 1.14 / 1.24. The placebo
  falls as far as it should. The review finds this part sound: the shifted arm's weights come from
  green plus one global offset, so nothing is selected on red's data, and the score is the cross-power
  of two folds of disjoint planes.
- What 1.11-1.17 / 1.19-1.27 is: the fixed shift, on five neutral crops of two stacks, before the
  colour finish. The blend returns less: at power 4 it reads 1.10-1.11 / 1.14-1.18. The blend as the
  lane specified it (cell 16 px, power 16) was scored on three crops, one of them neutral (1.15 /
  1.23), and its two constants were picked on those same crops.
- `own` reads above `shifted` by 6-8 % in red and by 7-12 % in blue, where the offset is one plane and
  there is nothing to fetch. That excess is the selector's bias, and its B3 noise power rises 1.8-2.7
  times. This rules the own election out.
- The noise of a shift: the share of one frame's noise variance left in a fused coefficient is
  `sum w^2 / (sum w)^2`. On the lettering crop, finest two levels: shared 0.420 / 0.193, shifted
  0.407 / 0.204, component 0.314 / 0.193, own 0.607 / 0.272 (DERIVED from the emulation's weights).
  The half-fold noise estimate misreads where red has no B3 signal (the M1 crops: 1.3 on two crops,
  2.2 on the PLA).
- Blue: shifted 0.99-1.00 / 0.97-1.00. Nothing to gain.
- After the carried-colour finish (`colour-carry.rs` `smooth_chroma`, 1 px): shifted 1.09-1.13 /
  1.08-1.09, component 1.14-1.25 / 1.14-1.19, placebo 0.73-0.76 / 0.78-0.83. False colour against
  shared: PLA 0.69 (shifted), 0.53 (component), 1.84 (placebo); lettering 0.93, 0.80, 1.30; coin
  dimples 0.83, 0.80, 1.57; coin rim 0.94, 0.88, 1.61; bevel 1.11, 1.06, 1.14 (the bevel's grind marks
  are diffraction-coloured). The false-colour control, red moved 0.5 px in the shared arm, reads +4 to
  +16 %: a blunt instrument for misplacement and a fair one for a blur mismatch.
- Viewed at native size, one display transform (`experiments/frontier-2026-12-10/pictures/colour-focus/`):
  the PLA's bright specks are cyan-cored with a red haze in shared, neutral in shifted, worse in the
  placebo; the same on the coin's specks; no visible harm on the blade's lettering or the bevel.

*The two results that limit the item.*

1. **At 20,000 to 23,000 there is nothing to return.** Red keeps 0.95-0.99 there and the shifted fold
   reads x 0.98-1.00 on the butterfly wing. The item is a close-focus item.
2. **The shift loses where the subject lies before the stack's first plane, and only there.** On the
   upper of two crops of tonight's green scarab head (y 2560) the fixed shift lost 12-16 % of red
   amplitude. The lane listed four candidate causes, settled none, read the loss as "a lens offset
   applied blindly is not safe on this subject", and made a two-candidate blend the form to build. The
   review took the crop apart (MEASURED by the reviewer, not independently checked; the lane's own
   scripts on tonight's dense f/8 stack, re-cut; both of the lane's crops reproduce to the third
   digit). In 44 of the crop's 64 blocks of 64 px green's detail energy is largest on the first three
   planes of the stack: the surface there lies before the first plane (the tile fits fall about 1.5
   units per pixel along that row, which puts the crop's right half below 56,140). Green's weight then
   sits on plane 0 and the shift hands it to red's plane 2.7, further from a focus the stack never
   reached. By quadrant: the one in range gains 1.08 / 1.07 with the placebo at 0.77 / 0.65; the three
   pinned to the first plane lose 11 to 38 % with the placebo at 0.94 to 1.19. So the reading "not
   safe on this subject" is not supported: the loss is the start of the stack, not the scarab.

   Eleven 512 px crops of that stack, red amplitude against shared, B1 / B2:

   | Crops | Shifted | Placebo | Adaptive blend, power 4 | Shifted, after the colour finish |
   | --- | --- | --- | --- | --- |
   | nine in range (two of them with weak signal) | 1.05-1.10 / 1.03-1.10 | 0.71-0.81 / 0.63-0.70 | 1.03-1.06 / 1.01-1.06 | 1.03-1.06 / 0.98-1.04 |
   | the lane's upper crop, mostly before the first plane | 0.879 / 0.843 | 0.949 / 0.912 | 0.998 / 0.985 | 0.896 / 0.968 |
   | 256 px to its right, nothing in focus | 0.740 / 0.672 | 1.040 / 1.025 | 0.979 / 0.965 | 0.782 / 0.968 |

   With an end rule on the shift (no shift for weight on the end plane, rising to the full shift over
   three planes; specification, part 1, step 3) the upper crop reads 1.018 / 1.017 and two in-range
   crops are unchanged (1.093 / 1.097 and 1.078 / 1.064). On every in-range crop the plain shift beats
   the blend at power 4, by 1 to 4 %. The blend costs four more red pyramids and is a selector on
   red's own energy. **So the first arm to build is the fixed shift with the end rule, and the
   two-candidate blend is a fallback arm.** What the lane measured for the blend stays on file: it
   kept 60-75 % of the shift's gain at p = 4 and all of it at p = 16 on the lettering and the lower
   scarab crop (alpha 0.98 and 0.86), and read 2 % above shared on the upper one (alpha 0.31); cell 16
   px, power 16, red B1 / B2 on M1 lettering, scarab upper, scarab lower: 1.148 / 1.226, 1.022 / 1.022,
   1.087 / 1.090.
3. **On a coloured subject the gain is small and the fringe measure cannot judge it** (the review). On
   the nine in-range scarab crops the shift returns x 1.05-1.10 / 1.03-1.10 and, after the default
   colour finish, x 1.03-1.06 in B1 and x 0.98-1.04 in B2. On eight of those nine the R-G "fringe"
   measure rises 3 to 8 % with the shift, where it fell 6 to 31 % on neutral targets: on a coloured
   subject it counts real colour detail. How these can be fooled: all crops are one stack of one
   beetle at one focus distance, cut where the tile fits found focus, in an emulated fold; the
   registration residual is 0.17 to 0.29 px a plane.

*Not settled (the lane's own list).*

- Nothing was built. The emulation has no pooled evidence, ensemble gate, hull clamp or site lift, and
  its weights are not the engine's. Acceptance 2 is the real test.
- Red against green registration after the shift, with the engine's own alignment. The engine's frames
  a few planes apart did not sit on each other in November (0.32-0.48 px at four planes). The
  prototype removes one similarity per crop and arm, which hides exactly the part the lateral
  refinement would have to absorb. Not measured on today's build.
- The share of green-band light in the red channel: about 0.10 on one neutral target under tonight's
  lamp against 0.18 in the profile; blue's could not be measured; whether it is a camera constant or
  depends on the light is open. The by-component form waits on it.
- Between 23,000 and 56,000 lens units there is no stack; the record cannot be interpolated there.
- Red's B3 at closest focus and f/8 is below the estimator's reach.
- Device details: whether the device fold consumes frames strictly in index order; the ring's cost;
  the decimated ring for dense stacks. All UNVERIFIED until built.
- The engine's master with current defaults was not measured.
- Why the scarab's upper crop prefers the unshifted red: answered by the review (the stack's range),
  on its own unchecked runs. The end rule has run on three crops, in the emulation only. Not run: the
  end rule on a stack that covers its subject front to back, scored after the colour finish
  (acceptance 7).
- The fallback arm's cell and power were not tuned (they were picked on the crops they were scored
  on), and the blend mixes two candidates whose red sits 0.15-0.5 px apart at closest focus; whether
  that softens B3 where alpha is near one half was not isolated.
- The offset at 56,500 rests on one coloured subject; no neutral target was shot there.
- Not measured for time: this round's dense f/7.1 stack (it was not kept and has to be captured
  again before `run_dense.py dense-f71 3` can run), and
  `stack-1795860804269-14989` (56,870-59,880, f/5.6) and E1, which `run-measure2.sh` does.

**Specification.**

Five parts, in the lane's order. Part 1 is the change to the fold; part 2 feeds it; part 3 lists the
stages that must change with it or it will fringe and mis-restore; part 4 is the capture side; part 5
hands three side findings to other items.

*Order with F1 and F2 (the section's rule, the same in F2, item 8).* F1 first; F2 is prototyped and
measured on green; **F2 and F3 are accepted together; neither becomes a default alone.** Part 1 below is
the colour-focus lane's design under today's election, with the review's end rule, and it is the arm
that is meaningful alone: the shift under the election is what the lane's emulation and the
reviewer's measured. Under F2 the same offset field
`D_c(x)` (part 2) is applied to F1's depth. With F2's depth-read source the window of colour `c` is
centred on `z_j + D_c(x)` and evaluated per element, so no ring of weight maps is needed, and the end
rule of step 3 becomes a rule on the window's centre; with its energy-read source the ring of part 1
is used unchanged (fusion.md 5.2; stated there, not measured). Parts 2 to 4 carry
over as they are. So the ring is built for the election arm and for F2's first stage, and F2's
depth-read stage does not use it.

*Part 1 (CF1). The election: red takes green's weights from the plane where green stood at red's
focus, with an end rule.*

1. *Form to build: the shift with the end rule.* A colour whose offset passes part 2's threshold is
   accumulated with green's weights shifted by D (step 2), ruled at the stack's ends by step 3. One
   accumulation per colour, as today. In practice that is red: blue had nothing to gain at any
   measured position and stays under the threshold. This follows the review, not the lane's final
   text, which made a two-candidate blend the form to build on the strength of one crop (Evidence,
   limit 2).

   *Fallback arm: two candidates and a pooled choice* (`blend`; the lane's form, kept in case the end
   rule fails in the engine). Red is accumulated twice: with green's weights as today (candidate 0)
   and shifted (candidate D). At the finish, per level and per cell of about 16 level px,

       alpha = E_D^p / (E_0^p + E_D^p)        p = 16
       fused red = (1 - alpha) candidate 0 + alpha candidate D

   with E the cell's sum of squared fused coefficients of each candidate. Both candidates carry the
   same weights' noise, so the comparison is between their signals. It is still a selector on red's
   own energy, it costs four more red pyramids, its constants were picked on the crops it was scored
   on, and on every in-range scarab crop the plain shift beat it by 1 to 4 % at power 4 (the review).
2. *The shift.* The election does not change: evidence from green luma, the injected noise model, the
   gate, pooled evidence, the ensemble gate, the exponent ladder and both fallbacks stay as they are,
   one weight map per level and frame. What changes is which frame's weight multiplies a colour's
   coefficient. With `D_c(x)` the offset of colour c in planes of this stack at field position x,
   positive when the colour focuses later in fold order, `n = floor(D_c)` and `f = D_c - n`:

       w_c(j, x) = (1 - f) w_G(j - n, x) + f w_G(j - n - 1, x)        (green: D = 0, today's weight)
       num_c += w_c l_c      den_c += w_c      fused_c = num_c / den_c

   and the same substitution in the power fallback's key and value sums. The unweighted fallback
   (`usum / n` where no frame cleared the gate) is untouched.
3. *Ends.* Two rules, one for each end.
   - *The end the shift points away from (the first frames in fold order).* Green weight that sits on
     the first plane says the surface is at or before that plane; it does not say red's focus is
     inside the stack. So the weight of green plane `i` moves by `D min(i / ceil(D), 1)`: nothing for
     the first plane, the full offset from plane `ceil(D)` on (the review's rule, run in the
     emulation). In the form of step 2, colour plane `j` reads green's weight at plane
     `j / (1 + D / ceil(D))` while `j < ceil(D) + D`, and at `j - D` after that, by the same linear
     interpolation; the ring already holds those slots. The lane's rule here (the first `ceil(D)`
     frames' colour planes "take what weight exists") is what lost 11 to 38 % on the quadrants pinned
     to the first plane, and its sentence "never worse than today at either end" is false at this end.
   - *The end the shift points towards (the last frames).* At the last frame the green weights that
     have not yet been read by a colour (those of the last `n + 1` frames) are added to the last
     frame's colour planes, so a subject at that end takes red from the last plane, which is nearer
     red's focus than green's plane is (ARGUED by the lane; not measured). Part 4 is for the planes
     that do not exist.
4. *Why green's weights shifted, and not the colour's own election.* The offset is the same in B1 and
   B2 (51.1 and 52.0 units, MEASURED) and widths differ by 10-20 %, so the shifted weights are the
   right ones wherever green's are, including at depth edges, and they stay independent of the
   colour's own noise. The own election is biased and noisy (Evidence).
5. *Why not borrow samples* (`STREHL_AXIAL_CA`, which reads red of frame k + d into frame k before the
   fold): that needs frames several planes apart registered pairwise (0.53 px rms at five planes on
   the coin, `axial-colour.rs`), a second gather of every frame, and a 1 px split to protect a
   demosaic. Here each frame is gathered once at its own placement and four-shot groups carry measured
   red at every site.
6. *Device fold, data flow* (`strehl-gpu/src/fold.wgsl`, `strehl-gpu/src/lib.rs`):
   1. Before the fold: `D_R`, `D_B` in planes as four coefficients each (`a + b u + c v + e r^2`,
      normalised plane coordinates, as `axial-colour.rs` already fits) from part 2.
      `K = ceil(max D) + 2`. If part 2 says both colours are under its threshold the mechanism is off
      and the fold is today's, byte for byte.
   2. A ring of K weight pyramids (one f32 plane-equivalent per level each) in the work bank. Frame
      j's `level` dispatch writes its weight into slot `j mod K` instead of the per-frame slot it uses
      now.
   3. `accum`, green's four planes: weight from slot `j mod K`, shared `den`, as now. A shifted
      colour's four planes: per element evaluate `D_c` at the element's position, read slots
      `(j - n) mod K` and `(j - n - 1) mod K`, interpolate, add to `num` and `usum` as now and to that
      colour's `den` (the dispatch's `0x100` flag, pointed at `den_R` or `den_B`). Slots not yet
      written count as zero.
   4. After the last frame: one small dispatch sums, per element, the ring slots a colour has not
      read, and one more `accum` per colour adds the last frame's planes with that weight.
   5. Finish with a den per colour (in the fallback arm, then the pooled choice of step 1 for red). Site
      lift and the green pair lift act inside one colour and are unchanged; the hull bounds are per
      plane over all frames and still bound any convex combination.
7. *Order.* The ring needs frames in index order inside an accumulator. The frame source "serves each
   planned index once and in order" (`merge_cmd.rs`, `FrameSource::decode_direct` doc; VERIFIED by
   reading). That the device fold consumes strictly in that order is UNVERIFIED and is the first thing
   to check. If a capture runs from large lens units to small, `D` is negative in fold order: fold
   that stack in reverse order under this switch (the sums are order-free up to rounding, and the
   switch already changes bytes) instead of delaying eight colour planes a frame.
8. *The restoration's alternate-frame halves.* The ring is one (all frames' weights); each frame's
   colour planes go to their own half with that half's `den_c`. This is why a den per colour is
   needed even though, on a complete stack with the end rule, the sum of a colour's weights equals
   green's.
9. *CPU fold* (`strehl-core/src/pyramid.rs` `BandMerge::add_frame*`, `absorb`, `finish`;
   `merge_cmd.rs` `BandWorker`): the canonical reduction chunks are contiguous runs absorbed left to
   right, so each chunk keeps a ring and begins by computing the weights of the `ceil(max D) + 1`
   frames before it (prepare, green pyramid and `level` only; no accumulation).
10. *Dense stacks: a bounded ring.* A dense stack makes D large in planes (step 6 at 56,500: 5.4-7.1
    planes, K 8-9, inside the bound; the same step at closest focus, 9.5 planes, is not). Bound K at
    10: write only every q-th frame's weights into the ring, `q = ceil(D / 8)`, and interpolate along
    the plane axis. The weight curve along that axis is about `W / sqrt(p)` wide (p the exponent, 8:
    40-50 units at closest focus), so samples up to about 10 units apart lose nothing (ARGUED; to be
    shown on the dense stacks by folding them at q = 1 and q = 2).
11. *Option if the device is short of memory:* the ring as log2-encoded u16 (1/256 octave, 0.14 % on
    a weight), green's own weight exact. Halves the ring.
12. *By component (research arm `component`, not the form to ship).* The folded red and blue planes
    are the own bands `C - s_c G` at the same site (both are in hand in a four-shot group and the
    transform is linear, so it can be applied to the level coefficients inside `accum`), shifted by
    the own band's offset; at the finish `C = fused(C - s_c G) + s_c fused(G)`. The green-band light a
    red photosite records then keeps green's weights, which is where it is sharp. On a neutral subject
    this differs little from the whole-channel shift (own band 6 units further out: +57.1 / +54.7
    units for red with s = 0.09). On tonight's scarab crops it gained on one and lost on the other
    against its unshifted control, with the share unsettled (part 5).
13. *Switch and arms.* `STREHL_COLOUR_FOCUS` = `off` (default, bytes identical to today) | `on` (the
    shift with the end rule, for each colour over part 2's threshold) | `noend` (the shift with the
    lane's end rule: the control that must lose where the subject lies before the first plane) |
    `blend` (two candidates and the pooled choice, the fallback arm) | `component` | `placebo`
    (offsets reversed; must lose) | `own` (CPU fold only: each colour's own evidence; exists to
    reproduce the noise finding, not to ship). `STREHL_COLOUR_FOCUS_D` = `r,b` in lens units overrides
    the record (experiments, plants). Refused where the twelve-plane carry is off. `STREHL_AXIAL_CA`
    stays as it is for single-shot stacks and stays refused with pixel-shift assembly. (The earlier
    draft of this item named the blend `on` and the plain shift `fixed`.)
14. *Open in the specification (not settled by the lane).* (a) The end rule on the device: step 3
    states it for the ring; the dispatch that reads the stretched index for the first frames is not
    worked out. (b) For the fallback arm only: the cell of the pooled choice (the prototype used a
    Gaussian cell of 16 px on a full-resolution pyramid; the lane says "per level and per cell of
    about 16 level px" and does not say whether the window is Gaussian or a block, nor whether one
    alpha map serves all four red site planes); whether alpha is computed once from the whole stack or
    per alternate-frame half (per half, the two halves choose differently and the restoration's half
    difference reads the choice as noise); which candidate the lateral refinement of part 3 measures
    (the two candidates' red sit 0.15-0.5 px apart at closest focus); its accumulation count and
    time. (c) The lane's data flow (step 6) and threshold paragraph were written for a shift of both
    colours, with blue "riding along for free when red is on"; under part 2's threshold blue is off
    at every measured position, and this plan follows the threshold.

*Part 2 (CF2). The offset record.*

1. *What is stored.* Per body, lens and converter (`LensType3`), f-number and focus position: red's
   and blue's offsets in lens units, for the whole channels and for the own bands; the field term
   (centre value and r^2 coefficient; tilts are the scene's slope leaking in and are not stored);
   green's B2 through-focus width in lens units; the shares used; source capture and date. A JSON file
   beside `optical-cutoffs.json` in the engine cache (`colour-focus.json`, schema
   `strehl.colour-focus.v1`), seeded in code from the lens table above as `optical-cutoffs.rs` seeds
   its fits. The offset in lens units belongs to the lens; planes are this stack's: `D = d / step`,
   signed by the fold order.
2. *Lookup.* Same body, lens and converter; f-number within a third of a stop of a record (f/8 and
   f/5.6 agree within 2 units at 22,600 and within 1 unit at 56,600); linear in focus position between
   the two nearest records, refused when the nearest is more than 5,000 units away. Tonight's table
   leaves 23,000-56,000 empty: stacks there run with the switch off until one of them has been
   measured.
3. *Threshold (the self-disabling rule).* The mechanism is on for a colour when `|d| > 0.15 W_B2`
   (kept under 0.94). By the lane's text that is red at closest focus only (0.39-0.48); red at
   20,000-23,000 (0.09-0.13) and blue everywhere (0.12-0.15) are off. That sentence predates the
   lane's dense-stack rows. DERIVED by this plan from the lane's numbers: at 56,500 a red offset of
   33-37 units against a B2 width of 103-126 units (128 px blocks) is 0.26-0.36 of the width, so red
   is on there too. The rule leaves blue's B3 at f/5.6 and closest focus (kept 0.82) where it is.
4. *Measurement in the engine*, per stack, during any render, for the record and for later renders:
   - The depth measurement that already runs during the fold (`depth_guide`,
     `STREHL_DEPTH_PASS=fused`) keeps, per frame and per 64-plane-px cell, the energy of green luma's
     finest band. Add the same for red, blue and the two own bands at pyramid levels 0 and 1 of the
     site planes (B2 and B1): ten floats a cell and frame, accumulated on the device and read once.
   - After the fold, per cell and colour, a peak fit of energy against focus position (Gaussian plus
     constant: the energy carries a noise floor that is constant along the stack and does not move the
     peak). Cells accepted as in `analyse_rgb.py`: green's fit valid (peak inside the run by two
     pairs, W 1.5-40 steps, A at least 8 x the fit residual's scatter, an unclipped pair within W/4 of
     the peak), a colour's fit kept under the same rules. Offset = median over cells of the colour's
     peak less green's, in lens units, with the r^2 term fitted robustly. The two green sites are
     measured the same way and must read 0 +/- 0.1 plane, else nothing is stored.
   - Which value a render uses: the capture's stored value if it has one, so later renders equal each
     other; else the record interpolated from other captures. When a capture's own measurement differs
     from what its first render used by more than 0.1 W_B2, the log says so and the stored value takes
     over for later renders.
   - `strehl colour-focus <capture>` runs the measurement alone (calibration from a tilted flat
     target; later the Setup page's job).

*Part 3 (CF3). What must follow the election.*

1. *Lateral-colour refinement* (`merge_cmd.rs` `ca_refine`). Its preview folds every stride-th frame
   with shared weights and measures red and blue against green on the result. Under part 1 the preview
   must take each colour where the full render will: for each stride frame j also decode frames
   `j + round(D_R)` and `j + round(D_B)`, fold green from the stride frames only, and give the partner
   frames' colour planes the stride frame's weight (a ring keyed by true frame index). Without this
   the correction is 0.2-0.5 px off for red at closest focus (MEASURED: at closest focus red read at
   its own focus sits 0.15 px and 32 ppm from the defocused red read at green's focus at f/8, 0.5 px
   and 66 ppm at f/5.6; blue moves under 0.1 px), and it would not absorb the alignment's lag error
   (Risks 1). `colour-components.rs`' preview rule (measure the own band alone) carries over
   unchanged.
2. *Optical restoration* (`optical-restore.rs`). Its reference is two folded frames at green's focus
   per in-focus tile (`observe`, `gather_restoration_references`), from which it fits the cutoff per
   channel and the blend transfer. Red in those frames is defocused: today that makes the reference
   and the fused red equally soft, so the blend transfer is right and the cutoff is read from a
   defocused red (the root's suspicion; not checked, no default render of a closest-focus stack ran in
   the lane). Under part 1 the fused red is sharper than that reference and the blend transfer would
   read above one. The reference for red and blue must be the frames at focus + D_c. Then the model's
   premise (each colour in focus, softened by diffraction, the photosite and the blend) holds for all
   three.
3. *Glint layer* (`glint-layer.rs`). The layer `G = sum w_k x_k / sum w_k` uses one weight per frame
   and place for every folded plane, from green luma's finest-band energy, so glints carry red from
   green's focus too (the cyan cores and red haze on the M1 and coin specks are this defect at small
   scale). The same shift applies: its weights are per 8 px cell, so a ring of them costs nothing; a
   den per colour for the layer.
4. *Highlight fusion and its plan.* Companions replace clipped samples per frame before the fold, so
   the mechanism is untouched, but the fold now reads red from frames j + D, where a red glint is in
   focus and more concentrated than in frame j. The plan must cover those planes (it plans from
   per-plane clipping, which already includes them if any channel's clipping counts; to be checked on
   a ladder capture, acceptance 8).
5. *Unchanged:* site lift, green pair lift, hull, the depth guide, confidence map and placement check
   (all green), and the colour carry's 1 px chroma smoothing (it hides part of the gain on neutral
   detail and none of it on coloured detail).

*Part 4 (CF4). Capture: at close focus the stack must reach red's focus.*

Red of the subject's last in-focus green plane is sharp `d_R` lens units further on (towards the
lens's closest-focus end, larger units). If the stack ends where green's focus leaves the subject,
those planes do not exist and part 1's end rule can only give the last one. When the record says the
mechanism is on, the planner extends the stack by `ceil(d_R / step)` planes at the large-units end:
4-5 planes on a 31-plane closest-focus stack at step 13 (+14 % capture time), and only where the
subject, not the ground, occupies that end. DERIVED from the table; not captured. The extension is a
fixed span in lens units, so its plane count follows the step C2 offers (2 planes at a step of 20 near
56,500, where red's offset is 33-37 units), and its share of the capture time does not depend on the
shutter. Larger units focus closer on this lens, so the added planes lie beyond the subject's nearest
surface. The fusion lane asks for the same extension plus one coherent width for a matched window and
words it as "beyond the far side" (fusion.md 5.9, item 7); the colour-focus lane measured the sign, and
this document follows it.

*Part 5 (CF5). Side findings, and where each belongs.*

1. *Lateral colour by component* (`STREHL_CA_COMPONENTS`, off by default) returned 1.06-1.12 (B1) and
   1.16-1.18 (B2) of red signal amplitude on the two off-axis M1 crops in the emulation and nothing on
   the coin's central crop (MEASURED on the emulation, arm `component0`). Where lateral colour is 2
   px, red's own band and the green-band light in the red channel interfere when placed as one
   channel. It is not an axial effect and not part of F3's `on`. It has no item of its own in this
   plan: it is listed among [the plan's](../2026-12-image-quality-frontier.md) open questions as an
   engine measurement at closest focus, where lateral colour is five times what it is at 22,000 (-825
   against -162 ppm red), and it is a precondition for F3's `component` arm.
2. *The share* in `optics.rs` `ColourComponents` (0.18 red, 0.17 blue; scarab, 2026-11-16) reads about
   0.10 for red on tonight's neutral target and lamp, three ways (the decorrelation plateau 0.09-0.11
   in B2; the own-band offset largest at s about 0.08; the false-colour minimum at s 0.09, 0.53 of
   today's, rising to 0.64 at 0.18 and 1.16 at 0.30). An overstated share moves green's detail into
   red. Before either by-component switch ships: measure the share per lamp with the decorrelation
   plateau (`pairx / (2 pair_G)` on outer tiles of a flat neutral target) and by the false-colour
   minimum, and decide whether it is a camera constant or a lighting property. It is a profile
   constant measured per lamp, so its nearest home is D8 ([finish.md](finish.md): camera colour, the
   chart frame taken under the same lamp).
3. *The audit's in-group B3 signal is a lower bound* by more than tenfold at closest focus (2.5 against
   40-45 DN^2 on M1's plane 15): inside a group Ga and Gb at one site come from different members, and
   member misplacement turns their cross-power near Nyquist negative. The adjacent-plane pair estimator
   is the unbiased one for that band. This belongs to the plan's common acceptance protocol and to
   every item that reads B3 at closest focus (C1, C3, F2); the misplacement itself is item
   [P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly).

*Not proposed by the lane.*

- Each colour's own election: biased and 1.8-2.7 times the B3 noise power (MEASURED on the emulation);
  `pyramid.rs` already records why.
- Restoring red's defocus in the restoration instead of fetching it: the same B2 amplitude costs
  1 / 0.65 = 1.5 times red's noise power, and the planes that hold the signal are in the stack.
- Pooling red's and blue's evidence, shifted, into green's election (three looks at each depth): needs
  look-ahead, that is every plane of D frames held (twelve plane-equivalents a frame against one for
  the ring). Unmeasured; a later research arm once the ring exists.

**Acceptance.** Each with the input that makes it fail.

1. *Offsets first.* Green site against green site reads 0 +/- 0.1 plane and a planted 3-plane
   re-indexing of red reads back within 10 % (part 2's measurement; fails on a stack with fewer than
   about 20 textured cells). Two neutral stacks at one focus position and aperture agree within 0.1 W.
2. *Red detail at the fold* (restoration off, `STREHL_CARRY_RGB=raw`), closest-focus neutral target
   (M1) and the dense f/8 stack: the master's red band power over the frames' red at its own focus,
   divided by the same for green (`master_rgb.py`), rises from 0.75 / 0.68 (B1 / B2, MEASURED on M1) to
   at least 0.93 / 0.90 with `on`; `placebo` falls below `off`. Read also after the default colour
   finish, which is what the owner sees: red amplitude against `off` at least 1.05 in B1 and B2
   (emulation 1.08 to 1.13 on neutral crops). Fooled by: noise in the master (read B1 and B2 only), a
   wrong tile correspondence (the Ga against Gb ratio must stay 1).
3. *False colour, neutral targets only.* On the neutral target the signal amplitude of
   (R / mean - G / mean) in 0.05-0.25 cy/px, from two half-stack renders, falls by at least 20 %
   against `off`; the planted control (red moved 0.5 px) must read at least +4 %; `placebo` must rise.
   Native crops of specks and of an occlusion edge viewed for all arms with one transform. This
   measure is not used on a coloured subject: on eight of nine in-range scarab crops it rose 3 to 8 %
   with the shift, because there it counts real colour detail (MEASURED by the reviewer, not
   independently checked). On a coloured subject the judgement is criterion 7 and the crops by eye.
4. *Registration.* The lateral refinement's fit on the elected preview stays inside its bounds and its
   residual is no worse than `off` + 0.03 px rms; red against green in the final master, per tile, no
   worse than `off` + 0.05 px at the 84th percentile. This is the check on the alignment's lag-D error
   (Risks 1).
5. *Noise.* Red and blue noise power in 0.30-0.50 cy/px from the half-stack difference within 5 % of
   `off` (`own` is expected to fail this at 1.8-2.7 times).
6. *Far focus.* A 20,000-23,000 stack: the switch self-disables and the output is byte-identical.
7. *Coloured subject, and the ends of the stack* (rewritten from the review's cheapest experiment).
   A stack that covers its coloured subject front to back near 56,500 (the green scarab's f/8 product
   stack, 55760..56780 in steps of 20, which is kept: `stack-1796903300319-8919`), six crops, and a dense
   stack of the head with a region that lies before its first plane (the round's `dense-f8`, crops
   (2560, 7680) and (2560, 7936) of the review's table). Arms `off`, `on`, `noend`, `placebo`, scored
   after the default colour finish from two half-stack renders. Required: red band power with `on`
   not below `off` by more than 2 % in B1 or B2 on any tile, in range or not; above `off` in B1 on
   the in-range tiles (emulation x 1.03 to 1.06 in amplitude); `placebo` below `off` on the in-range
   tiles. Must fail: `noend` loses on the tiles whose green focus sits on the first three planes
   (emulation: 11 to 38 % by quadrant). If `on` passes, `blend` leaves the first build. Of the
   round's dense stacks the f/8 one is kept (rig.md lists the folders) and the f/5.6 one is not; it is
   captured again with `rig/fr.py` (`dense dense-f56 56080 56860 6 560 100 0.5`: the green scarab's
   head in steps of 6 units, ISO 100, four-shot groups, f/5.6 and 0.5 s; the commands are in rig.md
   and `rig/seq3.sh`).
8. *Glints and highlights.* On the dense stacks and a ladder capture: clipped red samples per plane at
   j + D against the highlight groups that exist; glint cores' red over green against `off`.
9. *Performance* (rule 51): both passes, device and CPU fold, on a closest-focus stack (triggers
   everywhere) and a far one (self-disables: must cost nothing), against the same build with the
   switch off; desktop interaction unchanged.
10. *The bounded ring.* The dense stacks folded at q = 1 and q = 2 (the lane names the test and no
    threshold; proposed here: red band power in B1 and B2 equal within the half-stack scatter).
11. *Capture extension (part 4).* On a stack shot with and without the extension, red band power of
    the tiles focused in green's last three planes.

**Cost.**

- Memory, the ring: K slots of 4/3 of a plane. At 4752 x 3168 planes a slot is 80 MB. M1 (own band
  4.3 planes at step 13): K 7, 0.56 GB. Coin (6.6 planes at step 8): K 9, 0.72 GB. Plus `den_R`,
  `den_B`: 0.16 GB, 0.32 GB with the halves. Against today's accumulators (`accumulator_floats`:
  2 x 12 + 1 and more plane-equivalents per accumulator) about +10-15 % (DERIVED).
- Memory, the fallback arm's second candidate only: four red numerator pyramids and one den per
  accumulator, 0.4 GB at 4752 x 3168, twice that with the restoration's halves. The form to build
  does not need it.
- Time: `accum` reads two weights instead of one for eight of twelve planes and adds two more dens a
  frame (25 accumulations become 27). ARGUED: a few per cent of the accumulate stage. The lane's
  figure was written for the shift of both colours; for the form to build (red shifted, blue as
  today) it is an upper bound.
- Part 2: ten small reductions a frame on the device, one readback, a few thousand curve fits on the
  CPU (milliseconds). The existing module's separate decode pass (19.3 s on 107 frames) is not needed.
- Part 3, the refinement preview: up to three times the preview's frames when the switch is on.
- Part 4: 4-5 planes on a 31-plane stack, +14 % capture time, at close focus only.
- No engine timing exists for any of it. All UNVERIFIED until built.

**Risks.**

1. *Placement becomes colour registration.* Red now comes from frames D planes from green's. Gathered
   frames four planes apart sat 0.32-0.48 px rms from each other on the scarab (`frame-refine.rs`,
   2026-11-16), nearly all of it one similarity per pair, linear in the plane distance (the
   alignment's magnification step about 8 % short). Linear in lag means red is offset from green by
   one constant similarity, which the lateral refinement absorbs if it measures the elected preview
   (part 3, step 1). The part that is not linear in lag would show as fringing that varies with depth.
   UNVERIFIED on today's alignment; acceptance 4 is the test, `STREHL_REFINE_FRAMES` the fallback.
2. *A wrong offset.* An error of 0.1 W (11 units in B2 at closest focus) costs under 3 % of power; the
   placebo shows what a gross error costs (amplitude 0.54-0.70). Offsets come from a record (part 2); a
   stack far from any record runs with the switch off.
3. *A subject that lies outside the stack's range.* The shift without an end rule lost 12-16 % on one
   scarab crop, 11 to 38 % on the quadrants pinned to the first plane. Guard: the end rule of part 1,
   step 3, with `noend` as its control; C2's span for the capture. The end rule has run on three
   crops, in the emulation. The component form depends on the share (part 5).
4. *A per-stack measurement on a subject whose red and green come from different surfaces* (glints on
   a coloured body) is biased. Guard: a lens record with a per-stack check rather than a per-stack fit
   alone, and the neutral-tile split as the record's quality gate.
5. *Stack ends:* the rule at the first frames is MEASURED by the reviewer in the emulation; the rule
   at the last frames is ARGUED. Part 4 for the planes that do not exist.
6. *Memory on the device:* Cost, and the bounded or u16 ring.
7. *Depth-dependent offsets inside one stack:* the offset moves about 1 unit per 1,000 units of focus
   position, a stack spans a few hundred: ignored.
8. *The fallback arm's blend of two candidates displaced against each other* (0.15-0.5 px at closest
   focus) may soften B3 where alpha is near one half. Not isolated by the lane.
9. *The lens's travel end* (ARGUED by this plan, not by the lane): the extension of part 4 runs
   towards the closest-focus end of the lens, where the travel stops at 63,487. A subject framed
   within `d_R` of that end cannot be extended, and the end rule is all there is.
10. *Little to see on coloured subjects.* After the colour finish the scarab gains 3 to 6 % in B1 and
    nothing in B2 (emulation). The item's case rests on neutral detail at closest focus: specks,
    scratches, pale scales.

**Falsified by.** Acceptance 2 failing on the device fold with the offsets confirmed by acceptance 1
(the emulation's weights are not the engine's: pooled evidence and the ensemble gate could make the
shifted weights wrong where the emulation's were right). Or acceptance 4 failing with refinement and
`STREHL_REFINE_FRAMES` both on (the alignment's lag-D error is not a similarity). Or false colour
rising on real specimens' occlusion edges (the "same series displaced" premise failing where the
lens's blur is colour-dependent in shape, not only in position). Or acceptance 7 failing with `on`
on tiles at the stack's start (the end rule does not carry from the emulation to the engine's own
alignment over three planes), with `blend` failing there too. For the record of part 2: two neutral
stacks at one focus position and aperture disagreeing by more than 0.1 W.

**Depends on / interacts with.**

- **F1, F2.** The section's rule (specification, "Order with F1 and F2"): F1 first, F2 prototyped on
  green, F2 and F3 accepted together, neither a default alone. Part 1 as specified assumes today's
  election: it reuses green's elected weight maps and only changes which frame's map multiplies a
  colour's coefficient. Under F2's depth-read source red's weights are evaluated directly at
  `z_j + D_R(x)` and the ring is not needed; under its energy-read source the ring is used unchanged.
  The offset record (part 2), the stages of part 3 and the capture rule of part 4 carry over. The
  size of the gain does not carry over: the lane's figures rest on a weight curve about `W / sqrt(p)`
  wide (40-50 units), no wider than the red offset at closest focus, and a matched filter's weights
  are as wide as the power curve, so a matched window centred on green already holds part of red's
  sharp planes (F2, item 8: in power about the square root of what the election keeps, DERIVED, not
  measured). F3's acceptance 2 and 7 are run again on the F2 fold, and the fallback arm is kept
  until they pass without it.
- **R1, R2, R3.** Part 3, step 2 is a hard dependency in both directions. Today the restoration reads
  red's cutoff and blend transfer from frames in which red is defocused, so a low fitted red cutoff at
  closest focus may partly be red's defocus (the root's suspicion; not checked). With R1 the cutoff
  comes from the lens state and no longer absorbs it, but the blend transfer is still measured on
  references, and under F3 those must be the frames at focus + D_c or the transfer reads above one.
  Accept R1 to R3 again with F3 on. Red's diffraction cutoff near 0.33 cy/px at f/8 and closest focus
  means red has no B3 to return there at any election.
- **P1.** Part 2's measurement fits a peak to energy against focus position, and the fallback arm's
  pooled choice compares the energies of two folds that draw red from different frames, at p = 16.
  Both assume planes agree in level; the lamp moved them by 1.7 to 1.9 % rms from frame to frame when
  it was unsettled tonight and by 0.1 to 0.3 % otherwise (exposure.md section 1). ARGUED by this plan:
  P1 first, or the fit and the choice carry the lamp's wander as noise.
- **P3.** Red and blue have their own pulls, so their sub-pixel phase walks against green's, and under
  F3 red comes from other frames than green, at other phases. Under Catmull-Rom red's fine-band
  transfer then differs from green's by gather phase as well as by focus, and in the fallback arm a
  sharp choice at the finest level can follow the gather's pattern. ARGUED by this plan, not
  measured: run F3's acceptance with P3 on, or show that red's gain (and the fallback's alpha) does
  not correlate with the pull's phase. The pin test and the kernel are per channel plane, so the
  shifted red needs nothing new from P3.
- **C2 (step and span), C1.** `D = d / step`, so the step sets the ring's size (K, the bound of 10 and
  the decimated ring) and how near red's focus a plane exists at all: with a step coarser than the
  offset there may be no plane close to red's focus and the gain is bounded by the spacing. At C2's
  rule (about 20 units near 56,500, against an offset of 33-37) red's focus is at most half a step, 10
  units, from a plane. Part 4 adds a fixed span in lens units to the plan that C2 sizes and C1 times.
  The planner needs part 2's record to do either.
- **F4, F5.** The lane's premise is that the shifted weights are right wherever green's are,
  "including at depth edges"; its third falsifier is false colour at occlusion edges. Where F4 changes
  which layer is shown, red must follow the same layer decision.
- **D8** ([finish.md](finish.md)). The share (part 5, finding 2).
- **Highlight ladder and the glint layer.** Part 3, steps 3 and 4.

### F4. The front layer at depth edges

The census lane's specification D1 ("Depth edges: the front layer first"), from
[census.md](../../../experiments/frontier-2026-12-10/census.md) sections 4.1 to 4.4, 5 (D1) and 6, with
what the fusion lane measured on two-layer pixels
([fusion.md](../../../experiments/frontier-2026-12-10/fusion.md) sections 3.6, 5.1, 5.2, 5.4, 5.8).

**What the owner will see.** A hair, bristle or leg that stands in front of a busy background is drawn
as one whole line or body. Today it is drawn in pieces, with the tuft or scales behind it showing
through the gaps.

**Mechanism.** Where a pixel holds two sharp layers at two depths, the picture must show the nearer one
wherever it covers, whatever the contrast of the one behind. The fold's weights follow contrast alone,
so the layer with more fine contrast wins the pixel, front or back.

The physics the item rests on (census 4.1; the reversed-projection blurring model of Asada, Fujiwara
and Matsuyama 1998, used by McGuire et al. 2005 and Hasinoff and Kutulakos 2007, cited by the lane
from memory and not re-read). A foreground with matte `M` and colour `F` stands in front of a
background `B`; `D_r` is the blur disc of radius `r`:

```text
foreground in focus:  I_f = M F + (1 - M) (B * D_r)
background in focus:  I_b = B (1 - M * D_r) + (F M) * D_r
```

The frame focused on the foreground is clean where the foreground is, and outside it shows the
background blurred but not occluded. So `P = F M` can be read from the foreground's own frame. That is
all F4 uses. The second line (the veil and the attenuation in the frames focused behind) is F5.

A glint also has two maxima through focus (the surface, and the lamp's image at a virtual depth), but
it adds light and covers nothing. It is not an occlusion and this item must leave it alone.

**Evidence.**

The defect, at 100 % (MEASURED, census 4.3 a). Exhibit
`bfly8-leg-stack-master-planes-72-84-87-x180-y128-s96-gain6-x4view.png`: a hair that is one continuous
sharp line in planes 84 and 87 is two separate pieces in the master, with the tuft behind it (in focus
at plane 72) drawn across the gap.

The count (MEASURED, `census/twolayer.py`, butterfly f/8, three 480 px crops). A pixel is counted
two-layered when its focus curve has two maxima at least six planes apart, the weaker at least a
quarter of the stronger and six times the floor. "Follows" means the master's fine band correlates with
that plane's by more than 0.1 over the other's, in a 9 px window.

| Crop | Two-layered share of lit pixels | Median gap | Back layer is the stronger | Master follows the back / the front / neither |
| --- | --- | --- | --- | --- |
| bfly8-leg (hairs over a dark leg) | 11.3 % | 11 planes | 44 % | 17 % / 30 % / 54 % |
| bfly8-hair (hairs over wing scales) | 24.2 % | 14 planes | 44 % | 20 % / 30 % / 51 % |
| bfly8-tips (hair fringe over the ground) | 14.8 % | 12 planes | 50 % | 12 % / 7 % / 81 % |

So 11 to 24 % of lit pixels in hairy regions hold two sharp layers, and on 17 to 20 % of those the
master follows the layer behind (12 % on the fringe over the ground).

The lane's own caveats, which stand:

- The count has **no validated one-layer control**. The intended control, a one-layer patch, failed as
  a control because the hair fringe is itself many layers deep. The exhibit is what the count rests on.
- **Glints inflate the count** by an unknown share. On the striped scarab the engine's depth map jumps
  39 planes across the lamp's reflection on a smooth elytron.
- On 51 to 81 % of the two-layered pixels the master follows neither plane by the 0.1 margin. The lane
  does not say what the master shows there.

The blur law (MEASURED, census 4.2, `hairprofile.py`, `blurlaw.py`, `edge.py`): the across-hair
profile of one isolated hair over the black ground, every plane, fitted as the sharpest plane's profile
convolved with the line spread of a kernel of radius `r`, gain and offset free; and the razor's
bevel-to-flat step in M1.

| Stack | Aperture, step | Radius per plane | Per focus unit | Scatter | Disc against a Gaussian of the same second moment |
| --- | --- | --- | --- | --- | --- |
| bfly8 | f/8, 8 units | 0.742 px (0.740 below focus, 0.744 above) | 0.093 px | 0.11 px over 16 planes a side | disc residual 0.0084 of the feature, Gaussian 0.0118 (1.40x worse) for r over 4 px |
| bfly56 | f/5.6, 8 units | 1.017 px (1.019 / 1.014) | 0.127 px | 0.10 to 0.13 px | equal (1.00) |
| m1 | 13 units, far focus | 0.57 px (0.572 / 0.525) | 0.044 px | 0.15 to 0.22 px | equal (0.94); radii under 13 px |

The radius is linear in plane distance on both sides of focus and symmetric to 1 %. The two butterfly
stacks are the same hair at two apertures: 1.017 / 0.742 = 1.37 against 8 / 5.6 = 1.43. The hair's
integrated light is constant across the 33 planes. The law depends on magnification (M1's is half the
butterfly's per unit), so it is fitted per stack. The kernel's shape is weakly constrained at these
radii (the disc wins once and ties twice).

The remedy, prototyped (MEASURED on a Python prototype built from unrestored planes, census 4.4,
`layers.py`, `invert_real.py`; not an engine result). Panels master | strongest plane per pixel | front
layer first | front layer over the de-veiled back | matte:

- `bfly8-leg-layered-master-strongest-frontfirst-layered-matte-x180-y128-s96-x4view-gain6.png` (the
  exhibit hair at 4x), with the same five panels at
  `...-x150-y110-s160-x2view-gain6.png` and `...-x40-y40-s400-x1view-gain6.png`;
- `bfly8-leg-twolayer-master-strongest-front-back-map-x130-y130-s180-x2view-gain6.png` (the two-layer
  map).

The front-first and layered panels show the broken hair whole. They are softer than the master
everywhere else because they are built from unrestored planes, and the prototype leaves dark fringes
beside bright background glints where its matte is wrong. It shows the mechanism; it is not a finished
picture.

Where the prototype fails (MEASURED, census 4.4). On the hair-over-wing-scales crop (`bfly8-hair`, split
at plane 66) the run is not valid: the tilted wing's own depths (planes 59 to 67) straddle any single
split, 63 % of the window is labelled front, the far-pixel calibration reads 0.815 in place of 1, and on
the held-out plane the plain back frame (0.170) beats the layered prediction (0.254). Picture:
`bfly8-hair-layered-master-strongest-frontfirst-layered-matte-x40-y40-s400-x1view-gain2.5.jpg`. A split
into two depth groups only describes a scene that has two. The engine version needs front and back per
pixel (specification step 3), which the prototype does not have.

What was looked for and not found (MEASURED, census 4.3 c). A hair alone over the black ground is
neither softened nor haloed: width 1.33 px in the master against 1.32 px in the best single plane per
block (`hairwidth.py`, twelve 8-row blocks, ratio 1.006, quartiles 0.971 to 1.049), peak ratio 1.03,
skirt at 6 to 10 px 0.65 % of the peak against 0.20 %. The razor over the print in M1 shows no veil.
The defect is confined to a front layer over a background with contrast of its own.

The same pixels as the fusion lane sees them (MEASURED on Python prototypes, fusion 3.6, 5.1, 5.4; two
butterfly tiles where hair stands 15 to 19 planes off the surface behind it):

- Where the pooled through-focus energy is at least 1.3 times as wide as the median (26 to 29 % of
  those tiles), a one-layer energy-matched estimate keeps 0.74 to 0.77 of the election's fine detail
  (0.80 in `twolayer_ls.py`'s zones) and a one-layer depth window 0.82 (0.95 to 0.97); by eye the hairs
  there are veiled. Outside the zones 0.98 to 0.99.
- A two-layer least-squares solve keeps **1.04**.
- The two-peak rule marks 4 to 8 % of those tiles (8 to 14 % with its margin).
- So F2 cannot ship without a treatment of these pixels, and the two items share one depth product.

Not measured by either lane: D1 as the engine would run it (mattes estimated in the engine, the tile
pass, the occlusion test); the count on a subject other than one butterfly; the count with glints
excluded; a whole-frame share of candidate tiles; layers closer than about twice the coherent width
(4 to 8 planes); any timing.

**Specification.** Not implemented. Default off, off byte-identical to today.

1. *Candidates, from data the fold already has.* The depth product of F1 carries two peaks per cell:
   pages 0 and 1 as today (strongest peak, its contrast), page 2 the second layer, page 3 its
   contrast, on F1's one definition: a local maximum of the cell's focus curve at least `sep` planes
   from the first, with a valley between, at least a quarter of the first and above the noise gate's
   floor. `sep` is the plane distance at which the calibrated radius reaches 3 px (by this document's
   arithmetic 4.0 planes at 0.742 px a plane, 2.9 at 1.017). A cell is a candidate when it has a
   second layer and no glint flag, or when its first peak differs from a neighbour's two cells away
   by `sep` or more with both cells measured (a depth step with one layer on each side: it nominates
   the tile and writes no second layer). Candidate cells are dilated by one blur radius and grouped
   into tiles of 256 master px. The census lane wrote the first test without the valley and without
   the opening of the cell set; F1 says why the fusion lane's form is the one kept.
2. *Blur law, once per stack.* `r = c |dk|`. Fit `c` on isolated bright single-layer features with a
   dark surround (ridge pixels of the candidate analysis whose 20 px neighbourhood is ground or more
   than 4 times darker): width against plane over at least 8 planes a side, both sides agreeing to
   10 %, median over at least 10 features. Fallback when none qualify: `c` from the aperture and the
   stack's fitted scale drift (UNVERIFIED that the drift determines it; measured values 0.093 px per
   unit at f/8 and 0.127 at f/5.6 at one focus position). Recorded in the render report with its
   scatter.
3. *Per candidate tile, full resolution.* Gather the planes from two below the lowest peak to two above
   the highest. Focus measure per pixel and plane (band 0.8 to 2 px, smoothed 1.5 px, floor removed),
   front and back plane per pixel as `twolayer.py`. Front label: front measure significant and a local
   ridge or area of the front plane. Matte by the colour line between the front colour (on the ridge,
   or the label's eroded core for bodies wider than 5 px) and the defocused background under it (the
   front plane's own neighbourhood outside the label). `P = M F`.
4. *Occlusion test.* A two-peak pixel is an occlusion only if the back layer is attenuated where the
   front covers: in the back plane, the mean over the label of `(I_back - S) / A` must agree with the
   back plane's level beside the label within the noise, and the pixel must not be in the glint mask
   the glint layer already carries. Otherwise the tile is left as the fold made it. This is what
   excludes reflections, which add and do not cover.
5. *Composite.* In the tile, on the fold's linear output and before optical restoration:
   `C = P + (1 - M) B_fold`, feathered into the untouched surround over 8 px. `B_fold` is the fold's
   own output with the front planes excluded from the weights inside the dilated label (a second fold
   of the tile with a plane mask), so the restoration, the noise gate and the colour carry stay the
   fold's. This is the form under the election, which is what can be built today. Under F2 the
   coefficients it covers come, for both layers, from its two-layer solve (step 9).
6. *Where in the engine.* A tile pass between the fold and the optical restoration, the same shape of
   work as the tile-wise rebuild of refused highlight groups (UNVERIFIED that the code path can be
   shared). The two-peak pages are written where the depth map is written (`STREHL_DEPTH_MAP`). To
   avoid decoding frames twice, candidates can be found in the alignment pre-pass and the fold's frame
   loop can keep u16 CFA crops of the candidate tiles for the needed planes (10 % of the frame x 30
   planes x 2 bytes is about 360 MB). Whether that respects "never materialise an aligned-frame
   volume" is for the owner of that rule to say: the crops are unaligned storage and are gathered at
   the consumer, but they are a partial volume.
7. *Switches.* `STREHL_DEPTH_EDGE=off|front|layered` (off by default; `front` is this item, `layered`
   is this item plus F5). `STREHL_DEPTH_EDGE_MAP=<path>` writes the candidate tiles, the front and
   back planes, the matte and the occlusion test's verdict. `STREHL_DEPTH_EDGE_SEP` and
   `STREHL_DEPTH_EDGE_RADIUS` (override `c`) for experiments.
8. *Arms* (the lane gives the switch; the arms are this document's arrangement of it). A0 off, the
   reference. A1 `front`. A2 `front` with the occlusion test disabled: must fail the reflection
   criterion below, or the test is not what excludes glints. A3 `front` with `STREHL_DEPTH_EDGE_RADIUS`
   forced to 0.6 and 1.5 times the fitted `c`: shows how much the labels depend on the law. A4
   `layered` (F5).
9. *With F1 and F2.* The depth product of F1 and this item's two-peak pages are one product, built
   once. From it this item takes: the second layer and its contrast per cell (pages 2 and 3); which
   of the two layers is nearer the lens (F1, item 7: the manifest's lens positions and the lens
   profile's sign; in bfly8 the plane index rises toward the lens, the hairs at planes 84 and 87 and
   the tuft behind them at 72); the glint flag, so that step 4 refuses reflections; and a line in the
   render report beside this item's own blur law `c`. The product is per 8 px cell; the labels and
   the matte of step 3 are per pixel and come from this item's tile pass, with the product nominating
   the tiles.

   The composite depends on the fold. *Under the election* (today, and whenever F2 is off): step 5 as
   written, the back layer from a second election of the tile with a plane mask. *Under F2*: on the
   coefficients F2 covers (after the review, the lifted planes above 0.25 cycles/px in its first stage,
   and `LL` levels 0 and 1 only where its noise-limit gate admits them) the matched filter's two-layer
   solve supplies the two per-layer estimates, each at its own focus and with a known variance, and this
   item's matte composes them, `S_near + (1 - M) S_far`; where this item is off or has no matte the fold
   delivers `S1 + S2` (fusion.md 5.1). F2 leaves everything else to the election, so the second fold of
   the tile still runs for the rest (this document's reading: neither lane says so). The fusion lane's
   reasons for the swap: without a two-layer estimate each layer comes from single frames, with the
   election's noise; without the matte the far layer is drawn through a thick near one. The acceptance
   below decides whether the solve replaces the second election on the fine levels.

**Acceptance.** Controls first.

- *Flat control*: on the PLA print (x < 4400 of M1) fewer than 0.1 % of tiles are candidates.
- *Must-fail inputs*: the same stack with the front planes removed from the capture list must leave
  the pass with nothing to do there (no label). A stack with a reflection on a smooth surface (the
  striped scarab's elytron, (4250, 4400)) must come out bit-identical in that tile.
- *Planted occlusion through the engine*: the scene of `census/synth.py` written as a synthetic stack
  (frames from the pupil-sampled model at the measured blur law, the engine's own noise model).
  Accept: the planted hairs' continuity (next line) at 1.00, and no change outside one radius of the
  plant (bit-identical tiles).
- *Continuity on the RAWs*: along the exhibit hair's line (taken from plane 86), the share of its
  length on which the master's fine band correlates above 0.6 with the front plane. Today the hair is
  broken; accept 0.9 or more.
- *The count*: two-layered pixels on which the master follows the back, from 17 to 20 % to 5 % or less
  on the three butterfly crops, counted again with F1's one definition (the 17 to 20 % used the
  lane's earlier rule: six planes, a quarter, six times the floor) and with the glint-excluded count
  stated.
- *Eye*: native crops, off and on, one transform, at the exhibit and at ten nominated depth-step
  tiles.
- *With F2 on: the acceptance that decides the composite* (this document's arrangement of the two
  lanes' criteria). On this item's three butterfly crops, the fusion lane's two butterfly tiles and
  the green scarab's leg-over-body crops, three arms: F2 with its two-layer solve and this item's
  matte; F2 with one layer and this item's second election of the tile; F2 with this item off.
  Required of the first arm: fine detail (levels 0 and 1, rms) inside the two-layer zones at least
  0.97 of today's with the energy-read weights and at least 1.0 with the depth product (fusion 5.6,
  criterion 3); continuity and the count as above; no far layer drawn through the leg on the
  leg-over-body crops, against the frame focused on the leg (fusion 5.8, 4); and noise at matched MTF
  inside the zones no higher than the second arm's. The last is the fusion lane's score, which cannot
  see a repeatable error (the review, claim 1): it counts only together with the other three and
  with the planted occlusion above scored against its truth. If it meets all four, the solve replaces
  the second election on the coefficients F2 covers. If not, the tile pass keeps the second election
  on every level under F2 as well.
- GPU fold and CPU fold. Rule 51 timings before any default.

**Cost.** Proportional to the candidate area: 11 to 24 % of lit pixels in the hairiest crops, a few
per cent of a whole frame (not measured for a frame). The kept CFA crops are about 360 MB by the
estimate in step 6. Zero when off. Rule 51 timings are owed before any default. Under F2 the fusion
lane puts the second layer's sums in the two-layer tiles at under 0.3 GB (DERIVED from its layout, not
measured).

**Risks.**

- A cut-out look if the matte is hard. The feather and sub-pixel coverage matter more than anything
  else. The prototype's mattes are crude, and its dark fringes beside bright background glints are
  matte errors.
- The prototype's split into two depth groups fails on a tilted surface under hairs (the wing-scales
  crop). The per-pixel front and back of step 3 is untested.
- Glints misread as occluders. Guard: step 4.
- Semi-transparent subjects (wing membranes, displaced scales), for which "covers" is false. The pass
  must refuse when the occlusion test fails.
- A front layer dimmer than the noise gate allows is not found at all.
- The planted control ran in Python with a stand-in pyramid, not through the engine's fold.

**Falsified by.** With mattes estimated by the engine, the planted hairs are not continuous or the
surround changes. On a second subject the owner prefers the off picture at the nominated tiles. The
occlusion test cannot separate the striped scarab's reflection from an occluder. From the fusion lane
(fusion 5.8, 3): two-layer and wide zones cover more than about a fifth of typical subjects and the
depth product cannot resolve them (layers 2 to 6 planes apart); count the zones on the four standing
stacks before building.

**Depends on / interacts with.**

- **F1** (the depth product): a second depth where two layers overlap, with which layer is in front.
  A glint focused off the surface is the same two-peak case as a hair over a wing and reaches this
  item through the same pages; the glint flag is what tells them apart.
- **F2** (matched-filter fusion): a matched filter averages over a window in depth, so on a two-layer
  pixel a one-layer estimate veils the hair (0.74 to 0.82 of the election's detail). F2 hands such
  pixels to its two-layer solve or back to the election, and its sum `S1 + S2` is wrong where the near
  layer covers: this item's matte is the cure (fusion 5.8, 4, to be tested on the leg-over-body crops
  of the green scarab against the frame focused on the leg). The two are accepted together on the
  hair tiles (step 9 and the acceptance).
- **F3**: where this item changes which layer is shown, red and blue follow the same layer decision,
  each at its own offset from that layer's depth.
- **F5**: uses this item's tiles, labels, matte and blur law.
- **D1 and D2 of [the finish](finish.md)**: the ground key keeps a neighbourhood round fine hair tips, a
  moat of unkeyed ground about 10 px wide that shows once the shadows are lifted (census 3.7, R4). Hair
  tips over the ground are also where 81 % of two-layered pixels follow neither plane. A lift of the
  darks by hand shows both; the coverage-aware key and this item's matte describe the same edge and
  should not disagree about it.
- **P3** (the gather): the tile pass gathers planes again and its focus measure works in the 0.8 to
  2 px band, where the gather's transfer depends on phase. The tile pass must use the fold's kernel
  and prefilter (this document's note; neither lane states it).
- **R1 to R3**: the composite is made before optical restoration, so the restoration sees one linear
  picture; the tiles are built from the fold's own output for that reason.

### F5. The veil behind a defocused foreground

The census lane's specification D2 ("Depth edges: remove the veil from the layer behind"), from
[census.md](../../../experiments/frontier-2026-12-10/census.md) sections 4.1, 4.3 b and d, 4.4, 5 (D2) and
6, against the veil lane's counter-evidence in
[veil.md](../../../experiments/frontier-2026-12-10/veil.md) section 1.6 and "Not to build".

Priority: after F4, and only if F4's acceptance run leaves a veil that can be seen at the nominated
tiles. On the evidence so far it is a few per cent of local level beside hairs, measured on one crop,
and one lane advises against building it.

**What the owner will see.** Slightly more contrast in the surface just beside a hair or leg that
stands in front of it. Nothing elsewhere. This is the smaller of the two depth-edge effects and comes
after F4.

**Mechanism.** No frame shows the background near a foreground as it is. In the frame focused on the
background the foreground is a blur disc:

```text
I_b = B (1 - M * D_r) + (F M) * D_r          attenuation A = 1 - M * D_r,   veil S = (F M) * D_r
```

The background there carries the foreground's light spread over the disc (`S`) and loses the share of
the pupil the foreground blocks (`A`). For a hair of width `w` the veil at the centre of its blur is
about `2 w / (pi r)` of the hair's level; for a straight edge it is half the foreground's level at the
edge and reaches one radius out. With `P = F M`, `M` and `r` known from F4, the back layer is
`B = (I - S) / A`.

What cannot be recovered is where `A` is small: a slit between two foreground bodies narrower than the
blur (`A` about `2 g / (pi r)` for a slit of width `g`), where the division multiplies the noise by
`1 / A` and any matte error by more. A straight edge never takes `A` below one half; a lone hair never
below `1 - 2 w / (pi r)`. A deeper stack does not help: the limit is the aperture's width, not the
number of planes.

**Evidence.**

Its size on a real stack (MEASURED through the model, census 4.3 b, `invert_real.py`, hair-over-leg
crop, 400 px window, one crop of one stack). Within one blur radius (6.7 px) of the hairs the single
frames focused on the leg carry a veil of 5.8 % of the hairs' excess over the leg on average and 15 %
at the 90th percentile; that is 12 % of the leg's own level. The pupil share `A` there is 0.91 at the
median and 0.74 at the 5th percentile. **The master keeps half**: over those 45 523 pixels it sits at
0.941 of the single frame's level, the de-veiled estimate at 0.895; far from any hair (35 198 px)
master and frame agree to 0.994, which calibrates the comparison. "Half" is DERIVED from the model's
estimate; the held-out frame below is what supports the model.

Why the fold keeps part of it (census 4.3 d). The veil is smooth, so it lives in the bands at the scale
of the blur radius. The fine bands that pick the background plane do not carry it, the coarse bands are
the same in every frame, and the bands in between take it from whichever plane wins there.

The model inverts: a planted occlusion (MEASURED in Python, census 4.4, `layers.py`, `synth.py`; the
pyramid row is a stand-in and not the engine). A real single-depth texture as background; three opaque
hairs (1.5, 3, 6 px) and a textured slab with a straight edge and a 6 px slit, 12 planes nearer; radius
1 px per plane; frames from the pupil-sampled model plus an in-focus point spread and noise. Error
against the true all-in-focus picture over the background within one radius of the foreground, in
units of the edge contrast:

| Arm | Veil (mean error) | rms error | In the slit: veil / rms |
| --- | --- | --- | --- |
| before: the background-focused frame | +0.157 | 0.310 | +0.412 / 1.219 |
| seven-band soft-power pyramid of the frames (stand-in) | +0.054 | 0.224 | -0.037 / 0.739 |
| inversion, true layers, true law | +0.0004 | 0.030 | -0.004 / 0.080 |
| inversion, layers estimated from the frames | +0.014 | 0.105 | -0.235 / 0.510 |
| true layers, radius x0.6 | +0.049 | 0.201 | +0.190 / 0.907 |
| true layers, radius x0.8 | +0.019 | 0.110 | +0.091 / 0.552 |
| true layers, radius x1.25 | -0.009 | 0.127 | -0.135 / 0.885 |
| true layers, radius x1.5 | -0.010 | 0.219 | -0.315 / 1.825 |
| true layers, Gaussian of the same second moment | +0.023 | 0.080 | +0.068 / 0.404 |
| true layers, ring (rim-weighted) kernel | -0.047 | 0.226 | -0.347 / 2.004 |

- With true layers and the true law the inversion reaches the noise: rms 0.030 is the noise, 0.011,
  times `1 / A`.
- A wrong law fails visibly: 20 % off in radius is 3.7 to 4.2 times the error, 50 % off is as bad as
  the plain pyramid, a wrong kernel shape 2.7 to 7.5 times.
- **The matte is the weak part**: with layers estimated from the frames the error is 3.5 times the
  oracle's, still half the pyramid's.
- The stand-in pyramid keeps a third of the mean veil (0.054 of 0.157) and 72 % of the rms error.
- In the slit the pupil share is 0.31 at the median and 0.19 at the least; the oracle still recovers
  it, the estimated layers do not (0.51).
- Pictures: `synth-c1-gap12-truth-before-pyramid-oracle-estimated-wrong1p5-s360.jpg` and
  `synth-c1-gap12-error-x4-before-pyramid-oracle-estimated-wrong1p5-s360.jpg`.

The wrong-law control on real data (MEASURED, census 4.4). Hair-over-leg crop, radius 0.74 px per plane
taken from a different crop of the same stack. A frame between the two depth groups, used nowhere in
the estimate, predicted as `S_k + A_k (B * D)`:

| Held-out plane 78, whole 400 px window | rms error / rms of the frame |
| --- | --- |
| layered model, radius x0.5 | 0.321 |
| radius x0.75 | 0.252 |
| **calibrated radius** | **0.221** |
| radius x1.33 | 0.255 |
| radius x2 | 0.365 |
| no foreground model (the back frame blurred) | 0.263 |

The calibrated radius is the minimum, by 12 to 13 % against a 25 to 33 % error in radius. On the 160 px
window around the exhibit: 0.258 at the calibrated radius, 0.275 and 0.280 beside it, 0.406 with no
foreground model; plane 79 the same. Pictures (back frame | de-veiled | difference x4):
`bfly8-leg-layered-backframe-before-after-veil-x180-y128-s96-x4view-gain6.png`, and the same at
`...-x150-y110-s160-x2view-gain6.png` and `...-x40-y40-s400-x1view-gain6.png`.

The veil lane's counter-evidence, side by side. The two lanes looked at the same physics at two scales
and with two kinds of evidence.

| | Census lane | Veil lane |
| --- | --- | --- |
| Case | hairs over a leg (median gap 11 planes in that crop), blur radius 6.7 px | a step or overhang (a leg over the body, the limb); a 2 mm step gives a band of 92 um, 29 px, at about 1.2x with NA 0.046 |
| Size in a single frame | 5.8 % of the hairs' excess on average, 15 % at the 90th percentile, 12 % of the leg's level (MEASURED through the model, one crop) | not measured for an occluder; the veil of glints focused elsewhere was 0 to 2.4 % of the body (model median) against noise of 0.5 to 2.8 % (the earlier GS4 measurement) |
| What the fold keeps | about half (0.941 against a de-veiled 0.895; DERIVED from the model's estimate); a stand-in pyramid keeps a third of a planted veil (MEASURED in Python) | none of the pedestal: it is smooth over the band, so it lives in bands coarser than the band, and the fold takes those near an edge from the frame where the edge is sharp (ARGUED from the fold's design) |
| At silhouettes | a lone hair over the ground is not haloed (MEASURED) | the audit measured no added halo at silhouettes under the default |
| Verdict | specify it, after D1, as modest | not to build: "acts on bands of about 29 px per 2 mm of overlap; the fold already takes the coarse bands there from the sharp-edge frame" |

Where they agree: this is the smaller effect. Nothing here is a veil over the body as a whole ([the
plan's](../2026-12-image-quality-frontier.md) list of refuted hypotheses), nothing shows at a silhouette
over the ground, and the dimming of fine detail by the blocked share of the cone is in every frame.
Where they differ: the veil lane argues that the fold removes the pedestal because it is coarse; the
census lane's numbers say that beside hairs, where the blur radius is a few pixels and the pedestal sits
in the middle bands, the fold keeps about half. The veil lane's case was not sized on a real overlap
("not sized on tonight's head and neck subject, which has more overlap; the fusion lane owns depth
edges"), and the census lane's "half" rests on one crop and on its own model. So the disagreement is
about a few per cent of local level in a band a few pixels wide, and neither side has an engine
measurement.

Not measured: the item through the engine; a second crop or a second stack; a subject with larger
depth gaps or a wider aperture, where the lane expects the gain to grow; whether the remaining veil is
visible at 100 % once F4 has made the hairs whole.

**Specification.** Not implemented. Default off; runs only inside F4's tile pass.

1. *Data flow.* For the back planes that the second fold of the tile uses: bin the front label by
   front plane (every 2 planes). Per back plane `k`, `S_k` and `A_k` are sums over the bins of `P_bin`
   and `M_bin` convolved with the disc of radius `c |k - bin|`. Hand the fold
   `(I_k - S_k) / max(A_k, 0.3)` in place of `I_k`, and scale that frame's noise variance by
   `1 / A_k^2` so the noise gate and the weights see the amplified noise. Where `A_k < 0.3` the frame
   is used unchanged and the pixel is reported as unrecoverable in the map. (The lane writes both the
   clamp at 0.3 and the bypass under 0.3; with the bypass the clamp never acts.)
2. *Where it runs.* A second pass on candidate tiles, not per frame before the fold. Per frame before
   the fold would need the layers before the fold exists, touches every frame, and puts a serial stage
   on the fold's critical path. The second pass costs only where there is an edge and leaves every
   other pixel bit-identical. It still corrects frames of the tile and not the master, because the
   veil differs per frame and the master's mixture of them is not known in closed form.
3. *Blur law.* F4's step 2. In addition each tile checks itself: a plane between the two groups, left
   out of the estimate, is predicted from the layers at radius `c` x {0.75, 1, 1.33}. If the minimum is
   not at 1 the tile is refused and reported. This is the held-out control above, used as a run-time
   gate.
4. *Switch.* `STREHL_DEPTH_EDGE=layered` (F4 plus this item). `STREHL_DEPTH_EDGE_MAP` also writes the
   unrecoverable pixels and the refused tiles.
5. *Under F2.* The fusion lane specifies no de-veiling, and neither lane has worked out the
   combination. What the two specifications imply (ARGUED by this document, not prototyped): where
   the back layer's coefficients come from F2's two-layer solve (F4, step 9), the corrected frames
   `(I_k - S_k) / A_k` enter that solve's sums for the far layer in the tile, each with its variance
   scaled by `1 / A_k^2`. Not to be built before F4 has been accepted under F2 and the stop under
   "Falsified by" has been checked there.

**Acceptance.**

- *Planted occlusion through the engine*: the veil (mean error within one radius of the plant, in
  units of the edge contrast) from 0.054, or whatever the engine's fold reads there, to 0.02 or less;
  rms to 0.11 or less (the prototype's 0.105 with estimated layers; 0.030 is the oracle's bound). With
  the radius forced to x0.6 and x1.5 the rms must be at least twice the calibrated one, or the test is
  not measuring the law.
- *Edge-profile veil on RAWs*: hair-over-leg crop, the master's level within one radius of the hairs
  against the single back frame's, normalised by the same ratio far from hairs. Today 0.941 (the
  de-veiled estimate is 0.895); accept 0.905 or less with the far ratio unchanged (0.994 +- 0.005).
- *Held-out frame*: minimum at the calibrated radius on every accepted tile.
- *Noise*: rms of the fine band in the corrected zone no more than `1 / median(A)` times the
  uncorrected one (1.1x at `A` = 0.91).
- GPU fold and CPU fold. Rule 51 timings before any default.

**Cost.** One disc convolution per front bin and back plane per tile (about 10 bins x 10 planes on a
256 px tile), all on the device; negligible beside the gather (the lane's estimate, not measured). Zero
when off.

**Risks.**

- A matte error becomes a dark or bright fringe; the prototype shows it beside background glints.
- The division amplifies noise where `A` is small.
- A wrong radius over- or under-subtracts; hence the gate.
- The gain on the subjects measured is modest: half of a 6 % veil. It grows with the radius, that is
  with depth gaps and wider apertures.
- Not recoverable at all: slits narrower than the blur between two front bodies (`A` down to 0.19 in
  the control, recovered only with a perfect matte); backgrounds behind dense hair where `A` stays
  under 0.3; anything behind an opaque body in the centre view. A smaller aperture narrows all of these
  and costs diffraction; more planes do not.

**Falsified by.** The engine-run planted occlusion does not reach the prototype's numbers with
estimated layers. Accepted tiles on a second subject show fringes at 100 %. The held-out gate refuses
most tiles: then the law or the registration at defocus is not good enough, and that is the thing to
fix first. This document adds the veil lane's reading as a stop: if with F4 on the edge-profile ratio
already sits at 0.905 or less, or no veil is visible beside the hairs at 100 %, the fold has removed it
and the item is not built.

**Depends on / interacts with.**

- **F4**: everything it uses (tiles, front label, matte, blur law, the occlusion test).
- **F1** (the depth product): the same second depth. A glint focused off the surface is a two-peak
  cell like a hair over a wing, but it adds light and blocks none of the pupil, so it has no `A` to
  divide by; the glint flag keeps this item off it.
- **F2** (matched-filter fusion): a matched sum over more planes near the back layer's focus takes in
  frames at more distances from the front layer, each with its own veil. Whether that leaves more or
  less of it than the election does is not measured (step 5).
- **D1 and D2 of [the finish](finish.md)**: lifting the body's darks by hand is what would make a veil
  beside hairs over dark cuticle visible; the ground key's moat round fine hair tips is the same
  neighbourhood seen from the ground side.
- **P3** (the gather): the corrected frames are gathered with the fold's kernel; the disc convolutions
  act on gathered tiles.
