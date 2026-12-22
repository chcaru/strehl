# qf-flakeline: the dark line round bright flakes with highlight groups

> **Status, 2026-12-22: reviewed** ([reviews/qf-flakeline.md](reviews/qf-flakeline.md)): `rank` is not fit in
> this form. Two revised forms were tried by the author and are not fit either (section 9). The code of this
> lane is not on main; it is on the branch `impl/qf-glintsquares` at `424552f9e`, and the engine there has
> not changed since.

Ledger row `quality-fixes-qf-flakeline-2026-12-22`. Branch `impl/qf-glintsquares`. Author-run. `rank`
was reviewed on 2026-12-22 and is not fit in this form. Scripts, tables and crops in [qf-flakeline/](qf-flakeline/).

**In short.**

- **After the review: `rank` is not fit.** It darkens the brightest places of the dragonfly. Two forms that
  follow
  evidence of focus were tried and neither holds every condition, so neither is in the engine. Section 9.
- The dark line and the darker inside come from the merge, not from the raws. Where a 0.6 s sample replaces
  a 6 s one, the fold is told a noise about ten times larger. So it marks down the plane in focus where it
  is brightest. Out-of-focus planes take its place, and the restoration draws a thin line at the step.
- `STREHL_HIGHLIGHT_VARIANCE=rank` (off unless set) keeps the honest noise for "is this detail real" and
  changes only the rank between planes. Outline with a dark line: 20.8 % to 1.9 % (raws 0.9 %). Light inside
  the flakes over the raws: 0.843 to 1.075.
- The largest gain is on the green scarab (exposure ratio about 80): light inside three bright places 0.80,
  0.88 and 0.65 of the raws by default, 0.97, 1.09 and 0.98 with `rank`. Dark holes and blocky patches go.
- **Harm that stays, on the green-gold scarab:** 2.9 % less light over 0.75 of the pin than the default, and
  one pale knob about 8 px wide beside a white band, near (5354, 4773).
- **One constant, `RANK_GROWTH` = 4, was chosen on that one stack. Nothing derives it.** Section 6 names the
  stacks that had no part in it.

## 1. The defect, and which stage makes it

Input: the jewel beetle, first pass (`stack-1797937805213-651`, four-shot, 107 planes at 6 s, a 0.6 s
highlight group on every second plane), a copy of the finish lane's warp map for each arm, GPU fold.
Runner and resolved environment: `qf-flakeline/run.py`, `BASE`. Places: the flakes round (3280, 5095) and
the rim round (2050, 1150). Master hashes and builds: `tables/renders-ledger.txt`.

`line.py` reads camera green outward from the flakes' outline (696 px). A dark line is a minimum within
6 px that is followed by a rise of over 15 %. MEASURED:

| Arm | Outline with a dark line | Light 6 to 12 px inside, over the 0.6 s raws |
| --- | --- | --- |
| 0.6 s raws, plane 74 | 0.9 % | 1.000 |
| 6 s raws, plane 74 | 0.9 % | 1.012 |
| default (`d8cc0d6c`, the finish lane's master) | 20.8 % | 0.843 |
| glint layer off | 20.8 % | 0.843 |
| no split | 20.8 % | 0.843 |
| `STREHL_GLINT_LAYER_RIM=measured` | 20.8 % | 0.843 |
| restoration off | 0.6 % | 0.824 |
| highlight groups left out | 0.6 % | 1.055 |
| `STREHL_HIGHLIGHT_VARIANCE=base` | 1.3 % | 1.087 |
| `rank`, growth 1 (`26450f89`) | 1.9 % | 1.077 |
| **`rank`, growth 4, the final form (`f60ff952`)** | **1.9 %** | **1.075** |

- The input that fails this count is the default, 20.8 %. Its floor, on raws that have no line, is 0.9 %.
- **The line is not in the raws (MEASURED).** The two exposures agree within about 1 % where neither is
  pinned. The darker inside is wrong too: 0.76 in the 6 s raws, 0.63 in the default master.
- **Two stages (MEASURED).** The fold loses the light. The restoration then draws the thin line: with it
  off the line is gone and the inside is still dark. With the light kept, the restoration draws no line.
  An earlier message of this lane named the fold alone. That was incomplete.
- The restoration lifts the light inside by 5 to 9 % in every arm where the fold keeps it. That is not
  part of this defect and was not looked into.

## 2. Cause

- A site near the 6 s limit is replaced by the 0.6 s sample times the exposure ratio `k`. Its noise
  variance is then about `k` times that of a 6 s sample of the same light.
- The fold weighs a plane by its detail over its noise, to the 4th to 8th power. So the sharp plane,
  which is the bright one, is marked down by the exposure ratio. Planes out of focus, not bright enough to
  be replaced, are not. They win, and they are darker there.
- MEASURED by one arm: `base` tells the fold the noise a 6 s sample would have. Nothing else changes, and
  the light comes back.

**Why the light is lost where nothing is pinned (MEASURED, `reach.py`, plane 74).** Two reasons.

- A site is replaced when the brightest sample in an 8 px window passes 0.75 of the pin. All six places
  of the finish lane lie inside that area, with weights 0.15 to 1.0.
- The loss spreads through the coarse levels. Mean loss against `base`, in parts of white, by distance outside
  the replaced area: 0.22 inside it, 0.04 at 0 to 3 px, 0.02 at 3 to 5, 0.013 at 5 to 8, 0.005 at 8 to 12,
  under 0.001 beyond.

## 3. Prior art

- The variance came with plan X4 on 2026-11-24 (commit c1ddc101d;
  `docs/proposals/2026-11-subject-highlights-and-detail-plan.md`,
  "Noise"): "The same injected model, evaluated on the companion's raw sample and scaled by the ratio
  squared. One model, no private estimate." The election was left as it was, on purpose (M54). The gates
  were pinned sites, the hand-over ratio and equality of the two folds. No gate compared a glint's light
  with the raws. VERIFIED by reading.
- The same fault was met once, in the glint layer (`experiments/software-round-2026-12-07/gs3b.md`, "Two
  weights I tried and dropped"): dividing by this variance "divides the in-focus frame's weight down". It was
  solved there for the layer's own weight. The fold was not looked at.
- SYNTHESIS fact 685 (M54) had said the general thing: at a glint the frame in focus is the brightest, so
  a rule that marks down bright frames darkens real highlights.
- Uses of the variance in the fold: the evidence, the gate, the rank between planes, and the ensemble
  test. The rank is also the averaging weight: the fold has one weight, not two. The glint layer reads the
  level 0 variance as well. The restoration does not read it. VERIFIED by reading `pyramid.rs`, `fold.wgsl`.

## 4. The forms tried, and the one kept

`k` is the exposure ratio, `r` the light over the pin. "Gate" is the test that detail stands above noise.

| Form | What the fold is told | Result (MEASURED) |
| --- | --- | --- |
| `base` | a 6 s sample's noise everywhere, gate included | proves the cause; not honest: a flat bright area keeps 1.17 of one plane's noise instead of 0.35 |
| 1 (66ceec4f1) | gate honest; the weight divided by a capped noise floor | glow beside the flakes: 16.4 at 6 to 8 px out, raws 14.0 (x 1000) |
| 2 (8e60f3614) | gate honest; evidence above it in units of at most a 6 s sample's noise at the pin | good on the beetle; 5033 px of false light on the green-gold scarab (`blotch.py`; the default 0) |
| 3 (30e79ee7c, growth 1) | as 2, the unit growing with `r (1 + g (r - 1))`, `g` = 1 | good on two stacks; two pale knobs on the green-gold scarab |
| **3 (424552f9e, growth 4)** | the same, `g` = 4 | **kept**; one faint knob |

**Why this form (DERIVED).** Two questions had shared one number. "Is this detail or noise" needs the sample's
own noise, and keeps it: the gate, the ensemble test and the glint layer are untouched. "Which plane is in
focus" should not depend on which exposure held the light. So above the gate, a replaced sample counts as a
6 s sample would. That alone lets bright out-of-focus glow win beside a band far over white. The growth term
marks light down again as it goes far over the pin, and the unit never exceeds the sample's own noise.

**The growth sweep, green-gold scarab (MEASURED).** `edge.py` counts px at the band's dark edge over the short
raws by 0.05 of the pin. `truth2.py` gives light over the short raws at A (4544, 2464), B (4848, 4552),
C (4912, 4760) and D (5360, 4832).

| Arm | False light, px | A | B | C | D |
| --- | --- | --- | --- | --- | --- |
| default | 9 | 0.842 | 1.004 | 0.954 | 0.928 |
| growth 0 | 2382 | 1.074 | 1.014 | 0.973 | 0.954 |
| growth 0.25 | 714 | 1.057 | 0.967 | 0.925 | 0.895 |
| growth 0.5 | 381 | 1.043 | 0.958 | 0.907 | 0.883 |
| growth 1 | 173 | 1.020 | 0.972 | 0.912 | 0.898 |
| growth 2 | 63 | 0.990 | 0.986 | 0.928 | 0.913 |
| **growth 4** | **18** | **0.962** | **0.993** | **0.939** | **0.919** |
| `base` | 1612 | 1.043 | 1.014 | 0.973 | 0.959 |
| groups left out | 2658 | 0.906 | 0.239 | 0.249 | 0.269 |

- The input that makes the count fail: groups left out, 2658 px.
- An earlier count (`blotch.py`, threshold 0.15 of the pin) read 22 px at growth 1 and was reported as a pass.
  The developed picture showed the knobs. The threshold was too high for a dark area; `knob.py` (0.03 and 1.5 x)
  and `edge.py` replace it. `knob.py` reads 0, 134, 45 and 1 px for the default and growths 1, 2 and 4. It
  reads almost nothing at growth 4 although the knob can be seen. The developed pair decides, not a count.

## 5. Harm, and the input that makes each measure fail

| Measure | Result with `rank`, growth 4 | The input that fails it |
| --- | --- | --- |
| flat bright area, noise over one plane's (unit test, ratio 50) | 0.360 at 2.0, 0.9 and 0.6 of the pin; default 0.351 | `base`: 1.17 |
| flake light (unit test, ratio 10) | 1.006; `base` 1.011 | default: 0.923 |
| dark line on the beetle | 1.9 % | default: 20.8 % |
| violet dots at the rim (2050, 1145), px and excess | 31 and 2.0 | default: 137 and 21.9 |
| light 6 to 8 px outside the flakes, x 1000 (raws 14.0) | 13.8 | form 1: 16.4 |
| false light at a depth step beside a band far over white | 18 px | groups left out: 2658 px |
| light over 0.75 of the pin, green-gold scarab, whole picture | **0.971 of the default's** | growth 1: 0.953 |

- **The knob.** At (5354, 4773) on the green-gold scarab, about 8 px wide, faint in the developed picture
  ([pair-ggsD-growth-400.png](qf-flakeline/crops/pair-ggsD-growth-400.png), and
  [at 4 x](qf-flakeline/crops/pair-ggsD-growth-80x4.png)).
- **The lost light.** That beetle's bands far over white lose 1 to 2 % against the default at the three places
  B, C and D, and 2.9 % summed over the picture.
- **False colour on one glint** near (4936, 4710), a few blue and yellow px at its edge
  ([ggs-C5.png](qf-flakeline/crops/ggs-C5.png)). By eye the default has a few, growth 1 the most, growth 4
  fewer than growth 1 and more than the default. The glint is also narrower than the default's. The short raws
  of plane 96 show it wider and without specks. Not counted.
- **One glint stays broken** on the beetle's antenna, (8046, 784). See section 7.
- **Away from bright light nothing much moves (MEASURED, `harm.py`, beetle at growth 1).** Over 60 px from light
  over 0.6 of the pin, light and fine energy equal the default's to four decimals.

**The finish lane's five places (`places.py`, beetle, parts of the pin).** Each master cell gives the
master's own
green, as the finish lane reads it, then camera green. The raws are camera green, so the second figure is the
like-for-like one.

| Place | 0.6 s raws x 10 | default | `rank`, growth 4 | groups left out |
| --- | --- | --- | --- | --- |
| (3310, 5075) | 0.875 | 0.589 / 0.616 | 0.912 / 0.947 | 0.894 / 0.897 |
| (3265, 5030) | 0.740 | 0.546 / 0.573 | 0.707 / 0.725 | 0.712 / 0.721 |
| (3250, 5115) | 0.576 | 0.480 / 0.499 | 0.654 / 0.673 | 0.651 / 0.666 |
| (3260, 5170) | 0.649 | 0.585 / 0.608 | 0.668 / 0.695 | 0.676 / 0.705 |
| (3245, 5145) | 0.525 | 0.501 / 0.520 | 0.580 / 0.603 | 0.590 / 0.610 |
| burnt, (3290, 5050) | 1.176 | 0.850 / 0.883 | 1.170 / 1.210 | 1.048 / 1.048 |
| control, (7300, 900) | 0.056 | 0.055 / 0.051 | 0.055 / 0.051 | 0.055 / 0.051 |

- Like for like, `rank` stands 2 % under to 17 % over the raws at the five places. The two highest, (3250, 5115)
  and (3245, 5145), stand as high with the groups left out, so that excess is not the switch's doing.
- (3245, 5145) was at raw level by default (0.520 against 0.525). There the switch adds light the raws do
  not have.

## 6. The other stacks, and the constant

**Green scarab** (`stack-1796268703331-23913`, ratio about 80), light over its own short raws:

| Place | default | growth 1 | growth 4 |
| --- | --- | --- | --- |
| (3888, 5136) | 0.802 | 1.012 | 0.974 |
| (4590, 3750) | 0.884 | 1.085 | 1.085 |
| (2740, 4512) | 0.653 | 1.019 | 0.982 |

No false light at the three places, by `blotch.py`, whose threshold is known to be high. By eye the default has
dark holes and blocky patches; `rank` has none.

**Limits of the evidence.**

- `RANK_GROWTH` = 4 was chosen on the green-gold scarab (`stack-1796516720085-650`), by that one edge and the
  light at four places. The jewel beetle and the green scarab were then only checked with it.
- **Held-out stacks.** The glitter weevil, the dragonfly and night 11's close-up had no part in the choice of
  the constant. The dragonfly was then used in the review and in section 9, so it is no longer held out. The
  same holds for any other stack with highlight groups, and
  for the beetle's passes 2 and 3. A reviewer should use these.
- The dark-line count does not work on the scarabs: their raws alone read 30 to 68 %. Light over the raws and
  false light stand in for it there.
- The four-shot CPU fold was not run on a stack: it does not fit this PC's limits. The device and CPU folds
  agree bit for bit in the unit tests, with a cap that changes the weights.

**Finished pictures.** Native 400 px, the owner's own edits and export presets, light over 203 nits, clipped.

| Picture | Files in `qf-flakeline/crops/` | What it shows |
| --- | --- | --- |
| Beetle, HDR (final form) | `pair-flakes-growth4-400.png`, `pair-rim-growth4-400.png` | the thin line is gone; the violet dots are weaker, not gone |
| Beetle, Web (growth 1) | `pair-web-flakes-400.png`, `pair-web-rim-400.png` | at the flakes, no difference seen |
| Green scarab, HDR (final form) | `pair-gsG-growth4-400.png`, `pair-gsE-growth4-400.png` | holes and blocky patches gone |
| Green-gold scarab, HDR (growths 1, 2, 4) | `pair-ggsD-growth-400.png`, `pair-ggsA-growth-400.png` | the knobs; the brighter glint |

The pairs named `pair-<place>-400.png` without a growth are the same places at growth 1.

## 7. What the result says about the merge, and a lead

**Where a replaced plane meets one that is not.** The coordinator's reading: in a flake the replaced plane
is the
one in focus and must win; in the glow beside a band it is the one out of focus and must lose; the sample's own
level cannot tell the two apart. `planes.py` supports it at the knob (MEASURED, 10 px patch at (5354, 4773)):

| Plane | Light, short raws | Replaced | Fine detail over light |
| --- | --- | --- | --- |
| 80, out of focus | 0.180 | 16 % | 0.051 |
| 98, near focus | 0.034 | 0 % | 0.123 |

**A case it does not cover.** At (4544, 2464) every plane is replaced, and the default still loses the light
(0.842). No unreplaced plane is there to win. How the light is lost at such a place is an open question.

**It is not the ensemble gate, for the part `rank` gives back.** That gate puts the plain mean of all planes
where
the whole stack looks like noise, and was a fair suspect. But `rank` does not change its inputs (VERIFIED by
reading `fused_pooled_level` and `fold.wgsl`: `z` still divides by the sample's own noise). The logs agree
(MEASURED, `tables/ensemble-gate.txt`): the share of each band that the gate averages is the same to the last
printed digit for the default, growths 1 and 4 and `base` on all three stacks. That is a figure for the whole
picture, not for one place; the reading is the stronger evidence. So the light `rank` returns at (4544,
2464) and on the green scarab
was lost in the weights. Whether the gate costs part of what is still missing is open.

**A place the fix does not explain or cure.** The defect hunt on the beetle (lane `qf-javanicahunt`, its
figures,
not measured here) looked at 642 bright glints of the first pass. The highlight groups break one of them to the
eye: a white glint on the antenna at (8046, 784) comes out as a patchwork of red and blue with rings. With
`rank`,
growth 4, it is brighter and less red, but still broken. The hunt's figure for colour disorder is 0.065 without
groups, 0.184 with them and 0.220 with the fix, so by that count the fix is a little worse. The hunt's crop
agrees
by eye. The glint sits on a thin free part, so the 6 s and 0.6 s frames may not agree there because it moved
between them. That is a guess (ARGUED); nobody has compared the two exposures at that place.

**Lead, not built (ARGUED).** Let the relief follow evidence of focus: give a replaced sample the 6 s yardstick
only as far as that plane also holds fine detail near the site.

- The fold runs from fine to coarse and already carries each level's evidence into the next. So the coarse
  levels
  can see the fine ones, but only in noise units, where the replaced plane is already marked down.
- It would need a second carried figure per plane: fine detail over light, free of the noise. Per level that
  is one
  more reduction and one more working buffer, on the device and on the CPU, and the same sum in both.
- The first level has nothing finer to look at and needs its own rule.
- It must also be tested where every plane is replaced, which the reading above does not explain.

**Other forms not built.** A principled treatment would rank planes on detail with its noise share removed,
not on
a ratio of detail to noise. Noise would then gate, but not rank. This touches Q49 and Q59 of the hunt log (false
glare beside bright glints). Today the default's penalty on short samples happens to hold back out-of-focus glow
beside bands far over white, so any such change must be tested at the green-gold scarab's band.

## 8. Builds, identity and commands

Final form: commit **424552f9e**, `strehl-cli-flakeline-424552f9e.exe`, sha256
`245d453c4cdde4629393980f473ca7b937d204eab2b6957ee7dee65f5f0fde7e`, in the lane's scratch, `flakes/bin/`.
MEASURED on that program:

| Stack | unset | the reference it must equal | `rank` |
| --- | --- | --- | --- |
| jewel beetle, first pass | `d8cc0d6c4dcadf16` | `d8cc0d6c4dcadf16`, the finish lane's | `f60ff952f44fa559` |
| green-gold scarab | `704a43aa6ca53337` | `704a43aa6ca53337`, candidate 23's program | `52f9dece16a5deea` |
| green scarab | `af2f8af5f5405132` | `af2f8af5f5405132`, the re-stack's | `cff3c324cbd482ba` |

- Hashes are the first 16 digits of the linear master's sha256. The three `rank` masters equal those of the
  sweep build, so every growth 4 figure above holds for the commit.
- The green-gold reference was rendered for this check with candidate 23's packaged program (arm `ggs-c23`): the
  published master of that stack is from an older version.
- **A misspelt value stops the render:** `STREHL_HIGHLIGHT_VARIANCE=rnak` gives exit 1 after 1 s, names the
  switch
  and its three values, and writes no master.
- Tests on that commit: `strehl-gpu` test `fold` 5 passed (the device and CPU folds bit for bit, also with a
  cap);
  `strehl-cli` `highlight_fusion` 34 passed, 2 ignored; `strehl-core` `pyramid::` and `session_fusion` 153
  passed,
  1 ignored. The whole `strehl-core` suite was started once and hit a 170 s limit before its end, with no
  failure
  up to there.
  Clippy with `--lib --bins --tests` on `strehl-core`, `strehl-gpu` and `strehl-cli` exits 0 with no warning
  on a
  line this branch changed (`-D warnings` was not used: the base has warnings of its own). With
  `--all-targets` two
  examples, `build-gatefloor` and `build-demosaic-truth`, do not compile: `ui-progress.rs`, which this
  branch does not
  touch, names a type they lack. The base was not built to confirm that it fails the same way.
- `check-defaults.py` finds no undeclared switch.

The growth 1 program, handed to the finish lane for the three-pass beetle: commit 30e79ee7c, sha256
`c4b434aa7e8d7b713fe42c275dc4fc083d7e40ddb0f147f416a72dc0500a734b`. Its unset masters equal the same three
references. Its beetle `rank` master is `26450f89983aa485`. That commit's `strehl-core` tests did not compile (a
test's settings lacked the two new fields); addfbe1ec mends it.

One command makes any arm: `python -I run.py <batch file>`, one line per arm. The lines, with every setting that
differs from `run.py`'s `BASE`, are in [arms.txt](qf-flakeline/arms.txt). Masters, builds, exit codes and memory
are in [renders-ledger.txt](qf-flakeline/tables/renders-ledger.txt). Every render's log stays in the lane's
scratch, `flakes/runs/<tag>/render.log`. Masters identical to one that is kept were deleted;
`master-removed.txt`
in the run's folder names the copy. The seconds in the ledger are not timings to quote: other work ran beside
them. In the ledger and the tables `rank` means form 1, `rank2` form 2, `rank3` growth 1, and `g25` to
`g400` the
sweep.

**Not done here.** Rule 51 timings (the coordinator schedules them), an independent review, passes 2 and 3
of the
beetle, and `rank` on a three-pass stack.

## 9. After the review: `rank` is not fit, and evidence of focus does not replace it

**The review's verdict on `rank`: not fit in this form.** It stays behind its switch. On the dragonfly
(`stack-1795713444768-14989`, exposure ratio 52, held out until then) it darkens the brightest places. Of 23
places over 10 times the pin, 19 fall under 0.9 of the raws; the default has none. The cause is right and is
confirmed from the code (VERIFIED by reading): the relief falls as the light rises, so a sharp plane at 8 times
the pin loses to a replaced plane near the pin. The three stacks of sections 5 and 6 could not show it. The
beetle has nothing over 2.2 times the pin, and no place on the green-gold scarab peaks over 10.

**What was tried.** Two forms, both in [focus-form.diff](qf-flakeline/focus-form.diff). Neither is in the engine.

- **`focus`.** A replaced sample is judged by the 6 s yardstick in full at the finest level. At each coarser
  level
  its evidence may rise only to `gate + support x (the finer levels' pooled evidence, less their gate)`. It
  never
  falls below the default's evidence. One number, `support`. No new buffer and no new pass.
- **Combined.** The larger of `rank`'s evidence and `focus`'s at support 1. This form was chosen after seeing
  the four stacks. No further form was tried, because each one weakens the test.

**In short: no form holds every condition.** The beetle needs a support of about 16, and the green-gold scarab's
knob needs about 1. The combined form still darkens the dragonfly.

### The review's conditions, on the dragonfly

MEASURED with the review's own scripts and its own scan of the raws, so not independent of it. `conds.py`
adds the
place by place lines. "Growth 0" is the constant relief: the default's order between two replaced planes.

| Condition | default | `rank` | growth 0 | `focus` 1 | `focus` 4 | `focus` 16 | combined |
| --- | --- | --- | --- | --- | --- | --- | --- |
| a, by the letter: of 23 places over 10 x the pin, off the default by over 3 % | 0 | 20 | 10 | 19 | 21 | 21 | 15 |
| of those, darker than the default | 0 | 20 | 1 | 0 | 0 | 0 | 14 |
| a, under 0.9 of the raws | 0 | 19 | 0 | 0 | 0 | 0 | 4 |
| a, against the raws: mean log error | 0.036 | 0.167 | 0.020 | 0.024 | 0.041 | 0.046 | 0.080 |
| b, places under 2 x the pin, median light over the raws (0.97 or more) | 0.724 | 0.992 | 1.007 | 0.973 | 0.983 | 1.002 | 0.998 |
| c, new false light, px (3,832 or less) | 0 | 3,832 | 23,128 | 2,080 | 3,720 | 7,388 | 4,960 |
| d, new smear or hollow, finished pair, by eye | none | both places | not made | none seen | not made | tail | body and tail |

- **Condition a, both ways.** By the letter every form fails. Against the raws, `focus` 1 is nearer than the
  default. All 19 of its places that move by over 3 % get brighter, by 7 % at most. The reviewer decides which
  reading stands.
- **Condition d.** `focus` 16 spills light over the tail plate's rim at (9304, 1872). The combined form keeps
  `rank`'s two smears at the body, near (6365, 1625) and (6500, 1535), and dims the tail plate (0.77 of the
  raws) and
  the body's facet (0.76). Pairs: [tail](qf-flakeline/crops/pair-dfly-tail-400.png),
  [body](qf-flakeline/crops/pair-dfly-body-400.png) (white at 677 nits),
  [a place the default loses](qf-flakeline/crops/pair-dfly-gain-400.png) (white at 203 nits). HDR preset, native.
- **This lane's own reading** uses the other raw reference (detail alone), cuts places at half their peak and
  smooths half as much. It finds 30 places over 10 times the pin and gives the same order with smaller steps:
  default 0.957, `rank` 0.926, `focus` 1 0.963, `focus` 16 0.966, combined 0.934. Under 0.9: 3, 10, 3, 3 and 6.
  Under 1 time the pin that reference is not usable: it reads 0.09 to 0.18 for every arm.
- **A measure that proved nothing.** This lane's own count of false light (10 % over the brightest raws
  within 12 px)
  reads 0 px for every arm, growth 0 included. It never fired, so it is no evidence. Condition c rests on the
  review's count alone.

Light over the raws by class, medians over the replaced area. Classes are parts of the pin.

| Dragonfly | 0.5 to 0.75 | 0.75 to 1 | 1 to 1.5 | 1.5 to 2.5 | 2.5 to 5 | 5 to 10 | places nearer / further by over 3 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| default | 0.785 | 0.808 | 0.876 | 0.943 | 0.984 | 1.001 | |
| `rank` | 0.895 | 0.835 | 0.799 | 0.803 | 0.849 | 0.906 | 91 / 26 |
| `focus` 1 | 0.906 | 0.923 | 0.956 | 0.988 | 1.011 | 1.020 | 106 / 8 |
| `focus` 4 | 0.974 | 0.988 | 1.009 | 1.020 | 1.029 | 1.033 | 106 / 14 |
| `focus` 16 | 1.015 | 1.021 | 1.030 | 1.029 | 1.029 | 1.027 | 106 / 15 |
| combined | 0.949 | 0.922 | 0.899 | 0.904 | 0.942 | 0.977 | 100 / 16 |

Native figure at (7976, 1062), raws beside the arms: [dfly-7976-forms.png](qf-flakeline/crops/dfly-7976-forms.png).

### What each form keeps of `rank`'s repairs, and the sweep

MEASURED by `line.py`, `truth2.py`, `edge.py` and `knob.py`, the measures of sections 1, 4 and 5.

| Measure | raws | default | `rank` | `focus` 1 | `focus` 4 | `focus` 16 | combined |
| --- | --- | --- | --- | --- | --- | --- | --- |
| beetle, outline with a dark line | 0.9 % | 20.8 % | 1.9 % | 20.3 % | 16.1 % | 3.0 % | 1.9 % |
| beetle, light inside the flakes | 1 | 0.843 | 1.075 | 0.847 | 0.882 | 0.981 | 1.076 |
| green scarab (3888, 5136) | 1 | 0.802 | 0.974 | 0.779 | 1.033 | 1.053 | 1.013 |
| green scarab (4590, 3750) | 1 | 0.884 | 1.085 | 1.085 | 1.085 | 1.085 | 1.085 |
| green scarab (2740, 4512) | 1 | 0.653 | 0.982 | 0.789 | 1.041 | 1.061 | 1.027 |
| green-gold scarab (4544, 2464) | 1 | 0.842 | 0.962 | 0.864 | 0.998 | 1.068 | 1.031 |
| green-gold scarab, false light at the band, `edge.py`, px | 0 | 9 | 18 | 8 | 489 | 1794 | 19 |
| the same, `knob.py`, px | 0 | 0 | 1 | 0 | 472 | 1807 | 15 |
| flat bright area, noise over one plane's (unit test) | | 0.351 | 0.360 | not run | not run | 0.351 | not run |

- **The range is not narrow but empty.** The knob is clean at 1 and spills at 4. The beetle's line is still
  there at 4
  and nearly gone at 16. Support 64 was planned and not run: 16 already fails at the knob and at condition c.
- **The knob, plainly (ARGUED):** `focus` does not separate the glow beside the band from the dark plane in
  focus. At
  (5354, 4773) the glow holds about as much fine detail in units of noise as the sharp plane does.
- **Why the beetle needs so much support (ARGUED).** Its flakes are in focus but have mostly shape and only
  faint fine
  detail. A rule that asks finer levels to bear out the coarse ones gives them little. The haze lane met the
  same
  limit with its own rule. The unit test's smooth flake agrees: `focus` 16 returns 0.960 of the light,
  `rank` 1.006,
  the default 0.923. That test's limit is 2 %, so it fails in the diff, and it is left failing there.
- **The haze lane's warning, checked.** `focus` only limits the relief. It cannot mark a sample down below the
  default, so the halo and the coarse errors of that lane's hard rule cannot arise (VERIFIED by reading). On
  dark
  ground 12 to 120 px from bright things the mean light stays within 0.0004 of the pin of the default's on the
  dragonfly for `focus`, and within 0.00003 on the green-gold scarab. A smooth bright replaced surface on the
  green-gold scarab (692 px) reads 0.987 of the raws in the default and 0.986 to 0.987 in every arm. The
  beetle and the
  dragonfly have no such surface by that count, so this check rests on one small place.
- Figures: [the beetle's flakes](qf-flakeline/crops/jav-flakes-forms.png),
  [the knob](qf-flakeline/crops/ggs-knob-forms.png).

Light over the raws by class on the other three stacks, and places nearer / further from the raws by over 3 %:

| Jewel beetle | 0.5 to 0.75 | 0.75 to 1 | 1 to 1.5 | 1.5 to 2.5 | 2.5 to 5 | 5 to 10 | nearer / further |
| --- | --- | --- | --- | --- | --- | --- | --- |
| default | 0.806 | 0.751 | 0.826 | 0.914 | - | - |  |
| `rank` | 0.970 | 0.970 | 0.953 | 0.889 | - | - | 8 / 0 |
| `focus` 4 | 0.881 | 0.792 | 0.895 | 0.968 | - | - | 7 / 0 |
| `focus` 16 | 0.963 | 0.888 | 1.002 | 0.999 | - | - | 8 / 0 |
| combined | 0.974 | 0.977 | 0.967 | 0.931 | - | - | 8 / 0 |

| Green-gold scarab | 0.5 to 0.75 | 0.75 to 1 | 1 to 1.5 | 1.5 to 2.5 | 2.5 to 5 | 5 to 10 | nearer / further |
| --- | --- | --- | --- | --- | --- | --- | --- |
| default | 0.904 | 0.907 | 0.931 | 0.960 | 0.982 | 0.987 |  |
| `rank` | 0.917 | 0.871 | 0.867 | 0.907 | 0.971 | 0.987 | 4 / 9 |
| `focus` 1 | 0.940 | 0.939 | 0.956 | 0.976 | 0.988 | 0.986 | 5 / 0 |
| `focus` 4 | 0.978 | 0.980 | 0.989 | 1.000 | 0.995 | 0.983 | 10 / 1 |
| `focus` 16 | 1.008 | 1.011 | 1.009 | 1.016 | 1.011 | 0.988 | 12 / 2 |
| combined | 0.962 | 0.929 | 0.923 | 0.939 | 0.979 | 0.986 | 8 / 3 |

| Green scarab | 0.5 to 0.75 | 0.75 to 1 | 1 to 1.5 | 1.5 to 2.5 | 2.5 to 5 | 5 to 10 | nearer / further |
| --- | --- | --- | --- | --- | --- | --- | --- |
| default | 0.943 | 0.959 | 0.977 | 0.992 | 0.990 | - |  |
| `rank` | 1.001 | 1.001 | 1.000 | 0.997 | 0.991 | - | 567 / 24 |
| `focus` 4 | 1.006 | 1.007 | 1.006 | 1.006 | 1.002 | - | 579 / 16 |
| `focus` 16 | 1.007 | 1.008 | 1.007 | 1.007 | 1.003 | - | 579 / 16 |
| combined | 1.006 | 1.005 | 1.004 | 1.003 | 0.999 | - | 578 / 14 |

**A small gain, little harm seen (MEASURED, not proposed as a cure).** At support 1, `focus` stands nearer
the raws
than the default at 106 places of the dragonfly and further at 8, and at 5 and 0 on the green-gold scarab.
On the green
scarab it is no cure: (3888, 5136) reads 0.779, a little under the default's 0.802, and (2740, 4512) only
0.789. The finished
dragonfly shows a few pale specks low in the tail plate that the default does not have. It does not mend the
beetle's dark line, which is the defect this lane was asked to mend.

### The reviewer's other form, and what it would cost

The form: sum replaced and unreplaced planes apart, each with the default's order inside, and weigh the two
sums at
the end. Not built.

- **Memory (DERIVED).** Per level the accumulator holds 29 numbers a site for 12 planes
  (`planning_accumulator_floats`:
  two per plane, one weight sum, four for the ensemble test). A second weighted sum and weight add 13. On the
  four-shot lattice of 4752 x 3168 sites with its coarser levels that is 1.04 GB an accumulator and 2.1 GB
  for the
  two half-stacks, on the 8,734 MB the device holds now. No second pass over the frames.
- **Condition a (ARGUED): likely to pass.** Between replaced planes the default's order stands, and it is
  right there.
- **Condition c and the knob: open.** Inside the replaced sum this is growth 0's order, and growth 0 spills
  23,128 px.
  Everything rests on the rule that weighs the two sums, and nobody has one yet. A site that is partly
  replaced, as
  many are at coarse levels, also needs a rule.
- **Condition e: possible.** Growth 0 returns the light at (4544, 2464), 1.074, with the default's order
  between replaced
  planes. So section 7's open question has part of an answer: the order among fully replaced planes is not
  what loses
  the light there.

### Beside the haze lane's finding

The haze lane measured, on a crop of the beetle, that beside flakes and rim the fold's levels 3 and 4 take
planes 0 to 6
while the fine levels choose 74 to 77, and that the default holds 0.82 of the rim's captured light there,
with the
highlight groups out of account (its figures, author-run, not measured here).

- **Repaired by the relief on the variance side:** all that this lane's counts can see of the dark outline
  and of the
  flakes' loss. With the groups left out the outline has no line (0.6 %) and the light inside is 1.055.
  `rank` gives
  1.9 % and 1.075. So nothing is left over there for a second cause, by these counts (MEASURED).
- **Not repaired, whatever the relief is:** the haze lane's loss beside the flakes and the rim. It is there
  without
  the groups, so it does not come from a replaced sample's noise.
- "The loss spreads through the coarse levels" in section 2 is the difference between the default and
  `base`, both with
  the groups in. It is the variance's effect carried outward, not a measure of the haze lane's fault.
- **For the haze lane, two lines.** The rule as built acts only on replaced samples: the relief applies only
  where a
  sample's own noise unit is over a 6 s sample's at the pin, and an unreplaced sample's never is. So it does
  nothing
  for haze that is there with the groups left out (VERIFIED by reading `Rank::evidence` in the diff).

### Builds and commands of this section

- `focus`: `strehl-focus.exe`, sha256 `c7cd26ee7b5d095d293c5e23d743caecd829a3e5c63dfaa2620f7f98cf044378`.
  Combined: `strehl-both.exe`, sha256 `d7d256020758bfc0eddf05643000cbad8db5ca83fc4c4d66639416360ce73d35`.
  Both are 424552f9e's
  engine plus the diff, in the lane's scratch, `flakes/../bin/`. The support came from a sweep variable,
  `STREHL_HIGHLIGHT_VARIANCE_SUPPORT`; a negative value means the combined form. Do not commit it as it is.
- Device and CPU folds agree bit for bit with both forms (`strehl-gpu` test `fold`, 5 passed). `strehl-core`
  `pyramid::`, 153 passed with `focus` before the combined form was added, not repeated after. `strehl-cli`
  `highlight_fusion`: 33 passed, 1 failed, the smooth flake above.
- Unset and `rank` were not rendered again with these two programs. The committed engine has not changed since
  424552f9e, so section 8's identities stand.
- Commands: `arms-focus.txt` (renders, scans, develops); results in `tables/renders-ledger.txt`, `cmp-*.log` and
  `conds-*.log`. `two.py` runs `compare.py` and then `conds.py`.
- **Unseen.** The dragonfly is no longer held out. This lane has not rendered these four with any of its
  forms: the
  glitter weevil, night 11's close-up, the butterfly and the scarab ladder of 2026-12-06.
