# Census lane: what is visibly wrong in today's pictures, and the depth-edge study

Ledger row `frontier-census-2026-12-10`. Engine `C:\strehl-scratch\frontier\bin\strehl.exe` (3fa3a84c3, release),
desktop settings through `census/render.py` (the protocol's driver with this lane's scratch), 2026-12-10 from 01:35.
Scripts in `experiments/frontier-2026-12-10/census/`; crops in `experiments/frontier-2026-12-10/pictures/census/`
(native pixels, one display transform per picture, nearest-neighbour zoom where the file name says so).
Labels: MEASURED / VERIFIED / DERIVED / ARGUED / UNVERIFIED. Nothing was implemented in the engine; every
remedy below is a specification with a Python prototype or an emulation behind it.

## 0. Headlines

1. **Every insect picture has black holes inside its most saturated lights** (209 to 10 255 pixels per picture,
   clusters to 290 px). The placement step returns black for any colour whose BT.709 luminance is not positive;
   saturated blue and violet structural colour has a negative luminance. One line, emulated: 0 holes, no
   in-gamut pixel changes. MEASURED, mechanism VERIFIED in source.
2. **At depth edges the fold shows the layer with more contrast, not the layer in front.** A hair that is one
   continuous line in its own planes is drawn in pieces with the layer behind it showing through; 11 to 24 %
   of lit pixels in hairy regions hold two sharp layers, and on 17 to 20 % of those the master follows the one
   behind. MEASURED. The veil that the directive asked about exists but is the smaller effect on these
   subjects: 6 % of the hair's contrast on average (12 % of the background's level) within one blur radius, of
   which the master keeps half.
3. **The layered model inverts and the blur law can be calibrated from the stack.** Radius is linear in plane
   distance (0.742 px per plane at f/8, 1.017 at f/5.6, same hair); a planted occlusion inverts to the noise;
   a 20 % wrong radius is 4x worse; on the RAWs a held-out frame is predicted best at the calibrated radius.
   MEASURED. The weak part is the matte, not the physics.
4. **The default develop is dark** (subject median code 1 to 47 of 255; the two wing pictures are nearly black)
   and **glints are flat plateaus** (2 to 5 stops folded into 1.5 codes). Both come from where the white point
   is put and a shoulder with 0.2 of room. MEASURED; the remedy is a matter of the owner's taste.
5. **Single-frame photosite hits survive the fold** as lone pure-primary pixels (26 on one picture's ground;
   one traced to one frame of 728). MEASURED.
6. Looked for and not found: noise or chroma noise in dark tones (it is scene), seams on smooth cuticle,
   softening of a lone hair, banding in the 16-bit file, zipper. The audit's "ghost layer" at the wing tear is
   real displaced scales.

## 1. What was rendered

Every render: `strehl stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff` with
`STREHL_GPU_FOLD=auto STREHL_TEMPORAL_ENERGY=off STREHL_DEPTH_MAP=on STREHL_ALIGN_TILES=infocus
STREHL_HIGHLIGHT_SHIFT=fallback STREHL_TONE_GROUND=key STREHL_PIXEL_SHIFT=remosaic
STREHL_PIXEL_SHIFT_ASSEMBLY=refused STREHL_RESTORE_GLINTS=carry STREHL_HIGHLIGHT_PLAN_JOURNAL=off`, a private
`STREHL_CACHE_DIR`, `render.lock` held per render. The developed photograph is the desktop's default export
reproduced from the CLI: `DevelopmentRecipe::default()` with the ground key seeded as the desktop seeds it
(`crates/strehl-edit/examples/ground-key-review.rs`, its `key-on.tiff`; built with
`cargo build --release --locked -p strehl-edit --example ground-key-review`, exit 0, no source change); where no
ground key is measurable (the PLA scenes) `strehl develop master.tiff --out dev.tiff`.

| Tag | Capture | What it is (manifest and the picture) | master.tiff sha256 | Wall |
| --- | --- | --- | --- | --- |
| bfly8 | stack-1796648455445-2293 | sunset moth: wing scales, hairy body, legs; f/8, 99 planes step 8, 1 s base, 1/10 and 1/100 s groups on every second plane | 3b5c42fe | 105 s |
| bfly56 | stack-1796590004308-2293 | same subject at f/5.6, 99 planes step 8 | 4de9764d | 78 s |
| s2293 | stack-1796555766941-2293 | striped scarab, dorsal, whole animal; 135 planes step 6, ladder | cb15f642 | 117 s |
| s650 | stack-1796516720085-650 | the same striped scarab, earlier capture; 135 planes step 6 | b409bcde | 115 s |
| scarab | stack-1796268703331-23913 | green-and-gold granulate scarab, dorsal; 182 planes step 7, 2.5 s base, 1/30 s groups on every second plane | 7b7dcaf4 | 64 s |
| c23060 | stack-1795947971615-23060 | clear insect wing, close focus (iridescent membrane, veins); 216 planes step 14 | 86e00090 | 544 s |
| c14989a | stack-1795860804269-14989 | the same wing, another capture; 216 planes step 14 | 6ad43b4c | 543 s |
| c14989b | stack-1795713444768-14989 | 151 planes step 8 | not rendered | waited for the render lock from 02:37 to 02:52, then stopped at the root's request |
| e1 | stack-1796817766087-6379 | PLA print and razor blade, 16 planes step 15 | d53c9a0f | 35 s |
| m1 | stack-1796815577662-6379 | PLA print and razor blade, 31 planes step 13 | 38acf4f4 | 39 s |
| b16 | stack-1796854665711-8919 | PLA scene, 16 planes, 1.6 s base (overexposed) | 329b5d41 | 56 s |

The e1, m1, b16 and bfly8 hashes equal the ones the fix rounds recorded for these stacks on this build
(VERIFIED: the driver reproduces the known pictures). The first batch's orchestrator was stopped at 01:51 by
another lane by mistake (`shared/NOTICE-census-batch-killed.txt`); the render then running (s650) finished
normally (exit 0 in its log) and its hashes were taken afterwards; the rest were rerun. s650's
`highlight-report.jsonl` was removed by the restarted driver before it could be kept; nothing here uses it.

## 2. Tools and their controls

| Script | Does | Control |
| --- | --- | --- |
| `look.py`, `sheet.py` | overview (reduced, orientation only), native crops, pairs, sheets; one transform per picture | none needed |
| `nominate.py`, `steps.py` | rank 400 px tiles per class and list measured depth steps, so the looking is systematic | the eye decides |
| `frames.py`, `planeview.py`, `hlview.py` | one focal plane (base or highlight tier) from the RAWs on the master's lattice through the render's own map | placement check below |
| `holes.py`, `holefix.py` | black pixels where the master is bright; the finish chain emulated with and without the fix | `in_gamut` must be 0; emulation against the engine's photograph |
| `tone.py`, `tonefix.py` | where the default develop puts the tones; an alternative tone emulated | emulated statistics against the real export |
| `phase_mod.py`, `field.py` | fine-band contrast against gather phase and against field position | shuffled-phase placebo, wrong phase origin; PLA only |
| `ground.py`, `hotsite.py`, `transient.py` | what is left on the keyed ground; which frame holds a speck | every base frame scanned |
| `chroma_real.py` | fine luma and chroma: scene or noise (adjacent single planes) | a plane three planes away |
| `extract.py`, `stackview.py` | a registered crop stack: every plane on the master's lattice | colour-fit residual printed |
| `edge.py`, `hairprofile.py`, `blurlaw.py` | across-edge and across-hair profiles of every plane; the blur law | disc against Gaussian; two apertures |
| `hairwidth.py` | a hair in the master against its best single plane, block by block | replaces a row-averaged version that was wrong |
| `twolayer.py` | pixels with two sharp layers; which one the master follows | intended one-layer control failed (see 4.3) |
| `layers.py`, `synth.py`, `invert_real.py` | the two-layer model, the planted control, the inversion on RAWs | planted occlusion; wrong laws; held-out frames |
| `sweepview.py` | half-resolution views of a single-shot sweep | orientation only |

**Placement check (VERIFIED).** Master pixel (X, Y) maps to plane position `cover x ((X + 0.5)/2 - W_p/2)` from the
plane centre, the map's `a p + b` takes it to the frame, and the sensor pixel is `2 (Re + W_p/2) - 0.5`. Ten
in-focus spots on the butterfly, each with its own in-focus plane, land within 0.146 px rms (y) and 0.072 px rms
(x) of the master with no constant offset. A plane 13 planes out of focus read 4.1 / 1.9 px on the same test:
phase correlation of a sharp against a defocused picture is not a placement measurement, and neither is it on
clipped content (`planeview.py` printed 13 to 48 px "residuals" on the striped scarab's blown lamp reflection);
nothing below relies on it there.

## 3. The census

"100 %" is the picture at native pixels; "reduced" is the frame at about 1500 px across (a 6x reduction).

### 3.1 Ranked

| # | Defect | Stage that makes it | Where | At 100 % | Reduced | Label |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Black holes inside the most saturated lights | finish (placement) | all eight pictures counted | hard black pits | the larger clusters | MEASURED; mechanism VERIFIED |
| 2 | Front layer broken up or transparent at depth edges | fold (weighs by contrast, not by depth order) | hairy regions: 11 to 24 % of lit pixels are two-layered | yes | as thinned, patchy hair | MEASURED |
| 3 | Default develop is dark | finish (white point on the 99.9th percentile) | every insect picture; the wing pictures are nearly black | yes | yes, the whole picture | MEASURED |
| 4 | Glints are flat saturated plateaus; a blown reflection renders as confetti | finish (shoulder with 0.2 of room, hue kept) | scarabs, moth scales | yes | yes on the granulate scarab | MEASURED |
| 5 | Veil beside a defocused foreground | capture physics; the fold keeps half | hair over leg, hair over scales | as lowered contrast | no | MEASURED through the model |
| 6 | Softness away from the centre | capture, not followed by the restoration | PLA scenes (the only fair probe) | side by side only | no | MEASURED on PLA, cause ARGUED |
| 7 | Single-frame photosite hits kept as lone coloured pixels | capture; the fold keeps them | 26 on the granulate scarab's ground, 9 to 48 specks elsewhere | on black and dark tones | no | MEASURED (one traced) |
| 8 | Sharpness modulation by gather phase | fold (resampling) | bfly8 | no | no | MEASURED, 15 % of fine-band power |
| 9 | Ground-key moat; the key on a transparent wing | finish (ground key) | hair tips, specks; the wing pictures | only with shadows lifted | no | MEASURED |

### 3.2 Black holes in saturated lights (rank 1)

**What it looks like.** Inside the brightest blue and violet glints, and in the dark gaps between cyan-green
sparkles, the developed picture has pixels of exactly (0, 0, 0) with hard edges
(`scarab-holes-dev-vs-master-x1050-y2150-s200-x2view.png`, `scarab-pits-dev-vs-master-white6-x2660-y4420-s100-x4view.png`,
`bfly8-dev-vs-bfly8-master-x3870-y3220-s100-x4view.png`: left the default export, right the linear master at one
transform). The master is bright and smooth there.

**Count (MEASURED, `holes.py`: developed pixel exactly black where the master's largest channel exceeds 5 % of
the tone white).**

| Picture | Hole pixels | per million bright px | Clusters | of 9 px or more | Largest |
| --- | --- | --- | --- | --- | --- |
| scarab | 10 255 | 2 949 | 1 392 | 288 | 290 px |
| c23060 (wing) | 7 288 | 4 917 | | | |
| bfly56 | 3 130 | 152 | | | |
| bfly8 | 1 875 | 85 | 353 | 53 | 87 px |
| c14989a (wing) | 1 330 | 1 387 | | | |
| m1 (PLA and razor) | 225 | 10 | | | |
| s2293 | 209 | 26 | | | |
| s650 | 209 | 26 | | | |

On bfly8 and scarab the counts are the same in `result.tiff` (the engine's own photograph) and without the
ground key (1 875 and 10 255). Every hole pixel has a negative BT.709 luminance in the master (`neg_luma` = holes on seven
pictures, 7 283 of 7 288 on c23060, where the other five have a negative channel and were not examined;
`in_gamut` = 0 everywhere). Example, bfly8 (3916, 3274): master
(-0.878, -0.753, 8.775), luminance -0.092.

**Mechanism (VERIFIED in source).** `DisplayBaseline::place` (`crates/strehl-edit/src/image.rs:92`) computes
`l = luma(v).max(0.0)` and returns `[0.0; 3]` when `l <= 0`. A colour outside BT.709 on the blue side has a
negative luminance once blue exceeds about ten times the negative green, because blue carries 7 % of the
luminance. The rule was written for the ground (there a negative luminance is noise and black is right). The
saturation knee and the gamut blend that would bring these colours in run after placement and never see them.
For a pixel just on the positive side the gain is the full linear gain, so the rendering jumps from a saturated
colour to black as the luminance crosses zero.

**Remedy, emulated (MEASURED on the emulation).** Place by `n = max(luma(v), 0.0722 max(v))` in place of
`luma(v)`. For any colour with no negative channel `luma >= 0.0722 max`, so nothing in gamut changes.
`holefix.py` runs the chain (placement, shoulder, a stand-in saturation knee, coding, contrast) on a master
crop: the emulated current chain matches the engine's photograph to 0.29 codes rms (scarab crop, 18 990
in-gamut px) and 0.10 (bfly8) and reproduces the hole count exactly (1 204 and 9); with the new norm 0 holes,
and 0 in-gamut pixels differ (`scarab-holefix-engine-vs-emulated-vs-newnorm-x1050-y2150-s160-x2view.png`).

**Stage.** Finish; the master is right. Not in the audit's list.

### 3.3 The default develop is dark (rank 3)

MEASURED, `tone.py`, 8-bit display codes of the default export, subject pixels (not exactly black):

| Picture | Ground share | Subject luma code p5 / p25 / p50 / p75 / p95 / p99 | Below 16 | Below 32 | Master over the display-saturated pixels, in tone whites: median / p90 / max |
| --- | --- | --- | --- | --- | --- |
| c14989a (wing) | 0.347 | 0 / 1 / 1 / 3 / 17 / 70 | 95 % | 97 % | 1.68 / 2.99 / 11.0 |
| c23060 (wing) | 0.344 | 1 / 1 / 2 / 5 / 25 / 102 | 92 % | 96 % | 1.81 / 3.79 / 14.9 |
| scarab | 0.686 | 1 / 5 / 12 / 29 / 131 / 231 | 58 % | 77 % | 1.68 / 4.49 / 40.9 |
| bfly56 | 0.110 | 6 / 13 / 31 / 56 / 120 / 192 | 30 % | 51 % | 1.47 / 3.18 / 41.0 |
| bfly8 | 0.109 | 6 / 14 / 33 / 59 / 127 / 201 | 28 % | 49 % | 1.55 / 3.61 / 49.5 |
| s650 | 0.742 | 2 / 14 / 46 / 86 / 127 / 230 | 28 % | 42 % | 2.99 / 15.3 / 26.2 |
| s2293 | 0.743 | 2 / 14 / 47 / 87 / 127 / 229 | 27 % | 41 % | 2.97 / 25.9 / 119.9 |
| e1, m1, b16 (PLA) | 0 | 14 to 16 / 23 to 25 / 31 to 34 / 49 to 52 / 99 to 103 / 170 | 5 to 7 % | 45 to 52 % | 1.15 / 1.75 / 6 |

Middle grey on a display is code 119. Half of every subject sits below code 32 to 47; the two wing pictures
have a median of 1 and 2 and are black frames with a few lights (`c14989a-overview.jpg`). Every native crop in
this census needed a 3x to 6x display gain to be judged. Mechanism (VERIFIED in source): the white point is the
99.9th percentile of luminance mapped to 0.90 (`TONE_WHITE_PCT`, `TONE_WHITE_TARGET`,
`crates/strehl-cli/src/image_out.rs:1229`), a rule measured (M100) before these subjects; on a subject whose
glints cover more than 0.1 % of the frame that percentile is a glint. The display contrast curve (0.55) then
darkens everything below its midpoint again. Consequences: the butterfly's dark body spans 14 eight-bit codes
(p5 to p95), so an 8-bit copy has 14 levels there; the darkest third of the picture is where a screen shows
least.

An illustration for the owner's decision, not a proposal of constants (`tonefix.py`; its emulation of the
current chain reproduces the real export's median and below-32 share on scarab 12 / 0.769, s2293 47 / 0.417,
bfly8 33 / 0.493): exposure anchored on the kept subject's median (to display-linear 0.10), a long shoulder,
colour going toward white as it is compressed. It asks for +3.7 stops on the scarab, +1.9 on bfly8, +1.1 on
s2293 and more than +5 on the wing. `scarab-tone-current-vs-subject-anchored-overview-reduced8.jpg` shows the
animal's copper legs and blue tarsi, which the default renders as black. The same curve at 100 % on the
granule field (`scarab-tone-current-vs-subject-anchored-x6000-y3000-s400.png`) is **not** better: a global curve
that lifts the body washes the glint field. Lifting the body and keeping the glints needs the compression to
act on the large-scale level only (4.6, R3).

### 3.4 Glints as flat plateaus (rank 4): still present after the fix rounds

Unstretched native crops, `scarab-dev-sheet-stretch1-s400-5200-4192_6000-3000_4400-2400.png`: the granule ridges
are flat saturated yellow with a beaded outline and nothing inside. MEASURED (pixels with a channel at code
250 or more):

| Tile | Share of the tile on the plateau | Master inside it, p10 to p90 | Export inside it: sd of the largest channel |
| --- | --- | --- | --- |
| scarab (6000, 3000) | 6.8 % | 1.08 to 6.08 tone whites (2.5 stops) | 1.3 codes |
| scarab (4400, 2400) | 4.0 % | 1.03 to 4.29 (2.1 stops) | 1.5 codes |
| s2293 (4700, 4300), the lamp's reflection on the elytron | 23.1 % | 1.37 to 43.9 (5.0 stops) | 0.8 codes |
| bfly8 (7600, 0) | 6.9 % | 1.04 to 3.13 (1.6 stops) | 1.4 codes |
| bfly8 (5600, 800) | 10.1 % | 1.05 to 4.44 (2.1 stops) | 1.4 codes |

Mechanism (VERIFIED in source): `highlight_shoulder` (`crates/strehl-edit/src/image.rs:65`) rolls the largest
channel from the knee (0.8) to 1 with 0.2 of room, `k + (1 - k)(1 - exp(-(m - k)/(1 - k)))`, so everything above
1.4 display whites is within 1 % of the top; the other channels are scaled with it, so chromaticity is kept.
Two to five stops of structure become one saturated colour. On the striped scarab's lamp reflection the only
thing left that varies is chromaticity, and the band renders as pastel confetti
(`s2293-dev-x4700-y4300-s400.png`) where the linear master has a structured streak
(`s2293-master-white4-x4250-y4400-s400.png`).

Which part is the capture (MEASURED on one glint field, `hlview.py`, scarab (6100, 3100), plane 140): the single
1/30 s frame, scaled by the shutter ratio 75, shows the same beaded ridges at the same level as the master
(p99 2.98 against 2.58 tone whites, largest 17.4 against 16.4; the base frame is clipped on 6.4 % of the crop).
The beads are in the scene; the flatness is the finish. The master has green and red pixels inside the yellow
that the single frame does not (ARGUED fold, one crop, minor).

### 3.5 Softness away from the centre (rank 6)

MEASURED on the PLA print, one texture across the field (`field.py`, blocks of 64 px on measured depth cells,
x < 4400 so the razor is out; contrast power in B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px):

| Radius (share of the half diagonal) | m1 B2/B1 | m1 B3/B1 | e1 B2/B1 | e1 B3/B1 |
| --- | --- | --- | --- | --- |
| 0 to 0.25 | 1.000 | 1.000 | 1.000 | 1.000 |
| 0.25 to 0.40 | 0.869 | 0.846 | 0.866 | 0.915 |
| 0.40 to 0.55 | 0.795 | 0.733 | 0.780 | 0.805 |
| 0.55 to 0.70 | 0.751 | 0.710 | 0.752 | 0.777 |
| 0.70 to 0.85 | 0.768 | 0.713 | 0.750 | 0.786 |
| 0.85 to 1.00 | 0.798 | 0.660 | 0.766 | 0.755 |

A quarter of the fine-band power relative to the coarse band is gone by 60 % of the field in two independent
stacks, and the top third of the frame is worse than the bottom (B3/B1 0.62 against 0.82 on m1). The mean
level falls 5 to 13 % over the same range, so it is not vignetting. Fooled by: a print whose texture or
lighting angle changes across the field; it is one print lit from one side, so part of this may be the scene.
ARGUED: field aberrations at this magnification that the restoration, one filter for the field, does not
follow. The optics lane owns the point spread by field.

### 3.6 Sharpness modulation by gather phase (rank 8)

MEASURED on bfly8 (`phase_mod.py`, 26 367 blocks of 32 px, each with its in-focus plane's sub-pixel sampling
phase through the render's map, origin at half a photosite): B3/B1 falls from 1.000 at whole-photosite phase to
0.852 at half-photosite phase in both axes (0.905 and 0.884 for one axis), B2/B1 to 0.969. Shuffled-phase
placebo: 0.971 to 1.016. A phase origin of zero inverts the table (1.174 at the corner), as a real
half-photosite convention predicts. A four-tap cubic on one plane would give 0.371; what is left after the
fold's averaging over planes and the restoration is a sixth of the power (8 % in amplitude), and the per-block
correlation with the prediction is 0.061 against a block-to-block sd of 0.72 in log power. Not visible.

### 3.7 The ground, and single-frame hits (ranks 7 and 9)

MEASURED (`ground.py`): the keyed ground is exactly black over 99.5 to 99.95 % of the ground tiles, and without
the key it already sits at luma code 0.1 to 0.8 (median) and 0.8 to 1.1 (99th pct). The fix round's robust key
holds. What is left:

- **Lone pure-primary pixels.** 26 specks farther than 40 px from the subject on the granulate scarab (9 on
  s650, 12 on s2293), each one or two pixels of one primary, to code 82 in the export, each in a faint disc
  about 25 px across which is the key's kept neighbourhood (`scarab-ground-specks-dev-stretch4-...png`). They
  are not fixed hot photosites: at the mapped sensor position in planes 30, 90 and 150 (the map moves it 42 px
  over that span) nothing exceeds 30 DN. `transient.py` scanned all 728 base frames for the speck at
  (3749, 4704): **one frame**, plane 114 member 1 (`frame-000706.ARW`), has one green photosite at 3 285 DN over
  black in a neighbourhood of median 11 DN; no other frame exceeds 150 DN there. A single-frame, single-site
  hit (a particle hit or a blinking site). On empty ground it is the only contrast, so the fold selects it.
  By area the same rate puts a dozen more on the subject, where they pass as sparkle; only this one was traced
  (the others share its look: ARGUED).
- **A moat** of unkeyed ground about 10 px wide around hair tips and specks
  (`bfly8-keyon-vs-keyoff-x1700-y5250-s200-x2view-stretch12.png`): one code or less at the default tone, visible
  with the shadows lifted three stops.
- **On the clear wing the key is the wrong idea**: 63 % of the kept pixels of c14989a sit at ground level, and
  4 883 (c23060) and 2 171 (c14989a) visibly lit pixels are cut. A membrane the ground shows through is not
  separable from the ground by level.
- Elsewhere the key takes nothing visible: 0 px (bfly8), 13 (scarab), 18 (s650).
- Seen in the tone illustration at +3.7 stops without the key: the scarab's far ground is lifted and a darker
  band hugs the silhouette. Not investigated (UNVERIFIED cause); invisible with the key.

### 3.8 Looked for and not found, or found to be the scene

| Class | Result | Evidence |
| --- | --- | --- |
| Noise and chroma noise in dark tones | scene, not noise | adjacent single planes correlate 0.96 to 0.99 in fine luma and 0.87 to 0.94 in fine chroma on three dark patches (mean G 0.006 to 0.015 tone whites): bfly8 (6072, 1272), scarab (3272, 3672), s2293 (4472, 5672) |
| Colour grain on smooth green cuticle | scene | s2293 pronotum (4250, 1350): adjacent planes 0.970 luma, 0.949 R-G, 0.964 B-G; three planes away 0.84 / 0.81 / 0.83 |
| Rainbow beading along hairs | the audit found it to be scene (0.92 to 0.98 between planes); not re-measured on hair tonight | the butterfly's dark scales read 0.92 with the same statistic |
| The audit's "translucent ghost layer" at the wing tear (its item 6, UNVERIFIED there) | scene: displaced translucent scales | the same shapes in single planes 21 and 22 at (1560, 3090), depth flat (20.7 to 21.8) |
| Seams or contour arcs on smooth curved surfaces | none seen | s2293 pronotum and elytra, twelve 400 px tiles at 2x and 4x gain |
| Banding | none in the 16-bit file | dark smooth tiles use 3 277 of 3 277, 6 891 of 7 085, 23 355 of 29 282 possible levels |
| A lone fine hair softened by the fold | no | 4.3 (c) |
| Hard halo around silhouettes | no | hair over ground: skirt 0.65 % of the peak in the master against 0.20 % in the plane |
| Zipper, maze, lattice | none seen in about 70 native crops | ARGUED from looking |

Of the audit's finish list: ground lift is gone (3.7); Lanczos rims were not rechecked (the export here is the
16-bit default, not a resized web copy); plateaus remain (3.4); hair speckle is scene; the ghost layer is scene;
the close-tile weevil's glint rims and 2 px pattern were not rechecked (that stack is not in this list).

## 4. Depth edges, bristles, occlusion (part 2)

### 4.1 The physics, and what the frames must contain

Two layers, a foreground with matte M and colour F in front of a background B. A pupil point u sees a pinhole
picture in which a layer defocused by radius r is displaced by r u, and the frame is the mean over the pupil:

    I_k = mean_u [ (F M)(x - rF u) + (1 - M(x - rF u)) B(x - rB u) ]

When one layer is in focus this is a plain convolution with the blur disc D:

    background in focus:  I_b = B (1 - M * D_r) + (F M) * D_r        attenuation A = 1 - M * D_r, veil S = (F M) * D_r
    foreground in focus:  I_f = M F + (1 - M) (B * D_r)

(The model is the reversed-projection blurring model of Asada, Fujiwara and Matsuyama, PAMI 1998, used for
matting by McGuire et al., SIGGRAPH 2005, and for layered restoration by Hasinoff and Kutulakos, ICCV 2007;
cited from memory, not re-read tonight.) Consequences, each checked on RAWs below:

1. **No frame shows the background near a foreground as it is.** The frame focused on the background carries
   the foreground's light spread over a disc (S) and loses the share of the pupil the foreground blocks (A).
   For a hair of width w the veil at the centre of its blur is about 2 w / (pi r) of the hair's level; for a
   straight edge it is half the foreground's level at the edge and reaches one radius out.
2. **The foreground frame is clean where the foreground is**, and outside it shows the background blurred but
   not occluded. So P = F M can be read from its own frame and the veil in every other frame predicted from it,
   given the blur radius as a function of plane distance.
3. **What cannot be recovered** is where A is small: a slit between two foreground bodies narrower than the blur
   (A about 2 g / (pi r) for a slit of width g), where the division multiplies the noise by 1/A and any matte
   error by more. A straight edge never takes A below one half; a lone hair never below 1 - 2 w / (pi r). What
   is behind an opaque foreground in the centre view is not part of the picture. A deeper stack does not help:
   the limit is the aperture's width, not the number of planes.

### 4.2 The blur law, measured on the RAWs (MEASURED)

`hairprofile.py` + `blurlaw.py`: across-hair profile of one isolated hair over the black ground (butterfly crop
origin (1560, 5110)), every plane, fitted as the sharpest plane's profile convolved with the line-spread of a
kernel of radius r (gain and offset free); and the bevel-to-flat step of the razor in M1 (`edge.py`).

| Stack | Aperture, step | Radius per plane | per focus unit | Linear? | Disc against a Gaussian of the same second moment |
| --- | --- | --- | --- | --- | --- |
| bfly8 | f/8, 8 units | 0.742 px (0.740 below focus, 0.744 above) | 0.093 px | scatter 0.11 px over 16 planes a side | disc residual 0.0084 of the feature, Gaussian 0.0118 (1.40x worse) for r > 4 px |
| bfly56 | f/5.6, 8 units | 1.017 px (1.019 / 1.014) | 0.127 px | scatter 0.10 to 0.13 px | equal (1.00) |
| m1 | 13 units, far focus | 0.57 px (0.572 / 0.525) | 0.044 px | scatter 0.15 to 0.22 px | equal (0.94); radii under 13 px |

Linear in plane distance on both sides of focus and symmetric to 1 %. The two butterfly stacks are the same
hair at two apertures: 1.017 / 0.742 = 1.37 against 8 / 5.6 = 1.43. The hair's integrated light is constant
across the 33 planes (0.021 to 0.022 tone-white px): defocus spreads light, it does not lose it. The law
depends on magnification (M1's is half the butterfly's per unit), so it is fitted per stack, from one isolated
bright feature. The kernel's shape is weakly constrained at these radii (the disc wins once and ties twice).
First fit on bfly56 used the wrong box (the framing differs from bfly8) and returned gains of 0.35 to 0.48; the
gain column is what exposed it, and the table has the refit.

### 4.3 What is visibly wrong at depth edges in today's masters

**(a) Front hairs over a busy background are broken up or transparent (MEASURED, seen at 100 %).**
`bfly8-leg-stack-master-planes-72-84-87-x180-y128-s96-gain6-x4view.png`: a hair that is one continuous sharp
line in planes 84 and 87 is two separate pieces in the master, with the tuft behind it (in focus at plane 72)
drawn across the gap. `twolayer.py` counts it: a pixel is two-layered when its focus curve has two maxima at
least six planes apart, the weaker at least a quarter of the stronger and six times the floor.

| Crop (480 px) | Two-layered share of lit pixels | Median gap | Back layer is the stronger | Master follows the back / the front / neither |
| --- | --- | --- | --- | --- |
| bfly8-leg (hairs over a dark leg) | 11.3 % | 11 planes | 44 % | 17 % / 30 % / 54 % |
| bfly8-hair (hairs over wing scales) | 24.2 % | 14 planes | 44 % | 20 % / 30 % / 51 % |
| bfly8-tips (hair fringe over the ground) | 14.8 % | 12 planes | 50 % | 12 % / 7 % / 81 % |

"Follows" = the master's fine band correlates with that plane's by more than 0.1 over the other's (9 px
window). The intended control, a one-layer patch, failed as a control: the hair fringe is itself many layers
deep. The count is therefore not validated against a known single layer; the exhibit is what it rests on.
Glints, which focus at a virtual depth, also count as two-layered (on the striped scarab the engine's depth map
jumps 39 planes across the lamp's reflection on a smooth elytron); they are not occlusions and the remedy must
leave them alone (4.5, risks).

**(b) The veil (MEASURED through the model).** `invert_real.py`, hair-over-leg crop, 400 px window, front = in
focus at plane 79 or nearer. Within one blur radius (6.7 px) of the hairs the single frames focused on the leg
carry a veil of 5.8 % of the hairs' excess over the leg on average, 15 % at the 90th percentile; that is 12 % of
the leg's own level. The pupil share A there is 0.91 at the median and 0.74 at the 5th percentile. The master
keeps half: over those 45 523 pixels it sits at 0.941 of the single frame's level, the de-veiled estimate at
0.895; far from any hair (35 198 px) master and frame agree to 0.994, which calibrates the comparison. "Half"
is DERIVED from the model's estimate; the held-out frame in 4.4 is what supports the model.

**(c) What was not found.** A hair alone over the black ground is neither softened nor haloed (`hairwidth.py`,
twelve 8-row blocks of one hair: width 1.33 px in the master against 1.32 px in the best single plane per
block, ratio 1.006, quartiles 0.971 to 1.049; peak ratio 1.03; skirt at 6 to 10 px 0.65 % of the peak against
0.20 %). A first row-averaged version read the master as wider than the plane: the hair's curvature smeared a
straight-line average. The razor over the print in M1 shows no veil: its radius at the 14-plane step is 8 px
and both sides of the edge are dark.

**(d) Does the pyramid hide or keep the veil?** It keeps about half (b). In the planted control (4.4) a
seven-band soft-power pyramid of the frames, a stand-in and not the engine, keeps a third of the mean veil
(0.054 of 0.157) and 72 % of the rms error. The mechanism is the same in both: the veil is smooth, so it lives
in the bands at the scale of the blur radius; the fine bands that pick the background plane do not carry it,
the coarse bands are the same in every frame, and the bands in between take it from whichever plane wins
there.

### 4.4 The inversion, prototyped

`layers.py` (model, renderer, conjugate-gradient solve), `synth.py` (planted control), `invert_real.py` (RAWs).

    S_k = P * D_r(k)      A_k = 1 - M * D_r(k)      B = argmin sum_k w_k || I_k - S_k - A_k (B * D_rB(k)) ||^2

**Control: a planted occlusion (MEASURED).** A real single-depth texture as background; three opaque hairs
(1.5, 3, 6 px), a textured slab with a straight edge and a 6 px slit, 12 planes nearer; radius 1 px per plane;
frames rendered with the pupil-sampled model (not the layered approximation) plus an in-focus point spread and
noise. Error against the true all-in-focus picture over the background within one radius of the foreground, in
units of the edge contrast:

| Arm | Veil (mean error) | rms error | In the slit: veil / rms |
| --- | --- | --- | --- |
| before: the background-focused frame | +0.157 | 0.310 | +0.412 / 1.219 |
| seven-band soft-power pyramid of the frames (stand-in, not the engine) | +0.054 | 0.224 | -0.037 / 0.739 |
| inversion, true layers, true law | +0.0004 | 0.030 | -0.004 / 0.080 |
| inversion, layers estimated from the frames | +0.014 | 0.105 | -0.235 / 0.510 |
| true layers, radius x0.6 | +0.049 | 0.201 | +0.190 / 0.907 |
| true layers, radius x0.8 | +0.019 | 0.110 | +0.091 / 0.552 |
| true layers, radius x1.25 | -0.009 | 0.127 | -0.135 / 0.885 |
| true layers, radius x1.5 | -0.010 | 0.219 | -0.315 / 1.825 |
| true layers, Gaussian of the same second moment | +0.023 | 0.080 | +0.068 / 0.404 |
| true layers, ring (rim-weighted) kernel | -0.047 | 0.226 | -0.347 / 2.004 |

The model inverts (rms 0.030 is the noise, 0.011, times 1/A). A wrong law fails visibly: 20 % off in radius is
3.7x to 4.2x the error, 50 % off is as bad as the plain pyramid, a wrong kernel shape 2.7x to 7.5x. The matte
is the weak part: with layers estimated from the frames the error is 3.5x the oracle's, still half the
pyramid's. In the slit the pupil share is 0.31 at the median and 0.19 at the least; the oracle still recovers
it, the estimated layers do not (0.51). (First run of this control read 0.12 for the oracle. Cause: the
control's renderer sampled the pupil at 1.85 px spacing, coarser than the 1.5 px hair, and the score compared a
bare background with a composite. Fixed: 0.96 px spacing, exact convolution where a layer is in focus,
composite against composite.)

**On the RAWs (MEASURED).** Hair-over-leg crop, radius 0.74 px per plane from 4.2, taken from a different crop
of the same stack. A frame between the two groups, used nowhere in the estimate, predicted as S_k + A_k (B * D):

| Held-out plane 78, whole 400 px window | rms error / rms of the frame |
| --- | --- |
| layered model, radius x0.5 | 0.321 |
| radius x0.75 | 0.252 |
| **calibrated radius** | **0.221** |
| radius x1.33 | 0.255 |
| radius x2 | 0.365 |
| no foreground model (the back frame blurred) | 0.263 |

The calibrated radius is the minimum, by 12 to 13 % against a 25 to 33 % error in radius (on the 160 px window
around the exhibit: 0.258 at the calibrated radius, 0.275 and 0.280 beside it, 0.406 with no foreground model;
plane 79 the same). This is the wrong-law control on real data. Pictures:
`bfly8-leg-layered-master-strongest-frontfirst-layered-matte-x180-y128-s96-x4view-gain6.png` (master | strongest
plane per pixel | front layer first | front layer over the de-veiled back | matte) and
`bfly8-leg-layered-backframe-before-after-veil-...png` (back frame | de-veiled | difference x4). The front-first
and layered panels show the broken hair whole. They are built from unrestored planes, so they are softer than
the master everywhere else, and the prototype leaves dark fringes beside bright background glints where its
matte is wrong. It shows the mechanism; it is not a finished picture.

**Where the prototype fails (MEASURED).** The same script on the hair-over-wing-scales crop (`bfly8-hair`,
split at plane 66) is not valid: the tilted wing's own depths (planes 59 to 67) straddle any single split, so
63 % of the window is labelled front, the far-pixel calibration reads 0.815 in place of 1, and on the
held-out plane the plain back frame (0.170) beats the layered prediction (0.254). The radius minimum is still
at the calibrated value (0.275 / 0.254 / 0.266), but nothing else from that run is used. A split into two
depth groups only describes a scene that has two; the engine version needs front and back per pixel (D1,
step 3), which this prototype does not have.

### 4.5 Tonight's subject

The root renders tonight's product stack and reports it in rig.md.

## 5. Specifications

### D1. Depth edges: the front layer first (new; default off)

**Mechanism.** Where a pixel holds two sharp layers, the picture must show the nearer one wherever it covers,
whatever the contrast of the one behind. Today the fold's weights follow contrast alone.

**Data flow.**

1. *Candidates, from data the fold already has.* Extend the depth map from one peak per cell to two: page 0 and
   1 as today (strongest peak, its contrast), page 2 the best second maximum of the cell's focus curve at least
   `sep` planes from the first, page 3 its contrast. `sep` = the plane distance at which the calibrated radius
   reaches 3 px. A cell is a candidate when page 3 is at least a quarter of page 1 and above the noise gate's
   floor, or when it differs from a neighbour two cells away by `sep` or more with both cells measured.
   Candidate cells are dilated by one blur radius and grouped into tiles of 256 master px.
2. *Blur law, once per stack.* r = c |dk|. Fit c on isolated bright single-layer features with a dark surround
   (ridge pixels of the candidate analysis whose 20 px neighbourhood is ground or more than 4x darker): width
   against plane over at least 8 planes a side, both sides agreeing to 10 %, median over at least 10 features.
   Fallback when none qualify: c from the aperture and the stack's fitted scale drift (UNVERIFIED that the
   drift determines it; measured values 0.093 px per unit at f/8 and 0.127 at f/5.6 at one focus position).
   Recorded in the render report with its scatter.
3. *Per candidate tile, full resolution.* Gather the planes from two below the lowest peak to two above the
   highest. Focus measure per pixel and plane (band 0.8 to 2 px, smoothed 1.5 px, floor removed), front and
   back plane per pixel as `twolayer.py`. Front label: front measure significant and a local ridge or area of
   the front plane. Matte by the colour line between the front colour (on the ridge, or the label's eroded
   core for bodies wider than 5 px) and the defocused background under it (the front plane's own neighbourhood
   outside the label). P = M F.
4. *Occlusion test.* A two-peak pixel is an occlusion only if the back layer is attenuated where the front
   covers: in the back plane, the mean over the label of (I_back - S) / A must agree with the back plane's
   level beside the label within the noise, and the pixel must not be in the glint mask the glint layer
   already carries. Otherwise the tile is left as the fold made it (this is what excludes reflections, which
   add and do not cover).
5. *Composite.* In the tile, on the fold's linear output and before optical restoration:
   C = P + (1 - M) B_fold, feathered into the untouched surround over 8 px, where B_fold is the fold's own
   output with the front planes excluded from the weights inside the dilated label (a second fold of the tile
   with a plane mask), so the restoration, the noise gate and the colour carry stay the fold's.

**Where in the engine.** A tile pass between the fold and the optical restoration, the same shape of work as
the tile-wise rebuild of refused highlight groups (UNVERIFIED that the code path can be shared). The
two-peak pages are written where the depth map is written (`STREHL_DEPTH_MAP`). To avoid decoding frames
twice, candidates can be found in the alignment pre-pass and the fold's frame loop can keep u16 CFA crops of
the candidate tiles for the needed planes (10 % of the frame x 30 planes x 2 bytes is about 360 MB); whether
that respects "never materialise an aligned-frame volume" is for the owner of that rule to say: the crops are
unaligned storage and are gathered at the consumer, but they are a partial volume.

**Switches.** `STREHL_DEPTH_EDGE=off|front|layered` (off by default; `front` = D1, `layered` = D1 + D2);
`STREHL_DEPTH_EDGE_MAP=<path>` writes the candidate tiles, the front and back planes, the matte and the
occlusion-test verdict; `STREHL_DEPTH_EDGE_SEP`, `STREHL_DEPTH_EDGE_RADIUS` (override c) for experiments.

**Controls and acceptance.**

- *Planted occlusion through the engine*: the scene of `synth.py` written as a synthetic stack (frames from the
  pupil-sampled model at the measured blur law, the engine's own noise model). Accept: the planted hairs'
  continuity (below) at 1.00; no change outside one radius of the plant (bit-identical tiles).
- *Continuity on the RAWs*: along the exhibit hair's line (taken from plane 86), the share of its length on
  which the master's fine band correlates above 0.6 with the front plane: today the hair is broken; accept
  0.9 or more. Two-layered pixels on which the master follows the back: from 17 to 20 % to 5 % or less on the
  three butterfly crops, with the glint-excluded count stated.
- *Must-fail input*: the same stack with the front planes removed from the capture list must leave the pass
  with nothing to do there (no label), and a stack with a reflection on a smooth surface (the striped scarab's
  elytron, (4250, 4400)) must come out bit-identical in that tile.
- *Flat control first*: on the PLA print (x < 4400 of M1) fewer than 0.1 % of tiles are candidates.
- *Eye*: native crops, master off and on, one transform, at the exhibit and at ten nominated depth-step tiles.

**Cost.** Proportional to the candidate area: 11 to 24 % of lit pixels in the hairiest crops, a few per cent of
a whole frame (not measured for a frame). Zero when off. Rule 51 timings are owed before any default.

**Risks.** Cut-out look if the matte is hard (feather and sub-pixel coverage matter more than anything else);
glints misread as occluders (step 4); semi-transparent subjects (wing membranes, displaced scales) for which
"covers" is false, so the pass must refuse when the occlusion test fails; a front layer that is dimmer than
the noise gate allows is not found at all.

**What would falsify it.** If, with mattes estimated by the engine, the planted hairs are not continuous or
the surround changes; if on a second subject the owner prefers the off picture at the nominated tiles; if the
occlusion test cannot separate the striped scarab's reflection from an occluder.

### D2. Depth edges: remove the veil from the layer behind (new; default off; after D1)

**Mechanism.** 4.1: beside a defocused front layer every back frame holds S = P * D_r and is attenuated by
A = 1 - M * D_r. With P, M and r from D1 the back layer is B = (I - S) / A, solved over the back planes near
their focus.

**Data flow.** Inside D1's tile pass, for the back planes the second fold of the tile uses: bin the front
label by front plane (every 2 planes); S_k and A_k per back plane as sums over the bins of P_bin and M_bin
convolved with the disc of radius c |k - bin|; hand the fold (I_k - S_k) / max(A_k, 0.3) in place of I_k, and
scale that frame's noise variance by 1 / A_k^2 so the noise gate and the weights see the amplified noise. Where
A_k < 0.3 the frame is used unchanged and the pixel is reported as unrecoverable in the map.

**Where it runs: per frame before the fold, or a second pass?** A second pass on candidate tiles. Per frame
before the fold would need the layers before the fold exists, touches every frame, and puts a serial stage on
the fold's critical path; the second pass costs only where there is an edge and leaves every other pixel
bit-identical. It still corrects *frames* (of the tile) and not the master, because the veil differs per
frame and the master's mixture of them is not known in closed form.

**Blur-law calibration.** D1 step 2. In addition each tile checks itself: a plane between the two groups,
left out of the estimate, is predicted from the layers at radius c x {0.75, 1, 1.33}; if the minimum is not at
1 the tile is refused and reported (the control of 4.4 as a run-time gate).

**Controls and acceptance.**

- *Planted occlusion through the engine*: veil (mean error within one radius of the plant, in units of the
  edge contrast) from 0.054 or whatever the engine's fold reads there to 0.02 or less; rms to 0.11 or less
  (the prototype's 0.105 with estimated layers; 0.030 is the oracle's bound). With the radius forced to x0.6
  and x1.5 the rms must be at least twice the calibrated one, or the test is not measuring the law.
- *Edge-profile veil on RAWs*: hair-over-leg crop, the master's level within one radius of the hairs against
  the single back frame's, normalised by the same ratio far from hairs: today 0.941 (the de-veiled estimate is
  0.895); accept 0.905 or less with the far ratio unchanged (0.994 +- 0.005).
- *Held-out frame*: minimum at the calibrated radius on every accepted tile.
- *Noise*: rms of the fine band in the corrected zone no more than 1 / median(A) times the uncorrected one
  (1.1x at A = 0.91).

**Cost.** One disc convolution per front bin and back plane per tile (about 10 bins x 10 planes on a 256 px
tile), all on the device; negligible beside the gather. Zero when off.

**Risks.** A matte error becomes a dark or bright fringe (seen in the prototype beside background glints);
the division amplifies noise where A is small; a wrong radius over- or under-subtracts (hence the gate). On
tonight's subjects the gain is modest (half of a 6 % veil); it grows with the radius, that is with depth gaps
and wider apertures.

**What would falsify it.** If the engine-run planted occlusion does not reach the estimated-layers numbers of
the prototype; if accepted tiles on a second subject show fringes at 100 %; if the held-out gate refuses most
tiles (then the law or the registration at defocus is not good enough, and that is the thing to fix first).

**What cannot be recovered.** Slits narrower than the blur between two front bodies (A to 0.19 in the control:
recovered only with a perfect matte); backgrounds behind dense hair where A stays under 0.3; anything behind an
opaque body in the centre view. A smaller aperture narrows all of these and costs diffraction; more planes do
not.

### R1. Black holes: place by a norm that is positive for any lit colour (bug fix)

`DisplayBaseline::place`: replace `l = luma(v).max(0.0); if l <= 0 { return [0; 3] }` by
`n = max(luma(v), 0.0722 * max(v)); if n <= 0 { return [0; 3] }` and use `n` where `l` is used. Identical for
every colour with no negative channel; out-of-gamut colours reach the saturation knee, which was built for
them. Controls: the hole count (`holes.py`) to 0 on the eight pictures; every in-gamut pixel of the default
export bit-identical (the emulation finds 0 differences on two crops; the engine must show it on whole
pictures); the ground still exactly black with the key (ground noise with a negative channel is placed
0.07 max higher at most, under the toe: check the exact-zero share does not move). Cost none. Risk: noise
pixels on an unkeyed ground that were black become faint colour at the toe; measure the unkeyed ground's 99th
percentile before and after. Falsified if any in-gamut pixel changes.

### R2. Single-frame photosite hits: reject before the fold (new; default off until timed)

A photosite is a hit when it exceeds the largest of its eight same-colour neighbours by more than k sigma of
the injected noise model at that level (k about 8) **and** the same scene point in the two adjacent planes'
frames (through the map, a 5 x 5 same-colour window, which a real point defocused by one plane still fills
with its whole light) holds less than a quarter of the excess. Replace by the same-colour neighbours' median
and mark the site so the noise model does not count it. Runs on the decoder threads on the u16 CFA, once per
frame. Controls: the traced hit (scarab plane 114 member 1, sensor (3756, 4693), 3 285 DN) must be found; a
real glint must not (plant: the same excess present in the adjacent planes); count per frame reported (the
ground count suggests about 0.05 per frame per 60 Mpx). Acceptance: the 26 ground specks gone, no change in
`chroma_real.py`'s adjacent-plane correlations on the three dark patches. Falsified if real one-plane sparkle
(a facet that flashes in a single plane) is removed: compare glint counts on the granule field off and on.

### R3. Tone: where the default puts the subject, and what the shoulder keeps (owner's decision)

Evidence in 3.3 and 3.4. The mechanism has three parts that need not be decided together.
(a) *Exposure anchor.* Place the kept subject's median (the ground key's complement) at a mid-tone and let the
white point follow from the shoulder, in place of the 99.9th percentile at 0.90. Asks +1.1 to +3.7 stops on the
beetles and moth and more than +5 on the wing.
(b) *A shoulder with room.* A curve on luminance with two or more stops of roll-off above the mid-tone, the
colour moved toward white in proportion to the compression, so that a glint has a hot core and a coloured rim
and a blown reflection does not turn to confetti.
(c) *Compress the large scale, keep the small.* The global curve of (b) washed the glint field at 100 %
(3.3). Split log luminance into a base (an edge-preserving low-pass at about 30 px) and detail, compress the
base only (Durand and Dorsey 2002; cited from memory). This is the part that needs design and the owner's eye.
Acceptance, if taken up: subject median code between 70 and 110 on the pictures of 3.3; plateau test of 3.4
(sd of the largest channel inside what is now plateau) above 8 codes; ground exactly black; hue of in-gamut
mid-tones unchanged. The ground key's threshold must follow the exposure, and the moat (3.7) becomes visible
at +3 stops unless the kept neighbourhood is feathered. Falsified by the owner preferring the current default
side by side on the scarab and the moth.

### R4. Smaller items

- *Ground-key moat*: taper the kept neighbourhood from the subject's edge to black over its width in place of
  a hard cut; matters only once shadows are lifted (R3). On a transparent subject offer the key as off.
- *Field softness*: not specified here; the optics lane's field-dependent point spread is the input a
  field-dependent restoration needs.
- *Gather phase*: no action; 8 % in amplitude at half-photosite phase and not visible.

## 6. What could not be settled

- The two-layer count has no validated one-layer control; glints inflate it by an unknown share.
- "The master keeps half the veil" rests on the model's de-veiled estimate, on one crop of one stack.
- The prototype's mattes are crude and its two-depth-group split fails on a tilted surface under hairs (4.4);
  D1 and D2 as the engine would run them are untested. The planted control
  ran in Python with a stand-in pyramid, not through the engine's fold.
- The blur law was measured at two apertures at one focus position and at one other magnification; the kernel
  shape (disc, or something with a brighter rim or a diffraction skirt) is not pinned.
- Only one photosite hit was traced to its frame.
- Field softness on the PLA print may be partly the print.
- c14989b was not rendered (the render lock was busy; stopped at the root's request). The close-tile weevil
  is not in this list. s650 and the two wing pictures were measured (tone, holes, ground) and seen as
  overviews and one sheet, not searched tile by tile.

## 7. Scratch and cleanup

Deleted at 02:53, one explicit path each: under `C:\strehl-scratch\frontier\census\` the folders `stacks`
(registered crop stacks), `cache` (private engine caches and maps), `cache8` (8-bit views), `groupcache`
(assembled RAW crops), `out` (ten renders: masters, photographs, key-on and key-off exports, depth maps, logs),
`tmp` (restored RAWs, already empty) and `bin` (the copied example binary), and the seven log files beside
them. The folder itself is left, empty. Also deleted: `census/__pycache__`, and the five
`ground-key-review` / `ground_key_review` files this lane's example build left in the checkout's
`target\release\examples` (the rest of that build directory is the root's and was not touched). No capture
folder was written to. Nothing was committed. Both batch tasks still waiting for the render lock were stopped
first; no census process was left and the lock was another lane's.

Kept: the 96 files (31 MB) in `experiments/frontier-2026-12-10/pictures/census/` (crops, overviews, sheets, the
`*-tiles.json` nominations), this record, and the scripts in `experiments/frontier-2026-12-10/census/`.
Every number above can be regenerated from the captures with those scripts; the masters cannot be inspected
again without rendering.

Full hashes of what was rendered (sha256 of `master.tiff`, then `result.tiff`):

| Tag | master.tiff | result.tiff |
| --- | --- | --- |
| bfly8 | 3b5c42fe67c6f4ebc31b934a03a8a98521c980244f0546aeba26968943e78a2b | 6d3514c8eca7e44498cd1419394e6b8e4750a0a71d08f01025df38e5f4f4d807 |
| scarab | 7b7dcaf45b40036cd04bfdc6168e2be6f671a7f064c0e7df5f61a40c5eb57fe2 | 793d2f71aecbb77a79d2840215be40faf18c9447cec3b6227573b8a4afa67583 |
| e1 | d53c9a0fd8849b935742c1ce1c6d7ca00f80f8b3bb857e976dd2c062ab4b79dd | b1ee7f86d60d83a86e6fb0e0ea16582d1b342c78e8e5abcfcfb1bec5be2cf990 |
| m1 | 38acf4f425a5bd8eb96435753e7969ff0d379d3932f29f871e27a76248b64b65 | 1587400429a9c0d47b12dcb95b3b0de266056541d1f07315cdaa72d1edd86a41 |
| b16 | 329b5d4109e9048e4556ff2f8c12fcab1e2fcb9338e366d504aa1d33254c1219 | f7eacce54bf5c59089b2bd160f5352b39425e1e44a05fec2f1fb315e2aa99a9f |
| bfly56 | 4de9764d042dfa9a041960c5d3d4be25819db6962c656a2e91d82ca89a1c333e | 7360c12e73a2fa1b4416c6aaa49618aa412765d208799c697b2453a0e91890be |
| s2293 | cb15f642fd2a9a1b87fc4d8b9ba1594871b68b94c1b54c08055e676ce4d55016 | 94f73a9b6c55009d1c3a50c967d4efd329236c6322feff0d7ed5c2aee3490096 |
| s650 | b409bcde0e0d8cb5621f04bd3e0cc1003baecb50be4e5dc9dc31ec869d30cccb | 178c6a908ad7354e413a500c61836ca18b64ab9ea05fdb3fb4f89739180ca1b4 |
| c23060 | 86e00090cfe620bc6838ec3e8101ec0aa5fd1957df5b40574a388007958e1b1e | 287aff8d50ef9866098a72bb91a6b4eff1cd67edda7df1b9dd053d935d243313 |
| c14989a | 6ad43b4c9f85a3cabfb7d36c637a8113b36afb37a3d29fc6e99592b01a9cc367 | 95ed633b84a9f9b82da3d0762bfae2b6b876542c3fe13df87e8bb5d4a0a769ec |
