# Review of qf-specks: the switch that removes one-shot bright dots

**Status: verdict FIT.** The switch may go into the next candidate, off by default, with no change to the code
first. It is not cleared to be on by default: timings and a CPU-fold render are owed.

- **It repaired nothing real on a subject its lane never saw.** 66 repairs on the jewel beetle, none on a real
  point of light, 95 % interval 0 to 5.4 %. Two later passes of the same animal agree.
- **In the finished picture, 21 repaired dots stand over 5 nits with the switch off and 5 with it on.** The usual
  ones fall from 40 to 55 nits to about zero. At Web size a person has to look for them.
- **No damage was found** in the crops, and none in the numbers.
- **Switched off it changes nothing**: the same master as the lane's, and the same as candidate 23's.

**What stays in with the switch on**

| Left in | On the beetle, pass 1 |
| --- | --- |
| Strikes on dim body, 10 to 60 DN of light round them | 24 of 47 over 129 DN |
| Strikes on lit surface, 60 to 300 DN | 40 of 48 over 129 DN; the brightest dots left are 50 and 44 nits |
| Strikes on bright places, over 300 DN | none is repaired; how many there are is not known |
| Anything under 129 DN | 161 events of 60 to 129 DN |
| Strikes beside a clipped sample | not counted; 2,884 candidates end there |
| Sensor sites that are always bright | at least four; two draw visible lines. Another defect, lane `qf-hotsites` |
| Everything in a single-shot stack | the switch is not run there |

**Wanted before it is on by default**

1. The timing of rule 51 and a CPU-fold render; see the last section.
2. An output file that says the switch was on. Today only the log does.
3. A decision on the limit for surrounding light. At 0.4 instead of 0.1 the rule takes 41 more strikes and
   nothing real (section 4). This is a lead, not a condition.

Reviewed: branch `impl/qf-specks` at `cef8a211c`. Reviewer's branch `impl/qf-review-specks`, ledger row
`quality-fixes-qf-specks-2026-12-21`. The lane's record is [qf-specks.md](../qf-specks.md). Levels are
DN over black at ISO 100. "Rise" is a site's value less the median of the light round it. An "event" is
one particle: all its sites in one shot. Every number is MEASURED unless marked otherwise.

## Inputs, program, settings

| What | Identity |
| --- | --- |
| Reviewer's build of `cef8a211c` | `strehl-review.exe`, sha256 `bc0fc2249203397c...` |
| Candidate 23's program | `strehl-cli.exe`, sha256 `54092a1e55f27006...` |
| New subject | jewel beetle, pass 1: 107 planes of 4 shots at 6 s, 54 of them with 4 shots at 0.6 s |
| Known subject | night 11, as in the lane's record |
| Beetle's map | solved by the reviewer's build, sha256 `cd6ecfb95424d803...`, 107 planes placed |

Renders: `strehl-cli stack <capture> --merge pyramid --srgb --out .. --linear-master ..`, GPU fold, with
`STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`, an isolated
`STREHL_WARPMAP` and the desktop's own settings; the full list is in `scripts/render.py`. The capture
folder was read only: the same 648 files and the same listing hash before and after.

## 1. Off is off

PASS. With the switch unset, the reviewer's build gives night 11's master as `cc01f466981193a7...`. That
is the lane's recorded hash, all digits. On the beetle the off master is `d8cc0d6c4dcadf16...`, equal to
the one the finish lane made with candidate 23. Candidate 23 does not contain the switch, so this
comparison comes from outside the lane.

Read in the diff (VERIFIED): with the switch off the new code is one read of the environment, tests of
`active()` and one more row in the trace. A misspelt value stops the render, for single-shot stacks as
well. The 16 unit tests of `site_hits` pass in the reviewer's build.

No output file records that the switch was on; only the log does. The desktop does not offer it and
removes `STREHL_*` from what it starts (`crates/strehl-ui/src/jobs.rs`), so today it can be reached from
the command line only.

## 2. What it repairs on a new subject

142 sites in 66 events. 94 sites came on the first look, 48 on the second. All 142 were judged, so there
was no sample.

**The witnesses** are ones the rule does not read: the 0.6 s group on the same plane, and the planes one
step before and after. The rule for reading them was written down before any site was seen
(`tables/expected-before-counting.txt`). The sites were judged in one shuffled list with 445 others,
and the list did not say where a site came from (`scripts/pool.py`, `patches.py`, `classify.py`,
`unblind.py`; seed 20261222).

| Source | Sites | Strike | Real | Open |
| --- | --- | --- | --- | --- |
| Repaired by the switch | 142 | 139 | 0 | 3 |
| Real points of like strength, seen by the other shots | 200 | 1 | 199 | 0 |
| Places 60 columns beside the repairs | 94 | 93 | 1 | 0 |
| Taken only by looser settings, half the planes | 151 | 69 | 78 | 4 |

The 78 "real" ones of the last row are not points of the animal either: all lie on four bad sensor sites (sections
3 and 4). The three open sites are weak second-look sites (43 to 56 DN) beside a stronger strike. By event the
count is 0 of 66 on something real, 95 % interval 0 to 5.4 % (Clopper-Pearson).

**Passes 2 and 3 as witnesses** (`scripts/other.py`, `passes.py`, `tables/passes.txt`). They show the same
animal 90 minutes and about three hours later. A real point is in all passes, a strike in one. Each pass was
laid over pass 1 by a fitted overlay, 0.7 and 0.45 px from it at the median, and levels were scaled by 1.034
and 1.057.

| Source | Pass 2: strike, real, open | Pass 3: strike, real, open |
| --- | --- | --- |
| Repaired by the switch, 142 | 140, 1, 1 | 141, 0, 1 |
| Real points, 200 | 2, 198, 0 | 2, 198, 0 |
| Places 60 columns beside, 94 | 93, 0, 1 | 93, 0, 1 |

By the rule fixed beforehand that is one site of 66 events, interval 0 to 8.2 %. Read in the raws, it is no real
point: site (7699, 5165) of plane 23 holds 50 DN beside the 1129 DN centre of a strike, the other three shots
and the planes on both sides hold 7 to 13 DN there, and pass 3 sees nothing. Pass 2 shows 27 to 29 DN there in
three of eight shots. Two of the three open sites are now strikes; the third, (303, 3310) of plane 80, stays
open at 43 DN beside a 263 DN strike. The count by inspection is therefore 0 of 66.

No two repairs, and no two of the 339 strikes of section 3, lie on the same sensor site. A bad site would
come back; these do not.

**The lane's own test captures, judged again by the same rule**: green-gold scarab 30 of 30 strikes,
exposure ladder 11 of 11, moth 5 of 5. The lane counts single sites there. They are about 24 separate
events, so the bound they give is about 12 to 14 %, not 10 %.

## 3. What it misses

`scripts/detect.py` is the reviewer's own detector. It compares a site with everything else that saw the
place, never with its own neighbours, so a track of sites side by side is not lost. `scripts/strikes.py`
reads its rows. All 66 events of the switch are in its list.

| Light round the strike | Over 129 DN | Repaired | Share, 95 % interval | Left in, absent from passes 2 and 3 |
| --- | --- | --- | --- | --- |
| Under 10 DN: ground and deep shade | 35 | 35 | 100 % (90 to 100) | |
| 10 to 60 DN: dim body | 47 | 23 | 49 % (34 to 64) | 24 of 24 |
| 60 to 300 DN: lit | 48 | 8 | 17 % (7 to 30) | 38 of 40 |

Over 300 DN the detector names 48 more, none repaired. The passes cannot confirm them, because the place itself
is bright in every pass. They are not counted. A further 161 events of 60 to 129 DN lie under the floor; none is
repaired.

**The detector's own inputs** (`scripts/recall.py`, `tables/recall.txt`; 6,000 planted sites in 5 planes). It
finds every plant on ground, 0.94 or more from 150 DN up on 10 to 60 DN, and 0.59 to 1.00 on 60 to 300 DN. Of
200 real points and 94 empty places it calls none a strike. So the counts on lit places are lower bounds.

**In the master, off against on.** Strikes over 20 DN on ground and shade: 42 off, 22 on. Over 60 DN:
27 off, 8 on. On the dim body, over 60 DN: 30 off, 17 on. On lit places this reading cannot tell a
strike from the subject's own points, so it gives no count there.

**The lane's list of what stays in is complete by class, but two entries read too mildly here.**

- *Strikes on lit surfaces.* The lane found none of 20 standing out on the scarab. On the beetle about
  ten of the 48 strongest left in show in the master as a coloured dot with a dark ring, seen by eye on
  a contact sheet. The clearest are at (440, 1475), (2368, 4823), (7726, 3498), (4658, 5308) and
  (2875, 2442), 14 to 50 nits in the full-size export. The light round them is 58 to 98 DN; they are
  not on bright glints.
- *Sites lit in several shots.* See the next section.

**Six dots named by the finish lane**, checked in all 428 long shots (`scripts/trace.py`,
`tables/trace-six.txt`). Each is lit in exactly one, so all six are strikes. The switch removes
(9024, 5575), (9051, 5108), (6268, 6058) and (7214, 4694), takes (8439, 5021) from 194 to 70 DN, and
leaves (8329, 5396) in the master, which at 127 DN is under the floor. In the finished export that last one is
black too once its brighter neighbour is gone.

### Hot sites: always bright, drawn as lines

The finish lane reported two dashed lines and took them for particle tracks. They are not. Each comes
from one or two sensor sites that are bright in every long shot read. Focusing changes the picture's
scale, so each plane is moved by a different amount, and a fixed site is drawn once per plane along a
line.

| Sensor site | Colour | Raw readings, 6 s | At 0.6 s | In the finished picture |
| --- | --- | --- | --- | --- |
| (9168, 1202) and (9166, 1202) | red | 181 DN in plane 0, 142 in plane 53, 130 in plane 106; surround 2 | 9 | red line, (9541, 1042) to (9189, 1195), 384 px |
| (1459, 4894) | green | +280 to +350 DN on about 40, in all 24 frames read | not read | green line, (1170, 5052) to (1457, 4898), 326 px |
| (9257, 5476) | green | 103 to 140 DN on 3 | not read | seen at (9308, 5499), (9411, 5555), (9448, 5575) |
| (2632, 1291) | green | 268 to 313 DN on about 18, in 11 shots of planes 56 to 70 | not read | not looked at |

Green (2547, 6206) reads about 200 DN in single shots of planes 32, 56, 88, 97 and 101 and looks unstable. It
was not traced through all frames.

**Check through the stack's own map.** The first two sites were sent through the map for all 107 planes
and the master was read where they land. Extra light in the site's colour, median: 83 DN on the red path
against 0 at 10 px beside it; 68 on the green path against 2 beside.

The switch cannot remove them and should not: it repairs light that one shot alone saw, and these are in
all four.

## 4. The estimator and the null

- **Where the limits came from.** The constants were shaped on night 11, the weevil, the scarab and the
  dragonfly, so on those four they were tested on the data that made them. The green-gold scarab, the
  ladder and the moth were held out. The beetle is new to both lanes, and it repeats the result.
- **What protects the animal's own points is the limit on surrounding light.** With the test on the other shots
  removed, the rule takes 75 more sites on half the planes. They pass for real points, because the other shots
  see them too. They are three hot sensor sites, read again and again; no point of the animal is among them. With
  the other shots read at a wrong place, the rule finds only 36 of its 71 sites, and takes 10 hot ones.
- **A shuffled shot order is no placebo here.** It repairs the same 71 sites, because the shots lie
  within one site of each other and the rule searches two sites round.
- **The limit on surrounding light is stricter than it needs to be.** It asks for the light round a
  strike to be under 0.1 of it. The even planes gave the idea; the odd planes were not used for it
  (`scripts/arms.py`, `odd.py`; `tables/arms.txt`, `odd.txt`).

| Limit | Even planes: strikes gained, real points taken | Odd planes: strikes gained, real points taken |
| --- | --- | --- |
| 0.1, as built | (36 events) | (30 events) |
| 0.2 | 10, 0 | 11, 0 |
| 0.4 | 24, 0 | 17, 0 |
| None | 39, at most 2 | 30, at most 2 |

  Counted in events. At 0.4 that is 0 real in 41, 95 % interval 0 to 8.6 %, on one subject. With no limit the
  sites in doubt are the unstable site (2547, 6206) and a point beside a lit edge, (4207, 5978) of plane 44. The lane
  saw its parked rule, which has no limit, take glints on night 11, so 0.4 must be tried there first.
- **Rate.** Over 60 DN the detector finds 339 events, inside the range written down before (257 to 383).
  Over 129 DN the count is higher than expected: 269 sites against about 96. On ground alone it is 0.057 events a
  second for the whole sensor (0.040 to 0.079). With dim and lit places added and bright ones left out it is 0.054
  (0.045 to 0.064). The lane has 0.038 sites a second (DERIVED). So strikes over the floor are more common here
  than the lane's rate says, by about 1.4 times. No reason was found.

**Plants** (`scripts/probe.py`, `tables/plants.txt`): single planted sites on ground are repaired from
150 DN up (0.99 to 1.00), none at 100 DN. On 10 to 60 DN a 300 DN plant is repaired 41 % of the time,
on 60 to 300 DN never.

## 5. The picture

Both masters were exported at the owner's Web and full sizes with the finish lane's recipe
(`recipe-final.json`: the published green-gold scarab's edits, +0.5 stops, ground key measured on this stack),
candidate 23's program, `develop --recipe .. --seed-ground-key --without-side-files --preset Web` and `HDR`.
Read in nits by `scripts/eye.py`, `tables/eye.txt`. A dot's height is its brightest pixel less the light round it.

| Repaired events in the picture, 59 | Off | On |
| --- | --- | --- |
| Over 5 nits, full size | 21 | 5 |
| Over 1 nit, full size | 29 | 11 |
| On black ground, over 1 nit, full size | 18 of 45 | 2 of 45 |
| Over 0.5 nits, Web size | 27 | 17 |

What still stands over 1 nit with the switch on is partly the animal's own light beside the repair.

| Place | Full size, off to on | Web, off to on | Crop |
| --- | --- | --- | --- |
| (6193, 3116) | 140.5 to 40.6; the rest is a bright patch beside it | 22.0 to 22.0 | `pair-1` |
| (4459, 2095) | 54.5 to 2.0 | 5.6 to 0.4 | `pair-2`, `owner-body` |
| (4287, 2259) | 52.8 to 1.5 | 3.6 to 1.8 | `pair-3`, `owner-body` |
| (9140, 3387), on black | 44.6 to 0.0 | 3.7 to 0.0 | `black-2` |
| (8346, 5387), on black | 40.3 to 0.0 | 4.2 to 0.0 | `owner-black` |

Crops are in `qf-specks/crops/`: left off, right on, one transform for both, not resampled; origin and size are in
each file name. At Web size the highest repaired dot, apart from the first row, stood 6.9 nits. A person has to
look for it.

**The most visible thing it damages: nothing found.** The repairs leave no mark in the crops. Away from them the
largest change in the full-size export is 10.5 nits on 514, or 2 %. In the linear master the same kind of place
changes by under 0.4 %. One number of the noise fit differs in its fifth digit between the two renders; that and
the lossy export are the likely causes (ARGUED). So "on" is not byte-identical away from the repairs.

**The most visible thing it leaves:** dots of 50 nits at (440, 1475) and 44 nits at (2368, 4823), where the
light round them is 98 and 94 DN (`left-1`, `left-2`), and the two lines of the hot sites
(`hot`, the red one).

## 6. The green-gold scarab's kept master

The lane's record says there is no older master to hold its off render against. There is one. The kept
master of candidate 20 is `3e15e96f0d2c5e6d...`, and candidate 22's record gives that hash for
`STREHL_HIGHLIGHT_PINNED_HUE=off`. The lane's off render, `704a43aa...`, is recorded there for the new
default `auto`. The difference at glints is that change, not the switch (VERIFIED in the records). No
render was made to show it; it does not bear on the verdict.

## What the timing must cover

No timing and no CPU-fold render was made in this review. Before the switch is on by default, rule 51 asks for:

- a usual four-shot stack and a heavy one. The beetle's pass 1 is a fair heavy case: 627,712 candidate sites;
- the switch on against off in the same build, and off against the build before it;
- both passes on the GPU fold and on the CPU fold, with `STREHL_FOLD_TRACE=1`, wall times, peak memory, host load;
- the CPU-fold picture with the switch on against the GPU one: the same sites repaired, and a like result;
- a single-shot stack, to show that the switch costs nothing where it does not run.

## Not done

Night 11 was not rendered with candidate 23's program, and the scarab was not rendered with the old hue
setting. The beetle's pass 1 was given its map, not left to solve its own. The switch was not run on passes 2 and
3. Groups assembled exactly, one-shot planes and highlight groups are left to the lane's own tests.
