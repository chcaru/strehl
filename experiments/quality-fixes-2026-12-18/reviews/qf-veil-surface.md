# Review of qf-veil-surface (quality fixes of 2026-12-18): step 0 of the veil route

> **Note added with the round's records (lane `qf-records`, 2026-12-19).** The two diagnostic-dump options
> this review added to the veil prototype's `crates/strehl-core/src/pyramid-depth-step.rs` are **not in
> the product**: only the records were taken. They are kept as
> [qf-veil-surface/dump-options.patch](qf-veil-surface/dump-options.patch)
> (`git diff bd91a8fc3 cf46989d0 -- crates`). It applies after the prototype,
> [../qf-veil/prototype.patch](../qf-veil/prototype.patch), on `f145d884d`; the two together give the
> code of `impl/qf-veil-surface` (VERIFIED on a scratch index).

Independent review of lane `qf-veil-surface` ([../qf-veil-surface.md](../qf-veil-surface.md), head `e10fea63a`), on
branch `impl/qf-review-veil-surface`. Evidence under [qf-veil-surface/](qf-veil-surface/): `scripts/`, `results/`,
`crops/` with [captions.txt](qf-veil-surface/crops/captions.txt). Labels: MEASURED, VERIFIED, DERIVED, ARGUED,
UNVERIFIED. Research only: nothing here is product code. No timings.

## Verdicts

| Attack | Lane's claim | Verdict | In one line |
| --- | --- | --- | --- |
| 1 The measure | Fails today, reads a planted veil, passes placebo and the eye's own frame | **confirmed, lowered** | Reproduced to the third decimal. It is a pointwise level test whose reference is built from nearly the same frames as the composite, so it is close to circular; it passes a plain darkening too. Texture is fine; but the composite stops at the matte's end, 96 px in, where today's veil is still +12 to +17 % |
| 2 No voids | No voids, hairs kept, ground unchanged | **refuted** | On the close-up's whole frame the composite acts in 59 regions: 6 on the eye (the target), 53 wrong (23 dark smudges in defocused foreground; 25 at glint scales, black voids in 11 of them; 2 one-sided seta glow; 3 other). The lane's rectangles missed them. On the weevil it acts almost nowhere because its near layer equals today there |
| 3 The surface | Passes points; coherent | **corrected** | The surface equals the fold's own weight-mean depth to 1-3 frames at every point read, the review's adversarial ones included; it jumps to bokeh on 0.4 % of the weevil's surface, not "almost everywhere", but so does a raw argmax (0.3 %). Aggregation cuts the close-up's wrong actions about 3x against a raw-argmax surface; it does not remove them |
| 4 Hairs and setae | 0.99 to 1.01; one faint seta-glow change | **lowered** | Hair contrast is safe by construction (levels 0-1 are today's). Ridge of the bright strands on the eye's own margin falls to 0.93 and 0.97; the seta-glow change is a seta never in focus (depth = the last frame) losing its glow on one side |
| 5 More pictures | Wanted before building | **done: no support** | Sunset moth and harlequin beetle, recipe unchanged, run once: neither shows a veil at its near-over-far steps and the composite does not act there; on the moth it acts on 89 wing regions with 75 void components and black shadows by bright scales; on the harlequin 34 faint regions, no voids |
| 6 What the pair hides | Member-1, luminance, ratio after restoration | **lowered** | The band is coloured by the bright side (b/g 1.10 against the eye's 1.30), so a real per-channel build would differ from the pair, probably for the better; restoration and four-shot effects UNVERIFIED |
| 7 Engine design | Two passes, about 8 days | **refuted as sized** | The "existing evidence pass before the fold" does not exist on the default path; pass 2 needs the matte before the fold, so the design needs a new full read of every file or per-depth-bin sums on the device. 7-10 days does not cover it, and the recipe fails its harm audit first |

**Fund the build: no.** What would change it is at the end.

## Method, and what differs from the lane

- **Build.** The lane's executable was made at `bd91a8fc3`, whose `crates` equal `e10fea63a`'s (VERIFIED with
  `git diff --stat bd91a8fc3 e10fea63a -- crates`, empty). I needed a whole-frame dump, which the lane's dump cannot
  write in 25 GB (level 0 of every frame). So I added two options to the diagnostic dump only
  (`pyramid-depth-step.rs`): a fifth number in a rectangle, the finest level written (`x,y,w,h,1`), and
  `STREHL_DEPTH_STEP_DUMP_NAMES` (here `l,w,ev`). Defaults unchanged; nothing in the fold reads them.
  `cargo build --locked --release -p strehl-cli --bin strehl`, lean environment, NASM on `PATH`: exit 0,
  "Compiling strehl-core". `cargo test --locked -p strehl-core --lib depth_step`: exit 0, 7 passed, 1 ignored.
  `rustfmt --edition 2024 --check` on the file: exit 0 (`cargo fmt -p strehl-core -- --check` reports 81 diffs in
  other files of the crate, none in this one; not mine).
- **Every master is byte-identical to the lane's** (VERIFIED, [results/renders.txt](qf-veil-surface/results/renders.txt)):
  close-up `090726b8`, weevil `20e5e81d`, scarab `14b1de53`. So the dumps are the same fold.
- **The lane's own scripts, unchanged, on the lane's rectangles** reproduce its numbers to the third decimal (T 9.0,
  near-layer share 0.0866, composite lift +0.026 / +0.035 / +0.043 / +0.066 / +0.069 / +0.082;
  [results/cu-r0-measure-rerun.json](qf-veil-surface/results/cu-r0-measure-rerun.json)). VERIFIED.
- **The whole frame.** [`wsurf.py`](qf-veil-surface/scripts/wsurf.py) runs the same recipe (every constant the
  lane's) tiled over the whole frame at level 1 and coarser. Three forced differences, all stated in the script: the
  median's range image is today's level-1 Gaussian, not the 2 x 2 mean of level 0; T is measured over the whole frame
  (close-up 8.5 against the lane's 9.0; weevil 24.0 = 24.0; scarab 17.0 = 17.0); the change is computed exactly but
  at level 1 (levels 0 and 1 of the composite are today's, so the level-0 change is EXPAND of it). Fidelity check:
  on the lane's close-up points the whole-frame surface reads within 1 frame of the lane's (cu-E1 36.8 = 36.8, cu-E2
  48.1 against 48.8, cu-E3 45.7 = 45.7).
- **The audit** ([`audit.py`](qf-veil-surface/scripts/audit.py)): "changed" is more than 3 % of today's level-1
  luminance and more than 0.2 % of the frame's 99.9th percentile (the dump's luma is in raw units, where the lane's
  0.002 absolute is nothing). Regions are 8-connected components on the level-1 grid (4 x 4 master px). Each was
  looked at as a native crop pair, today against the composite carried as a luminance ratio from level 1 (the lane's
  own pair method); ranks past what I looked at are classed by the cluster they sit in, and say so.
- **The one experiment** (stated before running): the same recipe with the coherent surface replaced by a raw
  per-pixel argmax of the level-1 evidence (`SURF=argmax`); everything else unchanged. It asks whether coherence or
  the rules keep the composite safe. One variant, one run per subject, nothing tuned.

## 1. The measure

**Rerun** (MEASURED, [results/cu-r0-measure-rerun.json](qf-veil-surface/results/cu-r0-measure-rerun.json)): placebo
0; planted veil read exactly; today +0.21 to +0.62; the eye's frame 48 +0.03 to +0.09; the composite +0.03 to +0.08.
Same as the lane.

**How it can be fooled.** It is the median over 75 rows of a pointwise difference from a reference, so any arm with
the reference's level near the edge passes. Two planted controls
([`texture.py`](qf-veil-surface/scripts/texture.py), [results/cu-texture.json](qf-veil-surface/results/cu-texture.json)):

| Arm | Lift at 80 / 48 / 24 / 16 px | Level over the reference, zones 8-24 / 24-48 / 48-80 px | Band-pass rms over the reference (sigma 0.5-1 / 1-2 / 2-4 plane px), zone 24-48 | Correlation with the reference's band-pass, zone 24-48 |
| --- | --- | --- | --- | --- |
| today | +0.21 / +0.30 / +0.50 / +0.62 | 1.48 / 1.32 / 1.21 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| composite | +0.03 / +0.04 / +0.07 / +0.08 | 1.07 / 1.05 / 1.04 | 1.00 / 1.00 / 1.01 | 1.00 / 1.00 / 1.00 |
| RATIO: today x (ref low-pass / today low-pass), a plain darkening | +0.02 / +0.02 / +0.04 / +0.08 | 1.04 / 1.01 / 1.00 | 0.80 / 0.81 / 0.85 | 1.00 / 1.00 / 1.00 |
| FLAT: the zone replaced by the reference's low-pass | +0.14 / +0.10 / +0.25 / +0.34 | 1.19 / 1.04 / 0.99 | 0.37 / 0.27 / 0.48 | -0.07 / 0.42 / 0.78 |
| the eye's own frame 48 | +0.05 / +0.04 / +0.09 / +0.07 | 1.08 / 1.04 / 1.01 | 0.69 / 0.73 / 0.86 | 0.77 / 0.90 / 0.97 |

So the measure passes a plain darkening (RATIO) as well as the composite; a flat fill fails it only partly. The
texture readings separate them: the composite keeps the eye's texture (rms 1.00-1.01, correlation 1.00 at 24-80 px;
at 8-24 px rms 1.12 / 1.10 / 1.21 and correlation 0.90 / 0.93 / 0.88, against today's 1.11 / 1.05 / 1.05 and
0.91 / 0.94 / 0.91: a little more mid-scale structure right at the edge). That is by construction: the
composite keeps today's levels 0 and 1, which already carry the eye's texture. **Texture: confirmed.**

**But the reference is nearly the composite.** The reference is the fold from the eye's frames 40-55 chosen by
evidence; the composite's coarse levels are the fold from frames within T (9) of the eye's depth (37-49 at the
margin). Inside the matte the two are the same construction, so the measure there checks the matte's extent more than
the method. It reads only 16-80 px. **Further in, the composite stops** ([`deep_profile.py`](qf-veil-surface/scripts/deep_profile.py),
[results/cu-deep-profile.json](qf-veil-surface/results/cu-deep-profile.json), MEASURED; level over the reference
after a 9-px running mean, median over the 75 rows):

| Master px into the eye | 8 | 24 | 48 | 72 | 88 | 96 | 104 | 112 | 128 | 160 | 200 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| today | 1.38 | 1.42 | 1.27 | 1.26 | 1.18 | 1.19 | 1.19 | 1.18 | 1.15 | 1.08 | 1.07 |
| composite | 1.13 | 1.06 | 1.04 | 1.03 | 1.03 | 1.05 | 1.12 | 1.16 | 1.15 | 1.08 | 1.07 |
| matte alpha | 0.86 | 1.00 | 1.00 | 1.00 | 1.00 | 0.96 | 0.44 | 0.02 | 0 | 0 | 0 |

Today's veil is a smooth ramp out to about 200 px (the earlier review: two thirds of it through the base level). The
matte's width is set by R = 24 level-1 px (96 master px), not by the veil, so the composite leaves a dark strip 96 px
wide and a rise of about 12 % of the eye's level over 16 px where the matte ends. At native scale in the owner's
transform I do not see it as an edge on this eye's speckled texture (crop `cu-eye-matte-end-...`), but it is a step
that the lane's measure cannot see, and on a smoother dark surface it would show. **Verdict 1: confirmed as a
reproduction, lowered as evidence:** the measure cannot fail the composite inside its matte, and it does not read the
matte's end.

## 2. Why no voids? The whole-frame audit

**Counts** (MEASURED; [results/](qf-veil-surface/results/) `*-regions.tsv`, `*-classified.tsv`, `*-summary.txt`):

| Subject | Regions changed | Changed share of the frame | Target (near dark surface at a step) | Wrong actions | Matte components with no action |
| --- | --- | --- | --- | --- | --- |
| close-up, coherent surface | 59 (16 808 level-1 px) | 0.45 % | 1 eye margin + 5 eye area (5 070 px) | **53** (11 738 px): 23 defocused foreground (dark smudges and blobs), 11 glint regions with black voids looked at, 3 glint regions faint, 11 small in the glint cluster, 2 one-sided seta glow, 3 other | 42 (2 217 px) |
| close-up, raw-argmax surface (control) | 268 (49 522 px) | 1.32 % | | not classed | 468 |
| glittering weevil, coherent | 5 (197 px) | 0.01 % | 2 (a dark knee before the bright elytron, faint) | 0 visible; 3 of 1-4 px | 441 (5 223 px) |
| weevil, raw argmax | 13 (236 px) | 0.01 % | | | 639 |
| green scarab, coherent | 35 (6 412 px) | 0.17 % | none found | **5 visible**: a black serrated band along a bright edge (3 736 px), black voids in a pit's glint rim (2 104 px), 3 glint voids; 13 faint; 17 of 4 px or less | 1 141 (15 667 px) |
| scarab, raw argmax | 44 (5 650 px) | 0.15 % | | | 2 401 |
| sunset moth (extra), coherent | 89 (23 165 px) | 0.62 % | none (legs over the orange fur: no veil today, no change) | glint glow on the wing scales darkened, with **75 void components** (1 053 px under half of today) and black shadows beside bright clusters | 259 (4 199 px) |
| harlequin beetle (extra), coherent | 34 (742 px) | 0.02 % | none (its legs are pale) | 34 faint (25 under 10 %; 9 peaking at 17-39 % on dark pixels by pits and edges), none visible at native scale, no voids | 2 146 (39 597 px) |

Voids counted the same way on every subject ([`voids.py`](qf-veil-surface/scripts/voids.py),
[results/voids.txt](qf-veil-surface/results/voids.txt); a void pixel: the composite under half of today's where
today's is above the frame's 20th percentile): close-up 95 px in 11 components (argmax 485 in 70); weevil 0;
scarab 1 020 in 29 (argmax 676 in 24); moth 1 053 in 75; harlequin 0.

**What I looked at.** Close-up ranks 0-39 and scarab ranks 0-17 one by one (sheets of native pairs; the first close-up
sheet is in `crops/`); weevil all five. Wrong actions are of three kinds, all visible at native scale:

- **Black voids round glints** ([crops/cu-glint-voids-...](qf-veil-surface/crops/cu-glint-voids-today-vs-composite-x4100-y5540-320px.png),
  [crops/sc-pit-rim-voids-...](qf-veil-surface/crops/sc-pit-rim-voids-today-vs-composite-x3520-y4900-320px.png)): at
  the close-up's cyan scales (master x 4100-4600, y 5500-6000) and the scarab's pit rim, the composite goes to zero or
  below in dark gaps next to bright glints (level-1 relative change down to -1.04 on the close-up, ratios to -27 on
  the scarab). A pyramid whose coarse levels come from other frames than its fine levels does not collapse to a
  valid image at strong contrast; the engine's hull would clamp the negatives to the frames' minimum, which is black.
  This is the same failure as the earlier review's "compose only where darker" arm.
- **Dark smudges in defocused foreground** ([crops/cu-defocused-blobs-...](qf-veil-surface/crops/cu-defocused-blobs-today-vs-composite-x120-y5400-320px.png)):
  the close-up's lower left is out of focus in every frame. The step rule and the darker test fire on it, and the
  near layer paints dark blobs and streaks into smooth blur. 23 regions, 9 733 level-1 px: about twice the area of the
  eye's correction.
- **A black serrated band along a bright edge** on the scarab (master x 2640-2960, y 4400-4720; seen at a brighter
  display, `white` 0.3, in the review's scratch; the record's crop is the pit).

**What is different from the earlier "darker" arm, and why the lane saw no voids.** Not the surface: on the close-up
the coherent surface cuts the changed area about 3x against a raw argmax with the same rules (16 808 against 49 522
px), but on the scarab it acts slightly more (6 412 against 5 650). What made the lane's checks clean is where it
looked: its close-up rectangles held the eye and the antenna club, not the scales or the defocused foreground, and on
the weevil and the scarab rectangles the matte did not fire. On the whole weevil the composite acts on 0.01 % of the
frame, because there the near layer equals today's fold (the fold already takes its coarse levels from those frames):
441 of 444 matte components change nothing. The weevil cannot test the composite's harm. **Verdict 2: refuted.**

## 3. The surface itself

([`coh.py`](qf-veil-surface/scripts/coh.py), results `*-coherence.json`, MEASURED.)

| Subject | T | Surface share | In front of the fold's own depth by more than 3 T | By more than 140 frames | Jumps of more than 3 T from its 9 x 9 (reduced) median | Step rule alone | After the darker test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| close-up | 8.5 | 0.270 | 0.76 % (argmax 0.07 %) | 0 | 2.5 % (argmax 4.0 %) | 1.53 % (argmax 4.62 %) | 0.62 % |
| weevil | 24.0 | 0.347 | 0.41 % (argmax 0.32 %) | 0.22 % (0.07 %) | 3.5 % (4.8 %) | 4.05 % (5.67 %) | 0.73 % |
| scarab | 17.0 | 0.336 | 0.87 % (argmax 0.24 %) | 0.02 % | 2.4 % (3.9 %) | 6.56 % (11.0 %) | 1.11 % |

At the review's adversarial weevil points, chosen from today's master before the surface ran
([scripts/weevil-review-points.json](qf-veil-surface/scripts/weevil-review-points.json): the 8 brightest glints,
legs and tarsi beside the elytra and over ground, a hair fringe over ground, the antenna over the head, the pronotum
and elytral margins, three dark bands), the surface lies within 0.5-3 frames of the fold's own weight-mean depth at
all 21 (T is 24), and the raw argmax within 3 frames of it too. None jumps to bokeh. So on this evidence the surface is
coherent, but **it is not what separates the arms**: the per-pixel argmax is nearly as coherent, and both sit on the
fold's own depth. The earlier review's "35-46 bins in front almost everywhere" was a property of the "nearest peak"
estimator, not of argmax maps (ARGUED from these readings). The step rule fires on 1.5-6.6 % of the frame and the darker test strips most of it;
the remaining errors are not bokeh depths but right depths composed wrongly (glint gaps, defocused regions).
**Verdict 3: corrected.** The lane's caveat was right and its maps were too small to show it.

## 4. Hairs and setae

On the lane's close-up rectangle with the lane's `measure_arm.py` and my windows
([scripts/hairs-closeup-review.json](qf-veil-surface/scripts/hairs-closeup-review.json),
[results/cu-hairs-review.json](qf-veil-surface/results/cu-hairs-review.json); band-pass contrast and ridge, composite
over today, MEASURED):

| Window (master px) | Band-pass | Ridge |
| --- | --- | --- |
| bright strands on the eye's own margin, 676,4200 | 1.23 | 0.97 |
| the same, 676,4300 | 1.27 | **0.93** |
| the defocused seta over the eye (the flagged glow), 680,4380 | 1.03 | 0.99 |
| the seta's lower part, 640,4440 | 1.00 | 0.99 |
| pronotum hairs at the edge (bright side), 750,4200 and 750,4320 | 1.00, 1.01 | 1.00, 1.00 |
| eye interior specks, 480,4150 | 1.00 | 1.00 |

The band-pass reading cannot fail this composite (levels 0-1 are today's, and contrast over the mean rises when the
mean falls). The ridge is the honest one: the bright strands on the eye's margin lose 3-7 % of their height above
the surface, one window under the lane's 0.95 line. **The flagged seta** is a seta never in focus in this stack (its
surface depth is the last frame, 63; points cu-S1 and cu-S2). The composite treats its defocus glow over the eye as
veil on one side only, so the glow becomes one-sided. Faint at native scale. Hairs over the ground and the bright
side are unchanged. **Verdict 4: lowered** (one hair window fails ridge 0.95; the glow change is a wrong action, not
a hair loss).

## 5. More pictures

Neither the night 11 folder (only the product stack may be opened) nor the library offered another picture known to
carry the eye's kind of veil, so I took the two with the clearest near-over-far steps in the owner's library: the
sunset moth (`stack-1796648455445-2293`, 99 planes; dark legs across the orange thorax fur) and the harlequin beetle
(`stack-1795371396674-6430`, 162 planes; long legs over the patterned elytra). Member-1, restoration off, whole frame
at level 1 and coarser; masters `08606d30` and `1de4a8e7`. The recipe ran once on each, unchanged (T measured: 13.0
and 16.0). Results are in the table of section 2.

- **The band.** At the moth's legs over the fur there is no visible veil today and the composite changes nothing
  (crop `bf-leg-over-fur-...`: ratio exactly 1). The harlequin's legs are pale; no dark-near over bright-far step
  carries a veil. So no band could be measured; the common-edge measure needs a level-0 rectangle and a veiled edge,
  and neither picture offered the edge.
- **The harm.** The moth's matte fires on the glinting green wing scales (step rule 2.5 % of the frame, 0.7 % after
  the darker test), and the composite darkens the glow round bright scales by 15-25 % with black shadows and 75 void
  components (crop `bf-wing-glints-...`). Whether removing that glow is right is open: against the single frame
  sharp there, at level 1, the darkest 30 % of the window reads today 616, composite 474, single frame 495 at one
  place, and today 333, composite 296, single frame 397 at another (`single_l1.py`): it moves towards the frame at
  one and away at the other. The voids are wrong either way. The harlequin is harmless: 34 faint changes.

**Verdict 5: done; no support.** Two more pictures add no veil that the method fixes and one more subject it harms.

## 6. What the pair hides

- **Colour.** In the member-1 master the band 8-48 px into the eye has r/g 0.69, b/g 1.10; the eye's interior 0.67,
  1.30; the bright side 0.95, 0.72 ([results/cu-band-colour-member1.txt](qf-veil-surface/results/cu-band-colour-member1.txt),
  MEASURED). The veil carries the pronotum's warmer colour. A build composes every plane with the near layer's
  weights and so would restore the eye's bluer colour; the pair scales today's colour and keeps the tint. The build's
  band would look different from the pair, probably better (ARGUED).
- **Restoration after the fold.** The pair multiplies a restored master; a build hands the restoration a steeper
  dark-to-bright edge. The composite only changes levels 2 and coarser (8 master px and up), where the restoration's
  gain is small, so ringing on the new edge is unlikely to be large (ARGUED, UNVERIFIED; not tested: the four-shot CPU
  fold does not fit and no build exists).
- **Four-shot.** One weight map per group from planes 1 and 2, shared by 12 site planes, with site lift; noise in
  noise units about a quarter lower, so the evidence, T, the confidence line and the step rule all move. Member-1
  stands in; UNVERIFIED in what direction.
- **Voids at the owner's settings.** The four-shot fold has the hull and the ensemble blend, which the rebuild lacks;
  the hull clamps the negatives, so the voids stay black (ARGUED).

## 7. The engine design and its size

From the code (an Explore agent read `strehl-gpu/src/lib.rs`, `fold.wgsl`, `pyramid.rs`, `merge_cmd.rs`,
`depth-guide.rs`; I checked `depth-guide.rs` 509-615 myself):

- **There is no evidence pass before the fold on the default path.** Pooled evidence is computed on the device per
  frame per level (`fold.wgsl` 469-499, `ev_a`) and level 1's is overwritten by level 2 within the same frame. The
  restoration's depth measurement is a tap **during** the fold on the default path (`begin_tap`, depth-guide.rs
  1238-1254), on 8-plane-px cells and two Gaussian bands, not pyramid evidence; the pre-pass
  (`install_if_requested`) runs only for `STREHL_DEPTH_PASS=prepass`, fusion=depth, defects, temporal energy or
  frame parity. The lateral-colour preview reads every 8th group only.
- **So the design's order does not fit the fold.** Pass 2 adds near-layer sums "where the candidate matte is set",
  from frames "within T of D_near": both need the surface before the first frame is folded. Two ways: (a) a new
  pre-pass reading, decoding and warping every file and building the evidence pyramid (about the fold's own cost;
  784 files on the close-up's four-shot; rule 51 needs the owner's explicit acceptance of extra files read); or (b)
  per-depth-bin near-layer sums for every bin through the fold, chosen afterwards (the shape of the CPU-only
  depth-step prototype, `Step::accumulate`, which the GPU refuses today).
- **Memory, DERIVED for the close-up four-shot** (plane 4752 x 3168, 12 site planes, restoration's two half arenas):
  the surface's running peak at level 1, six f32 buffers, 90 MB, plus a window of about 5 frames for the
  along-focus Gaussian, 75 MB; the frame-wise median that sets the confidence cannot be kept streaming and needs a
  replacement that must be re-validated. Near-layer sums at levels 2 and coarser: (12 + 1) x 4 B on 1/12 of the
  level-0 coefficients, 65 MB per bin, x 2 halves; route (b) with about 8-12 bins (frames / T) is 1.0-1.6 GB of device
  memory, plus per-bin level-1 luminance for the darker test, about 0.2-0.4 GB. Route (a) needs only one set (130 MB)
  but a second read of every file. Off, nothing runs: zero cost is achievable.
- **Size.** Beyond the lane's list: the device kernels for the running peak and the per-bin or matte-gated sums
  (WGSL, both arenas), their CPU mirror and a parity test; the interaction with the ensemble blend (the base inherits
  the coarsest band's blend), the hull, the glint layer (default on, its own level-0 accumulators) and site lift; a
  streaming replacement for the median; four-shot noise units; and first a recipe that passes its harm audit. My
  estimate after a recipe that passes: 12-18 days, not 7-10 (ARGUED).

## The plain answer

**Fund the build: no.** On the whole frame the recipe does more harm than good on the close-up (53 wrong actions
against 6 right, more than twice the area) and on the scarab (5 visible wrong actions, no target), and its fix on the eye
stops at 96 px with a 12 % rise where today's veil continues. The lane's positive result came from small
rectangles placed on the eye and on subjects where the composite does nothing.

**What would change the answer** (a new step 0, outside the engine, with the reviewer choosing places):

1. A whole-frame audit on the close-up, the glittering weevil, the scarab and two more veiled pictures with **no**
   wrong action visible at native scale: no voids (the review's `voids.py` count zero: no level-1 pixel under half of today's where today's
   is above the frame's 20th percentile), no change in regions no frame has in focus (surface confidence under
   0.7 everywhere in a 96-px window), changed area outside classed targets under 0.05 % of the frame.
2. The eye's level against its own frames within 1.00-1.08 from 8 to 200 px, with no rise over 3 % across any 16 px
   (the matte's end included).
3. Hair ridge at least 0.95 in every window, the eye's margin strands included, on the close-up and the weevil.
4. The design's order settled first: a pre-pass the owner accepts, or per-bin sums whose device memory is stated at
   the owner's four-shot settings.

If those pass, fund with these acceptance lines for the build: off byte-identical, GPU and CPU fold; on, the four
lines above re-measured on the build's own renders at the owner's settings, GPU fold, plus a rule-51 timing on a
typical stack and one that triggers the matte everywhere. The first thing to build would then be the depth surface's
running peak on the device behind a default-off switch, writing the surface and matte as a diagnostic image, with no
change to the picture.

Cheaper directions worth a look first (UNTESTED): restricting the matte to strips whose far side is bright (the veil
needs a bright source within reach of the base level), and widening the matte with a ramp sized from the base level's
reach instead of a fixed R.

## Commands and exit codes

- Build and test as in "Method": exit 0 both.
- Renders (the lane's driver with this review's paths, [scripts/render.py](qf-veil-surface/scripts/render.py);
  ticket and lock, start at 27 GB available, stop under 10 GB, idle probe `idle_s` over 50 000, `wow=0`, the quiet
  flag absent): five renders, every one exit 0, master equal to the lane's where the lane rendered the same stack,
  input listing unchanged, lowest available memory 22.7-24.8 GB
  ([results/renders.txt](qf-veil-surface/results/renders.txt)): `cu-dump` `090726b8`, `gw-dump` `20e5e81d`, `sc-dump`
  `14b1de53`, `bf-dump` `08606d30`, `hq-dump` `1de4a8e7`. The dump forces the CPU fold (member-1 and single shot only,
  as the lane did); the four-shot fold was not run.
- Analysis, all exit 0, one Python process at a time, under about 5 GB: the lane's `surface.py`, `composite.py`,
  `measure_common.py`, `measure_arm.py` on the close-up rectangle; `texture.py`, `deep_profile.py`, `band_colour.py`;
  `wsurf.py` (coherent and argmax) and `audit.py` on each subject; `coh.py`; `classify_cu.py`; `sheet.py`;
  `pair_w.py`.

## Kept and deleted

In git: scripts, tables, crops (under 2 MB). Scratch `C:\strehl-scratch\impl\qf-review-veil-surface\`: dumps deleted
after each subject's numbers were recorded; renders, npz and the audit's crops deleted at the end. The worktree's
`target` is left for the root. No file of `%LOCALAPPDATA%\strehl` was opened; captures only read (every listing
unchanged).
