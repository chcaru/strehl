# The flat fill in pit floors and dark skin

> **Status, 2026-12-24: the cause is shown in a replay of the fold; the first remedy, a held clamp, is
> NOT fit to build.** Section 14 has the next form, REPLAY ONLY, for a review. The captures hold the
> grain that the finished pictures lack. Reviewed the same day ([review](reviews/qf-pitfloor.md));
> section 12 lists what the review changed, and the text is put right where it was wrong. Nothing is
> timed. The only change to the engine is a hook for study, which is off unless asked for.

Lane `impl/qf-pitfloor`, from main `d496e6491`, row `quality-fixes-qf-pitfloor-2026-12-24`. Two stacks:
the black jewel beetle (131 planes) and the Cyphogastra (181 planes). Places are px of the picture
turned a quarter to the left. All figures below are MEASURED by the script named with them, unless
marked.

## 1. What the capture holds

At all twelve places a captured plane shows the grain, and all four of its shots show it alike
(`tables/kept.txt`, `tables/shots.txt`). So the fault is the merge's and not the capture's.

The measure is `scripts/referee.py`. *Kept* is the strength of the grain that two neighbouring planes
share, as found in the master: 1 as in one plane, 0 none. *Alike* is how much of what the master shows
is that grain. A copy of one plane reads kept 1 and alike 0.88 to 1.00. The mean of eight planes reads
0.92 and 1.00. So a copy does not win. **Kept has its zero at about 0.2, not at 0**: a plane blurred by
3 px, with no fine grain left, still reads 0.18 to 0.22 (review). And alike does not see blur: the same
plane blurred by 1 px reads 0.96. `tables/referee-known-inputs.txt` has the inputs that make it fail,
and its head says which way it is fooled.

## 2. The cause

`scripts/fold.py` replays the device fold on the kept planes. At the shown places it is within 0.03 DN
of the program (median), and at most 1 px in 1,000 is off by over 5 % of the light there (review). The
tails are long elsewhere: the 99 % point is 4.2 and 5.0 DN on the Cyphogastra's windows, 3.6 on the
beetle's pits. In the window of the beetle's patches as `cells.py` cut it, 18.6 % of the px are off by
over 5 %, since the cut takes the coarse scales' surround away. Under the haze rule it is off at a shown
place too: Cyphogastra P1 keeps 0.49 in the replay and 0.477 in the whole render, found by the review of
the kept-window prototype, whose other three figures agree (0.687 against 0.69, and two more). So a
figure of the replay is good to about 0.02 of kept at best, and **every figure here that no render
confirms rests on the replay alone**. One thing is changed at a time.

**There are two causes, and which one leads depends on the place.**

*In the named pits, scales 0 and 1 take planes far out of focus*, whose spread light has strong edges.
The weight on planes more than four away from the sharp one, at scale 0 and at scale 1: Cyphogastra P1
0.68 and 0.73, P2 0.53 and 0.77, P3 0.35 and 0.60, beetle P1 0.45 and 0.96, P2 0.28 and 0.49.

*In half or more of all places that lose grain, the coarser scales give too little light.* This lane
missed it; the review found it. Of 553 cells of 48 px that keep under 0.7, the sum of the scales before
the last clamp still holds the grain in 276, today's fold in 31. The sum's light is near zero or under
it, so the clamp writes over grain that the scales had kept. The cells' figure for this in this record,
kept, divides by that light and could not show it.

**In both cases the last clamp then writes the fill.** The scales come from different planes, so their
sum falls under every plane. The fold's last step lifts it to the least value of any plane at that px.
That happens to 87 to 100 % of the px in four of the five pits, and 81 % in the fifth. The count alone
is no proof at one place: 5 to 15 % of the cells that keep their grain also have half their px there
(review). The map of least values by itself reads almost as today's picture does (`scripts/floor.py`):

| Kept | today | the least of all planes |
| --- | --- | --- |
| Cyphogastra, pits P1, P2, P3 | 0.47, 0.44, 0.54 | 0.45, 0.30, 0.37 |
| Cyphogastra, patches F2, F3 | 0.48, 0.45 | 0.37, 0.34 |
| Beetle, pits P1, P2 | 0.38, 0.63 | 0.38, 0.48 |

Without the clamp the floors are black holes, so the clamp hides a worse fault (`crops/clamp-p1.png`).

**On the beetle's patches F1 to F3 it is something else.** The clamp sets 0 to 11 % of the px there. The
light of a far, bright plane is taken instead, and at scale 0 the mean of all planes where none has
evidence.

**The edges are drawn where scales 0 and 1 change plane** (shown on the beetle and in Cyphogastra B; in
Cyphogastra A the review found no difference from the same map moved by 24 px). `scripts/edges.py` finds
steps that today's fold has and the captured planes lack. On the beetle's four patches there are 183 to
274 such px a window.

| What is changed | Share of the step left, F1 to F4 |
| --- | --- |
| nothing that should matter: gate, lift, a round kernel | 0.92 to 1.11 |
| the pyramid's grid begun 5 px further in | 0.90 to 1.41 |
| one smooth depth at scales 0 and 1 | 0.22, 0.18, 0.20, under 0 |
| the same depth 24 planes off | under 0, 0.18, 0.12, under 0 |

A wrong but smooth depth removes the edges too, and keeps none of the grain. So the edges come from the
change of plane, and the loss from the wrong plane. They are not cells of a grid. In the pits this
measure finds few edges (0 to 42 px, except 216 at the beetle's P2). It sees steps of 2 % of the light a
px and more; fainter ones, which show when shadows are lifted, it does not judge.

**An early error.** The pale box in Cyphogastra's pit (3970, 3936) was first reported as in no plane.
Plane 114 shows a glint of that shape. The merge had lost its light.

## 3. How the right planes were chosen

The first oracle took one plane a place, picked by the referee, which then scored it. That proves only
that the fold passes good planes through. It is replaced. The depth is now the plane with the most
weight at scale 4 under the haze rule, median of 3 x 3 samples, brought down by straight lines
(`depth()` in `scripts/stage.py`). It reads the fold's own evidence and never the referee. No argmax at
a fine scale is in it. Its placebo is the same map 24 planes off.

| Kept, scales 0 and 1 from that depth | places | 24 off |
| --- | --- | --- |
| Cyphogastra P1, P2, P3, F2, F3 | 0.72, 0.64, 0.83, 0.92, 0.89 | 0.37, 0.28, 0.25, 0.03, 0.10 |
| Beetle F1, F2, F3, F4, P1, P2 | 0.29, 0.48, 0.61, 0.27, 0.61, 0.86 | 0.04, 0.07, 0.01, 0.17, 0.32, 0.07 |

## 4. Forms tried

- **Haze rule**, already on main behind a switch: helps the patches, much less the pits.
- **Contrast floor at scales 0 and 1**, refused by an earlier review: helps, and stays refused. At that
  review's twelve real things it loses over 10 % of the light at seven. Used only where the fine winner
  lies over eight planes from the coarse depth, it is hardly narrower (0.51 for 0.48 on hair 116).
- **F5**, the form that review left untested (contrast read at scales 2, 3 or 4): spares both weevil
  scales, still loses hair 116 (0.71), patch 94 (0.67) and spark 47 (0.89). `tables/costs.txt`.
- **Lower end held**: no choice of plane is changed. The last clamp takes its lower end from the nine
  planes round the coarse depth, not from all.

## 5. The candidate: the last clamp's lower end held near the depth

**Verdict: do not build it.** It helps the Cyphogastra's pits. On the beetle nine planes are too many:
with a perfect depth in every cell the least of them keeps 0.40, since that grain is gone after four
planes (review). And it fails beside a rim that hides the depth of the floor. The figures are *kept*,
unless marked.

### Where it helps

| Kept | today | held | haze rule | rule, held | rule + F5, held |
| --- | --- | --- | --- | --- | --- |
| Cyphogastra P1 | 0.47 | 0.64 | 0.49 | 0.65 | 0.74 |
| Cyphogastra P2 | 0.44 | 0.66 | 0.54 | 0.68 | 0.85 |
| Cyphogastra P3 | 0.54 | 0.71 | 0.64 | 0.76 | 0.88 |
| Cyphogastra F2 | 0.48 | 0.78 | 0.94 | 0.96 | 0.98 |
| Cyphogastra F3 | 0.45 | 0.86 | 0.72 | 0.92 | 0.97 |
| Beetle P1 | 0.38 | 0.54 | 0.49 | 0.59 | 0.86 |
| Beetle P2 | 0.63 | 0.71 | 0.69 | 0.76 | 0.80 |
| Beetle F4 | 0.27 | 0.41 | 0.28 | 0.41 | 0.59 |
| Beetle F1, F2, F3 | 0.13, 0.21, 0.18 | the same | 0.20, 0.31, 0.49 | the same | 0.34, 0.65, 0.72 |

Held to a depth 24 planes off, the clamped places keep 0.09 at most. F1 to F3 do not move, as they are
not clamped (section 2).

**Places nobody chose** (`scripts/cells.py`: every 64 px cell of four windows, except near the places
above). Alike, of the cells where today's clamp wrote half the px or more, better or worse by over 0.05:

| Window | cells | held, against today | on top of the haze rule | 24 planes off |
| --- | --- | --- | --- | --- |
| Cyphogastra A | 99 | 27 better, 3 worse | 9, 2 | 0, 99 |
| Cyphogastra B | 53 | 22 better, 0 worse | 7, 0 | 0, 53 |
| Beetle, patches | 383 | 251 better, 0 worse | 120, 0 | 0, 373 |
| Beetle, pits | 215 | 77 better, 4 worse | 19, 2 | 1, 214 |

Cells with little clamping do not change. The haze rule alone gives most of this gain on these cells.
**The pit floors it leaves flat to the eye.**

*Read this table with care.* It counts by alike, so "better" means that foreign light went, and not that
fine detail came back. And the row of the beetle's patches comes from the cut where the replay is not
the engine's picture. The review counted again on 2,916 cells where it is: held 533 better and 4 worse
by alike, but 256 and **32** by kept; haze rule 603 and 4, 701 and 8. In cells that had lost grain, the
form held gives back 0.59 and 0.66 of it on the Cyphogastra, and only **0.14 and 0.16 on the beetle**.

**In a finished picture** (`scripts/finished.py`, `tables/finished.txt`). The beetle's own recorded
recipe, and the same with the shadows up. At P1 the change shows at native size
(`crops/finished-beetle-p1-native.png`): a flat green fill becomes orange matter with shape. In the 200
to 400 px round it 25 % of the px move by over 5 of 255, and 8 % on top of the haze rule. At P2 it is 6
% and 2 %, and shows at four times.

**The clamp also makes a false colour.** Each colour's least value comes from its own plane. On P1's
floor red over green is 0.67 to 0.80 in the planes round the depth, 0.43 in today's fill, and 0.75 in
the least of the nine near planes (`tables/colour.txt`). So the orange is captured.

### Where it fails

**A made pit whose floor is known** (`scripts/rings.py`). *It is harder than the pits shown* (review):
the real rims of the Cyphogastra lie 2 planes from the floor and not 20. With the real numbers of P1 the
form mends it, 0.59 to 0.92. With those of the beetle's P1 it still fails, 0.56 to 0.08, though the
captured P1 rises. A dish with fine grain, a bright broken rim 20 planes in front of it. Kept, against
the dish alone, by distance from the rim in half-size px:

| | 12 to 20 | 20 to 30 | 30 to 45 | 45 to 70 |
| --- | --- | --- | --- | --- |
| Coarse depth: share of px that have the dish's | 0.00 | 0.00 | 0.27 | 0.86 |
| today | 0.47 | 0.72 | 1.02 | 1.02 |
| held to the coarse depth | **0.06** | 0.27 | 0.78 | 1.00 |
| held to the dish's own depth | **0.93** | 0.96 | 1.02 | 1.02 |

So the plant shows the fault (half the grain lost by the rim, none without a rim) and the idea is sound.
The depth is not. The rim's spread light has more evidence at scale 4 than the dark floor has, so the
coarse depth is the rim's, and the lower end is held to planes where the floor is a blur. With the rim
twice as far in front, or at a tenth of its light, or on both sides, the same happens. The haze rule
does not change it.

*What the plant assumes:* light only adds; a point out of focus is an even disc with a soft edge, whose
size and softness were set after a look at captured glints (`tables/spread.txt`); the floor is flat, its
grain 15 % and fine; noise as captured. It can show that the cause makes the fault. It cannot say how
often.

**When does this happen in the captured stacks?** Seldom, on these two animals, and the made pit and the
captured ones then agree. All four windows, cells that can be judged, held against today, alike by over
0.05:

| Coarse depth against the plane that holds the cell's grain | cells | better | worse |
| --- | --- | --- | --- |
| within 4 planes | 1,755 | 390 | **0** |
| over 4 and up to 8 | 50 | 3 | 2 |
| over 8 | 9 | **0** | 6 |

Most of these cells lie near a rim ten times as bright as they are (1,460 of 1,814), so rims as such do
no harm. ARGUED: the captured floors have grain strong enough to hold the coarse depth, and the made
floor has not. A darker or smoother floor, or a brighter rim, would tip a real pit the same way. 46
cells of 1,860 could not be judged, and they may well be of that kind.

**Which way it is fooled.** DERIVED from the arithmetic: the held lower end is never under today's, so
the result is never darker than today. Nor is it lighter than the greater of today's value and the least
of the nine near planes. So it errs towards glow and towards dark things filled up. MEASURED:

| What it is tried on | Result |
| --- | --- |
| Twelve real things of an earlier review, over the haze rule | light 1.00 at ten, 1.03 and 1.18 at two marks; contrast over the surround 0.93 to 1.03 |
| Real small things far from the coarse depth, bright (this row and the next two: rule and held, over the rule) | Cyphogastra A 40 of 59 lose over a tenth, beetle's pits 31 of 51 |
| The same, dark | 16 of 17, 8 of 15 |
| All real small things, bright / dark, that lose over a tenth | 1.2 to 2.2 % / 1.3 to 3.3 % |
| Made hair in front of skin: the skin beside it | alike 0.96 to 0.92, error 0.056 to 0.064 of the light |
| Made border between two depths | alike 0.78 to 0.66, error 0.127 to 0.099 |
| Ground beside a rim, 99 % of the px under, DN | Cyphogastra A 26 to 30, B 26 to 31; beetle 27 to 29, 28 to 30 |

The last line is a faint lift of the black ground, which the owner wants black. The tables are
`costs.txt`, `small-*.txt`, `fooled.txt`, `cells-*.txt`.

**A form with one pass** (depth kept as the fold goes along, lower end from that plane and the four
after it) does nearly as well on the first three windows and worse on the beetle's pits (48 better, 8
worse).

### Met again: dark discs round crumbs, under crossed light

A later pass of the Cyphogastra, with crossed polarisers, holds only 10 to 30 DN on the dark skin. Its
master shows dark green discs without texture, about 100 px across, round bright crumbs. Places are px
of that master, upright. Three discs with six spots of plain skin, two controls beside them, and one
smooth blue patch.

**The texture is in the frames** (`scripts/plainskin.py`, `tables/crossed-plainskin.txt`). Only plain
skin counts here, as bright points would carry the figure. Two neighbouring single shots agree at r 0.46
to 0.85 in the discs, and planes far away at 0.03 to 0.13. That is the wrong control: neighbours can
agree on a blur too, up to 0.92 sixty planes from focus. The review's is the right one: the same skin in
the harsh pass, another capture, agrees at 0.58 to 0.77, and 200 other places at 0.17 to 0.28 (median).
So it is skin. The first disc is the weakest, at 10 DN: half of one shot is noise there.

**The last clamp wrote the discs** (`scripts/wrote.py`, from the engine's own files, no replay;
`tables/crossed-wrote.txt`). In the discs 0.43 to 0.90 of the px stand at the least value of all planes,
to the bit. At the controls it is 0.01 and 0.07. The coarse scales mostly have the right plane. Scale 1
has it at 0.00 to 0.14 of the px: the crumb's spread light takes the rest. So a crumb does here what a
rim does in a pit. The least value takes most from the weakest colour, hence the green: at the first
disc the plane reads 4 10 7 (red green blue) and the fold 1 7 4.

**The smooth blue patch is the other fault.** The clamp wrote 0.01 of it. Scales 1 to 3 take plane 9,
where the skin is sharp at 142, and scale 0 takes the mean of all planes at 0.70 of the px.

**The candidate helps in the discs** (`scripts/discs.py`, `tables/crossed-discs.txt`). The depth is
right at all nine spots.

| Kept, fine band | today | held | 24 planes off | haze rule | rule, held |
| --- | --- | --- | --- | --- | --- |
| Disc at (3324, 5206), two spots | 0.35, 0.57 | 1.01, 1.05 | 0.02, 0.10 | 0.35, 0.54 | 0.99, 1.02 |
| Disc at (2311, 5574), two spots | 0.65, 0.58 | 0.91, 0.83 | 0.00, 0.22 | 0.66, 0.70 | 0.91, 0.83 |
| Disc at (3992, 6403), two spots | 0.39, 0.57 | 0.65, 0.78 | 0.05, 0.10 | 0.43, 0.67 | 0.63, 0.80 |
| Controls | 1.02, 0.94 | 1.02, 0.97 | 0.42, 0.47 | 1.02, 0.94 | 1.02, 0.97 |
| Smooth blue patch | 0.22 | 0.22 | 0.21 | 0.27 | 0.27 |

In skin this dark the judge's own noise could flatter it, since the least of the near planes includes
the judging pair. Without that pair the least value keeps 0.02 to 0.07 less (`scripts/unseen.py`). So
the gain is not noise.

**It does not remove the disc.** The texture comes back, the light goes from 0.70 to 0.80 of the plane's
at the first disc, and red over green from 0.14 to 0.25, where the plane has 0.40. A least value of
noisy planes is always too low. The disc stays greener than the skin (`crops/crossed-discs-1.png`,
`crossed-discs-2.png`). This lane had predicted that the candidate would help little here; the
prediction was wrong for the texture and half right for the colour.

## 6. Proposal

**Section 14 replaces points 2 and 3.** Not small, so not built. ARGUED, from the measured figures
above.

1. **First the haze rule, as already planned.** It costs none of the earlier review's things and gives
   most of the gain outside the pits. It does not mend the pit floors. It does not lift the ground
   (section 13).
2. **Then the choice at scales 0 and 1, and the light that the coarser scales give**, before any depth
   for the clamp. The two causes of section 2 are met there and not at the clamp.
3. **The held clamp only if those two leave something for it.** One pass can do it: per half-size px the
   strongest coarse evidence so far, its plane, and the least value since. A new leader starts the least
   value again. That is one more set of twelve planes on the card (about 720 MB, DERIVED) and one map.
   The processor's fold needs the same, and the two halves must be joined by the leader's evidence. A
   default-off switch, unset bytes equal.
4. **Pass lines for an engine form:** the CPU and GPU folds equal to the bit; no more cells worse by
   over 0.05 than the eight counted above; the ground's 99 % point not lifted by more than 1 DN; hairs
   over dark skin looked at in native crops.

The candidate mends the clamp's fill. The better cure is upstream, at scales 0 and 1, which let a small
bright thing's spread light win over dark skin. The forms of section 4 cost real things there; section
14 has one that costs few.

F5 on top is left out. It helps most in the pits, and it still loses three of the review's twelve
things.

## 7. The bench's two tools

**`scripts/window.py`** opens a rectangle of a stack: the placed planes, the plane taken at each scale,
the fold, the master's crop, as plain arrays with coordinates. Its head says what a lane must know. The
choice comes from the engine (`crates/strehl-gpu/src/fold-dump.rs`, `STREHL_FOLD_DUMP`), in the run that
made the master.

- Unset, no region is laid out and nothing runs or is read. VERIFIED on the whole Cyphogastra stack: the
  master has the bytes of a like build of the base. With the hook set the bytes are the same again.
- Against the replay (today's fold) the engine's choice is the same plane at 98.8 to 100 % of px at
  every scale. With the haze rule it is 92 to 97 % at scales 2 to 5 and 63 to 80 % at scales 6 and 7.
  The replay has the rule's exact form and the engine its slots; the engine's is the true one.
- Cost for 1,536 x 1,536 px and 181 planes: 5.3 GB on disk, about twice that while it is packed, and 32
  MB more on the card. Two whole-stack runs with it took 161 and 237 s of wall time on a shared machine;
  that is no timing. A rectangle asked for is widened by 256 px a side and to whole blocks of 256.

**`scripts/referee.py`** gives kept and alike for a stack, its masters and a list of places. It answers
"cannot judge" where the pair of planes shares less than half of what it shows, does not stand out of
chance, or lies at the end of the planes read.

## 8. Limits

- Two beetles, three passes, one lamp. The replay stands for the fold; no remedy has run in the engine.
- The best plane at a place is the one with the most common grain. Grain of a second depth counts as
  lost.
- The render with the hook set was compared on one stack, with today's fold only.
- Device tests of the hook: 14 pass, with the hook unset. Not run: those that lose the device on
  purpose, and the hook set with the haze rule compared by bytes.
- The finished pictures carry the replay's change into the master by a 3 x 3 fitted to the calm px. The
  lens restoration, the glint layer and the ring were not run again on it.
- `cells.py` judges by the pair of planes with the most common grain. Where a floor shows none, it is
  silent.
- `scripts/add-dump.py` put an older diagnostic into the tree for the first windows. It is not needed
  now.
- The stacks' folders and maps are arguments, or stand in a settings file outside the repository.

## 9. Commands

Every job ran under the shared lock by `python -B render.py cmd <name> <GB> python -B <script>
<arguments>`. Windows: `cyA`, `cyB` (Cyphogastra), `beF` (beetle, a dump of another lane), `beP`
(beetle). Tables have the name of the job.

```
python -B window.py <capture> <map> <out> 5250,3500,750,750 [--set STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast]
python -B stage.py <window> first|edges|floors|depth
python -B edges.py|floor.py|small.py|cells.py <window>
python -B costs.py      python -B fooled.py      python -B rings.py      python -B made.py floors
python -B plainskin.py <kept> <json> <master>    python -B wrote.py <window> <x,y,pair> ...
python -B discs.py      python -B unseen.py
python -B answers.py    python -B colour.py      python -B finishedsheet.py <x,y> <side> <times> <out>
python -B finished.py <recipe> <recipe with shadows up> <program> <out>
python -B referee.py <master folder> <map> <x,y> ... --upright --keep <folder>
python -B referee-check.py <kept windows>
python -B render.py be-off be-relative be-contrast      python -B ground.py master | pictures <develop program> <recipe> ...
python -B choice.py <window> two|three      python -B past.py      python -B rimpit.py      python -B deficit.py <window>
python -B discs.py next      python -B costs.py next      python -B small.py <stack> next [mirror]      python -B groundforms.py
```

## 10. An error of this lane worth keeping

The first made pit was scored against a scene that held the bright rim as well, sharp. The rim's tails
counted as floor, and today's fold read 0.84. Against the floor alone it is 0.47 to 0.48
(`scripts/answers.py`). A made stack needs its answer layer by layer, and a statement of the zone in
which it is fair.

## 11. Crops

Px are repeated, never resampled. One gain a row, or one recipe a row. In `qf-pitfloor/crops/`.

| File | What it shows |
| --- | --- |
| `clamp-p1.png` | Cyphogastra P1: today, without the last clamp, and (grey) the px that the clamp raised |
| `forms-cyphogastra-x4.png`, `-native.png` | The forms at the Cyphogastra's places, green. Last column: the captured plane |
| `forms-beetle-pits-x4.png`, `-native.png` | The same at the beetle's P1 (upper) and P2 |
| `forms-beetle-patches-x4.png` | The same at F1 to F4. F1 to F3 are not mended by the clamp |
| `finished-beetle-p1-native.png`, `-x4.png` | P1 developed: today, held, haze rule, rule and held, rule with F5 and held. Lower row: shadows up |
| `finished-beetle-p2-x4.png` | The same at P2 |
| `crossed-discs-1.png`, `-2.png` | Crossed light, 4 times: today, held, haze rule, rule and held, rule with F5 and held, a captured plane. Third row of the first: the blue patch; of the second: a control |
| `not-real.png` | Rims of spread light that `small.py` first counted as real things |

## 12. What the review changed

All eight claims held, five with a change. What this record should not have said, now put right above:
one cause for all places; "within 0.03 DN (median)" without the tails; "53 to 82 % of the weight", which
its tables do not hold; neighbours' agreement as proof of texture; "better" from alike alone; the haze
rule's cost without the ground (which this lane then gave with a wrong label: section 13). A clamp that
lifts the light and leaves the grain was tried by the review and refused: black holes open.

## 13. The haze rule and the ground

**On the black jewel beetle the rule does not lift the ground.** MEASURED on the engine: three whole
renders on the device fold, the switch off, `relative` and `relative-contrast`, nothing else changed.
Green, DN, by distance from the animal's outline (`scripts/ground.py`, `tables/ground-master.txt`):

| px from the outline | off: mean, 99 % | `relative` | `relative-contrast` |
| --- | --- | --- | --- |
| 30 to 60 | 5.39, 27.3 | 5.38, 26.2 | 5.37, 25.9 |
| 60 to 150 | 3.80, 9.0 | 3.79, 8.8 | 3.79, 8.8 |
| 150 to 400 | 4.16, 7.1 | 4.15, 7.1 | 4.15, 7.1 |
| over 400 | 4.91, 7.1 | 4.91, 7.1 | 4.91, 7.1 |

Of 4,315 blocks of 64 px the most lifted gains 0.8 DN. In the engine's own finished picture the share
that is exactly black stays: 97.93, 97.95 and 97.94 % at 60 to 150 px. At 30 to 60 px it is 0.1 to 0.2
points less; the review puts that down to dark edge of the animal left outside this outline. With the
bar's recorded recipe and the ground key: 98.07, 98.09, 98.09 % (`tables/ground-pictures.txt`). So the
key has nothing extra to take off. The review repeated this with an outline of its own, right up to the
animal, and agrees.

**Where the old figures came from.** Sections 4 and 5 and their tables called everything under 25 DN
"ground". On the same renders that mask gives, at its 99 % point, 27 DN off, 55 under `relative` and 42
under `relative-contrast` in one window, 28, 51 and 44 in the other. But 98 % and 93 % of its px lie
inside the animal (`scripts/groundsplit.py`). It is dark skin.

**What rises on that skin is not all detail.** The review's test: a rise that stops at the light of the
plane that is sharp there is detail, a rise past all 17 near planes is foreign light. Of the px up by
over 15 DN, 79 and 65 % are foreign under `relative`, 39 and 40 % under `relative-contrast`. Over all
skin of the two windows foreign light goes from 8.2 and 2.7 % of px today to 9.3 and 2.9 % under
`relative`, and down to 6.7 and 2.1 % under `relative-contrast`.

*Limit:* one subject. A faint patch that the haze lane found on the green scarab's ground stands.

## 14. Next step: the choice at the fine scales, and the light of the coarse ones

> **REPLAY ONLY.** Every figure of this section comes from `scripts/fold.py`; no engine has rendered the
> form. Exceptions are marked. The replay is off at its tails (section 2).

### Why the coarse scales give too little light

`scripts/deficit.py` splits the missing light exactly, scale by scale: the fold's part less the part of
the plane that is sharp there, over that plane's light. Medians over the review's lost cells:

| Scale | 0 | 1 | 2 | 3 | 4 | 5 to base | light of the sum |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cyphogastra A, today | -0.03 | -0.24 | -0.36 | -0.07 | 0.01 | 0 | 0.23 |
| Cyphogastra B, today | -0.01 | -0.17 | -0.47 | -0.35 | -0.01 | 0 to 0.01 | 0.04 |
| Beetle's pits, today | -0.01 | -0.21 | -0.72 | -1.02 | -0.36 | 0.01 to 0.02 | -1.56 |
| Beetle's pits, haze rule | -0.01 | -0.21 | -0.01 | 0 | 0 | 0 to 0.01 | 0.78 |
| Sound cells, today, three windows | -0.01 | 0 to -0.01 | 0 to -0.01 | 0 | 0 | 0 | 0.94 to 0.98 |

Beside a bright rim every scale has a dark lobe, deepest in the plane where the rim is sharp at that
scale. The fold takes the plane with the most energy, and there that is the deepest lobe. At scales 1 to
3 it is among the lowest tenth of all planes in 61 to 100 % of the lost cells; in sound cells in 27 to
51 %, and 10 % would be chance. Each lobe comes from another plane, so nothing brings the light back.

**The haze rule mends this at scales 2 and up. What it leaves is scale 1.**

### The form

Three parts. None needs a map of depth, and none reads the referee.

1. **The haze rule from scale 1**, not 2 (`relative-contrast`, no other change).
2. **The last clamp's rule at every scale.** As the picture is built up, its light at each scale is held
   to the range of the planes' own light there. This is the engine's `STREHL_HULL=per-level`, which
   `qf-haze.md` tried and refused since it lifts the ground 2.6 times and leaves coloured patches. New
   here: it acts by the haze rule's own ramp, only where some plane shows fine detail.
3. **Foreign light.** At scales 0 and 1, and in the rule's evidence, a plane's fine detail counts by
   `min(1, E / (c X^2))^2`. E is the energy of its finest band. X is the light it has there over the
   darkest plane. Detail in light that is not the place's own must be as strong as that light.

Part 3 does the contrast floor's work without its cost, since it asks for the light a plane has too much
and not for all its light:

| Light over the haze rule's (`tables/costs-next.txt`) | contrast floor F5 | foreign light, c 0.03 | c 0.1 |
| --- | --- | --- | --- |
| Hair 116 | 0.72 | 1.00 | 0.99 |
| Wing patch 94 | 0.67 | 1.00 | 1.00 |
| Wing spark 47 | 0.89 | 1.00 | 1.00 |
| The other nine real things, least | 0.93 | 0.99 | 0.97 |
| Spread light, discs D1 and D2 (should fall) | 0.13, 0.07 | 0.56, 0.07 | 0.07, 0.07 |

Streak 11 keeps its light at c 0.03, but stands out of its surround by 0.92 of the rule's, and 0.86 at c
0.1.

### Is it grain?

`scripts/past.py` asks the review's test of section 13. A lost cell counts as held only with grain over
0.7, r over 0.8 and foreign light in at most 2 % of its px. That line was set before any form was read.
553 lost cells, 3,231 judged:

| | held | the same without the test | kept better, worse by over 0.1, all cells | px with foreign light, all cells |
| --- | --- | --- | --- | --- |
| today | 1 | 31 | | 4.68 % |
| haze rule | 123 | 236 | 770, 11 | 3.82 % |
| rule from scale 1 | 266 | 350 | 957, 10 | 2.12 % |
| and the range at every scale | 262 | 372 | 1,001, 10 | 2.46 % |
| **and foreign light, c 0.03** | **384** | 462 | **1,024, 7** | **1.22 %** |
| the same, c 0.1 | 397 | 479 | 1,029, 3 | 1.21 % |
| control: range taken 96 px away | 17 | 197 | 326, 1,956 | 44.8 % |
| control: a copy of the sharp plane | 551 | 553 | | 0.01 % |

The column without the test is what this lane first reported to the root (479). It flatters: 82 of those
cells hold grain and foreign light together. The range alone adds foreign light on the beetle (part 2
without part 3: 133 held against 139 in the patches). It earns its place in the made pit below.

### The other tests

| Test | Result |
| --- | --- |
| Named pits, kept: Cyphogastra P1, P2, P3 | today 0.47, 0.44, 0.54; haze rule 0.49, 0.54, 0.64; form 0.66, 0.92, 0.84 |
| Beetle P1, P2 | 0.38, 0.63; 0.49, 0.69; form 0.84, 0.79 |
| Beetle F1 to F4 | 0.13, 0.21, 0.18, 0.27; 0.20, 0.31, 0.49, 0.28; form 0.34, 0.74, 0.72, 0.64 |
| Made pit, real numbers, 12 to 20 px from the rim (`rimpit.py`) | Cyphogastra P1 0.59 to 0.96, beetle P1 0.56 to 0.86, beetle P1 with the brighter rim 0.44 to 0.56. Against today no ring of any scene falls by over 0.01 |
| True ground in the windows (`groundforms.py`), against the haze rule | mean up by 0.01 to 0.22 DN, 99 % point down by 0.7 to up by 0.8 DN |
| Discs in crossed light, six spots (`discs-next.txt`) | **uneven.** Kept 0.35, 0.57, 0.65, 0.58, 0.39, 0.57 to 0.29, 0.44, 0.65, 0.89, 0.66, 0.79. The first two get worse |
| Noise in the ten calmest lit cells, over the haze rule's: median, most | beetle's pits 0.96, 1.14; Cyphogastra 1.00, 1.01; dragonfly 0.99, 1.16; weevil 1.00, 1.00; **weevil close-up 1.02, 1.39; at c 0.1 most 1.75** |
| Change of the picture in the same cells, rms, % of light: median, most | **beetle's pits 28, 40; dragonfly 7, 37**; Cyphogastra 2.5, 14; weevil close-up 1.6, 5.4; weevil 0.5, 16. Not judged there: right or wrong is not known |

### Stacks it was not made on, and small real things

`scripts/small.py` counts real small things that lose over a tenth of their contrast. The things are
found in one picture, so that picture cannot lose any. So it is counted both ways: things of the haze
rule's picture in the form, and (mirror) things of the form's picture (c 0.1) in the haze rule's.

| Stack | rule's things: bright, dark | lost over a tenth in the form, c 0.03 | mirror: form's things: bright, dark | lost over a tenth in the haze rule |
| --- | --- | --- | --- | --- |
| Beetle's pits | 6867, 722 | 141 (2.1 %), 63 (8.7 %) | 7536, 738 | 2003 (26.6 %), 192 (26.0 %) |
| Cyphogastra A | 9569, 2570 | 80 (0.8 %), 46 (1.8 %) | not run |  |
| **Dragonfly** | 4991, 1150 | 52 (1.0 %), 39 (3.4 %) | 5277, 1183 | 1096 (20.8 %), 160 (13.5 %) |
| **Weevil** | 10595, 1829 | 20 (0.2 %), 7 (0.4 %) | 10711, 1826 | 577 (5.4 %), 38 (2.1 %) |
| **Weevil, close-up** | 3639, 636 | 28 (0.8 %), 19 (3.0 %) | 3711, 663 | 643 (17.3 %), 92 (13.9 %) |

On the four stacks counted both ways the haze rule loses 3 to 29 times as many of the form's things as
the form loses of the rule's. The two counts do not use the same c.

Dragonfly, weevil and weevil close-up are stacks that no part of the form was looked at on. The numbers
were set on the two beetles.

### By eye

[next-finished-native.png](qf-pitfloor/crops/next-finished-native.png) and
[next-finished-x4.png](qf-pitfloor/crops/next-finished-x4.png): the beetle's P1 (upper row) and **P2,
the second pit (lower row)**, in the bar's recorded recipe. Columns: today, haze rule, parts 1 and 2,
the whole form (c 0.1). The replay's change is carried into the master, as in section 5.

- P1: the flat green fill becomes orange matter with shape, more of it than under the haze rule. About a
  third of the floor stays flat.
- **P2 stays flat, as today.** Its floor is the same smooth green patch in all four columns.
- A violet fringe a px or two wide appears at the left of the glint beside P2. The haze rule has none
  there. Not explained.

[next-beF-x3.png](qf-pitfloor/crops/next-beF-x3.png),
[next-beP-x3.png](qf-pitfloor/crops/next-beP-x3.png),
[next-cyA-x3.png](qf-pitfloor/crops/next-cyA-x3.png), green, last column one captured plane: the pale
clouds on the beetle's dark skin shrink and do not go. The Cyphogastra's skin comes near the plane.

### What it would take, and what is not shown

- **Proposal, for a review first.** Parts 1 and 3 change weights only. Part 3 needs the darkest light of
  all planes at three coarse scales before the weights, so one more pass or the haze rule's sliding
  slots. Part 2 needs the least and greatest light at each scale from 1 up, about 0.5 GB for twelve
  planes and less for the light alone (DERIVED), and has no code on the card.
- **Open:** the noise in calm cells of the close-up (part 3 asks a smooth lit surface for detail it does
  not have; the haze rule's ramp could spare it, not tried); the crossed discs; P2; the violet fringe.
- Not run: any engine form, any whole picture, the green scarab. Nothing is timed.
- c was read at three values on the windows that judge it. The strict count is 364, 384 and 397 at 0.01,
  0.03 and 0.1. The tables put 0.03 first because of the noise and the streak at 0.1, so the weevil
  close-up helped to choose it and is no longer a fresh test of c. The finished picture was made with
  0.1.
