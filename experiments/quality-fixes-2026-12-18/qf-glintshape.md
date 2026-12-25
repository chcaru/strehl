# The shape of a glint: a rule for the merge, in replay

**No form passes every line that was fixed beforehand. One form gives the glints of the green scarab the
shape of the sharp shot, and passes most lines; it fails on faint hairs beside glints, on stray px at
the rims, and by a little on noise and on the dragonfly.** It is worth a second round. It is not ready
for a builder.

**Round 2 is in [qf-glintshape-round-2.md](qf-glintshape-round-2.md): after the glint layer the form
does not beat switches that exist already, and it needs no weights and no hard end.**

2026-12-25. All in replay on the three kept windows. No engine code was changed, nothing was folded by
an engine for the form. Plan: `qf-glintshape/plan.md` (fixed first), line I added in `plan-line-i.md` at
the root's word. Pictures are before the glint layer. Every figure is MEASURED here unless marked.

## What a person would see

On the scarab a glint is today two to four times the size it has in the sharp shot, often square or with
a dark ring in it, and dull: its top is 0.39 of the sharp shot's. With the form it has the sharp shot's
outline, a white core, and its own light. The skin round it shows grain where today it is flat and
brown. On the beetle the glints were nearly right before; there the red and dark rings inside them go.
On the dragonfly the change is small.

The price that shows: here and there a coloured or dark px at a glint's rim, which the sharp shot has
too; a faint hair that runs beside a glint may break; a few yellowish specks in the skin at one place.

Crops: `qf-glintshape/glint-1.png` to `glint-4.png`, left the sharp shot, middle today, right the form.

## The fault, reproduced

- The replay of today's merge against the engine's own fold, scarab: 99 % of the values within 0.0007
  DN.
- Thirteen glints, area over the sharp plane's: 2.7, 4.5, 4.5, 2.6, 3.2, 3.0, 3.0, 2.6, 3.0, 3.1, 3.7,
  3.1, 3.1. The first three are the named ones.
- All 559 glints of the scarab: 2.54 at the middle, 4.57 at 90 %; over 1.5 at 72 %. The beetle's 317:
  1.05 and 1.67. The dragonfly's 203: 1.11 and 2.34. So this is mostly a fault of the scarab.
- Cause: each size of detail picks its own plane, up to tens of planes apart, so the sum is of no one
  shot.

## The form

Today's weights are kept. Each is multiplied by a share between 0 and 1. All of it acts near glints
only.

1. **Named planes.** From the held evidence at 16 px that the haze rule already keeps: every plane that
   is a top through focus (4 planes either way) and has 0.7 of the greatest. Several may be named: a
   hair before a skin names two. A Gaussian of 0.7 planes lies round each. A named plane whose light at
   16 px lies over the darkest named one's by over 0.25 in the logarithm counts less (Gaussian of 0.15).
2. **The glint's own core.** The brightest any plane is at a sample (after one blur), and which plane
   that is. Core: 0.5 to 0.8 of the greatest within 4 samples, 2 to 4 times today's picture at 64 px, 8
   to 16 times the lit middle, and 0.25 to 0.5 of the greatest evidence at 16 px (soft ramps,
   multiplied). In a core that plane is named, and planes within 5 to 8 of it are not, save itself.
3. **Hairs.** At a hair's plane the light of its own samples dips: it is darker than 4 planes before and
   after, by 0.4 to 0.8 in the logarithm, where there is evidence at 8 px (0.25 of the greatest). The
   blur of a glint only comes or goes. At such samples (at least 3 of 9 together) the hair's plane is
   named and what lies behind gives way.
4. **A hard end.** The share over the greatest at the sample, 0 at a half and 1 at 1. Without it a plane
   let in by a fiftieth still wins, for today's weights differ by powers of ten.
5. **The nine differences between a colour's sites** come in one piece from the planes the 2 px size
   takes, and not split into sizes.
6. **Where:** 16 samples (32 px) round every core, faded by three blurs. Today's averaging gate and the
   last clamp stay. It acts on 62 % of the scarab's sites, 47 % of the beetle's, 43 % of the
   dragonfly's.

Exact: `forms.py`, `T4` with `least=2, far=1, reach=16` (called `U`), and `full.py`, `finish(...,
'one')`.

## The lines

| Line | Bound | The form | |
| --- | --- | --- | --- |
| A thirteen areas | each at most 1.5 | greatest 1.30 | PASS |
| B tops over today's | each at least 0.9 | least 0.92 scarab, 0.94 beetle, **0.71 dragonfly** (2 of 203 under) | **FAIL** |
| C1 nine hairs | each at least 0.9 of today | **0.87** (one hair, 0.76 to 0.66) | **FAIL** |
| C1 eighteen hairs | the same, of the 8 that today holds | **0.58 and 0.83** at two | **FAIL** |
| C2 thin things | none under half, 5 % under 0.9 | 0, 3.0 % scarab; 0, 0 % beetle | PASS |
| C3 real thin lines | under 0.7 at most 1 % | **2.0 % (4 of 199)** scarab; 0.3 % beetle; none under half | **FAIL** |
| D1 pits, ground | not under today; 0.1 DN | 0.41 and 0.94 (today 0.41, 0.24); 0.039 and 0.060 DN | PASS |
| D2 drawn noise | 1.10, 1.50 | scarab 1.005 and **1.54**; beetle 1.00 and 1.24 | **FAIL** |
| D3 foreign light | not over today; clumps + 0.1 | 0.28 % (0.54), 2.14 % (2.22); clumps 0.10 (0.26), 1.99 (2.08) | PASS |
| E straight edges | under 46, 38, 86 | 31, 33, 51 | PASS |
| F keyed 24 planes on | fails A at 10 or more | fails at 13 | PASS |
| G dragonfly | none over today; blocks 0.2 % | **foreign 1.06 (0.96), straight 561 (528), torn rims 1.40 % (1.35)**; E 51, blocks 0.11 % | **FAIL** |
| H blind | better at 9 of 13, worse at none; no fault twice | 13 of 13, none worse; **stray px at rims at 4 of 23** | **FAIL** |
| I sum under every plane | at most 6 % scarab | 3.6 % (today 37); beetle 1.0 (9.3), dragonfly 3.7 (12.6) | PASS |

C2 was not told on the dragonfly: there is no list of thin things for it.

**The inputs that must fail, did:** A, the plane 6 on: over 1.5 at 8 of 13. B, the mean of all planes:
under 0.9 at 558 of 559. C1 and C2, one plane a place at 32 px: least -0.05 and 0.40; 12 and 2 things
under half. D1, the placebo's ground: 0.63 and 0.12 DN. D3, the placebo: 32 % and 14 %. E, cells of 8
px: 1274. G, one plane a place: 0.92 % of blocks lost. D2, the loud arm: 1.46 and 2.29, 1.41 and 1.83.

**What the failures are, by eye.** *C1:* the hair of 0.58 is 2 px wide, dark, and runs 6 px beside a
glint, 6 planes nearer; it breaks beside the glint. The hair of 0.83 is drawn far better than today; the
measure looks at the one stretch that is still grey. *C3:* I looked at five of the worst; in at least
two the finder's line is the rim of a blurred glint and not a thing. The form holds 126 of the 279 lines
that today loses (round 4: 41). *D2:* over all it changes the grain is 1.41 times today's on the scarab,
near one sharp plane's own: the flat skin was flat for lack of grain. *B:* two neighbours on the
dragonfly; each is whiter and calmer than today, with one small grey ring beside them. *H, the px:* the
sharp shot carries coloured px at the same rims. Torn px at rims on the scarab, not a line: 9.0 %
against 4.9 % today.

**H was not wholly blind.** I judged it, and I had seen six of the thirteen while I searched. The
answers were written into `judged.py` before the key was opened. An independent eye should repeat it.

**My own hardest case, no line.** Twelve hairs drawn right across a glint. Today keeps nine at half or
more, the form five. Dark ones it keeps (0.7 to 1.0). Lit ones it loses: in their own plane they are as
bright as the glint's blur, so nothing in the shots tells them from it.

## Line I, and the pit cure

| Sum under the least of all planes, `stillout.py`'s count | Today | Round 4 (the review) | The form |
| --- | --- | --- | --- |
| scarab, where the form in question acts | 37 to 46 % | 12.5 % | **3.6 %** |
| scarab, where round 4 acts | 46 % | 12.5 % | 7.6 % |
| 3950,3940: written by the last clamp | 94 % | 91 % | **4 %** |
| 4500,4720: written by the last clamp | 46 % | 47 % | 20 % |

(My box is 24 px about the place; the reviewer's for 4500,4720 is another, so his 69 % is not in the
table.) The root's reading holds: a swollen glint and a flat floor beside it are one fault. Sizes of one
place come from planes that do not belong together, and the sum falls out of the shots' range.

- **Near a glint the form does the pit cure's work, and more:** flat blocks mended on the scarab 0.74
  (round 4 0.59), foreign light 0.28 % (0.40 %).
- **Away from a glint it does nothing:** the beetle's first pit stays as today, 0.41 (round 4 0.99);
  flat blocks mended there 0.39 (0.81).
- **So: with the cure, not in its place.** I laid the form over round 4's picture: the thirteen stay at
  most 1.30, the beetle's pits read 0.99 and 0.96, flat blocks mended 0.83 and 0.81, straight edges 15
  and 19. They do not fight at the glints or in the floors. **Not settled:** only round 4's finished
  picture is kept, not its sizes, so my stand-in differs from it by over 1 DN at 42 % of the px where
  the form does not act. Its foreign light (1.35 % on the scarab) and its ground (1 DN) are therefore no
  verdict. Both rules have to run in one replay.

## What was dropped, and why

- **One surface, one plane a place** (evidence at 8 or 16 px): areas 1.04, but it cuts hairs to 0.44 to
  0.67.
- **Shares without a hard end:** 268 straight edges for today's 92, yellow smears.
- **All tops at 8 px let in:** holds every hair, but the rims of blurred glints come in; areas 2.1 at 90
  %.
- **A bright crest as a sign of a hair:** another glint's blur makes crests too; yellow patches.
- **A light test on its own:** 72 to 75 edges for 73.
- **The site differences from the mean, or with their smooth part taken away:** weave on 14 to 16 % of
  the halo px, 8.3 % in one piece (today 10.3).
- **A reach of 24 px:** nine hairs pass (0.97), but line I reads 6.1 % for 6. The reach was chosen on
  these windows.

## Open

- Faint dark hairs beside a glint. The evidence at 8 px is the glint's there, and a hair of 2 px is one
  sample.
- Weave: new on 221 of 672 glints of the scarab, 12 of 257, 11 of 135. Round 4's rule for the site
  differences (1 of 672) was not tried on this form.
- Stray px at rims; the glint layer after the merge was not laid over the form.
- Every number of the form was chosen on the scarab. Beetle and dragonfly were told once, with it fixed.
- Cost in an engine: evidence at 16 and 8 px by plane, the brightest plane, and the light 4 planes
  either way. The replay needs two reads. ARGUED, not looked into.

## Limits kept

Python under the guard of 5.7 GB: it ended three jobs at that size (two on the dragonfly); the largest
that ended well held 5.57 GB. For some minutes a second, smaller job ran beside the largest, so that
together they may have passed 6 GB. Head cbcfe2228 plus this branch.
