# Review of qf-veilbuild: the veil seam in the CPU fold (form 6)

Independent review of lane `qf-veilbuild` ([../qf-veilbuild.md](../qf-veilbuild.md) on `impl/qf-veilseam`, head
`da7c8b32e`, code `f80aee115`, exe `c1fe5ca1`), by the reviewer who set its lines (review of qf-depthwin, sections 9
and 9b). The lane's files were read only. Scripts are under `qf-depthwin/scripts/vs/`, tables `qf-depthwin/tables/vb-*`,
crops `qf-depthwin/crops/06..12`. One transform per crop row (linear to that row's white, then sRGB). Labels:
MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

## Verdict, the picture first

- **The close-up's eye: a real, visible gain, inflated by the failing lamp.** At 16 to 32 px from the eye's edge
  the finished HDR export falls from 2.75 / 2.50 / 2.31 nits to 1.82 / 1.66 / 1.63 (25 to 34 % in a region near
  2 nits); the bright side keeps 20.05 nits (MEASURED). The model says most of this veil exists because the
  pronotum's planes were lit 24 % brighter than the eye's (section 6, DERIVED).
- **The five published pictures: none is clearly better at the owner's sizes.** The green scarab's gain is real
  where witnessed but small (patches of 2 to 5 eight-bit codes at Web size); the dragonfly's most visible change is
  its harm; the glitter weevil's most visible change is an overshoot; the butterfly and the green-gold scarab do
  not change visibly (MEASURED, ARGUED by eye).
- **Harm is a class, not two cases.** Besides the two lines the detector found, the hunt finds a third notch the
  detector cannot see (a smooth far field on the close-up) and the weevil's overshoot. All four are cells the plan
  should not act on; a soft hand-over softens them but does not cure them.
- **Fit for main: no; keep it a patch on record** until an evenly lit capture shows the veil exists without a lamp
  step. Code quality is not the reason: off is identical on both folds (section 5).

## 1. The gain, in the picture (A)

**Master, the 9b lines (MEASURED, `vs-rule-v6.txt`).** v6 (`C6veil`, `f14fa920`) reads, against the halves' mean,
+0.062 / +0.038 / +0.004 / -0.042 / -0.031 at 8 / 16 / 24 / 32 / 48 px and -0.017 / -0.003 / -0.026 at 64 / 96 /
128 px (today +0.512 / +0.534 / +0.465 / +0.320 / +0.251, then +0.223 / +0.160 / +0.103). The bright side reads
median 1.000, lowest row 0.966, none under 0.95. v6 equals v5 in the eye to three decimals. Both lines pass.

**Exports (MEASURED, `vb-export-eye.txt`, `scripts/vs/vsexport.py`).** The lane's candidate 22 exports with the owner's
GlitterWeevil preset, decoded by libavif, PQ to nits, BT.2020 luminance, on the review's own edge rule (P10to20):

| Export | 8 px | 16 px | 24 px | 32 px | 48 px | eye 100..150 px | bright +4..+40 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| HDR today | 3.203 | 2.753 | 2.500 | 2.311 | 1.623 | 1.901 | 20.052 |
| HDR v6 | 2.484 | 1.818 | 1.661 | 1.629 | 1.218 | 1.708 | 20.046 |
| Web today | 3.710 | 2.865 | 2.526 | 2.427 | 1.632 | 1.924 | 21.092 |
| Web v6 | 2.909 | 1.900 | 1.731 | 1.763 | 1.213 | 1.701 | 20.996 |

These agree with the lane's reading in direction and size (it reports 0.53 to 0.55 nits on its own edges). The
change is visible side by side at native size: about half a stop in a dark band 16 to 48 px wide (ARGUED).

**Real light removed? (MEASURED by eye against witnesses, crops 06 and 07.)** The largest changes on the close-up
that the seam detector does not flag, (1184, 4288) and (1088, 4256), darken the gaps between scales; the witnesses
at their depth (29 to 34: `W27to32`, `P30to40`) show the gaps as dark. Supported. One is not: **(4416, 4608)**, a
smooth out-of-focus field at depth 12 to 23. There v6 cuts a darker patch with an edge into a smooth ramp (row mean
0.0764 to 0.0559 at x 4440, -27 %), and the witness `P10to20` shows the field smooth with no such patch. That is
light removed that no witness supports, of the same kind as the dragonfly's notch; the detector misses it because
no bright edge borders it. The seam at (536, 6242) also removes light from a bright surface's rim with no witness
(v6 0.0937 against today 0.1325 at x 560, y 6288).

## 2. The harm, as a class (B)

**Seam components viewed (MEASURED by eye; crops 08 to 10):**

| Picture | Viewed | Harm | Veil removed | Texture, no visible change |
| --- | --- | --- | --- | --- |
| Close-up | 11 of 11 | 1 (560 px, the seam) | 10 (544 px; `W27to32` dark between granules) | 0 |
| Dragonfly | 7 of 7 | 3 (219 px), all one notch at x 5452..5514, y 1610..1635 | 1 (38 px) | 3 (158 px) |
| Green scarab | 15 (seeded random draw from the 30 the table lists; it omits 15 small ones) | 0 | 10 (5 checked against `WPgs131`/`WPgs139`: gaps dark) | 5 |

Real harm found by the detector: two places, 779 px. In 2 of the 15 scarab components a cell-sized step shows at
x4 zoom and not at native scale.

**Harm the detector misses (MEASURED, `vb-hunt-*.txt`, `scripts/vs/vshunt.py`, crops 07, 11, 12):** the largest
8 px block changes per picture, viewed. The close-up's smooth far field at (4416, 4608), section 1. The glitter
weevil's cluster at (4620..4768, 4844..4980): 548 Web px with a mean display change of -0.026, the arm darker than
the in-focus witness (the lane's 0.0027 against 0.0041); an overshoot, a defect. The dragonfly's other large
changes (3072, 5728), (3040, 5664), (5376, 4384), (6048, 1792) darken glows; its witness is at the wrong depth
there (UNVERIFIED). Nothing brightens by more than 0.02 display units except one small point on the scarab
(6528, 3032), +0.067 at Web size, from the restoration's reach (ARGUED).

**What draws the edge (DERIVED from the code).** `correct_level` adds `a * min(0, mean3(median5(near - today)))`
at level 2. `a` is 1 out to 32 cells on every cell admitted as near side, 0 on others; admission
(`near1`, or `ds >= mid && luma <= mid_l`) flips per cell, so `a` steps 0 to 1 between neighbours. The collapse
spreads that step over only 8 to 16 px. Profile at x 560 (MEASURED, `vb-feather-seam-profile.txt`): today rises
0.0413 / 0.0521 / 0.0643 down the edge; v6 reads 0.0348 / 0.0260 / 0.0311, a 25 % dip.

**A soft hand-over (a PIXEL-SPACE STAND-IN, not the engine's form; `scripts/vs/vsfeather.py`).** out = today +
m (arm - today), m = the act map blurred by a Gaussian of sigma cells over its own value, with boundaries against a
far, 1.5x brighter neighbour (4 618 cells on the close-up) kept hard:

| Read | v6 | sigma 2 cells | sigma 4 cells |
| --- | --- | --- | --- |
| seam dip at x 560 (from 0.0348) | to 0.0260 (-25 %) | to 0.0324 (-7 %) | to 0.0339 (-3 %) |
| eye, halves' mean, 16 / 24 px | +0.038 / +0.004 | +0.062 / +0.009 (passes) | +0.136 / +0.061 (fails 0.10) |
| bright side, median / lowest row | 1.000 / 0.966 | 1.000 / 0.976 | 1.000 / 0.979 |
| dragonfly notch floor at x 5460 (today 0.0367) | 0.0087 | 0.0152 | |
| close-up far field at x 4432 (today 0.0601) | 0.0503 | 0.0518 | |

At sigma 2 the eye keeps its gain and the seam's dip shrinks to 7 %, but the notch and the far field stay
darkened: the hand-over cannot cure cells that should not be acted on at all (MEASURED on the stand-in). The cure
for the class is the admission rule the lane names (a side test against the cell's own surface; a label that does
not cross a far strip), with a two-cell feather on non-step boundaries.

## 3. The five published pictures (C)

At Web size (a display stand-in, `vsweb.py`: 4 x 4 box means, gamma 2.2 to the picture's p99.9; MEASURED,
`vb-web-*.txt`), Web pixels changed by more than 0.01 (about 2.5 eight-bit codes) and the largest such patch:

| Picture | Over 0.01 | Over 0.02 | Largest patch | Where |
| --- | --- | --- | --- | --- |
| Close-up (not published) | 15 832 | 5 224 | 3 072, mean -0.018 | the eye's edge |
| Green scarab | 13 537 | 3 117 | 439, mean -0.019 | haze between granules |
| Glitter weevil | 932 | 343 | 548, mean -0.026 | the overshoot |
| Dragonfly | 3 028 | 1 152 | 563, mean -0.031 | the notch and glare beside the glints |
| Butterfly | 234 | 0 | 41 | dark ground |
| Green-gold scarab | 20 | 0 | 20 | |

- **Green scarab:** the gain is real where witnessed (the lane's 116 of 125 voids, and 5 of my 15 components
  checked against witnesses). It is spread thin: no patch over 439 Web px, 2 to 5 codes. Visible only side by side
  (ARGUED).
- **Glitter weevil:** the overshoot is a defect (darker than the in-focus witness), and it is the picture's
  largest change (ARGUED that it is visible side by side at Web size).
- **Better with the switch on, at the owner's sizes:** none clearly. The scarab is marginal, the dragonfly and the
  weevil are worse where they change most, and the other two do not change.

## 4. The code (D)

- **Off identity (MEASURED, this review's runs, batch `r7`, the close-up, map `close-coff`).** Candidate 22's
  package on the GPU fold: `cc01f466`. v6 with the switch unset on the GPU fold: `cc01f466`. On the CPU fold:
  `cc01f466` (section 5).
- **CPU-only guard (DERIVED).** A released (GPU) merge drops its state (`self.veil = None`); `merge_cmd` prints
  one line and renders today's. The seam applies at one call site, the CPU path of
  `run_pyramid_prepared_with_sensor`, skipped under the lateral CA preview. Whether highlight passes fold through
  that site with the seam on was not traced (UNVERIFIED).
- **Memory (DERIVED, matches the log).** Three binned planes x 0.94 M cells x 4 B per bin of four frames: 11.3 MB a
  bin; 16 bins plus 15 MB of depth sums = 196 MB for 64 frames; it grows with the frame count (about 520 MB for 182
  frames). The halves' `alt` merge allocates the 15 MB sums too and never uses them (it is never labelled).
- **Critical path (DERIVED).** Each frame at level 2 runs `add` on the fold thread: two f64 sums and a
  `gaussian_at` collapse of three planes plus the bin add. Serial per frame. Acceptable behind a default-off switch;
  not shippable under rule 51 as it stands.
- **The unit test's 0.86 band (DERIVED).** The band is 860 against a far side of 1000, so it passes only while
  `VEIL_SHARE_MAX` exceeds 0.86. With the original 900 it fails (900 < 900 is false). The test can fail, but it
  pins the constant to one picture's reading. No test plants the seam's case (a bright near surface beside a thin
  far strip) or the notch's (a far glow reached by a near label).
- **The constants.** `VEIL_SHARE_MAX` says "ARGUED: the close-up's eye ... read about 0.86"; the mid-level rule
  cites "the close-up's green ground". Both name their one picture; neither says it is untested elsewhere. Both
  were read on a capture with a 24 % lamp step across the depth step (section 6).

## 5. Off identity on the CPU fold

v6 with the switch unset on the CPU fold (`STREHL_GPU_FOLD=off`): `cc01f466`, today's master to the bit, equal to
candidate 22's GPU render (MEASURED, ledger `I7v6cpu`, 15:04 on 12-20; owner not at the PC, `wow=0`; lowest available
memory 14.2 GB during the run). **Off identity VERIFIED on both folds** against candidate 22's package.

## 6. The lamp step (the root's question)

**(1) The step, MEASURED (`vb-lamp-levels.txt`).** Over large areas the pronotum's frames are brighter than the
eye's: P10to20 / P41to52 = 1.232 (pronotum), 1.286 (eye), 1.240 (whole frame). P30to40, P41to46 and P47to52 are
within 1 % of P41to52. Today's master is 1.144 x P41to52 on the pronotum and 1.026 on the eye.

Which measures it biases (ARGUED): the halves line compares the arm with renders lit like the eye's own frames
(the near bin is lit the same way), so it reads the cure against the right target. The bright-side line is a ratio
of two renders of the same frames, so the step cancels. The P10to20 edge rule takes a midpoint inside one render.
What it biases is the size of today's veil, and so the size of the gain.

**(2) How much of the veil is the step (DERIVED, the two-truth model of the qf-depthwin review's section 6, eye
from P41to52, bright side from P10to20; `scripts/vs/veilblend-gain.py`).** With
the bright truth scaled by 0.8 (a 1 / 1.24 equalisation), the 7-level blend's excess falls from 0.01177 to 0.00415
against the hard truth's 0.00367. In the model, almost all of the join's veil (0.0081 of 0.0081) comes from the
level mismatch between the two frame sets, which is the lamp step. The model assigns each coefficient to a side;
the real fold also takes the far frames' sharp coarse edge onto the eye side, which no gain equalisation removes,
so the real share is smaller than the model's (UNVERIFIED by how much). It would be measured on an evenly lit
depth step (the unattended rig session `s2` has known steps; not used here).

**(3) The constants (ARGUED).** The 0.86 that `VEIL_SHARE_MAX` = 0.9 was set against was read on this capture's
veiled band, which the lamp inflated; the mid-level rule's case (the green ground) is on the same capture. Neither
is established for an evenly lit step.

## 7. Verdict on the three questions (E)

1. **Not into main as it stands; keep it a patch on record** (the branch and its exe). It is clean code with off
   identity, but its one clear win sits on a capture whose veil the failing lamp largely made (by the model), and
   on the five published pictures it does not make a picture visibly better at the owner's sizes while it makes
   four visible harms of one class.
2. **The next stage, worth building only after a gate.** Gate: an evenly lit capture with a dark near surface
   in front of a bright far one (a re-shoot with a steady lamp, or `s2`). If today's veil there is under a third of
   the close-up's at 16 to 32 px, stop: the lamp was the cause, and a per-plane photometric gain (the hunt's lamp
   steadiness item) is the cure instead. If the veil holds: the admission rule (own-surface side test, no label
   across a far strip), a two-cell feather at non-step boundaries, the constants read on at least three captures,
   plant tests for the seam and the notch, then the five pictures again with the hunt and the Web-size table. A GPU
   form comes only after that passes. Negative if harms remain after the admission rule, or the gain stays under
   about 2 codes at Web size on the published pictures.
3. **For the owner:** on your published pictures it changes almost nothing you could see at your export sizes and
   cuts a dark notch where it acts hardest; its one clear win, the haze at the close-up weevil's eye, was largely
   made by the failing lamp.
