# Review of qf-flakeline: how the fold ranks a plane that a short exposure filled in

**Status: verdict NOT FIT in this form.** `STREHL_HIGHLIGHT_VARIANCE=rank` repairs places a little brighter than
white. It damages the brightest places on a subject its lane never saw, and the damage can be seen in the finished
picture. Off is off, so the branch does no harm behind its switch.

- **Dragonfly, held out.** Of 23 places that peak over 10 times the pin, 20 move away from the raws and none moves
  nearer. Their median light falls from 0.98 to 0.87 of the raws. Of 95 places that peak under twice the pin, 72
  move nearer and one away.
- **The stack the constant was chosen on gets worse too.** On the green-gold scarab 4 of 64 bright places move nearer
  the raws and 9 further. Light between 1 and 1.5 times the pin falls from 0.93 to 0.87 of the raws.
  Another capture of the same animal repeats it.
- **Four other stacks gain:** the green scarab and the beetle clearly, night 11 and the butterfly a little.
- **The cause the lane names is real.** This review found the same loss with its own reference, at places of its own.
- **The fault is in the form of the fix, not in the number 4.** One number per sample does two jobs. It gives a
  replaced plane relief against planes that are not replaced, which is wanted. It also marks the brighter of two
  replaced planes down, which is not, and which the default does not do.
- **No single value serves both jobs.** Growth 0 brings the brightest places back and lets six times as much false
  light in. Growth 1 has both faults.

**What to ask for.** Not another constant and not another formula of the same kind. A replaced plane needs relief
against planes that are not replaced, and two replaced planes need the default's order. With one number per sample
that is growth 0, and growth 0 fails on false light. Something new has to enter the ranking: which kind of plane a
sample competes with, or evidence of focus (section 6). A new form passes if:

| | Condition, dragonfly at the same settings | Default | `rank` now |
| --- | --- | --- | --- |
| a | Places peaking over 10 x the pin keep the default's light within 3 %; none under 0.9 of the raws | 0 under 0.9 | 19 of 23 under 0.9 |
| b | Places peaking under 2 x the pin keep the gain: median 0.97 of the raws or more | 0.66 to 0.73 | 0.99 |
| c | New false light no more than `rank` has | 0 | 3,832 px |
| d | No new smear or hollow at the tail and the body in the finished pair | none | both |
| e | The beetle's flakes and the green-gold scarab's band keep what the lane showed | | |

Reviewed: branch `impl/qf-glintsquares` at `c0c09b937`, code commit `424552f9e`. Reviewer's branch
`impl/qf-review-flakeline`, ledger row `quality-fixes-qf-flakeline-2026-12-22`. The lane's record is
[qf-flakeline.md](../qf-flakeline.md). "The pin" is the brightest level a base exposure can hold. "Replaced" means
that the short exposure stands in for the base exposure at a sample. Every number is MEASURED unless marked.

## Inputs, program, settings

Exposure ratios are the base over the longest highlight exposure, from each render's log.

| What | Identity |
| --- | --- |
| Reviewer's build of `c0c09b937` | `strehl-review.exe`, sha256 `cd575a29bacc14c3...` |
| The same source with the growth read from the environment | `strehl-sweep.exe` (`scripts/patch_sweep.py`), used for growths 0 and 1 only |
| Dragonfly | 151 planes; a short group on every 2nd plane, ratio 52 |
| Night 11's close-up | 64 planes at 8 s; a ladder of 1.3 s and 1/8 s on every 2nd plane, ratio 6.15 |
| Butterfly | 99 planes at 1 s; a ladder of 0.1 s and 0.01 s, ratio 10 |
| Green-gold scarab of 12-06 | 135 planes at 0.4 s; a ladder of 1/15 s and 1/125 s, ratio 6 |
| Glitter weevil | 199 planes, no highlight group at all |
| Jewel beetle, green scarab, green-gold scarab | the lane's own three stacks, one short group each, ratios 10, 75 and 6 |

Renders: `scripts/lockrun.py` holds the exact command. GPU fold, `STREHL_PIXEL_SHIFT=remosaic`, the desktop's
settings, `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`, an empty cache folder
and a map solved by this build. Other lanes used the PC at the same time (host load 45 to 84 % of the CPU). No time
in this record is a timing. Captures were only read.

What would count as a harm, and what would lead to which verdict, was written down before a held-out stack was
rendered ([expected-before-rendering.txt](qf-flakeline/tables/expected-before-rendering.txt)). FIT asked for no harm
that a person sees in the finished picture. NOT FIT was "a held-out stack is worse than the default in the finished
picture". The dragonfly has both visible gains and visible harms, so that line needed a judgement. The judgement is
NOT FIT, for two reasons. The harm falls on the brightest and most looked at places, where the default was right. And
no named part or limit cures it: the rule itself has to change, and a new rule needs its own proof.

## 1. Off is off

PASS. Masters of the reviewer's build with the switch unset, each with its own alignment solve:

| Stack | Reviewer's build, unset | Reference |
| --- | --- | --- |
| Beetle | `d8cc0d6c4dcadf16` | the same |
| Green scarab | `af2f8af5f5405132` | the same |
| Green-gold scarab | `704a43aa6ca53337` | the same |
| Dragonfly | `754588422a1482eb` | the same |
| Butterfly | `542524b15043f69c` | the same |
| Night 11 | `ca9b02613b9803ee` | `cc01f466981193a7` is listed; candidate 23's own program gives `ca9b02613b9803ee` at the same settings as here |

Candidate 23 does not contain the switch, so night 11 passes too. Why the listed hash differs was not found out. A
stored lens cutoff in that run's cache is likely (UNVERIFIED).

A misspelt value (`rnak`) stops the render: exit 1, no master, and the message names the three valid values. It stops
only when the preview pass begins, 24 s in, not at the start. With `rank`, the reviewer's build gives the lane's three
masters exactly (`f60ff952f44fa559`, `cff3c324cbd482ba`, `52f9dece16a5deea`).

Read in the code (VERIFIED): unset, the cap is `f32::MAX` (`highlight-fusion.rs`, `rank_variance`). `rank_unit`
(`pyramid.rs` line 3127) then returns two maxima, and `evidence` (line 6112) returns `e / unit` at its first test, as
before. What remains is one comparison per coefficient and two more numbers in the device's uniform. The capture
without a highlight group gets the same maxima even with `rank`.

## 2. The cause

**Read in the code (VERIFIED).** The fold's rank of a plane at a place is its fine detail's energy over the plane's
own noise unit (`evidence`), pooled from fine levels to coarse ones, less a gate of 2, to a power of 4 or more
(`select_weight`, line 6309). `fused_variance` (`highlight-fusion.rs` line 2953) gives a replaced sample about `k`
times the variance of a base sample at the same light, `k` being the exposure ratio.

**What follows (DERIVED, `scripts/weight.py`, [weight.txt](qf-flakeline/tables/weight.txt)).** For detail of relative
contrast `c` at light `r`, the default ranks an unreplaced plane by `c²r` and a replaced one by `c²r / k`. So a
sharp replaced plane loses against an unreplaced, out-of-focus one unless its contrast is about root `k` times
higher. That is the lane's story, and it is right. Between two replaced planes `k` cancels, and the brighter, sharper
one wins as it should.

**The fault, measured without the lane's tools.** `scripts/refscan.py` reads one shot of every plane that has a short
exposure and lays it on the picture's grid by the render's own map. It takes the light of the plane with the most
detail for its light, and measures the exposure ratios itself. `scripts/compare.py` compares a master with it.

| Check of the measure | Dragonfly | Beetle | Green scarab | Green-gold scarab | Butterfly | Night 11 |
| --- | --- | --- | --- | --- | --- | --- |
| Null: smooth places away from any replaced sample, light over the raws | 1.001 | 1.011 | 1.000 | 0.999 | 1.002 | **0.939** |
| Planted loss of 16 % at those places | 0.841 | 0.849 | 0.840 | 0.839 | 0.841 | 0.789 |

Night 11 fails the null by 6 %, and its colour fit is ten times worse than the others (0.10 against 0.01). So its
levels are not used below, only the change from one arm to the other. The cause was not found.

A first reference took the plane with the most detail, not detail over light. It picked bright blur and failed its
null (5 % off), so its results are void.

Light of the default over the raws, by the light in the raws:

| Light, parts of the pin | Dragonfly | Beetle | Green scarab | Green-gold scarab | Butterfly |
| --- | --- | --- | --- | --- | --- |
| 0.5 to 0.75 | 0.785 | 0.806 | 0.943 | 0.904 | 0.978 |
| 0.75 to 1 | 0.808 | 0.751 | 0.959 | 0.907 | 1.002 |
| 1 to 1.5 | 0.876 | 0.826 | 0.977 | 0.931 | 1.011 |
| 1.5 to 2.5 | 0.943 | 0.914 | 0.992 | 0.960 | 1.013 |
| 2.5 to 5 | 0.984 | none | 0.990 | 0.982 | 1.011 |
| 5 to 10 | 1.001 | none | few | 0.987 | 0.999 |

So the default loses light where it is near the pin, and little or nothing where it is far over it. There every plane
near focus is replaced, and `k` cancels. The table fits the derivation. On the green scarab the medians hide the fault:
between 1 and 1.5 times the pin 20 % of the pixels read under 0.85.

## 3. The subjects

**Places by their peak, `rank` against the default.** A place is 48 px or more over 0.6 of the pin. "Nearer" and
"further" mean by over 3 % of the light in the raws.

| Subject | Peak, parts of the pin | Places | Nearer | Further | Median light, default to `rank` | Under 0.9, default to `rank` |
| --- | --- | --- | --- | --- | --- | --- |
| Dragonfly | 0.6 to 1 | 52 | 38 | 1 | 0.731 to 0.992 | 34 to 4 |
|  | 1 to 2 | 43 | 34 | 0 | 0.658 to 0.988 | 30 to 8 |
|  | 2 to 5 | 35 | 17 | 2 | 0.875 to 0.976 | 20 to 14 |
|  | 5 to 10 | 16 | 2 | 3 | 0.982 to 0.961 | 4 to 3 |
|  | over 10 | 23 | 0 | 20 | 0.979 to 0.867 | 0 to 19 |
| Night 11 | 0.6 to 1 | 499 | 291 | 1 | 0.875 to 0.924 | 344 to 115 |
|  | 1 to 2 | 291 | 115 | 4 | 0.908 to 0.931 | 128 to 69 |
|  | 2 to 5 | 100 | 6 | 3 | 0.921 to 0.926 | 26 to 24 |
|  | 5 to 10 | 4 | 0 | 0 | 0.890 to 0.887 | 2 to 2 |
| Butterfly | 0.6 to 1 | 1521 | 400 | 84 | 1.002 to 1.020 | 267 to 33 |
|  | 1 to 2 | 1655 | 70 | 54 | 1.007 to 1.013 | 25 to 8 |
|  | 2 to 5 | 510 | 1 | 9 | 1.005 to 1.005 | 0 to 0 |
|  | 5 to 10 | 37 | 0 | 0 | 0.998 to 0.998 | 0 to 0 |
|  | over 10 | 1 | 0 | 0 | 0.951 to 0.938 | 0 to 0 |
| Beetle | 0.6 to 1 | 2 | 2 | 0 | 0.812 to 1.015 | 2 to 0 |
|  | 1 to 2 | 5 | 5 | 0 | 0.869 to 0.963 | 5 to 0 |
|  | 2 to 5 | 1 | 1 | 0 | 0.826 to 0.926 | 1 to 0 |
| Green scarab | 0.6 to 1 | 484 | 217 | 5 | 0.974 to 1.011 | 178 to 11 |
|  | 1 to 2 | 690 | 318 | 9 | 0.962 to 1.007 | 230 to 9 |
|  | 2 to 5 | 168 | 32 | 10 | 0.985 to 0.999 | 16 to 4 |
|  | 5 to 10 | 2 | 0 | 0 | 1.007 to 1.026 | 0 to 0 |
| Green-gold scarab | 0.6 to 1 | 22 | 2 | 0 | 1.002 to 1.008 | 2 to 0 |
|  | 1 to 2 | 22 | 2 | 1 | 1.000 to 1.000 | 3 to 2 |
|  | 2 to 5 | 13 | 0 | 5 | 0.998 to 0.948 | 1 to 2 |
|  | 5 to 10 | 7 | 0 | 3 | 0.974 to 0.941 | 0 to 0 |
| Same animal, 12-06 | 0.6 to 1 | 23 | 1 | 0 | 0.996 to 1.003 | 1 to 0 |
|  | 1 to 2 | 23 | 2 | 1 | 0.993 to 0.992 | 3 to 4 |
|  | 2 to 5 | 10 | 1 | 3 | 0.995 to 0.951 | 1 to 3 |
|  | 5 to 10 | 6 | 0 | 3 | 0.967 to 0.934 | 0 to 1 |
|  | over 10 | 4 | 0 | 1 | 0.964 to 0.955 | 0 to 1 |

- **Gain wherever the light is near the pin**, on every stack but the green-gold scarab, where it is small.
- **Loss far over the pin on three of the six stacks that have such places.** Over 5 times the pin: dragonfly 23 of 39
  further, green-gold scarab 3 of 7 and, on 12-06, 4 of 10, butterfly none of 38, night 11 none of 4,
  green scarab none of 2.
- **The exposure ratio does not sort the winners from the losers.** The green scarab at 75 gains and the green-gold one
  at 6 loses. So a limit on the ratio would not cure it.
- Why the butterfly's bright places are spared was not found. Its light over the pin sits in small scales with hard
  detail, the dragonfly's in smooth plates (ARGUED).

**Dragonfly, the whole picture.** Mean error over the replaced area: 0.104 of the pin by default, 0.145 with `rank`.
Light lost against the default: 20,512 px at 92 places. Light won back: 29,388 px. New false light: 3,832 px at 22
places. False colour: 972 px new, 1,884 px gone. Fine grain does not change. Over 120 px from a replaced sample the
largest change is 0.004 of the pin (table [cmp-dragonfly.txt](qf-flakeline/tables/cmp-dragonfly.txt)).

**Dragonfly, finished, HDR, the published edits.** Default left, `rank` right, one display transform. Crops marked
`light-x0.3` are shown at 0.3 of their light, because a plain display clips there and hides most of the harm.

| Place | What a person sees | Crop |
| --- | --- | --- |
| Tail plate (9304, 1872) | **Harm.** Streaks of the upper left half turn into smooth glow; dark blue hollows at the lower edge; glow past the rim on the right | [at 0.3](qf-flakeline/crops/dfly-tail_x9104_y1672_400x400_light-x0.3.png), [plain](qf-flakeline/crops/dfly-tail_x9104_y1672_400x400.png), [with the raws, linear](qf-flakeline/crops/dfly-tail-raws_x9134_y1702_340x340_linear.png) |
| Body (6390, 1472) | **Harm.** Lower half of the white facet gone, a magenta patch; two green-blue smears off the edge near (6365, 1625) and (6500, 1535) | [at 0.3](qf-flakeline/crops/dfly-body_x6190_y1272_400x400_light-x0.3.png), [plain](qf-flakeline/crops/dfly-body_x6190_y1272_400x400.png) |
| Triangle (7976, 1062) | **Harm.** The even bright triangle breaks into patches with square edges | [at 0.3](qf-flakeline/crops/dfly-tri_x7776_y862_400x400_light-x0.3.png), [with the raws, linear](qf-flakeline/crops/dfly-tri-raws_x7806_y892_340x340_linear.png) |
| Plates (2678, 2856) | **Gain.** Fuller, brighter, more structure | [plain](qf-flakeline/crops/dfly-gain_x2478_y2656_400x400.png) |
| Plates (6490, 2834) | **Gain.** Two plates that were dark in the middle fill in | [plain](qf-flakeline/crops/dfly-gain2_x6206_y2634_400x400.png) |

At Web size neither is seen unless a person is told where to look
([tail](qf-flakeline/crops/web-dfly-tail_x9104_y1672_400x400.png),
[plates](qf-flakeline/crops/web-dfly-gain_x2478_y2656_400x400.png)).

**Night 11, finished, HDR.** It has no published edits, so the weevil's were used. No harm was seen at the places that
measured worst ([here](qf-flakeline/crops/n11-harm_x2520_y5736_400x400.png)), and hardly any gain at the best
([here](qf-flakeline/crops/n11-gain_x1658_y5232_400x400.png)).

**Butterfly, finished, HDR, the published edits.** The scales are a little brighter with `rank` and a little smoother
([best measured gain](qf-flakeline/crops/bf-gain2_x1520_y0_400x400.png),
[worst measured harm](qf-flakeline/crops/bf-harm_x7582_y190_400x400.png)). The smoother one is the truer one: see the
next table. No harm was seen.

**Fine detail against the raws** (`scripts/finedetail.py`, green, windows of 300 or 400 px). The figure is the
correlation of the master's fine detail with the raws' detail; 1 is best.

| Window | Light | default | `rank` | growth 0 |
| --- | --- | --- | --- | --- |
| Butterfly (1520, 0) | over 0.3 of the pin | 0.978 | 0.994 | |
| Green scarab (2530, 4330) | over 0.3 | 0.915 | 0.991 | |
| Dragonfly plates (2478, 2656) | over 0.3 | 0.762 | 0.898 | |
| Dragonfly tail (9104, 1672) | over 0.3 | 0.880 | 0.898 | |
| Dragonfly tail (9104, 1672) | over 2.5 | 0.933 | 0.925 | 0.935 |
| Dragonfly triangle (7776, 862) | over 2.5 | 0.964 | 0.926 | 0.968 |
| Dragonfly body (6190, 1272) | over 2.5 | 0.986 | 0.971 | 0.986 |
| Dragonfly plates (5750, 2588) | over 2.5 | 0.984 | 0.971 | 0.984 |

The same split again: truer near the pin, less true far over it. Growth 0 is as good as the default there.

**Green scarab, linear.** The bright patch at (2680, 4482) goes from 0.62 to 0.93 of the raws, and its dark holes fill
([crop](qf-flakeline/crops/gs-gain_x2530_y4330_300x300_linear.png)). Five small places lose about 30 to 40 %, for one
(5188, 3398), 1.01 to 0.59. They are hard to find by eye
([crop](qf-flakeline/crops/gs-harm_x4980_y3310_300x300_linear.png)).

**Green-gold scarab, linear.** The lane's glint at (4570, 2456) gains, 0.78 to 0.91. A pale patch at (5170, 2632)
loses, 0.93 to 0.69, and a violet spot grows below it
([crop](qf-flakeline/crops/ggs-harm_x5000_y2520_340x340_linear.png)). The lane saw this side too: it
reports 2.9 % less light over 0.75 of the pin, and 1 to 2 % less at three places in the band. Its sum runs over the
brightest light, which hardly moves. The loss sits between 0.75 and 2.5 times the pin, where the median falls by
4 to 7 %.

**Glitter weevil.** No highlight group. With `rank` the master is `20206763fa66fb21`, the reference, as it should be.

**Green-gold scarab, the capture of 12-06.** The same animal in another capture, with a ladder. The result repeats: 4
of 66 places nearer and 8 further, and the light in the places peaking at 2 to 5 times the pin falls from 0.995 to
0.951 of the raws. Fine grain inside the replaced area rises by 4 %. The default's false light at (4912, 4584), 952 px,
goes away. So the loss on this animal is no accident of one capture.

## 4. The constant

Dragonfly, light over the raws, median of the places, and false light:

| Growth | peak 0.6 to 1 | 1 to 2 | 2 to 5 | 5 to 10 | over 10 | new false light | new lost light |
| --- | --- | --- | --- | --- | --- | --- | --- |
| default | 0.731 | 0.658 | 0.875 | 0.982 | 0.979 | | |
| 0 | 1.000 | 1.014 | 1.030 | 1.031 | 0.996 | 23,128 px | 1,036 px |
| 1 | 0.998 | 1.002 | 1.001 | 0.982 | 0.881 | 7,672 px | 9,448 px |
| 4 (`rank`) | 0.992 | 0.988 | 0.976 | 0.961 | 0.867 | 3,832 px | 20,512 px |

- **What 4 trades:** less glow beside very bright places for less light inside them. The lane's sweep shows both on
  the green-gold scarab, where the second is small at its three places. On the dragonfly it is large.
- **Is there a derived value? No (DERIVED).** Growth 0 follows from the noise model: rank as a base sample would, had
  it held the light. Growth 1 follows from it too: rank as the exposure just short enough to hold the light, which
  ranks on contrast alone. Growth 4 follows from nothing. All three are applied to each sample without regard to what
  it competes with. At a ratio of 50, a sharp plane at 8 times the pin needs this contrast to beat a plane of contrast
  1:

| Against | default | growth 0 | growth 1 | growth 4 |
| --- | --- | --- | --- | --- |
| an unreplaced plane at 0.5 of the pin | 1.77 | 0.25 | 0.71 | 1.35 |
| a replaced plane at 0.9 | 0.34 | 0.32 | 0.90 | 1.71 |
| a replaced plane at 2 | 0.50 | 0.50 | 1.00 | 1.20 |

  The first row wants a number under the default's. The other two want the default's own. Growth 0 is nearest to that,
  but in the first row it goes so far that glow far over the pin wins too.

## 5. One noise model, and ledger rule 4

- **The honest variance stays where noise is averaged or judged (VERIFIED by reading).** The ensemble gate, the band
  floor (`band_floor`, `pyramid.rs`), the glint layer and the restoration read the sample's own variance. `rank` changes
  only what stands above the gate in `evidence`.
- **One leak (VERIFIED by reading, size MEASURED in a unit test).** A level's excess just over the gate is multiplied by
  up to `k` before it is pooled into the coarser levels (lines 3976 and 3991). Chance noise just over the gate at a fine
  level thus counts for more at a coarse one. In a flat area the merged noise rises by 2 to 6 % when half or all planes
  are replaced, and by up to 10 % when 1 of 24 is, at a ratio of 50
  ([test-mixed.txt](qf-flakeline/tables/test-mixed.txt)). That is small. The lane's own flat test has all planes
  replaced and could not show it.
- **Is it a private noise estimate? Not strictly (ARGUED).** The cap comes from the injected model at the pin, and the
  ratio from the commanded exposures. The factor `1 + 4 (over - 1)` comes from neither. It is a preference written as if
  it were noise, and it should be named and set apart as one.
- **Rule 4 (ARGUED).** The rule holds that a regularised selector is still a selector, and wants the averaging gated by
  noise. That is kept. `rank` is no admission gate, so the ban on those does not apply. But the rank is also the
  averaging weight, so a bent rank is a bent average too.

## 6. What it leaves, and the lasting fix

The held-out evidence supports the lane's lead in part. Growth 0 shows that the light can be had in full, and that what
then goes wrong is out-of-focus glow winning beside a very bright place. Growth 4 shows that the light's level cannot
tell the two apart: it marks down the sharp plane as hard as the glow. So the relief has to follow something else than
light.

**Why another formula will not do (DERIVED).** To keep the default's order between replaced planes, every replaced
sample must get the same relief. Full relief is growth 0, measured above: 23,128 px of false light. A smaller fixed
relief lowers the false light and the gain together (not measured). Two things are left to try:

1. **What it competes with.** Sum replaced and unreplaced planes apart, each with the default's ranking inside, and
   weigh the two sums against each other at the end, with the light penalty only there. This removes the harm found
   here, by derivation. It needs more memory in the fold (ARGUED, size not worked out).
2. **Evidence of focus**, as the lane proposes. Relief only where the replaced plane holds fine detail near the site.

The evidence here does not choose between them. Conditions a to e judge either. Neither was built here.

## 7. Engineering rules

- **Device and CPU agree.** The five tests of `crates/strehl-gpu/tests/fold.rs` pass in the reviewer's build on this PC's
  card (MEASURED). The test `the_gpu_fold_is_bit_identical_to_the_cpu_fold` runs with the cap at
  its maximum and at 40, with variances from 97 to about 500 and the knee at 160. So it does enter the capped branch,
  the growth and the limit at the sample's own unit, and it asserts that the weights change (VERIFIED by reading). It is
  a synthetic stack. No stack has been rendered on the CPU fold with the switch on.
- **The constant is written twice**, in `pyramid.rs` line 6106 and in `fold.wgsl` line 487, joined by a comment only.
  The device test would catch a difference. It should be passed in the uniform all the same.
- **Cost on the critical path (VERIFIED by reading).** Nothing listed, sorted, read or uploaded per site or per frame.
  A comparison per coefficient, and a few operations where a sample is replaced and over the gate.
- **What the rule 51 timing must cover:** the butterfly (423 million replaced sites, the most of any stack here), the
  dragonfly (148 million) and one typical stack; both passes; GPU fold and CPU fold; switch off against candidate 23, and on against off, with
  `STREHL_FOLD_TRACE=1` and peak memory.
- **Record.** With the switch on, only one line in the log says so. No output file does. The desktop removes `STREHL_*`
  from what it starts, so today only the command line can reach it.

## Which published pictures would gain or lose

By this reference, if made again with `rank` as it is:

| Picture | Nearer / further | Would |
| --- | --- | --- |
| Green scarab | 567 / 24 | gain clearly |
| Butterfly | 471 / 147 | gain a little |
| Dragonfly | 91 / 26 | gain at the dimmer plates and be damaged at the brightest; not to be made |
| Green-gold scarab | 4 / 9 | lose a little; not to be made |
| Glitter weevil | none | not change |

The beetle gains at 8 of 8 places. The advice is to wait for a changed form, so that no picture is made twice. If the
green scarab or the beetle is wanted sooner, the switch does good there and the finished pair decides.

## Wanted before any later form is on by default

1. The changed rule, shown on conditions a to e, by someone other than its author.
2. A held-out subject with light far over the pin in every later proof. The dragonfly is one.
3. The timing above and a CPU-fold render of a stack.
4. The switch's state in an output file.
5. The constant, if one remains, passed to the device and not written twice.

## The parked rim fix at the beetle's square glints (no part of the verdict)

`STREHL_GLINT_LAYER_RIM=measured` on the beetle, alone (`1f984bb8bfb21bd4`) and with `rank` (`b0abac8cbab04c84`).
Crops: [at 1 x](qf-flakeline/crops/rim-glints_x1862_y6212_x335_y2230_x0_y2270_100x100_linear.png),
[shown at 4 x, pixels repeated](qf-flakeline/crops/rim-glints_x1887_y6237_x360_y2255_x15_y2295_50x50_linear_shown-x4.png).
Linear masters, default, `rank`, rim fix, both.

| Glint | default | `rank` | rim fix | both |
| --- | --- | --- | --- | --- |
| (1912, 6262) | square sides, near-black line on the right and below | the right line is weaker, the rest stays | as default, the line turns from green-black to black | as `rank` |
| (385, 2280) | square corner, black line below and right | black line gone, square corner stays | line stays and turns violet | as `rank` |
| (40, 2320) | dark outline | weaker | stronger colour at the left edge | as the rim fix, outline weaker |

- **Are the square sides and black lines gone? Not with the rim fix.** It changes the colour of the line, not the line.
  `rank` removes or weakens the black line at all three. Neither removes the square corners.
- **Does it change anything else?** Yes, a little. 7,122 px in 684 places move by over 0.05 master units, 306 px in 10
  places by over 0.3 (`scripts/rimdiff.py`). They sit on the edges of bright glints and of the rim near (2025, 1131). By
  eye at 4 x the bright rim and the flakes look the same, and the glint at (8322, 2087) gets hard green and red dots
  along its edge that it did not have
  ([crop](qf-flakeline/crops/rim-changes_x2000_y1110_x2212_y1445_x8297_y2062_x4326_y4072_50x50_linear_shown-x4.png)).
- **Does it deserve its own review? No, not for these glints.** The election is the larger part of this defect. The rim
  fix was made for another one, false colour round clipped glints, and should be judged on that.

## State and scratch

Done: everything named above. Nothing is queued and no program of this review is running. Not done: timings and
a CPU-fold render of a stack, which the root schedules; finished pictures of the two scarabs and of the beetle, which
the lane's record has; why night 11's reference reads 6 % low.

Kept in `C:/strehl-scratch/impl/qf-review-flakeline/`: `bin/` (the two programs), `runs/` with the masters of the
dragonfly (default, `rank`, growths 0 and 1) and of the green-gold scarab (default, `rank`), `scans/dfly` and
`scans/ggs` (the references, for judging a changed form without reading the raws again), `exports/` (the finished
dragonfly and butterfly) and `logs/`. The other masters were deleted; their hashes are in
[renders-ledger.txt](qf-flakeline/tables/renders-ledger.txt), and `scripts/lockrun.py` makes them again.

To judge a changed form on the dragonfly: render it with the settings in `scripts/lockrun.py`, then

```
python compare.py scans/dfly runs/dfly-off/master.tiff <new master>
python finedetail.py 2.5 dfly runs/dfly-off/master.tiff <new master> logs/cmp3-dfly.log 9104,1672,400 7776,862,400 6190,1272,400
```

under the lock, and read conditions a to c from the first one.
