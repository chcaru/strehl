# Review: the outline, the crumbs and the cover (lane 5)

> **Status, 2026-12-27: read at 6753f61b2 by a reader who wrote none of it. The code: MAY MERGE AS
> DRAFTS, with the conditions of section 9. It does not reach the plan's lines, and says so. The
> second round, at 3c75589e7: see "Short look" at the end.**

Python only: no engine, no render, no fill, no new place. Figures are of my own runs (MEASURED)
unless a line has another label. "Chosen" is the outline that the owner's picture was cut with. x, y
are px of the upright merge; for finished pictures, of that file.

## 1. The grids in the green scarab's yellow bumps

`for-the-root/scarab-grids.png`: two places at 3:1, merge, chosen picture, newer picture, and one
sharp shot.

- **What it is:** rows and columns of light exactly 2 px apart, in small patches beside bright
  yellow bumps. Clearest at 4346,4986 and 4132,4354 of the finished file.
- **Where it comes from: the merge.** At the 344 cells of 8 px where the chosen picture is striped,
  its merge has the same stripes, and the finish makes them 1.1 times as deep. The sharp single
  shots at the eight places that I looked at have none.
- **How deep:** 3.5 % of the light in the middle case, 15 % at the most.

| File | Striped cells | Of those looked at |
| --- | ---: | ---: |
| the merge with no switch | 1,271 | 0.20 % |
| the merge behind the chosen picture | 273 | 0.04 % |
| the merge with the second read for the pits | 21 | under 0.01 % |
| the newer merge, glints mended | 21 | under 0.01 % |
| **the chosen picture** | **344** | 0.12 % |
| **the newer picture** | **36** | 0.01 % |

- **At which size:** 3:1 shows it well. A period of 2 px is averaged away at half size, so no phone
  and no small print can show it (DERIVED). At 1:1 it is a slight roughness.
- The second read takes away nine tenths of it. That is a gain of the newer picture that nobody had
  counted. Why it cures it was not looked into.
- **Another fault stays in both pictures:** square rings some 5 px apart round a few small green or
  yellow glints, as at 2957,2842. They are in both merges. Seen by eye, not counted.
- How it was counted: light times +1, -1 along a line, mean of 9 x 9 px, over 2 % of the light and
  over 3/4 of all the fine contrast there. The no-switch merge shows that the count can go up.

## 2. The measures

- **The order holds.** The done-lines were committed before the workshop's first program was
  written, and the butterfly's list before the first program that ran on it (VERIFIED by commits and
  file times).
- **But the butterfly was no clean test.** A workshop program ran the draft on it, with the list of
  places outside, before the call was first committed. The README should say so. Whether a constant
  was changed for it, I cannot tell.
- **Line 1 repeats.** My runs give the author's four masks bit for bit. My own count, by true
  distance (over 2.3 px) and not by growing:

| Animal, arm | Beyond | Missing | Not named | Places named |
| --- | ---: | ---: | ---: | ---: |
| Scarab, merge | 95 (96) | 54 (59) | 55 (58) | 71 |
| Beetle, merge | 132 (133) | 67 (72) | 104 (107) | 61 |
| Beetle, finished | 33 (35) | 5 (5) | 17 (19) | 29 |

  In brackets the author's. The scarab's finished arm: the same mask, not counted again.
- **The line is not a fair one.** Twenty places by lot where the two part and the shots are kept, at
  3:1 beside the sharp shot (`probes/nearer-0.png`, `nearer-1.png`): **the chosen outline is nearer
  the truth at 9, the call at 5, and at 6 nobody can say.** At 1599,4084 the chosen outline holds a
  glow that the shot does not have; at 5061,2727 its straight line cuts a scale in two. A perfect
  outline would fail the line. A better one: no hair lost, no lit skin cut away, and by lot beside
  the sharp shot.

## 3. Why it fails, by kind

All 348 pieces, each looked at (`probes/tiles-*.png`, my eye; the list is `kinds.json`):

| Kind | Scarab | Beetle | What it costs the picture |
| --- | ---: | ---: | --- |
| **A hair or a leg lost** | **0** | **0** | |
| A rim of glow taken in, 3 to 6 px | 43 | 44 | a grey fringe on black |
| Ground between hairs, claws, legs | 29 | 0 | dim grey webs between them |
| A blurred thing beside the animal | 13 | 5 | a pale ghost beside a claw |
| Loose specks at dark skin | 10 | | little |
| **A bite out of plain skin** | **19** | **14** | **a black notch in the animal: the worst** |
| Dim blurred skin at an edge left out | 19 | 26 | the edge steps back 5 to 20 px |
| Glow that the chosen outline holds | 16 | | none: the call is right |
| A line that a hand drew through black skin | | 110 | none can be told from the picture |

- So over half of the beetle's pieces are the hand's own line. The author says "hairs" of its
  failures nowhere, and is right: hairs are what the call does well.
- **The bites are not in the author's list of weak points, and not on its sheets.** The worst cut
  lit skin: the claw at 1798,2601 stands 417 steps over the ground, and most of it is left out.
- **The cause of four of them is one line** (VERIFIED by a trial in a copy). In `outline.py`,
  `_find`, an island beside black skin is let in only within 12 px of the bridge: `loose &
  up(cv2.dilate(new, disc(3)))`. With the whole island taken: 1798,2601 from .26 of its box to .97,
  1432,2977 from .08 to .99, two more by half; beetle 199 pieces to 196; the scarab's mask the same
  to the bit.
- The others are dim skin beside something bright. There the call asks for 2 % of the lightest near
  by, up to 180 steps, and peels up to 40 px deep from outside.

## 4. What would pass

What exists:

- **The engine's own subject outline is no road for hairs.** The head of `tone-ground.rs` says that
  it leaves out claws and hairs (not repeated by me).
- **The depth file** says for squares of 16 px how sharp the sharpest plane was. Too coarse for a
  hair.
- `lost` and `drawing` answer for one place, or for cells of 40 px.

Tried on the kept windows, three of the scarab and one of the beetle, all planes read (`floor.py`,
`sep.py`, `piece.py`). For each px: the light in the plane that is sharpest near by, the darkest
shot, and how sharp it ever gets.

| Question | Told by |
| --- | --- |
| A blurred thing, or a hair | **How sharp it ever gets.** Under 4 times the bare ground: 7 of 8 blurred things, 17 of 180 pieces of hair, claw or leg edge. By px .93, by the darkest shot .97; the depth file .71 (.5 is chance) |
| Ground between hairs, or a hair | weak: .64 by px; under 20 times the ground 6 of 11, and 26 of 180 hairs |
| A rim of glow, or the skin's edge | not told: the bright edge beside it is sharp. A question of where on the slope to cut |

- The 17 that would be lost are dim: 15 steps at the most. So such a thing is *named*, and not
  dropped.
- One animal, 8 blurred things, and "ground" is what the chosen outline says. It is a pointer, not a
  proof.
- **The road I would take:** the three mends of the draft first, in the picture alone; then
  `outline(S, planes=...)` that reads, where planes are kept, how sharp each doubtful piece ever
  gets, and names it "never sharp". The whole picture needs the planes of every place (plan, item
  9), or this one number from the engine at 2 px and not at 16. That is a small change of the depth
  file, and the root's to weigh.

## 5. Crumbs

My plants on two finished pictures, three lots (`plants.py`). Distance from the outline as it stood
before. A crumb "named" lies in the outline and `unsure` calls it a hair.

| Plant | Found | Else |
| --- | ---: | --- |
| at 64 px, at 32 px | 42 of 42 each | |
| at 16 px, specks and clumps | 30 of 30 | |
| at 16 px, fibres | 0 of 12 | all 12 named |
| **at 8 px** | **9 of 42** | 31 in the outline, 13 of them named; 2 in neither |
| **between hairs** | **3 of 36** | 29 in the outline, 4 of them named; 4 in neither |
| on the animal | 0 of 24 | as the page says |
| glints on hairs | 0 of 30 taken | right |
| hairs drawn out from the animal, 50 to 110 px | 0 of 30 taken | right, all held |

- The page is honest, and stricter than it need be: 16 px for a speck, 32 for a fibre.
- **The README's "22 of 24, crumbs as near as 8 px" hides the case that matters.** That lot lets a
  crumb lie anywhere beyond 8 px, and most lie far off. At 8 px it is about one in five.
- A crumb on an eye or between hairs is not found by this call. The page should say so in its first
  lines, for that is what is asked for most.

## 6. Covers

- **Nothing outside a mask changes:** two runs on the beetle, 4,048 and 1,860 px changed, 0 outside,
  by my own count.
- **What the test proved:** that a patch on faultless skin is not seen. It says nothing of a real
  fault.
- **Two real faults, in the beetle's newer picture before its mend** (`probes/cov.png`, `cov2.png`:
  chosen, fault, `cover`, the finish's own mend):
  - the green patch at 2590,4091: gone; a small violet stroke is copied in. Good enough, and a
    little worse than the finish's fill;
  - **the pink grains in a pit at 5272,3960: worse than the fault.** With a loose mask it lays in a
    large bright glint, with a tight one a small blue-white glint. Both are inventions. The place
    needed its colour changed and not other skin.
- So: flat skin and black ground, yes. In a pit, at a glint, at an edge, no. `cover` takes its best
  match without saying how good it is. **It should give that number and refuse a bad one.**

## 7. Pages, tests, first screen, hand work

- First screen 45 lines. Nothing under `crates`. The sets: outline 15, `test-help.py Pages` 27,
  guards OK; `--check` of finishes, shelf and studies sound.
- **No page says "draft".** The first line of `outline` promises "Finds the animal's outline, legs
  and hairs too".
- "Up to about 2.8 GB" is true: at a guard of 2.5 GB both merges pass and a finished picture of 61
  million px stops for memory. So a lane cannot call it on one under the rules.
- **Sixteen removals, ten seen.** Not seen: the glow no longer peeled; gaps no longer named; slow
  edges no longer named; islands not taken; the faintest specks taken as crumbs; a patch's light not
  led over to its place. The list of unsure places is the call's promise, and two of its kinds have
  no test.
- The branch conflicts with main in `help.py` and `test-help.py`. Main's first screen has 45 lines
  too, so the two must be made one.
- **Of the author's list of hand work, main has now:** `pieces`, with its page (count, size, place
  and sheets of the parts of a mask, so of the difference of two outlines). That does its items 1
  and 2 for masters, and item 11 is gone. Still by hand: roughness and light of the ground, plants
  with a key, crops of several pictures in a mixed order, px that differ between two files, lit px
  of the ground, a viewer for finished files, the best, typical and worst place, and lines on a
  sheet.

## 8. The three sheets

Honest in their places and their titles: the worst place is the worst by their rule. Not to be sent
as they are:

- "as Strehl develops it" over each row, and "a finished picture ... no record lies beside it" three
  times below, are not so for the beetles: the sheet itself says that it is the merge before any
  finish.
- The rule leaves out the bites, so the fault that costs most is not shown.
- The butterfly's third row shows no line at all, and does not say so.

After that, one sheet, the scarab's, with this sentence: "A program found this line by itself. It
keeps every hair, and it still takes in some ground between claws, so nothing of yours is cut with
it yet."

## 9. Verdict

**MAY MERGE AS DRAFTS**, when:

1. the first line of the pages of `outline` and `crumbs` says "A draft, to look at and correct", and
   `cover`'s says that it is for flat skin and black ground;
2. the README has the bites, the crumbs at 8 px and between hairs, and the butterfly's earlier run;
3. the conflict with main is solved, with 45 lines.

**The second round, shortest first:**

1. Islands taken whole (one line, tried), with a test that fails without it.
2. Tests for gaps, slow edges and the peeling.
3. `cover`: how good is the match, and a refusal.
4. No peeling and no 180 steps where the dim side is skin: the other 29 bites.
5. The edge cut at half of its own slope, against the grey fringe.
6. Pockets between hairs left open where they are as dark as the glow round them.
7. A finder for crumbs between hairs and within 16 px, by form and colour.
8. "Never sharp", from the planes, for blurred things.
9. A new line 1, beside the sharp shots, by lot.

By hand: 437 lines of probes. Bench calls: 11 (`outline` 6, `crumbs` 3, `cover` 2). `judge` was used
for its inner parts only: no call gives the sharp shot at twenty places, or reads all planes of a
window. First result that can be repeated with one command, the count of stripes: 2 minutes. The
sheet of the grids: 6.

## Short look: the second round, at 3c75589e7

> **MAY MERGE AS DRAFTS.** Two sentences in the pages and the README want a new figure or word, and
> one label on the owner's sheet is not true. My own runs (MEASURED), unless a line says otherwise.

**1. The bites.** A bite counts as still there when over a quarter of its pixels are out, by hole.

| | Before | Now | px out before | px out now |
| --- | ---: | ---: | ---: | ---: |
| Green scarab, the merge | 19 | 3 | 10,913 | 1,252 |
| Black jewel beetle, the merge | 14 | 12 | 6,001 | 3,302 |

- The lane says 10 for the beetle. It counts only what lies past the 2.3 px line; I count the whole
  hole. At 1507,2932 and 3428,1474 the bright part is back and a dark rim is out, so 10 is fair.
- The lit claw at 1798,2601 is whole: 1,286 px were out, now none.
- **"As dark as the ground itself" is not true of all ten.** They stand 3 to 14 steps over the ground.
  What is out within 60 px of them stands at 0 to 1 (at 5143,3076: 6). In the finished picture they
  show at 7 to 19 of 255 in the middle, and up to 54. A cut by this line would leave a faint notch at
  5925,4621 (1,249 px) and at 5143,3076. The others a person would hardly miss. "As dark as the glow
  beside them" would be true.
- No hair and no leg is lost: no new piece is missing on the scarab, one on the beetle, at 5842,4459,
  and that is dark ground beside a lit scale. The finished scarab's mask is round one's, to the bit.
- The nine new pieces beyond the line on the scarab: eight pockets of ground or glow in the angle
  between a hair and the body or a leg, and one rim (4722,3275). None is animal. Whole counts now: 103
  beyond and 34 missing on the scarab, 131 and 66 on the beetle. Line 1 stays failed.

**2. The pages.** "A draft" stands in the first line of all three. The figures of `crumbs` repeat with
the new outline: 42 of 42 at 32 px and at 64, 30 of 42 at 16 (no fibre), 9 of 42 at 8, 3 of 36 between
hairs, 0 of 24 on the animal. Those of `outline` (87, 29, 18) are my counts of round one. **The 29 is
now 37**, by the eight pockets. The 13 is the lane's count, and fair.

**3. `cover`.** The pink grains are refused with both of my masks: "no patch fits the fault ... what
lies round the fault is like no other place (off by 0.19 ...). Nothing was written". Nothing was. The
green patch goes. With `kind='colour'` the pink turns to pale teal.

- The lane's six by lot: three refused, as it says. What two of them would have brought is wrong: a
  green glint on the butterfly, an orange spot on the scarab at 3076,5345. The third, at 3047,4083,
  would have looked right: too strict there. (The scarab's two at a radius of my own, 12 px.)
- The three that pass are honest.
- **16 more by a lot of my own: 14 pass, 2 are refused. Two of the 14 bring what was not there:** a red
  drop and a glint at 4113,5192, and a grey flake on plain skin at 4235,2864, both on the scarab. Such
  a colour lies in the rim, so the limit cannot see it. The page says "look at each": it must stay.
- Outside a mask 0 px changed, in every cover that I laid. These ran on crops of 700 px.

**4. Memory.** 1.90 GB at the most for the finished scarab, under a guard of 2.5 GB.

**5. Tests.** 26 of the lane's, 27 of `Pages`, all OK. The first screen has 45 lines. `finishes`,
`shelf` and `studies` are sound. Six removals of my own: four seen. **Two are not:** the limit on a
strange colour in `kind='colour'`, and `TRIES` set to 1 (7 of my covers needed 2 to 8 tries).

**6. The owner's sheet.** 1,374 px wide, the footer is right, a mended bite and one that is left are
shown. **One label is not true: "your line, by hand".** The finish's own record gives that outline as
made by a rule, and the owner drew none of it. "The line of your finish", as the footer has it, is
right. Mend it before it is sent. My sentence for it: "A program found the yellow line by itself. It
keeps every hair, but takes in ground between claws and still cuts into dark skin at three places, so
nothing of yours is cut with it."

**7. Verdict: MAY MERGE AS DRAFTS.** With the merge or right after: 29 to 37 in the page of `outline`,
"as dark as the glow beside it" in the README, and tests for the two removals.

By hand: 109 lines. Bench calls: 90 (`cover` 74, `outline` 10 with those inside `crumbs`, `crumbs` 6).
First result that can be repeated with one command, the scarab's count: 1 minute 15 seconds.
Pictures: `for-the-root/beetle-bites.png`, `scarab-nine-new.png`, `covers-lot.png` (each four:
as it was, the call, the best match without limits, the colour alone; black means refused).
