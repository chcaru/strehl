# Independent review: lane qf-lightwarn (the warning when the light changed during a capture)

Reviewer's branch `impl/qf-review-lightwarn` from main 5452cad5c. Lane commit reviewed: 222f5b67b.
The later commits, to 09f8c8986, are reviewed in section 14, which has its own verdicts.
Scripts and tables: [`qf-lightwarn/`](qf-lightwarn/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED,
UNVERIFIED.

## Verdict: FIT WITH CHANGES

The step warning is well founded. No false alarm of it was found, and every early warning on the owner's
captures is a real change of the lamp. No pixel changes. What is not fit is what the lane says when it
does not warn, and part of the wording when it does.

Before a candidate (each with its failing input in section 9):

1. **"Steady" is said of light that was not steady, or was never compared.** (F1)
2. **"by N % over the stack" is said of the light, but is mostly the lens and the subject.** (F2)
3. **A change of colour alone is invisible, and is then called "Steady".** (F3)
4. **The live line keeps the largest step for ever, so a lamp that keeps failing looks like one old
   event.** (F4)
5. **A fall is said with the percentage of a rise** ("fell 11 %" for a 10 % fall). (F5)
6. **The live warning is one grey run-on line, and glance mode gives an amber mark without a reason.**
   (F11)

May follow later: F6 to F10.

## 1. Build

MEASURED. The lane's commit was built in this review's own target (`cargo build --locked --release
--jobs 6 -p strehl-cli -p strehl-ui --bins`, exit 0, Compiling seen). `strehl.exe` sha256 15ee4870...,
`strehl-ui.exe` e6602732... Three small examples were added to a scratch worktree of that commit and are
kept here (`dump.rs`, `cases.rs`, `replay.rs`); no product code was changed. `git merge-tree` of the
lane onto main 5452cad5c is clean.

The lane deleted its raw scan and its planted copies. This review measured the captures again with its
own dump and the lane's own `Tracker`. All 99 readable captures give the same warn or silent answer as
the lane's table (MEASURED, `survey.py`, `tables/survey.txt`).

## 2. (a) The 30 warnings

MEASURED, `tables/survey.txt`. Local dates.

| Kind | Captures read | Warn |
| --- | --- | --- |
| owner's stacks (24 planes or more), before 12-06 | 17 | 3 (11-22, 11-23, 11-29) |
| owner's stacks, 12-06 and later | 4 | 1 (the 12-06 ladder) |
| small tests, before 12-06 | 30 | 3 (11-18, 11-19, 11-19) |
| small tests, 12-06 and later | 2 | 0 |
| rig, frontier | 1 | 0 |
| rig, night 11 and day 12 (12-18) | 44 | 22 |
| rig session 1 (12-20) | 1 | 1 |

The lane says the early ones are "five captures of 11-14 to 11-28". They are six, of 11-18 to 11-29.
VERIFIED.

**The six before 12-06 are the lamp.** MEASURED with `indep.py`: rawpy decode, mean of the whole frame
over black, every try and every shot, no blocks, no median, no clip test (`tables/indep.txt`). The proof
is inside one group, where the focus does not move:

| Capture | The four shots of one group, percent of the first group |
| --- | --- |
| 11-19 01:58, plane 1 | 100.0, 94.4, 90.0, 89.9 |
| 11-22, plane 70, retake | 99.0, 99.0, 107.0, 105.1 |
| 11-22, plane 77 | 105.6, 106.0, 103.7, 100.4 |
| 11-23, plane 45, third try | 96.5, 96.6, 100.6, 101.7 |

- On 11-18, 11-19 and 11-22 left, right, top and bottom halves step alike, within 0.4 points. On 11-22
  the step at planes 71 to 72 is 7.44 % by the whole frame and 7.50 % by the lane.
- Blue moves more than red, as a cooler filament does.
- On 11-29 the whole frame alternates -2.6, +3.1, -3.8, +3.9 and -3.6 % between planes.
- Twelve groups at one focus on 11-25 stay within 0.84 % from group to group (`tables/indep-fix25.tsv`).

DERIVED: the lamp already flickered in episodes on 11-18. About one in four of the owner's long stacks
before the bulb failed had an episode.

**Are frame means independent enough?** For one neighbour step, yes. Over a stack, no. The lane writes
that the mean "follows the light and not the focus". That is false in general. MEASURED: on
`stack-1795860804269-14989` (11-28, no warning) the whole-frame green changes 38.7 % over the stack, the
lane's chain 10.2 %, and the direct comparison of the first and last plane 25.8 %. The same subject on
the next night has the same curve (correlation 0.99). That is the lens and the scene.

**Five warnings rest on the 16-plane window alone.** Three of them are pushed over 6 % by the lens
(MEASURED for the readings; the lens part is the median of the other sweeps between the same lens
positions, `lens-part.py windows`, `tables/lens-windows.txt`):

| Capture (day 12) | Window read | Lens moved | Lens part | Left for the lamp |
| --- | --- | --- | --- | --- |
| r1 at f/7.1 | -7.9 % | 240 | -1.0 % | -6.5 % |
| r1 at f/8 | -5.7 % | 180 | -1.7 % | **-3.6 %** |
| `...643419242` | -6.7 % | 356 | -1.3 % | **-4.3 %** |
| `...650557995` | -6.3 % | 194 | -0.1 % | -6.4 % |
| `...651230928` | -5.8 % | 678 | -2.7 % | **-2.1 %** |

These are calibration sweeps with up to 138 units of lens travel a plane, not stacks. So "each is a real
change of the light" holds for 27 of 30; in the other three the lamp moved, but by less than the line.
Two of them are falls of under 6 % that pass only because a fall is counted as a rise (F5).

**The 198 unreadable captures.** VERIFIED from their records: one-plane tests (about 80 on 11-23 and
11-25 alone), dark frames, 16 single-shot runs so dark that no block reaches 300 DN, old captures with
no plane numbers, and one capture that alternates two shutters. They hide no long stack. But the last
kind matters: `stack-1796895967525-8919` (12 planes) has no two neighbours at one shutter, so nothing is
said, while `strehl lamp-check` calls the same capture "not steady". The table's "planes 0" does not say
which reason applies.

## 3. (b) The estimator under focus change

MEASURED on real captures, nothing planted (`focus-error.py`, `tables/focus-error.txt`). Shot to shot
inside a group the focus is still: that is the lamp and the noise. From the last shot of a plane to the
first of the next, the focus has also moved. All in percent, 90th / 99th / largest.

| Stack | Shot to shot | Last shot to next plane | The lane's step |
| --- | --- | --- | --- |
| glitter weevil | 0.13 / 0.45 / 0.68 | 0.25 / 0.61 / 0.81 | 0.31 / 0.67 / 0.80 |
| butterfly | 0.25 / 0.59 / 0.69 | 0.37 / 0.72 / 0.93 | 0.52 / 0.92 / 0.96 |
| dragonfly | 0.34 / 0.83 / 1.04 | 0.52 / 1.21 / 1.36 | 0.62 / 1.15 / 2.00 |
| green-gold scarab | 0.41 / 0.70 / 0.94 | 0.47 / 0.88 / 1.10 | 0.58 / 1.18 / 2.12 |
| green scarab | 0.31 / 0.71 / 1.11 | 0.44 / 0.83 / 0.87 | 0.58 / 1.19 / 2.11 |
| 11-28 | 0.30 / 0.62 / 1.19 | 0.37 / 0.72 / 1.59 | 0.35 / 0.64 / 0.89 |

The focus change adds a few tenths of a percent at the 99th percentile. The shiny subjects are no worse
than the others. The step's own tail is mostly the lamp's.

By lens distance, over the 17 stacks that do not warn (`steady.py`, `tables/steady.txt`):

| Link | Lens moved (median, most) | Links | 99th | Largest |
| --- | --- | --- | --- | --- |
| 1 plane | 8, 14 | 2,151 | 1.08 % | 2.52 % |
| 4 planes | 32, 56 | 2,100 | 1.76 % | 3.25 % |
| 16 planes | 128, 224 | 1,896 | 3.62 % | 4.87 % |

Close-up framing (night 11, 64 planes): the lamp was failing, so only quiet places can be used. Between
planes whose four shots agree within 1 % on both sides, 19 steps, the largest is 1.7 %. MEASURED, small
sample.

## 4. (c) Margins and false alarms

- **Step, 4 %.** MEASURED: 0 of 2,151 neighbour steps on the 17 non-warning stacks pass 3 %. Largest
  2.52 %. Where the shots prove the lamp quiet on both sides (892 steps on seven stacks) the largest is
  2.00 %.
- **Window, 6 %.** Largest on the same stacks 5.83 %, 4.69 % and 4.11 %. The lane states its margin from
  the dragonfly (1.31 points). From all captures it is 0.17 points. But the near ones are partly the
  lamp: on the green-gold scarab's window the shots inside the groups alone, at still focus, add up to
  +5.1 % (`window-cause.py`).
- **A steady 190-plane capture.** Observed: 0 false alarms on 17 stacks, 13 of them of 99 planes or
  more. The plain 95 % bound from 17 is 16 %. The tail of the steps falls about tenfold for each further
  1 %, which puts a false step warning well under 1 in 100 for such a capture. The window adds the lens:
  at the close-up's step of about 17 units, 16 planes are about 270 units, and the lens gives about 1 %
  there. **Expected: about 1 in 100, and below 1 in 6 with 95 % confidence.** DERIVED.
- **A lamp with episodes** as before the bulb failed gives a true warning on about one long stack in
  four. MEASURED.
- **Slow drift.** A drift of 8 % over 190 planes is silent and should be: it is 0.7 % in 16 planes, and
  planes that far apart rarely meet in one place of the picture (ARGUED). But 0.35 % a plane is silent
  too, and there the light nearly doubles. The window is right for a warning. It cannot support the word
  "Steady".

## 5. (d) Colour

MEASURED on real frames (`plant-check.py`, `tables/plant-check.txt`). Red alone at 0.85, blue alone at
0.85, and red 0.90 with blue 1.10 are silent on all four subjects tried. The joint step is the median
over all four colours, and two of the four are green, so a change of red or blue alone cannot move it.
The per-colour steps are measured correctly (-15.3 %) and kept in the journal, but nothing reads them
unless the joint step warns.

It should warn. The fold mixes planes, so a colour step can make a colour seam (ARGUED), and nothing
else reports it. The margin is wide: the largest difference of red or blue from green in one neighbour
step is 0.77 % on the non-warning stacks and 1.63 % on the flickering ones. **I would warn at 3
points.**

A brightness step of this lamp carries its colour. The sentence names a colour only when it differs by 2
points, which is right.

## 6. (e) Rungs, retakes, restarts, ends

VERIFIED in code, with the cases of `cases.rs` (`tables/cases.txt`).

- Only equal shutters and ISO are compared. Highlight groups are never compared. Good. Aperture is not
  compared: a hand change of aperture reads as a change of light, and that is a fair warning.
- A retake replaces its first try and links to a replaced group are dropped. MEASURED on 11-23: a drift
  read over planes 45 to 57 went away when plane 57 was retaken.
- A restart reads the neighbour again, one plane away only. The longer links across the restart are
  missing, so the window is blind there. Small.
- First and last planes: nothing special, correct.
- One plane: "Not compared between planes; shots of a plane within 0.4 %". True.
- **Between the shots of one plane.** The sentence is true about the light, but not about the picture.
  The engine divides a member's light out, or refuses the group and retakes it. One shot of 760 that is
  7 % off gives "Check the light" with nothing lost (case 12). See F9.

## 7. (f) Plants

MEASURED. `plant-check.py` writes the measure again from its description, on rawpy's decode. Unplanted,
it gives the lane's journal value to every printed digit on four captures: +2.14, -0.35, -0.41 and +0.81
% (pairs also equal: 1237, 5507, 344, 2021).

| New input | Read | Right? |
| --- | --- | --- |
| 10 % fall at a focus jump of 6 to 16 planes | -6.3 to -10.7 % | yes, warns on all four |
| 5 % fall at a focus jump, green-gold scarab | -1.1 % (the jump alone reads +4.1 %) | silent; the lamp of that window was rising |
| 10 % fall with only 86 of 3,504 blocks clear of the clip | -10.4 % | yes |
| 50 % rise there | reads from 8 pairs, the fewest allowed; a little more and the plane has no reading | no reading, then "Steady" |
| red or blue only | nothing | **no** (F3) |
| 10 % spread over three planes, long capture (synthetic) | warns by the window, named 13 planes early | half |
| the same, in a capture of 4 planes (synthetic) | "Steady: ... 11.1 % over the stack" | **no** (F1, F7) |
| one of two lamps, on 45 % of the lit blocks, at 0.70 | silent on three of four subjects | **no** (F8) |

## 8. (g) Rule 56, (h) pixels and cost

**Rule 56.** MEASURED with `r56-rv.py` (scratch caches and `LOCALAPPDATA`), on the red copy of section 9
(F3), against candidate 22's and candidate 23's packages. Record: `tables/r56.txt`. Lines, and in
brackets lines with the light.

| Arm | Before | After | With c22 | With c23 |
| --- | --- | --- | --- | --- |
| old checker resumes the lane's whole journal | 17 (8) | 18 (8) | exit 0 | exit 0 |
| old checker resumes it cut half way | 9 (4) | 18 (4) | exit 0 | exit 0 |
| lane's checker resumes an old journal | 17 (0) | 18 (0) | "no neighbouring planes compared" | the same |
| lane's checker resumes an old one cut half way | 9 (0) | 18 (4) | "steady over 5 planes" of 8 | the same |
| old desktop resumes the lane's cut journal | 9 (4) | 17 (4) | all 8 planes checked | all 8 planes checked |
| lane's desktop resumes an old cut journal | 9 (0) | 17 (4) | all 8 planes checked | all 8 planes checked |

Five renders over those journals (candidate 23 on two, the lane on three) give one master,
ea363dc8d443.... Without links the lane's row says "Not compared between planes", with half of them
"Only 4 of 8 planes compared". Both are true. A roll-back loses the light of the planes the old program
checks, and nothing else. The copy was unchanged after every arm.

**No pixel changes.** VERIFIED: against the lane's base, `merge_cmd.rs` gains 13 lines after the fold
that read the journal and print one line. Nothing else in the render is touched. MEASURED (`run-rv.py
masters.batch`, this review's build, inputs unchanged):

| Capture | Fold | Master | Reference |
| --- | --- | --- | --- |
| green-gold scarab | GPU | 704a43aa6ca5... | equal |
| night 11 close-up | GPU | cc01f4669811... | equal |
| night 11 close-up | CPU (`STREHL_GPU_FOLD=off`) | cc01f4669811... | equal |
| 12-06 ladder | GPU | 6816d8d2b1a5... | equal |

**Cost.** MEASURED beside other work, a reading and not a timing. The pass takes a median of 1.9 to 2.9
ms a plane (most 80 ms) in a group check of 360 to 580 ms, and 0.27 to 0.50 s over a whole capture of 64
to 162 planes. VERIFIED: it runs in the checker process, before the plane's line is written, so it sits
in front of the verdict the host waits for, by those milliseconds. After a restart or a late retake one
or two more decodes sit there too. It is not on the path that feeds the fold. A timing with the machine
idle is **owed**.

## 9. Faults, each with its failing input

**F1. "Steady" is said too easily.** MEASURED, `tables/cases.txt` and `tables/survey.txt`.

| Input | What is said |
| --- | --- |
| 0.35 % a plane over 190 planes, the light nearly doubles | "Steady: steps up to 0.4 % ..., 93.6 % over the stack" |
| every second plane 3.9 % dim | "Steady: steps up to 3.9 % ..." |
| 10 % fall over three planes in a capture of 4 (synthetic) | "Steady: ... 11.1 % over the stack" |
| the shutter changes half way: the halves were never compared | "Steady: steps up to 0.0 % ..." |
| planes 90 to 109 missing, light 30 % down after | "Only 170 of 190 planes compared: ... 0.0 % over the stack" |
| real, `stack-1795476520452-8651` (11-23) | "Steady: steps up to 2.6 % ..., 11.3 % over the stack" |

On that real capture the shots inside the groups alone, at still focus, add up to 8 %. `strehl
lamp-check` calls a lamp "not steady" over 0.5 % rms, so two parts of one program would disagree.
Change: do not say "Steady". Say what was tested: "No sudden change: steps up to 2.6 % between
neighbouring planes". Count the gaps between segments, and say "compared in 2 separate parts".

**F2. "Over the stack" is not the light.** Failing input: `stack-1797626842362-115392` (day 12) reads
32.5 %, with all nine sweeps falling 16 to 28 % over the travel in the same way: the lens.
`stack-1795860804269-14989` reads 10.2, 25.8 or 38.7 % by three routes. At 17 units a plane, 190 planes
give 8 to 11 % from the lens alone (DERIVED), so the next close-up will say this on a perfect lamp. It
is also the longest segment only. Change: drop the clause from the warning and from the row, or keep it
in the journal only. Where a change over a few planes is meant, the window (with F7) says it.

**F3. A colour change is invisible.** Failing inputs: section 5, cases 3 and 4, and end to end: a
scratch copy of 8 planes of the butterfly (40 to 47) with every red site of every shot at 0.85 from
plane 44 on (`plant-rv.py`, `colour:44:0.85:1:1`). The lane's checker ends with "steady over 8 planes,
largest step 0.8 %". MEASURED. Change: warn when red or blue differs from green by 3 points or more in
one step, and name the colour.

**F4. The live line cannot say "again".** MEASURED, `replay.rs`, `tables/replay.txt`. On the 12-06
ladder the line stops changing after plane 65; steps of 4 to 7 % at planes 94, 96, 104, 105, 121 and 122
change nothing. Night 11 has 8 steps of 4 % or more; the line stops at plane 27, with three still to
come. A person who looks once and sees "planes 6 and 7" at plane 122 thinks it is over. A single early
step also stays to the end, which is right for the record. Change: say the latest step and the count,
for example "The light changed 12 times, last between planes 121 and 122 (rose 6 %)", and when it has
been quiet since.

**F5. Falls are said as rises.** `percent_of` gives `e^|x| - 1`. A 10 % fall over a window is said as
"fell 11 %" (case 5). Two steps of 12 and 11 % down, together 22 %, are said as 28 % (case 14). Night
11's "31 %" is 24 % of the light before it. In the same sentence a step uses the other measure. Change:
use `step_percent` with the sign.

**F6. The window counts the lens on wide steps.** Section 2, three captures. F5's change removes two of
them (falls of 5.7 and 5.8 %). For the third (356 units in four planes): say nothing from the window
when the lens moved more than about 300 units across it.

**F7. The window needs multiples of four planes.** In a capture of 2 to 4 planes, or across a missing
link, only single steps can warn. Change: use links of two for spans of 2 and 6. Small.

**F8. One of two lamps.** With part of the frame changed, the median follows the larger part. A known
limit; the spread of the block ratios (a quartile range of 0.2 to 1.5 % on steady stacks) could show it
later.

**F9. The sentence does not say what to do, or what was lost.** "Check the light." is all. Someone at
the rig needs: wait until the lamp has settled, then retake the planes named. And the clause for the
shots of a plane should say that the stack takes such a change out.

**F10. The journal's light has a version but no key on the program** (rule 52). The checker's journal is
keyed by the capture's folder, as before this lane. If the measure ever changes, `VERSION` must be
raised by hand. A roll-back loses only the light of the planes the old program checks.

**F11. The live warning is easy to miss, and glance mode does not say it.** Section 10. Failing input:
the lane's own `flight+light` fixture; in glance mode the reason is absent. Change: give the light a
line of its own, first, in the ink of a warning, and say "The light changed" in glance mode.

## 10. (i) The view

MEASURED with a scratch instance (`shots-rv.py`: this review's desktop and engine, scratch settings,
library, cache and `LOCALAPPDATA`, a dead-end controller, offscreen pictures). The capture pictures are
from the lane's fixtures. The Checks rows are real renders of planted copies. Pictures:
`qf-lightwarn/png/`.

- **Look.** Square, ruled, in the instrument's own type and marks. It fits.
- **Steady captures are quiet.** The live line adds nothing (`in-flight-steady.png`).
- **The live warning is easy to miss** (`in-flight-light.png`). It is small grey text run together with
  the counts: "The light dropped 10 % between planes 23 and 24; changed 21 % between the shots of plane
  30 · 61 planes checked · 53 passed first time · ...". The only alarm is the amber mark. In these
  fixtures the mark and "Worth a look" are amber already, because planes were retaken, so there the
  light changes no mark at all.
- **Glance mode does not say it.** VERIFIED in `capture-glance.rs`: the row "Planes pass, 61 of 61"
  turns amber, with no word about the light. That is the view meant to be read from across the room.
  (F11)
- **It stays** to the end of the capture, whatever later planes do. It goes only when a retake replaces
  the plane. See F4.
- **At the end** the sentence heads the feed, in white, with its own mark. A good place.
- **In the stack's Checks** the row is the last, and is counted in "needs a look". Good. The title
  "Light steady" over "Steady: ..." says it twice, and on the copy whose red falls 15 % it is false
  (`red-0.85-row.png`).
- **A fall of 10 % over three planes** on a real copy of 6 planes does warn, because the subject's own
  step of 0.8 % carries one third of it over 4 %. It says "by up to 4 % between planes 41 and 42, and by
  12 % over the stack" (`three-plane-fall-checks.png`). Whether a short capture warns there is chance.
- **Would a person know what to do?** No. See F9.

## 11. (j) Other rigs

VERIFIED in code unless marked.

- **No recorded shutter** (by hand): unknown equals unknown, so all planes are compared. If the person
  changes the shutter unrecorded, it warns. Fair.
- **Single shots:** links work, there is no reading inside a plane. A capture of one single shot says
  "Not measured".
- **Flash:** a scatter of 3 % a flash warns on nearly every capture (the lane's own plant). Stated by
  the lane. With F4 as it is, the line would name one flash pair for ever. There is no setting, by the
  brief.
- **Another sensor:** the colours assume RGGB. The decoder refuses anything else, so this is safe today.
- Nothing names the owner's rig.

## 12. Thresholds I would set

| Reading | Lane | This review | Why |
| --- | --- | --- | --- |
| step | 4 % | 4 % | 0 of 2,151 pass 3 %; the smallest true single warnings are 4 to 5 % |
| window | 6 % over 16 planes | 6 %, only when the lens moved under about 300 units | F6; the lens is 1 % there |
| inside a plane | 6 % | 6 % | nothing read against it; the largest quiet one is 2.5 % |
| colour | names at 2 points | also warns at 3 points | F3; the largest harmless one is 0.77 |
| "steady" | anything under the lines | no such word | F1 |

## 13. Not verified

- A live capture on the rig, a real flash, a second camera.
- The cost with the machine idle (owed).
- The new bulb: whether it is steady is unknown, and so is the rate of true warnings from now on.
- The lens part of the close-up at 17 units a plane is scaled from day 12's sweeps, not measured on a
  steady close-up.

## 14. Delta review: 222f5b67b to 09f8c8986 (2026-12-21)

A closing review: only what would tell the owner something false, or stay silent when it should speak, is
a change request. The rest is one line each in the open list. Scripts, tables and pictures:
[`qf-lightwarn/round2/`](qf-lightwarn/round2/).

**Part 1, the light after the first review: FIT WITH CHANGES** (D1, D2, D3).
**Part 2, the host's messages: FIT WITH CHANGES** (D4).

Build of 09f8c8986 in this review's own target (Compiling seen, exit 0): `strehl.exe` 34018d5874e9...,
`strehl-ui.exe` c0ed94007980....

### Change requests, each with its failing input

**D1. A light change across a gap of 4 to 15 missing planes is called "no sudden change".** MEASURED
(`cases2.rs`, cases B1 to B3). Input: 190 planes, 90 to 96 missing, the light 30 % down after them. The
page says nothing during the capture, and at the end "Only 183 of 190 planes compared: no sudden change,
steps up to 0.0 % between neighbours, up to 0.0 % within 16 planes". The journal holds links of 8 and 16
planes across the gap that read the 30 %, and the reading itself uses one of them to join the levels. The
window drops it because it also wants a chain of links of four. With one or two planes missing the same
fall is said. No kept capture has such a gap with a usable link (`gaps.py` lists none), so the input is
made up. Fix: a link that bridges a gap and passes the line is a change; tell it.

For a gap of 16 planes or more nothing was compared across it, and "in 2 separate parts" is true. That is
enough: no warning wanted there.

**D2. "Let the light settle, then take planes 6 to 19 again" cannot be followed, and names good
planes.** VERIFIED in code: the Capture page offers "Retake" only on a row whose last try failed
(`capture-flight.rs`, `RetakeOffer`). A plane taken whole in changed light passes its checks, so its row
has no such button. The one other way is "Re-shoot" on a region of the finished stack, which does not go
by plane number. The host accepts a retake of any plane. MEASURED: with planes 40 and 50 dim and 41 to 49
good the advice is "take planes 40 to 50 again" (case A2); on the 12-06 ladder it says 6 to 19 while only
6 and 19 are dim, and two planes later it is gone. Fix: name only the planes that differ, and give the row
a "Retake" button; or leave the plane numbers out.

**D3. A slow fall is not read, and that is not said, when 16 planes cross 300 lens units.** MEASURED
(cases D3, D4). Input: a fall of 12 % over 16 planes at 40 units a plane, or of 30 % at 100 units a plane:
"No sudden change". On the owner's lens this begins at 19 units a plane; the close-up of night 11 has 17.
My first review asked for this limit and it is too blunt: the lens's own part is about 1.2 % for 300 units,
so it cannot explain 12 %. Fix: do not drop the window, raise its line by the lens's part (6 % plus 1.2 %
for each 300 units). The three false warnings of the first review stay silent under that rule (DERIVED:
5.7 % against 6.7 %, 6.7 % against 7.4 %, 5.8 % against 8.7 %). No kept capture lost a true warning by it.

**D4. After a capture has ended or stopped, a host that goes silent leaves its last message standing as if
it were current.** MEASURED (`tables/together-silent.txt`). Input: both plugs silent at the end of a run,
the Power row up, then the host gone for 64 s. The row still says "The camera may still be on ... trying
again every 15 s", with no word that the host is silent: `all()` adds "Host not answering" only while the
capture is active. The top bar does say that the rig is offline (VERIFIED in code). The host may have
switched the camera off since, or may itself be dead with the camera on; the row cannot know. Worse after a
fault: "The camera goes off at HH:MM" is worked out at each drawing from the last answer's seconds plus the
time now (`Standing::line`), so with a silent host the time moves on for ever and never comes (VERIFIED in
code; the row staying is measured, the moving clock was not run). Fix: count the time from the moment of the
last answer, and while the host is silent and a message stands say "Last heard at HH:MM", in every phase.
With no message standing, silence after the end needs no word, as the lane has it.

### What holds

- **The fifteen inputs of the first review** give what the lane's table says (MEASURED, the
  first review's `recount.rs`, my build). F1, F2, F4, F5 and F11 are closed. So are F3 for a step and F9 but for D2.
- **False alarms:** all readable captures again (MEASURED, my dumps): no capture warns that did not, and
  the three that stopped were under the line once told as falls, or pushed over it by the lens. The largest colour step on a capture that does
  not warn is 0.97 %. With highlight rungs and shiny subjects in the set, the 3 % line has room.
- **A slow colour change need not be read.** MEASURED (`colour16.py`, `colour-where.py`): over 16 planes red
  or blue moves up to 6.2 % against green on captures whose light is quiet, and the blocks of one
  frame differ among themselves by about as much as they move together. That is subject and focus, not the
  lamp. With the lens still the change is at most 0.6 % over 4 planes. A line at 3 % would give false
  alarms.
- **The live count going back** is right. MEASURED: of seven whole journals it happens once, at plane 57 of
  `stack-1795433406862-8651`: a retake replaced the group, and the change went with it. A count of what
  still stands may fall.
- **Naming no plane after one lasting step** is right: a retake would only move the step.
- **Rule 56:** the checkers of candidates 22 and 23 and of this version read and continue each other's
  journals, whole and cut: 14 of 14 runs exit 0 with the planes whole (MEASURED). The desktops of 23 and
  this version too.
- **Part 2 against the host's own code** (bc05f10e0). MEASURED, `together.py` with `review-serve-tests.rs`:
  the host's worker, session, web server, transfer and plug code on 127.0.0.1, its lane's stand-ins for the
  camera, the PC and the plugs, the real desktop headless beside it. Not the stand-in host of the lane.
  - Both plugs silent at a run's end: the Power row, the lamp and the notice come with the host's message
    and go within a second of its clearing (`tables/together-plug.txt`).
  - The PC gone in a run: "Waiting for the PC" while it waits, then the fault, "The camera goes off at
    19:29", then "Strehl switched the camera off after 90 s without a reconnect"; after the PC is back and
    a reconnect all of it is gone (`tables/together-pc.txt`). No state was refused by the desktop.
  - A second desktop started while a message stood showed it at once (the pictures).
  - The interactive window stays connected on every page (VERIFIED in code, `poll_background`), so leaving
    Capture does not lose a message.
- **The host's `buffer_full`** does not occur in ordinary captures: 0 of 1,070 groups of five kept captures
  had to wait for the queue (DERIVED from their receipts, `pending.py`). So "Waiting for the PC" is no
  false alarm.

### Open list, no change asked

- "No sudden change" speaks of brightness only, and does not say so: red 15 % down over 40 planes reads "up
  to 0.0 % within 16 planes" (case C1). "Brightness steps up to" would be exact.
- One dim plane is told by its larger edge: "rose 5 % between planes 40 and 41". "Plane 40 was 5 %
  darker" would be plainer.
- A dim first or last plane is told as a lasting step.
- `WINDOW_LENS` is in the owner's lens units. The generic quantity is the frame's change of scale across
  the window: 300 units are 0.48 % and 0.55 % of scale on two of the owner's captures (MEASURED,
  `scale-per-unit.py`). The checker's journal does not hold it.
- The host's waiting sentence alternates between two wordings every few seconds, so the row changes height
  and the rows below it move. The host should keep one.
- The host's sentences carry a full request address and an error text; both plugs silent fill 13 lines.
  The host should put what is wrong and what to do first, and the raw cause in its log.
- When one of two plug messages clears, the other is raised again as a new notice.
- The host says "use Reconnect camera"; the desktop's button is called "Recover camera", behind the
  pre-flight sentence.
- In a small window glance mode has room for six lines; a real fault with its address is longer.
- For up to about 30 s after a run ends, while the host is still trying a silent plug, the page says
  "Finished". The host has no message yet.

### Not verified in this round

- Smoothness on a quiet PC, and with a row showing: owed; the coordinator arranges it.
- The reference masters were not rendered again. No fold code changed (VERIFIED, `git diff --stat`); the lane
  rendered six and reports them equal.
- The real host on the rig, its real limits (here 6 times shorter), a real sleep of the PC.
- The clock of D4 with a silent host, a failed group with a silent plug, a silent camera, another device at
  a plug's address and a slow PC are scripted in `together.py` but were not run.
